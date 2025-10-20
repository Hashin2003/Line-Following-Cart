// ============================================================
// Curtin University
// Mechatronics Engineering
// Team Tritans - IR Sensor Serial Interface for Arduino Nano
// WITH START/STOP CONTROL + WHITE LINE FOLLOWER + REVERSE
// ============================================================

// ====== SYSTEM STATE ======
bool systemRunning = false;  // Tracks if system is started or stopped

// ====== HARDCODED SPEED VALUES ======
// Forward speeds (0-100 scale, mapped to 0-255)
const byte FORWARD_SPEED_LEFT = 65;   // Left motor forward speed
const byte FORWARD_SPEED_RIGHT = 65;  // Right motor forward speed

// Reverse speeds (0-100 scale, mapped to 0-255)
const byte REVERSE_SPEED_LEFT = 35;   // Left motor reverse speed
const byte REVERSE_SPEED_RIGHT = 35;  // Right motor reverse speed

// Turn adjustment values
const byte TURN_ADJUST_STRONG = 55;   // Strong turn adjustment
const byte TURN_ADJUST_MEDIUM = 45;   // Medium turn adjustment
const byte TURN_ADJUST_WEAK = 10;     // Weak turn adjustment

// ====== PORT VALUES ======
byte output1 = 255;
byte output2 = 255;
byte input1 = 0;
byte input2 = 0;

// Store actual PWM values (0–255)
byte pwm1_value = 0;
byte pwm2_value = 0;

// Serial communication bytes
byte startByte = 0;
byte commandByte = 0;
byte dataByte = 0;
byte checkByte = 0;
byte checkSum = 0;

// Constants
const byte START = 255;
const byte INPUT1 = 0;
const byte INPUT2 = 1;
const byte OUTPUT1 = 2;
const byte OUTPUT2 = 3;
const byte READ_IR = 4;
const byte START_CMD = 5;
const byte STOP_CMD = 6;
const byte REVERSE_CMD = 7;  // NEW: Reverse command

// ====== PIN ASSIGNMENTS ======
const byte DACPIN1[8] = {9,8,7,6,5,4,3,2};
const byte DACPIN2[8] = {A2,A3,A4,A5,A1,A0,11,10};
const byte IR_SENSOR_LEFT  = A6;
const byte IR_SENSOR_RIGHT = A7;

// IR Sensor variables
int sensorValue1 = 0;
int sensorValue2 = 0;
unsigned long lastSensorRead = 0;
const unsigned long sensorReadInterval = 200;  // 200ms

// Operation mode
enum OperationMode {
  MODE_STOPPED,
  MODE_FORWARD,
  MODE_REVERSE
};
OperationMode currentMode = MODE_STOPPED;

// ============================================================
// ===== MAPPING FUNCTION: GUI (0-100) to Hardware (0-255) =====
byte guiToHardware(byte guiValue) {
  guiValue = constrain(guiValue, 0, 100);
  return constrain(round(guiValue * 2.55), 0, 255);
}

// ============================================================
// ===== DAC CONTROL FUNCTIONS =====
void outputToDAC1(byte data) {
  for (int i = 0; i <= 7; i++)
    digitalWrite(DACPIN1[i], ((data >> i) & 1) ? HIGH : LOW);
}

void outputToDAC2(byte data) {
  for (int i = 0; i <= 7; i++)
    digitalWrite(DACPIN2[i], ((data >> i) & 1) ? HIGH : LOW);
}

void initDACs() {
  for (int i = 0; i <= 7; i++) {
    pinMode(DACPIN1[i], OUTPUT);
    pinMode(DACPIN2[i], OUTPUT);
  }
}

// ============================================================
// ===== START/STOP/REVERSE FUNCTIONS =====
void startSystem() {
  systemRunning = true;
  currentMode = MODE_FORWARD;

  // Convert hardcoded forward values to hardware scale
  pwm1_value = guiToHardware(FORWARD_SPEED_LEFT);
  pwm2_value = guiToHardware(FORWARD_SPEED_RIGHT);

  outputToDAC1(pwm1_value);
  outputToDAC2(pwm2_value);

  Serial.println("SYSTEM STARTED - FORWARD MODE");
  Serial.print("Left Speed: ");
  Serial.print(FORWARD_SPEED_LEFT);
  Serial.print(" -> HW=");
  Serial.print(pwm1_value);
  Serial.print(" | Right Speed: ");
  Serial.print(FORWARD_SPEED_RIGHT);
  Serial.print(" -> HW=");
  Serial.println(pwm2_value);
}

void reverseSystem() {
  systemRunning = true;
  currentMode = MODE_REVERSE;

  // Convert hardcoded reverse values to hardware scale
  pwm1_value = guiToHardware(REVERSE_SPEED_LEFT);
  pwm2_value = guiToHardware(REVERSE_SPEED_RIGHT);

  outputToDAC1(pwm1_value);
  outputToDAC2(pwm2_value);

  Serial.println("SYSTEM STARTED - REVERSE MODE");
  Serial.print("Left Speed: ");
  Serial.print(REVERSE_SPEED_LEFT);
  Serial.print(" -> HW=");
  Serial.print(pwm1_value);
  Serial.print(" | Right Speed: ");
  Serial.print(REVERSE_SPEED_RIGHT);
  Serial.print(" -> HW=");
  Serial.println(pwm2_value);
}

