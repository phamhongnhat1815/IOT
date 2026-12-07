#pragma once
// MAX30102 FIFO acquisition and one-second MLX90614 surface readings.

bool readRegister(uint8_t address, uint8_t &value) {
  Wire.beginTransmission(MAX_ADDRESS);
  Wire.write(address);
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom(MAX_ADDRESS, uint8_t(1)) != 1)
    return false;
  value = Wire.read();
  return true;
}

bool readSurfaceTemperature() {
  float object = mlx.readObjectTempC();
  float ambient = mlx.readAmbientTempC();
  lastTemperatureMs = millis();
  if (!isfinite(object) || !isfinite(ambient) || object < -70 || object > 380 || ambient < -40 ||
      ambient > 125) {
    objectTemp = ambientTemp = NAN;
    return false;
  }
  objectTemp = object;
  ambientTemp = ambient;
  return true;
}

void resetCapture(const char *reason) {
  if (capturing) {
    Serial.print("DO LAI: ");
    Serial.println(reason);
  }
  capturing = false;
  contactSince = 0;
  session.pairCount = session.temperatureCount = 0;
  maxSensor.clearFIFO();
  lastDrainUs = micros();
}

void beginCapture() {
  memset(&session, 0, sizeof(session));
  session.magic = SESSION_MAGIC;
  session.version = SESSION_VERSION;
  session.sampleRate = SAMPLE_HZ;
  session.batchSize = PAIRS_PER_BATCH;
  session.createdMs = millis();
  snprintf(session.deviceId, sizeof(session.deviceId), "%s", DEVICE_ID);
  snprintf(session.sessionId, sizeof(session.sessionId), "%s-%08lx%08lx-%lu", DEVICE_ID,
           (unsigned long)esp_random(), (unsigned long)esp_random(), (unsigned long)++attempts);
  session.temperatures[0] = {0, lastTemperatureMs, objectTemp, ambientTemp};
  session.temperatureCount = 1;
  capturing = true;
  Serial.print("CAPTURE: ");
  Serial.println(session.sessionId);
}

bool acceptPair(uint32_t red, uint32_t ir) {
  latestIR = ir;
  lastSampleMs = millis();
  if (ir <= FINGER_THRESHOLD) {
    if (capturing) {
      resetCapture("mat tiep xuc ngon tay");
      return false;
    }
    contactSince = 0;
    return true;
  }
  if (!capturing) {
    if (!contactSince)
      contactSince = millis();
    if (millis() - contactSince < CONTACT_STABLE_MS || !isfinite(objectTemp) ||
        !isfinite(ambientTemp) || millis() - lastTemperatureMs > 1500UL)
      return true;
    beginCapture();
  }
  uint16_t index = session.pairCount;
  if (index >= SESSION_PAIRS)
    return false;
  uint16_t batch = index / PAIRS_PER_BATCH;
  if (index % PAIRS_PER_BATCH == 0)
    session.batchStartUs[batch] = micros();
  session.pairs[index] = {red, ir};
  session.pairCount++;
  session.batchEndUs[batch] = micros();
  return session.pairCount < SESSION_PAIRS;
}

