// BENCH DIAGNOSTIC ONLY: no Wi-Fi, MQTT, fall detection, SOS, or alarm output.
// Reads MLX RAM/EEPROM without modifying EEPROM; tests MAX headroom separately.
#include <Arduino.h>
#include <Wire.h>
#include <math.h>
#include "MAX30105.h"

MAX30105 optical;
bool maxFound = false, maxOn = false, rawOutput = false;
uint16_t adcRange = 4096;
uint32_t lastReport = 0, samples = 0, seq = 0, firstSample = 0, lastSample = 0;
uint32_t irMin = UINT32_MAX, irMax = 0, redMin = UINT32_MAX, redMax = 0, clippedIR = 0,
         clippedRed = 0;
double irSum = 0, redSum = 0;
String command;

uint8_t crc8(const uint8_t *bytes, size_t n) {
  uint8_t crc = 0;
  for (size_t i = 0; i < n; i++) {
    crc ^= bytes[i];
    for (uint8_t b = 0; b < 8; b++)
      crc = (crc & 0x80) ? uint8_t((crc << 1) ^ 0x07) : uint8_t(crc << 1);
  }
  return crc;
}
// Read Word PEC covers address-W, command, address-R and both data bytes.
bool mlxRead(uint8_t reg, uint16_t &word) {
  Wire.beginTransmission(0x5A);
  Wire.write(reg);
  int bus = Wire.endTransmission(false);
  if (bus != 0) {
    Serial.printf("MLX BUS ERROR reg=0x%02X status=%d\n", reg, bus);
    return false;
  }
  if (Wire.requestFrom(uint8_t(0x5A), uint8_t(3)) != 3) {
    while (Wire.available())
      Wire.read();
    Serial.printf("MLX SHORT READ reg=0x%02X\n", reg);
    return false;
  }
  uint8_t low = Wire.read(), high = Wire.read(), pec = Wire.read();
  uint8_t frame[] = {0xB4, reg, 0xB5, low, high};
  uint8_t calculated = crc8(frame, sizeof(frame));
  if (calculated != pec) {
    Serial.printf("MLX PEC ERROR reg=0x%02X received=0x%02X expected=0x%02X\n", reg, pec,
                  calculated);
    return false;
  }
  word = uint16_t(low) | (uint16_t(high) << 8);
  return true;
}
void clearStats() {
  samples = clippedIR = clippedRed = 0;
  irMin = redMin = UINT32_MAX;
  irMax = redMax = 0;
  irSum = redSum = 0;
  firstSample = lastSample = 0;
}
void configureMax(bool on) {
  maxOn = on && maxFound;
  if (!maxFound) {
    Serial.println("MAX NOT FOUND");
    return;
  }
  optical.setup(60, 4, 2, 400, 411,
                adcRange); // Same LED drive/rate as main; only ADC range is selectable.
  optical.disableFIFORollover();
  optical.clearFIFO();
  if (!maxOn)
    optical.shutDown();
  clearStats();
  lastReport = millis();
  Serial.printf("MAX CONFIG on=%d LED=60 ADC_RANGE=%u output_nominal=100Hz\n", maxOn, adcRange);
}
void temperatures() {
  uint16_t ta = 0, to = 0, emiss = 0;
  bool a = mlxRead(0x06, ta), o = mlxRead(0x07, to), e = mlxRead(0x24, emiss);
  if (a && o && ta && to) {
    float ambient = ta * 0.02f - 273.15f, object = to * 0.02f - 273.15f;
    bool rangeOK = isfinite(ambient) && isfinite(object) && ambient >= -40 && ambient <= 125 &&
                   object >= -70 && object <= 380;
    Serial.printf("TEMP PEC=OK rangeOK=%d objectC=%.2f ambientC=%.2f rawObject=0x%04X "
                  "rawAmbient=0x%04X emissivity=",
                  rangeOK, object, ambient, to, ta);
    if (e)
      Serial.printf("%.5f raw=0x%04X", emiss / 65535.0, emiss);
    else
      Serial.print("READ_ERROR");
    Serial.printf(" MAX_ON=%d\n", maxOn);
  } else
    Serial.println("TEMP INVALID: xem BUS/PEC errors; khong tu bu nhiet.");
}
void setup() {
  Serial.begin(115200);
  delay(300);
  // Silence/disable board outputs left by previously flashed firmware.
  pinMode(25, OUTPUT);
  digitalWrite(25, HIGH); // Existing buzzer active LOW.
  for (uint8_t pin : {26, 27, 32}) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  Wire.begin(21, 22);
  Wire.setClock(100000);
  Wire.setTimeOut(10);
  Serial.println(
      "SENSOR DIAGNOSTICS ONLY - Serial 115200, Newline. KHONG co SOS/nga trong sketch nay.");
  Serial.println("Commands: MAX_OFF (default), MAX_ON, RANGE4, RANGE8, RAW_ON, RAW_OFF");
  Serial.print("I2C:");
  for (uint8_t a = 8; a < 120; a++) {
    Wire.beginTransmission(a);
    if (!Wire.endTransmission())
      Serial.printf(" 0x%02X", a);
  }
  Serial.println();
  uint8_t example[] = {0xB4, 0x07, 0xB5, 0xD2, 0x3A};
  Serial.printf("PEC SELFTEST=%s\n", crc8(example, sizeof(example)) == 0x30 ? "OK" : "FAIL");
  maxFound = optical.begin(Wire, I2C_SPEED_STANDARD);
  if (maxFound)
    configureMax(false);
  else
    Serial.println("MAX30102 NOT FOUND at 0x57");
  // Sensor configuration EEPROM is never written by this sketch.
}
void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      command.trim();
      if (command == "MAX_OFF")
        configureMax(false);
      else if (command == "MAX_ON")
        configureMax(true);
      else if (command == "RANGE4") {
        adcRange = 4096;
        configureMax(maxOn);
      } else if (command == "RANGE8") {
        adcRange = 8192;
        configureMax(maxOn);
      } else if (command == "RAW_ON")
        rawOutput = true;
      else if (command == "RAW_OFF")
        rawOutput = false;
      else if (command.length())
        Serial.println("Unknown command");
      command = "";
    } else if (command.length() < 24)
      command += c;
  }
  if (maxOn) {
    optical.check();
    while (optical.available()) {
      uint32_t ir = optical.getFIFOIR(), red = optical.getFIFORed();
      optical.nextSample();
      uint32_t now = micros();
      if (!samples)
        firstSample = now;
      lastSample = now;
      samples++;
      seq++;
      irMin = min(irMin, ir);
      irMax = max(irMax, ir);
      redMin = min(redMin, red);
      redMax = max(redMax, red);
      irSum += ir;
      redSum += red;
      clippedIR += ir >= 262143;
      clippedRed += red >= 262143;
      if (rawOutput)
        Serial.printf("PPG,%lu,%lu,%lu\n", (unsigned long)seq, (unsigned long)ir,
                      (unsigned long)red);
    }
  }
  if (millis() - lastReport >= 1000) {
    lastReport = millis();
    temperatures();
    if (maxOn && samples) {
      Serial.printf("PPG_STATS n=%lu IR[min=%lu max=%lu mean=%.0f clipped=%lu] RED[min=%lu max=%lu "
                    "mean=%.0f clipped=%lu] ADC_RANGE=%u\n",
                    (unsigned long)samples, (unsigned long)irMin, (unsigned long)irMax,
                    irSum / samples, (unsigned long)clippedIR, (unsigned long)redMin,
                    (unsigned long)redMax, redSum / samples, (unsigned long)clippedRed, adcRange);
      clearStats();
    } else if (maxOn)
      Serial.println("PPG NO SAMPLES");
  }
  delay(1);
}
