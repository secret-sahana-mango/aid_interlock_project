//#include <Arduino.h> //jk cause there is no arduino.h

/*REPRESENTS THE PHYSICAL INSULIN PUMP INTERLOCK*/

//variable definitions

const int LED_PIN = 13;             // Controls physical motor relay (Simulated via built-in LED)

const float U_MAX = 5.0;            //max single dose allowed (Units)
const float R_MAX_HOURLY = 10.0;    //max cumulative dose per rolling hour (Units)
const unsigned long T_MIN = 3000;   //min time separation between back-to-back commands (ms)

unsigned long start_time = 0;       //start timestamp of current tracking hour
unsigned long lastTime = 0;         //stores timestamp of last allowed command
float hourly_volume = 0.0;          //cumulative insulin unit volume


/* 
    Important conversion note!
    1 hour in real-world = 3,600,000 ms in real world
    This = 60,000 ms (60s) in our simulation world
*/
const unsigned long window_len = 60000; 

void setup() {
    Serial.begin(115200);
    pinMode(LED_PIN, OUTPUT);
    digitalWrite(LED_PIN, HIGH);      
    start_time = millis();
}

void loop() {
  unsigned long time_now = millis();

  // 1. Reset the rolling window.
  if ((time_now - start_time) >= window_len) {
    hourly_volume = 0.0;
    start_time = time_now;
  }

  // 2. Read incoming serial bytes, storing characters as they arrive in inputBuffer.
  static String inputBuffer = "";
  
  while (Serial.available() > 0) {
    char incomingChar = (char)Serial.read();
    
    if (incomingChar == '\n') { //(end of message)
      inputBuffer.trim(); //cleanly trim extraneous letters

        /*
        problem: time does not reset after a test -> tests were not independent -> interlock output affected.
        solution: reset time after each test -> tests are now independent.
          -> "combination attacks" (more reflective of real scenarios where multiple distinct commands are sent
            within a single timeframe) can be separately added and interpreted via  controller functions.
        */

        if (inputBuffer == "RESET") {
          hourly_volume = 0.0;
          lastTime = 0;
          start_time = time_now;
          inputBuffer = "";
          Serial.println("RESET_OK");
          continue;
        }

      
      //do not accept empty messages
      if (inputBuffer.length() == 0) {
        continue;
      }
      
      //convert text buffer into a number. clear immediately for next packet.
      float requestedDose = inputBuffer.toFloat();
      inputBuffer = "";
      
      bool safetyCheckPassed = true; //(change to false if we fail)

      //run safety tests!
      
      /*bad input*/            if (requestedDose <= 0.0)                           safetyCheckPassed = false;
      /*unsafe rate check*/    if (requestedDose > U_MAX)                          safetyCheckPassed = false;
      /*high-frequency check*/ if (lastTime > 0 && (time_now - lastTime) < T_MIN)  safetyCheckPassed = false;
      /*cumulative check*/     if ((hourly_volume + requestedDose) > R_MAX_HOURLY) safetyCheckPassed = false;

      //react appropriately to test results
      if (safetyCheckPassed) {
        //allow the dose to pass thru & continue timing.
        if (requestedDose > 0.0) hourly_volume += requestedDose;
        lastTime = time_now;

        //signal user/programmer
        digitalWrite(LED_PIN, HIGH); //physical signal --> turn on the light!
        Serial.println("ALLOW"); //Send back to Python instantly!
      }
      else {
        //signal user/programmer w/o allowing dose to pass thru ** (what if patient needs nonzero dose tho)
        digitalWrite(LED_PIN, LOW); //physical signal = lack of light :D
        Serial.println("BLOCK"); //Send back to Python instantly!
      }
    } 
    else {
      //not end of msg -> keep appending characters as they travel down the stream
      inputBuffer += incomingChar;
    }
  }
}
