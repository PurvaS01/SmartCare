// =============================================
// SMARTCARE HOSPITAL - ARDUINO NANO
// AUTOMATIC NOISE DETECTION WITH 8-SECOND ALERT
// =============================================

// BED LEDs
const int BED_GREEN  = 2;
const int BED_YELLOW = 3;
const int BED_RED    = 4;
const int BED_BLUE   = 5;

// NOISE LEDs
const int NOISE_RED   = 6;
const int NOISE_GREEN = 7;

// EMERGENCY BUTTONS
const int BUTTON_BED1 = 8;
const int BUTTON_BED2 = 9;

// SOUND SENSOR ANALOG OUTPUT
const int SOUND_SENSOR = A0;

// =============================================
// NOISE SETTINGS
// =============================================
const unsigned long ALERT_DURATION  = 8000; // 8 seconds red light
const unsigned long SAMPLE_DURATION = 50;   // 50ms sampling window

// Sensitivity margin above quiet baseline
// Lower = more sensitive (e.g., 6 or 8), Higher = less sensitive (e.g., 20)
const int SENSITIVITY_MARGIN = 12; 

int noiseThreshold = 15; // Auto-calculated during setup()

// Timing
unsigned long lastNoiseTime   = 0;
unsigned long lastNoiseSend   = 0;
unsigned long lastDebugTime   = 0;
unsigned long lastButtonTime1 = 0;
unsigned long lastButtonTime2 = 0;

// States
int lastButton1 = HIGH;
int lastButton2 = HIGH;
bool noiseAlert = false;
String command = "";

// =============================================
// BED LIGHT CONTROL
// =============================================
void setBedLights(String status) {
  digitalWrite(BED_GREEN, LOW);
  digitalWrite(BED_YELLOW, LOW);
  digitalWrite(BED_RED, LOW);
  digitalWrite(BED_BLUE, LOW);

  if (status == "AVAILABLE") {
    digitalWrite(BED_GREEN, HIGH);
  } else if (status == "CLEANING") {
    digitalWrite(BED_YELLOW, HIGH);
  } else if (status == "OCCUPIED") {
    digitalWrite(BED_RED, HIGH);
  } else if (status == "RESERVED") {
    digitalWrite(BED_BLUE, HIGH);
  }
}

// =============================================
// READ SERIAL COMMANDS
// =============================================
void readCommand() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      command.trim();
      if (command.startsWith("BED:")) {
        setBedLights(command.substring(4));
      }
      command = "";
    } else {
      command += c;
      if (command.length() > 40) {
        command = "";
      }
    }
  }
}

// =============================================
// EMERGENCY BUTTONS
// =============================================
void checkButtons() {
  unsigned long now = millis();
  int reading1 = digitalRead(BUTTON_BED1);
  int reading2 = digitalRead(BUTTON_BED2);

  if (reading1 != lastButton1 && now - lastButtonTime1 >= 50) {
    lastButtonTime1 = now;
    lastButton1 = reading1;
    if (reading1 == LOW) {
      Serial.println("BUTTON:Bed 1");
    }
  }

  if (reading2 != lastButton2 && now - lastButtonTime2 >= 50) {
    lastButtonTime2 = now;
    lastButton2 = reading2;
    if (reading2 == LOW) {
      Serial.println("BUTTON:Bed 2");
    }
  }
}

// =============================================
// READ SOUND SENSOR PEAK-TO-PEAK VARIATION
// =============================================
int readSoundLevel() {
  int minimum = 1023;
  int maximum = 0;
  unsigned long start = millis();

  while (millis() - start < SAMPLE_DURATION) {
    int value = analogRead(SOUND_SENSOR);
    if (value < minimum) minimum = value;
    if (value > maximum) maximum = value;
  }

  return maximum - minimum;
}

// =============================================
// AUTO-CALIBRATE QUIET BASELINE AT STARTUP
// =============================================
void calibrateSensor() {
  long sum = 0;
  int samples = 20;

  for (int i = 0; i < samples; i++) {
    sum += readSoundLevel();
  }

  int baseline = sum / samples;
  noiseThreshold = baseline + SENSITIVITY_MARGIN;

  Serial.print("Baseline: ");
  Serial.print(baseline);
  Serial.print(" | Threshold: ");
  Serial.println(noiseThreshold);
}

// =============================================
// NOISE DETECTION
// =============================================
void checkNoise() {
  int soundLevel = readSoundLevel();
  unsigned long now = millis();

  // Trigger immediately on any sound above threshold
  if (soundLevel >= noiseThreshold) {
    lastNoiseTime = now;
    noiseAlert = true;
  }

  // Return to GREEN after 8 seconds of quiet
  if (noiseAlert && (now - lastNoiseTime >= ALERT_DURATION)) {
    noiseAlert = false;
  }

  // Control LEDs
  if (noiseAlert) {
    digitalWrite(NOISE_RED, HIGH);
    digitalWrite(NOISE_GREEN, LOW);
  } else {
    digitalWrite(NOISE_RED, LOW);
    digitalWrite(NOISE_GREEN, HIGH);
  }

  // Send status to computer
  if (now - lastNoiseSend >= 250) {
    lastNoiseSend = now;
    Serial.print("NOISE:");
    Serial.println(noiseAlert ? 1 : 0);
  }

  // Debug output
  if (now - lastDebugTime >= 500) {
    lastDebugTime = now;
    Serial.print("Sound: ");
    Serial.print(soundLevel);
    Serial.print(" / ");
    Serial.print(noiseThreshold);
    Serial.print(" | ");
    Serial.println(noiseAlert ? "RED (ALERT)" : "GREEN (OK)");
  }
}

// =============================================
// SETUP
// =============================================
void setup() {
  pinMode(BED_GREEN, OUTPUT);
  pinMode(BED_YELLOW, OUTPUT);
  pinMode(BED_RED, OUTPUT);
  pinMode(BED_BLUE, OUTPUT);

  pinMode(NOISE_GREEN, OUTPUT);
  pinMode(NOISE_RED, OUTPUT);

  pinMode(BUTTON_BED1, INPUT_PULLUP);
  pinMode(BUTTON_BED2, INPUT_PULLUP);

  Serial.begin(9600);

  setBedLights("AVAILABLE");
  digitalWrite(NOISE_GREEN, HIGH);
  digitalWrite(NOISE_RED, LOW);

  delay(500);
  calibrateSensor();

  Serial.println("SMARTCARE SYSTEM READY");
}

// =============================================
// MAIN LOOP
// =============================================
void loop() {
  readCommand();
  checkButtons();
  checkNoise();
}
