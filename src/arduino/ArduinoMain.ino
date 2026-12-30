#include <LiquidCrystal_I2C.h>
#include <Wire.h>
#include "Adafruit_VL6180X.h"
#include <AccelStepper.h>

// FOR DEBUGGING PURPOSES
//   1 = ON
#define DEBUG 1

// ============================================================
// ERROR CODES — mirrors error_codes.py on the PC side
// Format: <Error,EXXX,short description>
// ============================================================
#define EC_TOF_NOT_FOUND      "E501"   // ToF sensor not found on I2C
#define EC_TOF_SYS_ERR        "E502"   // ToF system error
#define EC_TOF_ECE            "E503"   // ToF ECE failure
#define EC_TOF_NO_CONVERGE    "E504"   // ToF no convergence
#define EC_PICKUP_RETRY       "E505"   // Pickup retry limit reached
#define EC_OVERFLOW_FULL      "E506"   // Overflow tray full
#define EC_CMD_NOT_STARTED    "E507"   // Tray command rejected: machine stopped
#define EC_CMD_STARTED        "E508"   // Manual command rejected: machine running
#define EC_NOT_AT_HOME        "E509"   // Parameter change rejected: not at home
#define EC_HOME_X_FAIL        "E510"   // Homing failed: X endstop
#define EC_HOME_Y_FAIL        "E511"   // Homing failed: Y endstop
#define EC_HOME_Z_FAIL        "E512"   // Homing failed: Z endstop
#define EC_BUF_OVERFLOW       "E513"   // Serial buffer overflow / truncation
#define EC_UNKNOWN_CMD        "E514"   // Unrecognised command received

// Helper macro: sends a structured error over serial and shows code on LCD line 2
// Usage: REPORT_ERROR(EC_TOF_NOT_FOUND, "No ToF sensor")
#define REPORT_ERROR(code, msg) \
  do { \
    Serial.println("<Error," + String(code) + "," + String(msg) + ">"); \
    lcd.setCursor(0, 1); lcd.print(String(code) + " " + String(msg).substring(0, 11)); \
  } while(0)

// Helper function for clarity in code
#define ARRAY_SIZE(x) (sizeof(x) / sizeof((x)[0]))

//Pin Definitions for hardware control
enum Pins { 
    Xmin = 3, Ymin = 14, Zmax = 19,        //Endstops we are using
    Lights = 8, Vacuum1 = 9, Vacuum2 = 10, //Vacuums: Pickup/Release respectively
    Xenable = 38, Yenable = 56, Zenable = 62, E0enable = 24, E1enable = 30, //Motors
    Xstep = 54, Ystep = 60, Zstep = 46, E0step = 26, E1step = 36, //Stepper Controls
    Xdir = 55, Ydir = 61, Zdir = 48, E0dir = 28, E1dir = 34 //Directions
};

// The current step size on XY motors and z motor
#define XY_STEP_RATIO 4
#define Z_STEP_RATIO 4

#define MAX_CARDS_PER_TRAY 400

/**************************
//Initialize sensor
**************************/
const byte SHT_VL1 = 11;
const byte SHT_VL2 = 6;
const byte VL1_ADDRESS = 0x30;
Adafruit_VL6180X vl = Adafruit_VL6180X();
Adafruit_VL6180X vl2 = Adafruit_VL6180X();
uint16_t range[6];                         //Range readings from VL6180X sensor

bool initToFSensors() {
  pinMode(SHT_VL1, OUTPUT);
  pinMode(SHT_VL2, OUTPUT);
  digitalWrite(SHT_VL1, LOW);
  digitalWrite(SHT_VL2, LOW);
  delay(10);
  
  digitalWrite(SHT_VL1, HIGH);
  delay(10);
  if (!vl.begin()) return false;
  vl.setAddress(VL1_ADDRESS);

  digitalWrite(SHT_VL2, HIGH);
  delay(10);
  if (!vl2.begin()) return false;
  delay(10);

  return true;
}

/**************************
//Initialize Display
**************************/
LiquidCrystal_I2C lcd(0x27, 16, 2); 

