# Raspberry Pi 5 Step-by-Step Setup Guide

This guide will walk you through completely setting up your Raspberry Pi 5 from scratch so it can run the object detection robot.

## Step 1: Install the Operating System (Raspberry Pi OS)
1. On your main computer, download and install the **Raspberry Pi Imager** from the official website.
2. Insert your MicroSD card (at least 16GB, class 10 recommended) into your computer.
3. Open the Raspberry Pi Imager.
4. **Choose Device:** Select **Raspberry Pi 5**.
5. **Choose OS:** Select **Raspberry Pi OS (64-bit)**. 
6. **Choose Storage:** Select your MicroSD card.
7. Click **Next** -> **Edit Settings**. Here you should:
   * Set a hostname (e.g., `robot-pi`)
   * Enable SSH (Use password authentication)
   * Set a username and password (e.g., `pi` and `password`)
   * Configure your Wi-Fi credentials so it automatically connects to your network.
8. Click **Save** and then **Write**. Wait for it to finish and verify.

## Step 2: Connect Hardware
1. **Camera Connection:** 
   * The Raspberry Pi 5 has two smaller, higher-density MIPI ports. You will likely need a **Pi 5 specific camera ribbon cable** (it's narrower on the Pi side). 
   * Lift the plastic tab on the `CAM/DISP 0` port, insert the ribbon cable (metal contacts facing the center of the board), and press the tab down.
2. **Arduino Connection:** Connect the Arduino Uno to one of the Pi's USB ports using a USB cable.
3. Insert the MicroSD card and power on the Raspberry Pi 5 using the official 27W USB-C power supply (or a reliable power bank capable of 5V/3A+).

## Step 3: Enabling Camera & Updating System
If you connected a monitor to your Pi, open a terminal. If not, SSH into it from your computer (`ssh pi@robot-pi.local`).

1. Update your system to the latest packages:
   ```bash
   sudo apt update && sudo apt full-upgrade -y
   ```
2. Open the Raspberry Pi Configuration Tool:
   ```bash
   sudo raspi-config
   ```
3. Navigate to **Interface Options**, select **Camera** (or Legacy Camera depending on the module version) and enable it. 
   *(Note: For modern Pi OS Bookworm with new camera modules, it is often auto-detected via libcamera, but standard CSI modules might need legacy support turned on if OpenCV struggles to find it).*
4. Navigate to **Finish** and select **Yes** to reboot the Pi.

## Step 4: Python Environment & Dependencies
The newest Raspberry Pi OS (Bookworm) uses strict Python environments. Furthermore, because you are using the official **Raspberry Pi Camera Module** on a Pi 5, it is highly recommended to install OpenCV via the `apt` system repository, as this version comes specifically compiled and hooked into the Pi's `libcamera` streaming architecture.

1. Open your terminal on the Pi.
2. Install the native OpenCV package tailored for the Pi:
   ```bash
   sudo apt install python3-opencv -y
   ```
3. Create a folder for the project and move into it:
   ```bash
   mkdir ~/robot_project
   cd ~/robot_project
   ```
4. Create a Python Virtual Environment but use the `--system-site-packages` flag so it inherits the OpenCV library we just downloaded!
   ```bash
   python3 -m venv env --system-site-packages
   ```
5. Activate the environment:
   ```bash
   source env/bin/activate
   ```
   *(You should see `(env)` appear before your terminal prompt).*
6. Install purely Python-based libraries:
   ```bash
   pip install pyserial
   ```

## Step 5: Transfer the Code 
You need to put `pi_tracker.py` onto your Raspberry Pi.
* If you are using a monitor/mouse on the Pi, simply copy the code and save it as `pi_tracker.py` inside the `~/robot_project` folder.
* If you are using SSH, you can easily copy it from your main PC terminal using SCP:
  ```bash
  scp "d:\object detation bot\pi_tracker.py" pi@robot-pi.local:~/robot_project/
  ```

## Step 6: Identify Arduino Port
With the Arduino plugged in via USB, you need to find which port the Pi assigned to it.
Run this command in the Pi's terminal:
```bash
ls /dev/ttyA* /dev/ttyU*
```
You should see something like `/dev/ttyACM0` or `/dev/ttyUSB0`.
If the port in your terminal differs from `/dev/ttyACM0`, you must edit `pi_tracker.py` and update the `SERIAL_PORT` variable to match!

## Step 7: Run the Robot!
Ensure your Arduino is flashed with the `arduino_controller.ino` code and the batteries are turned on to power the L298N motor driver.

Run the script on your Raspberry Pi:
```bash
cd ~/robot_project
source env/bin/activate
python pi_tracker.py
```

* **First Run:** It will take a few seconds to automatically download the MobileNet SSD AI files. 
* **Following Runs:** It will instantly open the camera stream and begin tracking objects. Ensure the room has decent lighting for the best tracking performance!
