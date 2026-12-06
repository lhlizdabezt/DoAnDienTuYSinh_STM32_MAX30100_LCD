// Adapted from Luong Hai Long's STM32 MAX30100 LCD project (v1.2.3).
#include <LiquidCrystal.h>
#include <MAX30100_PulseOximeter.h>
#include <Wire.h>

constexpr uint32_t REPORT_MS = 1000;
constexpr uint32_t RETRY_MS = 3000;
constexpr uint32_t BEAT_TIMEOUT_MS = 3000;

LiquidCrystal lcd(PB12, PB14, PB15, PA8, PA9, PA10);
PulseOximeter pulse;
bool sensorReady = false;
bool beatReceived = false;
uint32_t lastBeat = 0;
uint32_t lastReport = 0;
uint32_t lastAttempt = 0;

void onBeat() {
  lastBeat = millis();
  beatReceived = true;
}

void show(const char* first, const char* second) {
  lcd.setCursor(0, 0);
  lcd.print(first);
  lcd.setCursor(0, 1);
  lcd.print(second);
}

void startSensor() {
  sensorReady = pulse.begin();
  lastAttempt = millis();
  if (sensorReady) {
    beatReceived = false;
    pulse.setIRLedCurrent(MAX30100_LED_CURR_7_6MA);
    pulse.setOnBeatDetectedCallback(onBeat);
  }
}

void setup() {
  Serial.begin(115200);
  lcd.begin(16, 2);
  show("MAX30100        ", "Starting...     ");
  Wire.setSDA(PB7);
  Wire.setSCL(PB6);
  startSensor();
}

void loop() {
  if (sensorReady) {
    pulse.update();
  } else if (millis() - lastAttempt >= RETRY_MS) {
    startSensor();
  }

  const uint32_t now = millis();
  if (now - lastReport < REPORT_MS) return;
  lastReport = now;

  if (!sensorReady) {
    show("Sensor error    ", "Check I2C       ");
    if (Serial) Serial.println("STATUS:SENSOR_ERROR");
    return;
  }

  const float bpm = pulse.getHeartRate();
  const unsigned int spo2 = pulse.getSpO2();
  if (!beatReceived || now - lastBeat >= BEAT_TIMEOUT_MS || !(bpm >= 1 && bpm <= 999)) {
    show("MAX30100        ", "Place finger    ");
    if (Serial) Serial.println("STATUS:WAIT_FINGER");
    return;
  }

  lcd.setCursor(0, 0);
  lcd.print("BPM : ");
  lcd.print(bpm, 0);
  lcd.print("          ");
  lcd.setCursor(0, 1);
  lcd.print("SpO2: ");
  if (spo2 > 0 && spo2 <= 100) {
    lcd.print(spo2);
    lcd.print("%         ");
  } else {
    lcd.print("--        ");
  }

  if (Serial) {
    Serial.print("{\"bpm\":");
    Serial.print(bpm, 1);
    Serial.print(",\"spo2\":");
    if (spo2 > 0 && spo2 <= 100) Serial.print(spo2);
    else Serial.print("null");
    Serial.println('}');
  }
}
