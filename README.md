# Object Detection Tracking Robot (Pi 5 + Arduino UNO)

This project contains two primary pieces of software that together create an autonomous tracking robot. It uses a **Raspberry Pi 5** with a camera to detect objects and an **Arduino UNO** to handle motor controls.

## 1. Project Wiring & Hardware Connections

### Motor Connections (4-Wheel Drive)
We map the left two motors to `Motor A` of the L298N and the right two motors to `Motor B`.
- **Left Motors**: Connect the positive terminals of BOTH left motors to L298N `OUT1` and negative to `OUT2`.
- **Right Motors**: Connect the positive terminals of BOTH right motors to L298N `OUT3` and negative to `OUT4`.

### Arduino to L298N Connections
The Arduino sends logic states and PWM signals to the L298N driver board:
| L298N Pin | Arduino Pin | Description |
|-----------|-------------|-------------|
| ENA | D9 (PWM) | Controls the speed of Left motors |
| IN1 | D8 | Direction 1 (Left) |
| IN2 | D7 | Direction 2 (Left) |
| IN3 | D5 | Direction 1 (Right) |
| IN4 | D4 | Direction 2 (Right) |
| ENB | D3 (PWM) | Controls the speed of Right motors |

### Power Supply Connections
To power both the motors and the Arduino from a single 12V LiPo/Battery pack:
1. **L298N `12V` Terminal**: Connect to the positive (+) of the 12V Battery.
2. **L298N `GND` Terminal**: Connect to the negative (-) of the 12V battery. ***CRITICAL: Also connect a wire from this same `GND` terminal to a `GND` pin on the Arduino Uno! They must share a common ground.***
3. **L298N `5V` Terminal**: (Usually an output if the 5V regulator jumper is installed). You can use this to power the Arduino by connecting it to the `VIN` pin on the Arduino Uno. *Do not use this if you are powering the Arduino separately over USB.*

### Raspberry Pi to Arduino
1. Connect the **Raspberry Pi 5** to the **Arduino UNO** using a standard USB A-to-B cable.
2. This single cable provides automatic Serial communication between both boards. It also provides 5V power to the logic circuit of the Arduino.

---

## 2. Setup Guide

### Uploading to Arduino
1. Open the Arduino IDE.
2. Open `arduino_controller/arduino_controller.ino`.
3. Select your **Arduino Uno** board and correct COM port.
4. Click **Upload**.

### Setting up Raspberry Pi 5
1. Open a terminal on your Raspberry Pi.
2. Ensure you have Python and `pip` installed.
3. Install the required OpenCV and Serial packages:
   ```bash
   pip install opencv-python numpy pyserial
   ```
4. Find the Serial port for your Arduino:
   ```bash
   ls /dev/ttyA*
   ls /dev/ttyU*
   ```
   *Look for something like `/dev/ttyACM0` or `/dev/ttyUSB0`.*
5. Open `pi_tracker.py` and ensure the `SERIAL_PORT` variable matches your discovered port. 

### Running the System
Place your robot in an empty space, run the python script on your Raspberry Pi:
```bash
python3 pi_tracker.py
```
> The script will automatically download the pre-trained `MobileNet SSD` AI parameters on its first launch. Once started, it looks for "Person" by default (this can be changed in the `pi_tracker.py` config).

---

## 3. Optimizations & Optional Upgrades

### Smooth Movement Transitions
The `pi_tracker.py` handles "smooth transitioning" inherently using **Threshold Zones**:
A `CENTER_MARGIN` defines a "deadzone". The robot won't helplessly jitter left and right continuously trying to perfectly align. When the object falls inside this margin width, the robot stops trying to turn and just moves forward. A wider center margin prevents jittering but will cause the robot to track with less narrow accuracy. 

### Speed Control 
You can easily update the speed based on how close the target is:
When you upgrade this system, you can use the `area` calculated in Python to write an integer over serial instead of a static character to scale `analogWrite()`. For example, sending `"F:255"` when far, and `"F:100"` when near. 

### Add PID Control
Replace static `motorSpeed` with a Proportional-Integral-Derivative controller. This entails sending the *offset distance* from the Pi (e.g. Center X minus Target X). The Arduino calculates how sharp the turn needs to be using the `error` signal, adjusting PWM gracefully rather than using tank style on/off turning.