/**************************
//Initialize Stepper Motors with Accel. and max Speed values
**************************/
AccelStepper stepperZ(AccelStepper::DRIVER, Zstep, Zdir);
AccelStepper stepperY(AccelStepper::DRIVER, Ystep, Ydir);AccelStepper stepperE1(AccelStepper::DRIVER, E1step, E1dir);
AccelStepper stepperX(AccelStepper::DRIVER, Xstep, Xdir);AccelStepper stepperE0(AccelStepper::DRIVER, E0step, E0dir);

// Can change these values if one desires. 
const float Z_TESTED_MAX_SPEED  = 1500.0 * Z_STEP_RATIO;  //steps/sec
const float Z_TESTED_ACCEL      = 2500.0 * Z_STEP_RATIO;  //steps/sec^2
const float XY_TESTED_MAX_SPEED = 700.0 * XY_STEP_RATIO;  //steps/sec
const float XY_TESTED_ACCEL     = 2500.0 * XY_STEP_RATIO;  //steps/sec^2

/**************************
//Initialize calibration and state variables
**************************/
// These should only be changed if the size of the trays change
short Xcal = 330 * XY_STEP_RATIO, Ycal = 455 * XY_STEP_RATIO, Zcal = 100 * Z_STEP_RATIO;

const int MM_FROM_ENDSTOP_TO_TOP_OF_TRAYS = 325;
long steps_away_from_z_endstop = 0;

// We are assuming that we are dropping from 20 mm (see pick()), thus
//  We want to drop it 5 mm more than that to ensure the card is in the tray
//  before release.
long initial_drop_distance = (long)25 * Zcal;
short pickup_threshold = 40, release_threshold = 40;
boolean whichVacuumPicks = false;
short HCC = 50;
uint8_t cardsSinceHoming = 0;

/**************************
//Flags and control variables for Serial communication
**************************/
boolean atHomePosition = false;  //Track if machine is at home position (safe for parameter changes)
boolean machineStarted = false; //Track if machine is in Started state (accepting tray commands)
byte PickupRetry;               //Buffer sizes for serial communication

// This is the variable that shall hold the Python commands
String cmdFromPC = "";

/**************************
//Timers and counters
**************************/
float timeoutcount = 0;
const float timeout = 10;

/**************************
//The array of trays as well as their orientation
**************************/
struct Tray {
  String assignedTrayValue;
  short numCards;
  Tray() { assignedTrayValue.reserve(20); assignedTrayValue = ""; numCards = 0; }
};
const uint8_t numTrays = 35;
Tray trays[numTrays];

/*
   33 25 19 15 17 23 31
 ^ 29 13  7  3  5 11 27
 | 22 10  2  0  1  9 21
 | 30 14  8  4  6 12 28
 Y 34 26 20 16 18 24 32
   X --->
*/
const short XYgrid[5][7] = {{34,26,20,16,18,24,32}, {30,14,8,4,6,12,28}, {22,10,2,0,1,9,21}, {29,13,7,3,5,11,27}, {33,25,19,15,17,23,31}};
const short HOME_X = 3, HOME_Y = 2;

/**************************
//The endstop tracking variables
**************************/
byte X_ENDSTOP_MIN, Y_ENDSTOP_MIN, Z_ENDSTOP_MAX;