void stopSystem() {
  systemRunning = false;
  currentMode = MODE_STOPPED;

  // Neutral 50% (128 in hardware)
  outputToDAC1(128);
  outputToDAC2(128);
  pwm1_value = 128;
  pwm2_value = 128;

  Serial.println("SYSTEM STOPPED - DACs set to 50% (128)");
}

// ============================================================
// ===== IR SENSOR READING FUNCTION =====
void readAndSendIRSensors() {
  sensorValue1 = analogRead(IR_SENSOR_LEFT);
  sensorValue2 = analogRead(IR_SENSOR_RIGHT);

  byte ir1_8bit = map(sensorValue1, 0, 1023, 0, 255);
  byte ir2_8bit = map(sensorValue2, 0, 1023, 0, 255);

  Serial.write(START);
  Serial.write(READ_IR);
  Serial.write(ir1_8bit);
  Serial.write(ir2_8bit);

  byte checkSum = (START + READ_IR + ir1_8bit + ir2_8bit) & 0xFF;
  Serial.write(checkSum);
}

// ============================================================
// ===== FORWARD MODE: IR-BASED MOVEMENT (WHITE LINE FOLLOW) =====
char lastWhiteSeen = 'N';

void processIRSensorsForward() {
  int irLeft = analogRead(IR_SENSOR_LEFT);
  int irRight = analogRead(IR_SENSOR_RIGHT);

  Serial.print("FORWARD | IR_L: ");
  Serial.print(irLeft);
  Serial.print(" | IR_R: ");
  Serial.println(irRight);

  const int WHITE_MIN = 10;
  const int WHITE_MAX = 100;
  const int BLACK_MIN = 600;

  // Forward line following logic
  if ((irLeft >= WHITE_MIN && irLeft <= WHITE_MAX) && 
      (irRight >= WHITE_MIN && irRight <= WHITE_MAX)) {
    // Both on white → straight
    outputToDAC1(pwm1_value);
    outputToDAC2(pwm2_value);
    lastWhiteSeen = 'N';
    Serial.println("FWD: STRAIGHT");
  }
  else if ((irLeft >= WHITE_MIN && irLeft <= WHITE_MAX) && (irRight > BLACK_MIN)) {
    // Left on white, right on black → turn right
    outputToDAC1(pwm1_value);
    outputToDAC2(pwm2_value-40);
    lastWhiteSeen = 'L';
    Serial.println("FWD: TURN RIGHT");
  }
  else if ((irRight >= WHITE_MIN && irRight <= WHITE_MAX) && (irLeft > BLACK_MIN)) {
    // Right on white, left on black → turn left
    outputToDAC1(pwm1_value-40);
    outputToDAC2(pwm2_value);
    lastWhiteSeen = 'R';
    Serial.println("FWD: TURN LEFT");
  }
  else if ((irLeft > BLACK_MIN) && (irRight > BLACK_MIN)) {
    // Both on black → search
    if (lastWhiteSeen == 'L') {
      outputToDAC1(pwm1_value);
      outputToDAC2(150);
      Serial.println("FWD: SEARCH LEFT");
    } 
    else if (lastWhiteSeen == 'R') {
      outputToDAC1(150);
      outputToDAC2(pwm2_value);
      Serial.println("FWD: SEARCH RIGHT");
    } 
    else {
      outputToDAC1(50);
      outputToDAC2(50);
      Serial.println("FWD: LOST → STOP");
    }
  }
  else {
    outputToDAC1(50);
    outputToDAC2(50);
    Serial.println("FWD: UNKNOWN → STOP");
  }
}

// ============================================================
// ===== REVERSE MODE: IR-BASED MOVEMENT (INVERTED LOGIC) =====
char lastWhiteSeenReverse = 'N';

