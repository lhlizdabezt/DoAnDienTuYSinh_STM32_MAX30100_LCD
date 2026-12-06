#pragma once

#include <Wire.h>

class Aht20 {
 public:
  float temperature = NAN;
  float humidity = NAN;

  void poll(uint32_t now) {
    if (waiting_) {
      if (now - started_ < 85 || now - lastRead_ < 5) return;
      lastRead_ = now;
      uint8_t data[7];
      if (Wire.requestFrom(address_, sizeof(data)) != sizeof(data)) {
        finish(false);
        return;
      }
      for (auto &byte : data) byte = Wire.read();
      if ((data[0] & busyBit_) && now - started_ < 200) return;
      if ((data[0] & (busyBit_ | calibratedBit_)) != calibratedBit_ ||
          checksum(data) != data[6]) {
        finish(false);
        return;
      }

      const uint32_t rawHumidity =
          (uint32_t(data[1]) << 12) | (uint32_t(data[2]) << 4) | (data[3] >> 4);
      const uint32_t rawTemperature =
          (uint32_t(data[3] & 0x0f) << 16) | (uint32_t(data[4]) << 8) | data[5];
      humidity = rawHumidity * (100.0f / 1048576.0f);
      temperature = rawTemperature * (200.0f / 1048576.0f) - 50.0f;
      finish(true);
      return;
    }

    if (initializing_) {
      if (now - started_ < 10) return;
      initializing_ = false;
      triggerMeasurement();
      return;
    }

    if (now - started_ < 2000 && attempted_) return;
    if (now < 100 && !attempted_) return;
    started_ = now;
    attempted_ = true;
    if (Wire.requestFrom(address_, size_t(1)) != 1) {
      finish(false);
      return;
    }
    const uint8_t status = Wire.read();
    if (status & busyBit_) {
      finish(false);
      return;
    }
    if (!(status & calibratedBit_)) {
      // Older AHT20 revisions can require an explicit calibration enable.
      initializing_ = sendCommand(0xbe, 0x08);
      started_ = millis();
      if (!initializing_) finish(false);
      return;
    }
    triggerMeasurement();
  }

 private:
  static constexpr uint8_t address_ = 0x38;
  static constexpr uint8_t busyBit_ = 0x80;
  static constexpr uint8_t calibratedBit_ = 0x08;
  uint32_t started_ = 0;
  uint32_t lastRead_ = 0;
  bool attempted_ = false;
  bool initializing_ = false;
  bool waiting_ = false;

  void finish(bool valid) {
    waiting_ = false;
    if (!valid) temperature = humidity = NAN;
  }

  void triggerMeasurement() {
    waiting_ = sendCommand(0xac, 0x33);
    started_ = millis();
    if (!waiting_) finish(false);
  }

  static bool sendCommand(uint8_t opcode, uint8_t parameter) {
    const uint8_t command[] = {opcode, parameter, 0x00};
    Wire.beginTransmission(address_);
    Wire.write(command, sizeof(command));
    return Wire.endTransmission() == 0;
  }

  static uint8_t checksum(const uint8_t *data) {
    uint8_t crc = 0xff;
    for (uint8_t i = 0; i < 6; ++i) {
      crc ^= data[i];
      for (uint8_t bit = 0; bit < 8; ++bit) {
        crc = (crc & 0x80) ? (crc << 1) ^ 0x31 : crc << 1;
      }
    }
    return crc;
  }
};

class Bh1750 {
 public:
  float lux = NAN;

  void poll(uint32_t now) {
    if (now - lastPoll_ < 1000) return;
    lastPoll_ = now;
    if (!address_) {
      for (const uint8_t candidate : {0x23, 0x5c}) {
        if (command(candidate, 0x01) && command(candidate, 0x10)) {
          address_ = candidate;
          return;
        }
      }
      return;
    }
    if (Wire.requestFrom(address_, size_t(2)) != 2) {
      address_ = 0;
      lux = NAN;
      return;
    }
    const uint16_t high = Wire.read();
    const uint16_t raw = (high << 8) | Wire.read();
    lux = raw / 1.2f;
  }

 private:
  uint8_t address_ = 0;
  uint32_t lastPoll_ = 0;

  static bool command(uint8_t address, uint8_t opcode) {
    Wire.beginTransmission(address);
    Wire.write(opcode);
    return Wire.endTransmission() == 0;
  }
};