void setup() {
  byte pins[] = { Xstep, Ystep, Zstep, E0step, E1step, Xdir, Ydir, Zdir, E0dir, E1dir, Xenable, Yenable, Zenable, E0enable, E1enable, Vacuum1, Vacuum2, Lights};
  for (byte pin : pins) { pinMode(pin, OUTPUT); }  //Set all pins as outputs
  
  // Motors enabled (LOW), vacuums off (LOW), lights ON (HIGH) by default
  digitalWrite(Xenable, LOW);    //X motor enabled
  digitalWrite(Yenable, LOW);    //Y motor enabled  
  digitalWrite(Zenable, LOW);    //Z motor enabled
  digitalWrite(E0enable, LOW);   //E0 motor enabled
  digitalWrite(E1enable, LOW);   //E1 motor enabled
  digitalWrite(Vacuum1, LOW);    //Vacuum1 off
  digitalWrite(Vacuum2, LOW);    //Vacuum2 off
  digitalWrite(Lights, HIGH);    //Lights on by default

  stepperZ.setMaxSpeed(Z_TESTED_MAX_SPEED);   stepperZ.setAcceleration(Z_TESTED_ACCEL);
  stepperX.setMaxSpeed(XY_TESTED_MAX_SPEED);  stepperX.setAcceleration(XY_TESTED_ACCEL);
  stepperE0.setMaxSpeed(XY_TESTED_MAX_SPEED); stepperE0.setAcceleration(XY_TESTED_ACCEL);
  stepperY.setMaxSpeed(XY_TESTED_MAX_SPEED);  stepperY.setAcceleration(XY_TESTED_ACCEL);
  stepperE1.setMaxSpeed(XY_TESTED_MAX_SPEED); stepperE1.setAcceleration(XY_TESTED_ACCEL);

  Serial.begin(9600);                        //Begin serial connection
  digitalWrite(13, HIGH);                    //Turn on the onboard LED for debugging
  while (!Serial) { delay(10); }             //Wait for serial to be ready
  lcd.init();lcd.backlight();lcd.setCursor(0, 0); //Initialize LCD and turn on the backlight

  Serial.println("Adafruit VL6180x test!");  //Print sensor initialization message
  while (!initToFSensors()) {
    REPORT_ERROR(EC_TOF_NOT_FOUND, "No ToF sensor");
    PrintLCD("E501 No ToF", "Check I2C wiring");
    delay(1000);
  }  
  Serial.println("Both sensors found!");PrintLCD("ToF sensor", "found");
  Homemachine(); //Call Homemachine to calibrate the system
  delay(100);
  Serial.println("<Arduino is ready>");
}

void loop() {
  //Assign some initial tray values that are reserved
  if (trays[34].assignedTrayValue != "OverflowTray") {trays[34].assignedTrayValue = "OverflowTray";} //Assign some initial tray values that are reserved
  if (trays[33].assignedTrayValue != "RejectCard") {trays[33].assignedTrayValue = "RejectCard";}

  //Check sensor error status and handle errors accordingly
  uint8_t vl_statuses[] = {vl.readRangeStatus(), vl2.readRangeStatus()}; 
  for (byte i = 0; i < ARRAY_SIZE(vl_statuses); i++) {
    if (vl_statuses[i] == VL6180X_ERROR_NONE) {
      ReadRange(1); 
      Serial.print("Range: "); Serial.println((range[0] + range[1]) / 2);
    } else {PrintLCD("ToF: No range", " ");}

    //Various errors that can happen with the range sensor
    switch (vl_statuses[i]) { 
      case VL6180X_ERROR_SYSERR_1 ... VL6180X_ERROR_SYSERR_5:
        REPORT_ERROR(EC_TOF_SYS_ERR, "System error"); break;
      case VL6180X_ERROR_ECEFAIL:
        REPORT_ERROR(EC_TOF_ECE, "ECE failure"); break;
      case VL6180X_ERROR_NOCONVERGE:
        REPORT_ERROR(EC_TOF_NO_CONVERGE, "No convergence"); break;
      case VL6180X_ERROR_RANGEIGNORE:
        Serial.println("<Info,E504,Ignoring range>"); break;
      case VL6180X_ERROR_SNR:
        REPORT_ERROR(EC_TOF_SYS_ERR, "Signal/Noise err"); break;
      case VL6180X_ERROR_RAWUFLOW:
        REPORT_ERROR(EC_TOF_SYS_ERR, "Raw underflow"); break;
      case VL6180X_ERROR_RAWOFLOW:
        REPORT_ERROR(EC_TOF_SYS_ERR, "Raw overflow"); break;
      case VL6180X_ERROR_RANGEUFLOW:
        REPORT_ERROR(EC_TOF_SYS_ERR, "Range underflow"); break;
      case VL6180X_ERROR_RANGEOFLOW:
        REPORT_ERROR(EC_TOF_SYS_ERR, "Range overflow"); break;
      default: break;
    } 
  }
  

  ReadEndstops(); //Read endstop values
  PrintLCD("Ready", " "); //Display "Ready" message on LCD 

  //read any available data from the serial buffer
  cmdFromPC = Serial.readString();delay(10); 
  if (cmdFromPC != "") {
    PrintLCD("Received: ", cmdFromPC); //Display the received data on the LCD
    ReadRange(1);
    DetermineAction(); //Decide what action to take based on received data
    Serial.println("<Arduino is ready>");
    timeoutcount = 0; //Reset timeout counter
  }  

  //Reset variables
  cmdFromPC = "";
}  

