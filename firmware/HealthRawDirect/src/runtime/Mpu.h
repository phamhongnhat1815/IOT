#pragma once
// MPU discovery, register setup and accelerometer/gyroscope sampling.

bool mpuWrite(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(MPU_ADDRESS);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}
bool mpuRead(float *v) {
  Wire.beginTransmission(MPU_ADDRESS);
  Wire.write(0x3B);
  int bus = Wire.endTransmission(false);
  mpuBusError = bus;
  if (bus != 0 || Wire.requestFrom(MPU_ADDRESS, uint8_t(14)) != 14) {
    if (!bus)
      mpuBusError = -2; // Incomplete read.
    while (Wire.available())
      Wire.read();
    return false;
  }
  int16_t raw[7];
  for (int i = 0; i < 7; i++)
    raw[i] = int16_t((uint16_t(Wire.read()) << 8) | uint8_t(Wire.read()));
  for (int i = 0; i < 3; i++)
    v[i] = raw[i] / 4096.0f; // +/-8g
  for (int i = 0; i < 3; i++)
    v[i + 3] = raw[i + 4] / 32.8f; // +/-1000 degrees/s
  return true;
}
// Caller owns Wire (before the task starts, or while holding sensorMutex).
void scanWearableBus() {
  Serial.print("I2C SCAN GPIO21=SDA GPIO22=SCL:");
  unsigned found = 0;
  for (uint8_t address = 8; address < 120; address++) {
    Wire.beginTransmission(address);
    if (Wire.endTransmission() == 0) {
      Serial.printf(" 0x%02X", address);
      ++found;
    }
  }
  if (!found)
    Serial.print(" KHONG THAY THIET BI");
  Serial.println("; can MAX=0x57 MLX=0x5A MPU=0x68 (AD0=GND)");
}
bool mpuReadByte(uint8_t reg, uint8_t &value) {
  Wire.beginTransmission(MPU_ADDRESS);
  Wire.write(reg);
  int bus = Wire.endTransmission(false);
  mpuBusError = bus;
  if (bus != 0)
    return false;
  if (Wire.requestFrom(MPU_ADDRESS, uint8_t(1)) != 1) {
    mpuBusError = -2;
    return false;
  }
  value = Wire.read();
  return true;
}
bool initMpu() {
  mpuIdentity = -1;
  uint8_t who = 0;
  if (!mpuReadByte(0x75, who))
    return false;
  mpuIdentity = who;
  const char *model = mpuModelName(who);
  if (!model) {
    mpuBusError = -3;
    return false;
  }
  bool ok = mpuWrite(0x6B, 0x01) && mpuWrite(0x6C, 0x00) && mpuWrite(0x1A, 0x03) &&
            mpuWrite(0x19, 9) && mpuWrite(0x1B, 0x10) && mpuWrite(0x1C, 0x10);
  // MPU6500/6515 have an independent acceleration filter at 0x1D.
  if (ok && mpuHasAccelFilter(who))
    ok = mpuWrite(0x1D, 0x03);
  if (!ok) {
    mpuBusError = -4;
    return false;
  }
  uint8_t gyro = 0, accel = 0, divider = 0, filter = 0, power = 0, axes = 0;
  if (!mpuReadByte(0x1B, gyro) || !mpuReadByte(0x1C, accel) || !mpuReadByte(0x19, divider) ||
      !mpuReadByte(0x1A, filter) || !mpuReadByte(0x6B, power) || !mpuReadByte(0x6C, axes))
    return false;
  if ((gyro & 0x1B) != 0x10 || (accel & 0x18) != 0x10 || divider != 9 || (filter & 7) != 3 ||
      (power & 0x60) || (axes & 0x3F)) {
    mpuBusError = -5;
    return false;
  }
  if (mpuHasAccelFilter(who)) {
    uint8_t af = 0;
    if (!mpuReadByte(0x1D, af))
      return false;
    if ((af & 0x0F) != 3) {
      mpuBusError = -5;
      return false;
    }
  }
  Serial.printf("MPU OK: %s WHO_AM_I=0x%02X addr=0x%02X; 100Hz +/-8g +/-1000dps\n", model, who,
                MPU_ADDRESS);
  return true;
}
