import cv2
import numpy as np
import serial
import time
try:
    from picamera2 import Picamera2
    HAS_PICAMERA = True
except ImportError:
    HAS_PICAMERA = False
    print("[WARNING] picamera2 not found. Falling back to OpenCV default camera.")

# Import YOLO (Requires installing ultralytics)
from ultralytics import YOLO
import torch

# Limit PyTorch CPU threads to prevent the Pi 5 from overheating
torch.set_num_threads(2) 

# ==========================================
# CONFIGURATION
# ==========================================
# In YOLO, 'person' is class 0. Change if you want a different object.
TARGET_CLASS_ID = 0  
CONFIDENCE_THRESHOLD = 0.5 

# Serial Port (Change '/dev/ttyACM0' to your Pi's assigned Arduino port)
SERIAL_PORT = '/dev/ttyACM0'
BAUD_RATE = 9600

# Camera Resolution (We use 640x480 as it's standard. 400x300 can hang the PiCamera2 pipeline)
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# Movement Logic Thresholds
# Center deadzone: Increased margin so it doesn't repeatedly jitter left and right
CENTER_MARGIN = 80 
CENTER_X_LEFT = (FRAME_WIDTH // 2) - CENTER_MARGIN
CENTER_X_RIGHT = (FRAME_WIDTH // 2) + CENTER_MARGIN

# Distance estimation (using Bounding Box Area)
AREA_TOO_CLOSE = 45000 # If area is larger than this, it's too close -> BACKWARD
AREA_MIN_TRACK = 500   # Skip noise

# Smoothing / Stutter prevention
TRACKING_TIMEOUT_FRAMES = 5 # Number of frames to keep moving if detection is lost

def init_serial():
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        time.sleep(2) # Give Arduino time to reset
        print("[INFO] Serial connection established.")
        return ser
    except Exception as e:
        print(f"[WARNING] Could not open serial port {SERIAL_PORT}. Running in test mode.")
        return None

def send_command(ser, command):
    if ser is not None:
        ser.write(command.encode('utf-8'))
    print(f"Command -> {command}")

def main():
    ser = init_serial()
    
    print("[INFO] Loading YOLOv8 nano model...")
    # This will automatically download yolov8n.pt the first time it runs
    model = YOLO("yolov8n.pt")
    
    # ---------------------------------------------
    # CAMERA INITIALIZATION
    # ---------------------------------------------
    if HAS_PICAMERA:
        print("[INFO] Starting native Pi 5 Camera Stream (Picamera2)...")
        picam2 = Picamera2()
        
        # Configure the camera to output raw RGB arrays matching our width/height
        config = picam2.create_preview_configuration(main={"size": (FRAME_WIDTH, FRAME_HEIGHT), "format": "RGB888"})
        picam2.configure(config)
        picam2.start()
        cap = None
    else:
        print("[INFO] Starting OpenCV Camera Stream (cv2.VideoCapture)...")
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
        picam2 = None
    
    last_command = 'S'
    active_command = 'S' # The command we intend to execute
    lost_frames_count = 0
    frame_count = 0
    
    while True:
        try:
            if HAS_PICAMERA:
                # Grab frame directly from Pi 5 hardware
                frame = picam2.capture_array()
                
                # Convert Native RGB to OpenCV's BGR color space
                frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                (h, w) = frame.shape[:2]
            else:
                ret, frame = cap.read()
                if not ret:
                    print("[ERROR] Failed to grab frame from OpenCV.")
                    break
                frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
                (h, w) = frame.shape[:2]
                
        except Exception as e:
            print(f"[ERROR] Failed to grab frame: {e}")
            break
        
        # Record start time to calculate and limit FPS
        start_time = time.time()
        
        # Prepare the frame to pass through the neural network using YOLO
        # We process with a smaller imgsz (160) to massively increase speed and reduce heat
        results = model.predict(frame, classes=[TARGET_CLASS_ID], conf=CONFIDENCE_THRESHOLD, imgsz=160, verbose=False)
        
        target_detected = False
        max_confidence = 0
        best_box = None
        
        # Extract detections from YOLO results
        for result in results:
            boxes = result.boxes
            for box in boxes:
                confidence = float(box.conf[0])
                if confidence > max_confidence:
                    max_confidence = confidence
                    # Get box coordinates as integers
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                    best_box = (x1, y1, x2, y2)
                    target_detected = True
                    
        # If we found our targeted object
        if target_detected:
            lost_frames_count = 0 # Reset lost frame counter
            (startX, startY, endX, endY) = best_box
            obj_center_x = (startX + endX) // 2
            obj_center_y = (startY + endY) // 2
            area = (endX - startX) * (endY - startY)
            
            if area > AREA_MIN_TRACK:
                # Draw bounding box and center point
                cv2.rectangle(frame, (startX, startY), (endX, endY), (0, 255, 0), 2)
                cv2.circle(frame, (obj_center_x, obj_center_y), 5, (0, 0, 255), -1)
                cv2.putText(frame, f"Person: {max_confidence:.2f}", (startX, startY - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                
                # Logic for Movement
                if area > AREA_TOO_CLOSE:
                    active_command = 'B' # Object is very large -> Too close
                elif obj_center_x < CENTER_X_LEFT:
                    active_command = 'L' # Object on the left
                elif obj_center_x > CENTER_X_RIGHT:
                    active_command = 'R' # Object on the right
                else:
                    active_command = 'F' # Object in the center

        else:
            lost_frames_count += 1
            if lost_frames_count >= TRACKING_TIMEOUT_FRAMES:
                active_command = 'S' # Object lost for too long -> Stop

        # Send command to Arduino only if it differs from the last one to avoid flooding buffer
        if active_command != last_command:
            send_command(ser, active_command)
            last_command = active_command
            
        # UI Overlays
        cv2.line(frame, (CENTER_X_LEFT, 0), (CENTER_X_LEFT, FRAME_HEIGHT), (255, 255, 0), 2)
        cv2.line(frame, (CENTER_X_RIGHT, 0), (CENTER_X_RIGHT, FRAME_HEIGHT), (255, 255, 0), 2)
        cv2.putText(frame, f"CMD: {active_command}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        
        cv2.imshow("Robot View", frame)
        
        # Give periodic console output so we know it's not frozen
        frame_count += 1
        if frame_count % 10 == 0:
            print(f"[STATUS] Running... Detection: {'YES' if target_detected else 'NO'} | FPS: {1.0/(time.time()-start_time):.1f} | Current CMD: {active_command}")
        
        # Calculate time taken and pause to prevent CPU overheating
        elapsed = time.time() - start_time
        # Aim for a maximum of ~10 FPS to keep Pi cool (0.1 seconds per frame total loop time)
        if elapsed < 0.1:
            time.sleep(0.1 - elapsed)

        # Press 'q' to exit
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # Clean up and ensure stop
    send_command(ser, 'S')
    if ser is not None:
        ser.close()
    if HAS_PICAMERA and picam2 is not None:
        picam2.stop()
    elif not HAS_PICAMERA and cap is not None:
        cap.release()
    cv2.destroyAllWindows()

if __name__ == '__main__':
    main()