//Handle the picking process, with retries
void pick(long steps, byte Release) {
  auto turnOnOffVacuum = [](byte OnOff, short someDelay) {
    if (whichVacuumPicks) {digitalWrite(Vacuum1, OnOff); delay(someDelay); }
    else { digitalWrite(Vacuum2,OnOff); delay(someDelay); }
  };

  PickupRetry = 0;
  Move1(-steps);

  if (Release == 1) {
    turnOnOffVacuum(LOW,300);
    Move1(steps);
    return;
  }

  // Only move up far enough to get barely over the tray.
  // When touching the endstop, there is 325- mm away. At the same time, there is 58 mm from
  //  suction cups to top of tray. 
  // Thus, however far we are from the endstop, subtract the 58 mm from it to know how far
  //  to get up to top of tray. Add 20 mm for clearance, and if somehow we mess up so badly in 
  //  50 attempts (how long it is until a homing), we deserve to fail.
  long steps_up_to_go = steps_away_from_z_endstop - (38 * Zcal);
  if (Release == 0) {
retrypickup:
    turnOnOffVacuum(HIGH,500);
    
    Move1(steps_up_to_go);
  }
    
  ReadRange(3);
  if (((range[2] + range[3]) / 2) > pickup_threshold) {
    PickupRetry++;
    turnOnOffVacuum(LOW, 0);
    if (PickupRetry >= 10) {
      REPORT_ERROR(EC_PICKUP_RETRY, "10 retries failed");
      StopMachine();
    } 
    else {Move1(-steps_up_to_go);goto retrypickup;}                
  }
}  

//The calibration-dependent part of homing
void GoToCenter() {
  Move4((long)Xcal * 3 + (85 * XY_STEP_RATIO), (long)Ycal * 2 + (41 * XY_STEP_RATIO));

  steps_away_from_z_endstop = 0;

  // Converge toward 98mm. Use a tolerance rather than exact equality — ToF
  // noise and mechanical rounding mean an exact integer match isn't
  // guaranteed — and cap attempts so a bad reading or overshoot can't hang
  // the whole board waiting forever (Homemachine() never returning means
  // "<Arduino is ready>" never prints, and the PC side just times out).
  const int Z_CENTER_TOLERANCE_MM = 1;
  const byte MAX_Z_CENTER_ATTEMPTS = 15;

  ReadRange(1);
  int awayFromPerfectmm = 98 - ((range[0] + range[1]) / 2);
  byte attempts = 0;
  while (abs(awayFromPerfectmm) > Z_CENTER_TOLERANCE_MM) {
    if (attempts >= MAX_Z_CENTER_ATTEMPTS) {
      REPORT_ERROR(EC_HOME_Z_FAIL, "Z center no converge");
      break;
    }
    long toMove = (long)awayFromPerfectmm * Zcal;
    Move1(toMove);
    ReadRange(1);
    awayFromPerfectmm = 98 - ((range[0] + range[1]) / 2);
    attempts++;
  }

  atHomePosition = true;
}