void processIRSensorsReverse() {
  int irLeft = analogRead(IR_SENSOR_LEFT);
  int irRight = analogRead(IR_SENSOR_RIGHT);

  Serial.print("REVERSE | IR_L: ");
  Serial.print(irLeft);
  Serial.print(" | IR_R: ");
  Serial.println(irRight);

  const int WHITE_MIN = 10;
  const int WHITE_MAX = 100;
  const int BLACK_MIN = 600;

  // Reverse line following logic (sensors at front, moving backward)
  if ((irLeft >= WHITE_MIN && irLeft <= WHITE_MAX) && 
      (irRight >= WHITE_MIN && irRight <= WHITE_MAX)) {
    // Both on white → straight backward
    outputToDAC1(pwm1_value);
    outputToDAC2(pwm2_value - TURN_ADJUST_WEAK);
    lastWhiteSeenReverse = 'N';
    Serial.println("REV: STRAIGHT BACK");
  }
  else if ((irLeft >= WHITE_MIN && irLeft <= WHITE_MAX) && (irRight > BLACK_MIN)) {
    // Left on white, right on black → turn left (backing up)
    outputToDAC1(pwm1_value - TURN_ADJUST_WEAK);
    outputToDAC2(pwm2_value + TURN_ADJUST_MEDIUM);
    lastWhiteSeenReverse = 'L';
    Serial.println("REV: TURN LEFT");
  }
  else if ((irRight >= WHITE_MIN && irRight <= WHITE_MAX) && (irLeft > BLACK_MIN)) {
    // Right on white, left on black → turn right (backing up)
    outputToDAC1(pwm1_value + TURN_ADJUST_STRONG);
    outputToDAC2(pwm2_value);
    lastWhiteSeenReverse = 'R';
    Serial.println("REV: TURN RIGHT");
  }
  else if ((irLeft > BLACK_MIN) && (irRight > BLACK_MIN)) {
    // Both on black → search
    if (lastWhiteSeenReverse == 'L') {
      outputToDAC1(pwm1_value - TURN_ADJUST_WEAK);
      outputToDAC2(pwm2_value + TURN_ADJUST_STRONG + 10);
      Serial.println("REV: SEARCH LEFT");
    } 
    else if (lastWhiteSeenReverse == 'R') {
      outputToDAC1(pwm1_value + TURN_ADJUST_STRONG + 20);
      outputToDAC2(pwm2_value);
      Serial.println("REV: SEARCH RIGHT");
    } 
    else {
      outputToDAC1(50);
      outputToDAC2(50);
      Serial.println("REV: LOST → STOP");
    }
  }
  else {
    outputToDAC1(50);
    outputToDAC2(50);
    Serial.println("REV: UNKNOWN → STOP");
  }
}

// ============================================================
// ===== SETUP =====
void setup() {
  Serial.begin(9600);
  initDACs();

  outputToDAC1(128);
  outputToDAC2(128);
  pwm1_value = pwm2_value = 128;

  pinMode(IR_SENSOR_LEFT, INPUT);
  pinMode(IR_SENSOR_RIGHT, INPUT);

  Serial.println("=== Team Tritans IR Sensor System with Reverse ===");
  Serial.println("System STOPPED - DACs at 50% (128)");
  Serial.println("Commands: START (forward), REVERSE, STOP");
  Serial.print("Forward Speeds: L=");
  Serial.print(FORWARD_SPEED_LEFT);
  Serial.print(" R=");
  Serial.println(FORWARD_SPEED_RIGHT);
  Serial.print("Reverse Speeds: L=");
  Serial.print(REVERSE_SPEED_LEFT);
  Serial.print(" R=");
  Serial.println(REVERSE_SPEED_RIGHT);
  Serial.println("Listening for commands...");
}

// ============================================================
// ===== MAIN LOOP =====
void loop() {
  // Run appropriate line-following logic based on mode
  if (systemRunning) {
    if (currentMode == MODE_FORWARD) {
      processIRSensorsForward();
    } else if (currentMode == MODE_REVERSE) {
      processIRSensorsReverse();
    }
  }

  // Handle incoming serial commands
  if (Serial.available() >= 4) {
    startByte = Serial.read();
    if (startByte == START) {
      commandByte = Serial.read();
      dataByte = Serial.read();
      checkByte = Serial.read();
      checkSum = (startByte + commandByte + dataByte) & 0xFF;

      if (checkByte == checkSum) {
        switch (commandByte) {
          case START_CMD: 
            startSystem(); 
            break;
            
          case REVERSE_CMD:
            reverseSystem();
            break;
            
          case STOP_CMD: 
            stopSystem(); 
            break;
            
          case READ_IR: 
            readAndSendIRSensors(); 
            break;

          case INPUT1:
            input1 = map(analogRead(IR_SENSOR_LEFT), 0, 1023, 0, 255);
            Serial.write(START); 
            Serial.write(commandByte);
            Serial.write(input1);
            Serial.write((START + commandByte + input1) & 0xFF);
            break;

          case INPUT2:
            input2 = map(analogRead(IR_SENSOR_RIGHT), 0, 1023, 0, 255);
            Serial.write(START); 
            Serial.write(commandByte);
            Serial.write(input2);
            Serial.write((START + commandByte + input2) & 0xFF);
            break;
        }
      } else {
        Serial.println("ERR:Checksum");
      }
    }
  }
}

// ============================================================
// ===== UTILITY FUNCTIONS =====
bool isSystemRunning() { return systemRunning; }
byte getPWM1() { return pwm1_value; }
byte getPWM2() { return pwm2_value; }
int getIR1_Raw() { return analogRead(IR_SENSOR_LEFT); }
int getIR2_Raw() { return analogRead(IR_SENSOR_RIGHT); }
byte getIR1_8bit() { return map(analogRead(IR_SENSOR_LEFT), 0, 1023, 0, 255); }
byte getIR2_8bit() { return map(analogRead(IR_SENSOR_RIGHT), 0, 1023, 0, 255); }
OperationMode getCurrentMode() { return currentMode; }