#include <Dynamixel2Arduino.h>

// OpenCR specific definitions for Dynamixel
#define DXL_SERIAL   Serial3 // OpenCR uses Serial3 for Dynamixels
#define DEBUG_SERIAL Serial  // USB PC connection
const int DXL_DIR_PIN = 84;  // OpenCR DIR PIN

// TurtleBot3 Motor IDs
const uint8_t LEFT_MOTOR_ID = 1;
const uint8_t RIGHT_MOTOR_ID = 2;

// Velocity constants
const int SPEED_STRAIGHT = 150;
const int SPEED_TURN = 100;

const float DXL_PROTOCOL_VERSION = 2.0;

// Initialize Dynamixel interface
Dynamixel2Arduino dxl(DXL_SERIAL, DXL_DIR_PIN);

void setup() {
  DEBUG_SERIAL.begin(9600); // Same Baud Rate as pi_tracker.py
  
  // Power on the OpenCR Dynamixel ports
  pinMode(BDPIN_DXL_PWR_EN, OUTPUT);
  digitalWrite(BDPIN_DXL_PWR_EN, HIGH);
  delay(500); // wait for power
  
  dxl.begin(1000000); // Default baudrate for TB3 Dynamixels
  dxl.setPortProtocolVersion(DXL_PROTOCOL_VERSION);
  
  // Setup Motors
  // Disable torque to change mode
  dxl.torqueOff(LEFT_MOTOR_ID);
  dxl.torqueOff(RIGHT_MOTOR_ID);
  
  // Set Operating Mode to Velocity 
  dxl.setOperatingMode(LEFT_MOTOR_ID, OP_VELOCITY);
  dxl.setOperatingMode(RIGHT_MOTOR_ID, OP_VELOCITY);
  
  // Re-enable torque
  dxl.torqueOn(LEFT_MOTOR_ID);
  dxl.torqueOn(RIGHT_MOTOR_ID);
  
  DEBUG_SERIAL.println("OpenCR Ready! Waiting for F/B/L/R/S from Pi via Serial...");
}

void loop() {
  // Read from python script (USB Serial)
  if (DEBUG_SERIAL.available() > 0) {
    char command = DEBUG_SERIAL.read();
    
    // Note: Dynamixel ID 1 (Left) & 2 (Right) might have inverted directions depending on how they are mounted.
    // Generally, positive velocity is forward for one, and negative for the other. 
    // Usually, on a TurtleBot3, Left Motor (ID 1) goes forward with positive values and Right Motor (ID 2) goes forward with negative values (or vice versa).
    // Adjust signs if necessary!
    
    switch (command) {
      case 'F': // Forward
        dxl.setGoalVelocity(LEFT_MOTOR_ID, SPEED_STRAIGHT);
        dxl.setGoalVelocity(RIGHT_MOTOR_ID, SPEED_STRAIGHT);
        break;
      case 'B': // Backward
        dxl.setGoalVelocity(LEFT_MOTOR_ID, -SPEED_STRAIGHT);
        dxl.setGoalVelocity(RIGHT_MOTOR_ID, -SPEED_STRAIGHT);
        break;
      case 'L': // Spin Left
        dxl.setGoalVelocity(LEFT_MOTOR_ID, -SPEED_TURN);
        dxl.setGoalVelocity(RIGHT_MOTOR_ID, SPEED_TURN);
        break;
      case 'R': // Spin Right
        dxl.setGoalVelocity(LEFT_MOTOR_ID, SPEED_TURN);
        dxl.setGoalVelocity(RIGHT_MOTOR_ID, -SPEED_TURN);
        break;
      case 'S': // Stop
        dxl.setGoalVelocity(LEFT_MOTOR_ID, 0);
        dxl.setGoalVelocity(RIGHT_MOTOR_ID, 0);
        break;
    }
  }
}