//Homing routine - endstop seek, then hands off to GoToCenter()
void Homemachine() {
  PrintLCD("Calibrating", " ");ReadEndstops();

  // Set constant speeds for each of the motors
  stepperX.setSpeed(-500);
  stepperE0.setSpeed(500);
  stepperY.setSpeed(-500);
  stepperE1.setSpeed(-500);
  stepperZ.setSpeed(1000);

  // Home Z
  while (Z_ENDSTOP_MAX == 1) {
    stepperZ.runSpeed();
     Z_ENDSTOP_MAX = digitalRead(Zmax);
  }
  stepperZ.setSpeed(0);
  delay(200);
  
  // Home Y
  while (Y_ENDSTOP_MIN == 1) {
    stepperY.runSpeed();
    stepperE1.runSpeed();
    Y_ENDSTOP_MIN = digitalRead(Ymin);
  }
  stepperY.setSpeed(0);
  stepperE1.setSpeed(0);
  delay(200);
  
  // Home X
  while (X_ENDSTOP_MIN == 1) {
    stepperX.runSpeed();
    stepperE0.runSpeed();
    X_ENDSTOP_MIN = digitalRead(Xmin);
  }
  stepperX.setSpeed(0);
  stepperE0.setSpeed(0);
  delay(200);

  GoToCenter();
}

void StopMachine() {
  REPORT_ERROR(EC_PICKUP_RETRY, "Machine halted");
  PrintLCD("E505 Halted", "Empty and reset"); MotorsOnOff(0); while (1) { delay(10000);}
}

void ReadEndstops() { //Read the endstop sensors
  X_ENDSTOP_MIN = digitalRead(Xmin);
  Y_ENDSTOP_MIN = digitalRead(Ymin);
  Z_ENDSTOP_MAX = digitalRead(Zmax);
}

void MotorsOnOff(boolean OnOff) { //Turns all motors on or off
  digitalWrite(Xenable, OnOff);digitalWrite(E0enable, OnOff);
  digitalWrite(Yenable, OnOff);digitalWrite(E1enable, OnOff);
  digitalWrite(Zenable, OnOff);
}

