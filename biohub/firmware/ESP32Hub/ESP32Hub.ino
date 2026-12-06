#include <ctype.h>
#include <esp_system.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <Preferences.h>
#include <WebServer.h>
#include <WiFi.h>
#include <Wire.h>

#include "dashboard.h"
#include "environment.h"

constexpr uint32_t VITALS_TIMEOUT_MS = 4500;
constexpr char AP_URL[] = "http://192.168.4.1/";
constexpr uint8_t SDA_PIN = 21;
constexpr uint8_t SCL_PIN = 22;

WebServer server(80);
Aht20 temperatureHumidity;
Bh1750 light;
float heartRate = NAN;
float spo2 = NAN;
uint32_t lastVitals = 0;
bool hasVitalsFrame = false;
bool vitalSensorError = false;
bool wifiReady = false;
char apName[24];
char apPassword[17];

bool vitalsFresh() {
  return hasVitalsFrame && millis() - lastVitals < VITALS_TIMEOUT_MS;
}

void encodeNumber(char *out, size_t length, float value) {
  if (isfinite(value)) {
    snprintf(out, length, "%.1f", double(value));
  } else {
    strcpy(out, "null");
  }
}

void encodeSnapshot(char *out, size_t length) {
  const bool fresh = vitalsFresh();
  char bpm[18], oxygen[18], temperature[18], humidity[18], lux[18];
  encodeNumber(bpm, sizeof bpm, fresh ? heartRate : NAN);
  encodeNumber(oxygen, sizeof oxygen, fresh ? spo2 : NAN);
  encodeNumber(temperature, sizeof temperature, temperatureHumidity.temperature);
  encodeNumber(humidity, sizeof humidity, temperatureHumidity.humidity);
  encodeNumber(lux, sizeof lux, light.lux);

  snprintf(out, length,
           "{\"v\":1,\"stm32\":\"%s\",\"bpm\":%s,\"spo2\":%s,"
           "\"temperature_c\":%s,\"humidity_rh\":%s,\"illuminance_lx\":%s}",
           !fresh ? "offline" : (vitalSensorError ? "sensor_error" : "online"),
           bpm, oxygen, temperature, humidity, lux);
}

void replyWithInfo() {
  if (wifiReady) {
    Serial.printf("BIOHUB,1,%s,%s,%s\n", apName, apPassword, AP_URL);
  } else {
    Serial.println("BIOHUB,1,-,-,-");
  }
}

bool parseValue(const char *field, float &result, float max) {
  if (strcmp(field, "NA") == 0) {
    result = NAN;
    return true;
  }
  const char *character = field;
  if (!isdigit(static_cast<unsigned char>(*character))) return false;
  while (isdigit(static_cast<unsigned char>(*character))) ++character;
  if (*character == '.') {
    ++character;
    if (!isdigit(static_cast<unsigned char>(*character))) return false;
    while (isdigit(static_cast<unsigned char>(*character))) ++character;
  }
  if (*character) return false;
  result = strtof(field, nullptr);
  return isfinite(result) && result > 0 && result <= max;
}

void processLine(char *line) {
  if (strcmp(line, "BIOHUB,INFO?") == 0) {
    replyWithInfo();
    return;
  }
  constexpr char prefix[] = "VITALS,1,";
  if (strncmp(line, prefix, sizeof(prefix) - 1) != 0) return;
  char *bpm = line + sizeof(prefix) - 1;
  char *separator = strchr(bpm, ',');
  if (!separator) return;
  *separator = '\0';
  char *oxygen = separator + 1;
  char *state = strchr(oxygen, ',');
  if (!state) return;
  *state++ = '\0';
  const bool sensorError = strcmp(state, "error") == 0;
  if (!sensorError && strcmp(state, "ok") != 0) return;
  float newHeartRate, newSpo2;
  if (!parseValue(bpm, newHeartRate, 999) || !parseValue(oxygen, newSpo2, 100)) return;
  heartRate = sensorError ? NAN : newHeartRate;
  spo2 = sensorError ? NAN : newSpo2;
  vitalSensorError = sensorError;
  lastVitals = millis();
  hasVitalsFrame = true;
}

void readBridge() {
  static char line[96];
  static size_t size = 0;
  static bool discard = false;
  for (uint16_t i = 0; i < 128 && Serial.available(); ++i) {
    const int character = Serial.read();
    if (character == '\n') {
      if (!discard) {
        if (size && line[size - 1] == '\r') --size;
        line[size] = '\0';
        processLine(line);
      }
      discard = false;
      size = 0;
    } else if (!discard) {
      if ((character >= ' ' || character == '\r') && character <= '~' && size < sizeof(line) - 1) {
        line[size++] = char(character);
      } else {
        discard = true;
      }
    }
  }
}

void startAccessPoint() {
  if (!WiFi.mode(WIFI_AP)) return;
  const uint32_t chip = uint32_t(ESP.getEfuseMac() >> 24) & 0xffffff;
  snprintf(apName, sizeof apName, "BioHub-%06lX", (unsigned long)chip);
  Preferences storage;
  const bool opened = storage.begin("biohub-v1", false);
  const String saved = opened ? storage.getString("ap-pass", "") : "";
  if (saved.length() == 16) {
    saved.toCharArray(apPassword, sizeof apPassword);
  } else {
    const uint32_t first = esp_random();
    const uint32_t second = esp_random();
    snprintf(apPassword, sizeof apPassword, "%08lx%08lx", (unsigned long)first, (unsigned long)second);
    if (opened) storage.putString("ap-pass", apPassword);
  }
  if (opened) storage.end();

  const IPAddress ip(192, 168, 4, 1);
  const IPAddress mask(255, 255, 255, 0);
  wifiReady = WiFi.softAPConfig(ip, ip, mask) &&
              WiFi.softAP(apName, apPassword, 6, 0, 4);
  if (!wifiReady) return;

  server.on("/", HTTP_GET, [] {
    server.sendHeader("Cache-Control", "no-store");
    server.sendHeader("X-Content-Type-Options", "nosniff");
    server.send_P(200, "text/html; charset=utf-8", DASHBOARD_HTML);
  });
  server.on("/api/telemetry", HTTP_GET, [] {
    char json[256];
    encodeSnapshot(json, sizeof json);
    server.sendHeader("Cache-Control", "no-store");
    server.send(200, "application/json; charset=utf-8", json);
  });
  server.onNotFound([] { server.send(404, "text/plain; charset=utf-8", "404"); });
  server.begin();
}

void setup() {
  Serial.begin(115200);
  Wire.begin(SDA_PIN, SCL_PIN, 100000);
  Wire.setTimeOut(30);
  startAccessPoint();
  replyWithInfo();
}

void loop() {
  static uint32_t lastSnapshot = 0;
  readBridge();
  if (wifiReady) server.handleClient();
  const uint32_t now = millis();
  temperatureHumidity.poll(now);
  light.poll(now);
  if (now - lastSnapshot >= 1000) {
    lastSnapshot = now;
    char json[256];
    encodeSnapshot(json, sizeof json);
    Serial.print("SNAP ");
    Serial.println(json);
  }
  delay(1);
}
