// ----------------------------------------------------
// L298N Motor Driver Pins Configuration
// ----------------------------------------------------
// Motor A (Left Motors)
int enA = 9;   // PWM pin for left motors speed
int in1 = 8;   // Direction pin 1
int in2 = 7;   // Direction pin 2

// Motor B (Right Motors)
int enB = 3;   // PWM pin for right motors speed
int in3 = 5;   // Direction pin 3
int in4 = 4;   // Direction pin 4

// Global Speed Variables (0 - 255)
// 150 is a safe starting speed for forward/backward
int motorSpeed = 150; 
// A 7x7 inch bot turns VERY quickly since it has a short wheelbase.
// Using a slower speed for turning prevents it from overshooting the target.
int turnSpeed = 100; 

void setup() {
  // Set all motor control pins to outputs
  pinMode(enA, OUTPUT);
  pinMode(in1, OUTPUT);
  pinMode(in2, OUTPUT);
  
  pinMode(enB, OUTPUT);
  pinMode(in3, OUTPUT);
  pinMode(in4, OUTPUT);
  
  // Begin Serial communication at 9600 baud
  Serial.begin(9600);
  
  // Ensure motors are initially stopped
  stopMotors();
}

void loop() {
  // Check if there's any data available to read from the Pi
  if (Serial.available() > 0) {
    char command = Serial.read(); // Read the command byte
    
    // Execute action based on command
    switch (command) {
      case 'F':
        moveForward();
        break;
      case 'B':
        moveBackward();
        break;
      case 'L':
        turnLeft();
        break;
      case 'R':
        turnRight();
        break;
      case 'S':
        stopMotors();
        break;
    }
  }
}

// ----------------------------------------------------
// Movement Functions
// ----------------------------------------------------

void moveForward() {
  // Left Motors Forward
  analogWrite(enA, motorSpeed);
  digitalWrite(in1, HIGH);
  digitalWrite(in2, LOW);
  
  // Right Motors Forward
  analogWrite(enB, motorSpeed);
  digitalWrite(in3, HIGH);
  digitalWrite(in4, LOW);
}

void moveBackward() {
  // Left Motors Backward
  analogWrite(enA, motorSpeed);
  digitalWrite(in1, LOW);
  digitalWrite(in2, HIGH);
  
  // Right Motors Backward
  analogWrite(enB, motorSpeed);
  digitalWrite(in3, LOW);
  digitalWrite(in4, HIGH);
}

void turnLeft() {
  // Left Motors Backward
  analogWrite(enA, turnSpeed);
  digitalWrite(in1, LOW);
  digitalWrite(in2, HIGH);
  
  // Right Motors Forward
  analogWrite(enB, turnSpeed);
  digitalWrite(in3, HIGH);
  digitalWrite(in4, LOW);
}

void turnRight() {
  // Left Motors Forward
  analogWrite(enA, turnSpeed);
  digitalWrite(in1, HIGH);
  digitalWrite(in2, LOW);
  
  // Right Motors Backward
  analogWrite(enB, turnSpeed);
  digitalWrite(in3, LOW);
  digitalWrite(in4, HIGH);
}

void stopMotors() {
  // Stop Power to both motors
  analogWrite(enA, 0);
  digitalWrite(in1, LOW);
  digitalWrite(in2, LOW);
  
  analogWrite(enB, 0);
  digitalWrite(in3, LOW);
  digitalWrite(in4, LOW);
}