void DetermineAction() { //Figure out what to do
  // Parse optional step count from manual movement commands (e.g. "CalibrateX1,10")
  long manualSteps = 5; // default steps per button press
  int commaIdx = cmdFromPC.indexOf(',');
  if (commaIdx > 0) {
    String stepStr = cmdFromPC.substring(commaIdx + 1);
    stepStr.trim();
    int parsed = stepStr.toInt();
    if (parsed > 0) manualSteps = parsed;
    cmdFromPC = cmdFromPC.substring(0, commaIdx); // strip suffix so equality checks below still work
  }

  // Start/Stop commands
  if (cmdFromPC == "StartMachine") {
    machineStarted = true;
    Serial.println("<OK,MachineStarted>");
    PrintLCD("Machine STARTED", "Accepting cards");
    return;
  } else if (cmdFromPC == "StopMachine") {
    machineStarted = false;
    Serial.println("<OK,MachineStopped>");
    PrintLCD("Machine STOPPED", "Controls enabled");
    return;
  }
  
  // Manual controls only allowed when machine is stopped
  if (cmdFromPC == "CalibrateX1" || cmdFromPC == "CalibrateX2" ||
      cmdFromPC == "CalibrateY1" || cmdFromPC == "CalibrateY2" ||
      cmdFromPC == "HomeButton") {
    if (machineStarted) {
      REPORT_ERROR(EC_CMD_STARTED, "Stop machine");
      PrintLCD("E508 Started", "Stop machine!");
      return;
    }
  }
  
  // Calibration commands (minor movements)
  if (cmdFromPC == "CalibrateX1") {Move4(-manualSteps,0);
  } else if (cmdFromPC == "CalibrateX2") {Move4(manualSteps,0);
  } else if (cmdFromPC == "CalibrateY1") {Move4(0,-manualSteps);
  } else if (cmdFromPC == "CalibrateY2") {Move4(0,manualSteps);
  } else if (cmdFromPC == "HomeButton") {Homemachine();atHomePosition = true;
  
  // Query sensor data
  } else if (cmdFromPC == "QuerySensors") {
    ReadRange(1);
    ReadEndstops();
    String response = "<Sensors,range=";
    response += String((range[0] + range[1]) / 2);
    response += ",xmin=" + String(X_ENDSTOP_MIN);
    response += ",ymin=" + String(Y_ENDSTOP_MIN);
    response += ",zmax=" + String(Z_ENDSTOP_MAX);
    response += ",home=" + String(atHomePosition ? 1 : 0);
    response += ",started=" + String(machineStarted ? 1 : 0);
    response += ">";
    Serial.println(response);
  
  // Motor control commands (only when stopped)
  } else if (cmdFromPC.startsWith("SetMotor,")) {
    if (machineStarted) {
      REPORT_ERROR(EC_CMD_STARTED, "Stop first");
      return;
    }
    
    int comma1 = cmdFromPC.indexOf(',');
    int comma2 = cmdFromPC.indexOf(',', comma1 + 1);
    String motor = cmdFromPC.substring(comma1 + 1, comma2);
    int state = cmdFromPC.substring(comma2 + 1).toInt();
    
    if (motor == "Xenable") digitalWrite(Xenable, state);
    else if (motor == "Yenable") digitalWrite(Yenable, state);
    else if (motor == "Zenable") digitalWrite(Zenable, state);
    else if (motor == "E0enable") digitalWrite(E0enable, state);
    else if (motor == "E1enable") digitalWrite(E1enable, state);
    else if (motor == "Vacuum1") digitalWrite(Vacuum1, state);
    else if (motor == "Vacuum2") digitalWrite(Vacuum2, state);
    else if (motor == "Lights") digitalWrite(Lights, state);
    
    Serial.println("<OK,Motor=" + motor + ",State=" + String(state) + ">");
  
  // Parameter update commands (only allowed at home position AND when stopped)
  } else if (cmdFromPC.startsWith("SetParam,")) {
    if (machineStarted) {
      REPORT_ERROR(EC_CMD_STARTED, "Stop first");
      return;
    }
    if (!atHomePosition) {
      REPORT_ERROR(EC_NOT_AT_HOME, "Home first");
      return;
    }
    
    int comma1 = cmdFromPC.indexOf(',');
    int comma2 = cmdFromPC.indexOf(',', comma1 + 1);
    String param = cmdFromPC.substring(comma1 + 1, comma2);
    int value = cmdFromPC.substring(comma2 + 1).toInt();
    
    
    if (param == "xcal") Xcal = value;
    else if (param == "ycal") Ycal = value;
    else if (param == "zcal") Zcal = value;
    else if (param == "pickup_thresh") pickup_threshold = value;
    else if (param == "release_thresh") release_threshold = value;
    else if (param == "hcc") HCC = value;
    
    Serial.println("<OK,Param=" + param + ",Value=" + String(value) + ">");
  
  // Query current parameters
  } else if (cmdFromPC == "QueryParams") {
    String response = "<Params";
    response += ",xcal=" + String(Xcal);
    response += ",ycal=" + String(Ycal);
    response += ",zcal=" + String(Zcal);
    response += ",pickup_thresh=" + String(pickup_threshold);
    response += ",release_thresh=" + String(release_threshold);
    response += ",hcc=" + String(HCC);
    response += ">";
    Serial.println(response);
  
  } else {
    REPORT_ERROR(EC_UNKNOWN_CMD, cmdFromPC.substring(0,10));
    LoopThroughTrays(1, 34); // Handle everything else <- THIS IS WHAT HAPPENS MOST OF THE TIME!!!
  }
}

//Loop through trays and assign values accordingly
void LoopThroughTrays(byte first, byte last) {
  for (byte i = first; i <= last; i++) {
    if (trays[i].assignedTrayValue == "") {
      trays[i].assignedTrayValue = cmdFromPC;
      PrintLCD("Tray assigned ", cmdFromPC);
      delay(10);                                 //if tray assignment is empty assign it the received variable
    }
    if (trays[i].assignedTrayValue == cmdFromPC && trays[i].numCards <= MAX_CARDS_PER_TRAY) {
      MoveCardToTray(i);                                   //if tray assignment equals received value go to that tray and break the loop
      Serial.println((String) "Went to tray" + i);
      break;
    }
    else if (i == 34 && trays[34].numCards < MAX_CARDS_PER_TRAY) {
      MoveCardToTray(34);                                  //If loop reaches 34 go to tray 34
      break; 
    }
    else if (i == 34 && trays[34].numCards >= MAX_CARDS_PER_TRAY) {
      StopMachine();                             //If loop reaches 34 and we've maxed out the cards, stop the machine
      cmdFromPC = "";
      break; 
    }
  }

  
}