void drainFifo() {
  if (session.pairCount >= SESSION_PAIRS)
    return;
  uint32_t now = micros();
  if (capturing && now - lastDrainUs > MAX_DRAIN_GAP_US) {
    ++lostEvents;
    resetCapture("vong doc bi tre >100ms");
    return;
  }
  lastDrainUs = now;
  uint8_t overflow = 0, writePtr = 0, readPtr = 0;
  if (!readRegister(0x05, overflow) || !readRegister(0x04, writePtr) ||
      !readRegister(0x06, readPtr)) {
    ++lostEvents;
    resetCapture("I2C loi doc FIFO pointers");
    return;
  }
  // Any overflow invalidates this acquisition; do not fake continuity.
  if (overflow & 0x1F) {
    ++lostEvents;
    resetCapture("FIFO overflow");
    return;
  }
  uint8_t available = (writePtr - readPtr) & 0x1F;
  while (available--) {
    Wire.beginTransmission(MAX_ADDRESS);
    Wire.write(0x07);
    if (Wire.endTransmission(false) != 0 || Wire.requestFrom(MAX_ADDRESS, uint8_t(6)) != 6) {
      while (Wire.available())
        Wire.read();
      ++lostEvents;
      resetCapture("I2C loi doc mau");
      return;
    }
    uint32_t red = uint32_t(Wire.read()) << 16;
    red |= uint32_t(Wire.read()) << 8;
    red |= Wire.read();
    uint32_t ir = uint32_t(Wire.read()) << 16;
    ir |= uint32_t(Wire.read()) << 8;
    ir |= Wire.read();
    if (!acceptPair(red & 0x3FFFF, ir & 0x3FFFF))
      return;
  }
}

bool acquireSession() {
  captureInterrupted = false;
  sound.store(SoundMode::MEASURING);
  capturing = false;
  contactSince = 0;
  session.pairCount = session.temperatureCount = 0;
  xSemaphoreTake(sensorMutex, portMAX_DELAY);
  readSurfaceTemperature();
  maxSensor.clearFIFO();
  maxSensor.wakeUp();
  xSemaphoreGive(sensorMutex);
  lastDrainUs = micros();
  lastSampleMs = millis();
  Serial.println("Dat ngon tay va giu yen ~16 giay. Khong can B=1.");
  while (session.pairCount < SESSION_PAIRS) {
    serialWearable();
    if (captureInterrupted.load() || emergency.load() || !mpuHealthy.load() ||
        millis() - mpuLastSample.load() > 100) {
      xSemaphoreTake(sensorMutex, portMAX_DELAY);
      maxSensor.shutDown();
      xSemaphoreGive(sensorMutex);
      capturing = false;
      sound.store(SoundMode::QUIET);
      Serial.println("CAPTURE ABORT: uu tien SOS/nga/loi MPU; khong luu phien do dang.");
      return false;
    }
    xSemaphoreTake(sensorMutex, portMAX_DELAY);
    drainFifo();
    xSemaphoreGive(sensorMutex);
    if (session.pairCount >= SESSION_PAIRS)
      break;
    if (millis() - lastTemperatureMs >= 1000UL) {
      xSemaphoreTake(sensorMutex, portMAX_DELAY);
      bool valid = readSurfaceTemperature();
      if (!valid)
        resetCapture("nhiet do khong hop le");
      else if (capturing && session.temperatureCount < MAX_TEMPERATURES &&
               session.pairCount > session.temperatures[session.temperatureCount - 1].sampleIndex)
        session.temperatures[session.temperatureCount++] = {session.pairCount, lastTemperatureMs,
                                                            objectTemp, ambientTemp};
      drainFifo();
      xSemaphoreGive(sensorMutex);
    }
    if (millis() - lastSampleMs > 3000UL)
      fatal("MAX30102 khong tra mau; kiem tra day/nguon");
    if (millis() - lastLog >= 1000UL) {
      lastLog = millis();
      Serial.printf("IR=%lu F=%d T=%d objectC=%.2f ambientC=%.2f samples=%u/1500 lost_events=%lu\n",
                    (unsigned long)latestIR, latestIR > FINGER_THRESHOLD,
                    isfinite(objectTemp) && isfinite(ambientTemp), objectTemp, ambientTemp,
                    session.pairCount, (unsigned long)lostEvents);
    }
    delay(1);
  }
  xSemaphoreTake(sensorMutex, portMAX_DELAY);
  maxSensor.shutDown();
  xSemaphoreGive(sensorMutex);
  capturing = false;
  sound.store(SoundMode::QUIET);
  Serial.printf("CAPTURE DONE: %u cap, %u lan nhiet do. Dang luu flash...\n", session.pairCount,
                session.temperatureCount);
  return true;
}
