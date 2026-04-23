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

# ==========================================
# CONFIGURATION
# ==========================================
# Serial Port (Change '/dev/ttyACM0' to your Pi's assigned Arduino port)
SERIAL_PORT = '/dev/ttyACM0'
BAUD_RATE = 9600

# Camera Resolution
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# This threshold determines how sensitive the obstacle avoidance is.
# If the robot stops too far away, increase this number. If it hits things, decrease it.
OBSTACLE_EDGE_THRESHOLD = 3000  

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
    
    # ---------------------------------------------
    # CAMERA INITIALIZATION
    # ---------------------------------------------
    if HAS_PICAMERA:
        print("[INFO] Starting native Pi 5 Camera Stream (Picamera2)...")
        picam2 = Picamera2()
        config = picam2.create_preview_configuration(main={"size": (FRAME_WIDTH, FRAME_HEIGHT), "format": "RGB888"})
        picam2.configure(config)
        picam2.start()
        cap = None
    else:
        print("[INFO] Starting OpenCV Camera Stream...")
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
        picam2 = None
    
    last_command = 'S'
    active_command = 'S'
    
    print("====================================")
    print("   OPENCV OBSTACLE AVOIDANCE MODE   ")
    print("====================================")
    
    while True:
        try:
            if HAS_PICAMERA:
                frame = picam2.capture_array()
                frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            else:
                ret, frame = cap.read()
                if not ret:
                    break
                frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
        except Exception as e:
            print(f"[ERROR] {e}")
            break
            
        start_time = time.time()
        
        # ---------------------------------------------
        # 1. OPENCV IMAGE PROCESSING FOR ENVIRONMENT
        # ---------------------------------------------
        # Convert to Grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Blur the image to remove small noise (like carpet textures)
        blur = cv2.GaussianBlur(gray, (15, 15), 0)
        
        # Use Canny Edge Detection to find the outlines of objects
        edges = cv2.Canny(blur, 30, 100)
        
        # We only care about the lower part of the screen (the floor immediately in front of the robot)
        # Using the bottom half represents roughly the 25cm distance range
        (h, w) = edges.shape
        roi_top = int(h * 0.6) # Start 60% of the way down the image
        roi_edges = edges[roi_top:h, :]
        
        # Count how many "edge" pixels exist in the floor area
        edge_pixels = cv2.countNonZero(roi_edges)
        
        # Draw a visual box on the camera so you can see the detection zone
        cv2.rectangle(frame, (0, roi_top), (w, h), (255, 0, 0), 2)
        cv2.putText(frame, f"Edges: {edge_pixels}", (10, roi_top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
        
        # ---------------------------------------------
        # 2. MOVEMENT LOGIC
        # ---------------------------------------------
        if edge_pixels > OBSTACLE_EDGE_THRESHOLD:
            # The contour/edge mass in front of it is too big! (Obstacle detected at ~25cm)
            cv2.putText(frame, "OBSTACLE! TURNING LEFT...", (w//2-150, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            active_command = 'L'
        else:
            # Path is clear
            cv2.putText(frame, "PATH CLEAR. MOVING FORWARD", (w//2-150, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            active_command = 'F'
            
        # Send command to Serial
        if active_command != last_command:
            send_command(ser, active_command)
            last_command = active_command

        # ---------------------------------------------
        # UI & CLEANUP
        # ---------------------------------------------
        # Show what the robot sees (both normal view and edge map)
        cv2.imshow("Robot View", frame)
        
        # Small preview of the edge detection logic so you can tune it
        edge_preview = cv2.cvtColor(roi_edges, cv2.COLOR_GRAY2BGR)
        cv2.imshow("Edge Detection (Avoidance Zone)", edge_preview)
        
        # Speed Limiter
        elapsed = time.time() - start_time
        if elapsed < 0.1:
            time.sleep(0.1 - elapsed)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # Stop command and cleanup
    send_command(ser, 'S')
    if ser is not None:
        ser.close()
    if HAS_PICAMERA and picam2 is not None:
        picam2.stop()
    cv2.destroyAllWindows()

if __name__ == '__main__':
    main()