//Function to handle the tray action based on the given tray number
void MoveCardToTray(short var) {
  atHomePosition = false;  //Mark as not at home during tray operation

  ReadRange(1); 

  //Pick the card, and decrease the constant mm for distance between TOF sensor and the vaccum cups
  long pickup_steps = (long)((range[0] + range[1]) / 2 - 22) * Zcal;
  Serial.println(pickup_steps);
  pick(pickup_steps, 0);

  //Determine the X and Y coordinates based on the tray number
  short x, y;
  for (byte j = 0; j < 5;j++) {
    for (byte i = 0; i < 7; i++) {
      if (XYgrid[j][i] == var) {
        // Find the offset (in tray units) of destination tray from home tray
        x = i - HOME_X;
        y = j - HOME_Y;
        goto knowXY;
      }
    }
  }
knowXY:

  // Multiply the offset by the size of a tray to find steps needed to travel the distance
  long XstepsToGo = (long)Xcal * x;
  long YstepsToGo = (long)Ycal * y;
  Move4(XstepsToGo, YstepsToGo); // Move to coordinate
 
  ReadRange(5); 
  pick(initial_drop_distance, 1);
  cardsSinceHoming++;
  trays[var].numCards++; 

  // Move back to home tray
  Move4(-XstepsToGo, -YstepsToGo); 

  // Make sure we are 98 mm away
  ReadRange(1);
  int awayFromPerfectmm = 98 - ((range[0] + range[1]) / 2);
  while (awayFromPerfectmm != 0) {
    long toMove = (long)awayFromPerfectmm * Zcal;
    Move1(toMove);
    ReadRange(1);
    awayFromPerfectmm = 98 - ((range[0] + range[1]) / 2);
  }


  //If HCC count reached, rehome the machine
  if (cardsSinceHoming % HCC == 0 && cardsSinceHoming >= HCC / 2) { 
    Homemachine(); 
  } 

  atHomePosition = true;  //Back at home position
}

//Function to move in 4 directions based on the provided parameters.
void Move4(long stepsX, long stepsY) {
  stepperX.move(stepsX);   stepperE0.move(-stepsX); // E0 must turn opposite of X
  stepperY.move(stepsY);   stepperE1.move(stepsY);  // E1 turns same as Y

  while (stepperX.distanceToGo() != 0 || stepperE0.distanceToGo() != 0 ||
         stepperY.distanceToGo() != 0 || stepperE1.distanceToGo() != 0) {
    stepperX.run(); stepperE0.run(); stepperY.run(); stepperE1.run();
  }
}

//Function to move along the Z-axis with a specified direction and steps
void Move1(long steps) {
  stepperZ.move(steps);

  // Log how far away we are moving from the endstop.
  steps_away_from_z_endstop += -steps;
  while (stepperZ.distanceToGo() != 0) {
    stepperZ.run();
  }
}

//Function to print a message to the LCD screen
void PrintLCD(String var1, String var2) {
  lcd.clear(); lcd.setCursor(0, 0); lcd.print(var1); lcd.setCursor(0, 1); lcd.print(var2);
}

//Function to read range values from the sensor
void ReadRange(byte var1) {
  #if DEBUG
    Serial.println("Reading TOF sensors.");
  #endif

  range[var1 - 1] = vl2.readRange();  delay(10);

  #if DEBUG
    Serial.println(range[var1 - 1]);
  #endif

  range[var1] = vl2.readRange();     delay(10);

  #if DEBUG
    Serial.println(range[var1]);
    Serial.println("Done with both TOF sensors.");
  #endif
}