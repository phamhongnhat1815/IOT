
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <time.h>
#include <Wire.h>
#include <LittleFS.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <Adafruit_MLX90614.h>
#include "MAX30105.h"
#include "src/domain/FirmwareTypes.h"
#include "MqttCloud.h"
#include "WiFiConfig.h"
#include <driver/gpio.h>
#include <esp_sleep.h>
#include <esp_system.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <atomic>
#include <math.h>
#include <errno.h>
#include <Preferences.h>
#include "src/domain/Reminder.h"

SET_LOOP_TASK_STACK_SIZE(12288);

// Inclusion order keeps runtime definitions in one Arduino translation unit.
#include "src/config/DeviceConfig.h"
#include "src/runtime/State.h"
#include "src/runtime/Wearable.h"

void fatal(const char *reason) {
  Serial.print("ERROR: ");
  Serial.println(reason);
  sound.store(SoundMode::QUIET);
  // Preserve SOS/fall task even when measurement or storage needs attention.
  while (true) {
    serialWearable();
    delay(10);
  }
}

#include "src/runtime/SessionStorage.h"
#include "src/runtime/Acquisition.h"
#include "src/runtime/Reminders.h"
#include "src/runtime/Network.h"

bool measurementRequested = true, measurementSensorsOK = false;
uint32_t lastReplayAttempt = 0;

void setup() {
  gpio_deep_sleep_hold_dis();
  gpio_hold_dis(static_cast<gpio_num_t>(BUZZER_PIN));
  buzzerWrite(false);
  pinMode(BUZZER_PIN, OUTPUT);
  Serial.setTxBufferSize(2048);
  Serial.begin(9600);
  delay(200);
  Serial.println("BOOT: WEARABLE_CONTINUOUS_V1");
  Serial.println("TRANSPORT: MQTT_CLOUD_TLS_V1");
  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(100000);
  Wire.setTimeOut(10);
  startWearable();
  mqttMutex = xSemaphoreCreateMutex();
  if (!mqttMutex)
    fatal("MQTT mutex");
  if (strcmp(CLOUD_HOST, "YOUR_MQTT_HOST") == 0 || !strlen(CLOUD_USER) || !strlen(CLOUD_PASSWORD) ||
      !strstr(CLOUD_CA, "-----BEGIN CERTIFICATE-----") || !identifierValid(DEVICE_ID, 32))
    fatal("Cau hinh MqttCloud.h/DEVICE_ID; SOS va MPU van chay.");
  transport.setConnectionTimeout(5000);
  transport.setHandshakeTimeout(8);
  transport.setCACert(CLOUD_CA);
  initReminders();
  mqtt.setServer(MQTT_SERVER, MQTT_PORT);
  mqtt.setCallback(ackCallback);
  mqtt.setSocketTimeout(MQTT_RESPONSE_TIMEOUT_S);
  mqtt.setKeepAlive(30);
  if (!mqtt.setBufferSize(MQTT_BYTES + 128))
    fatal("MQTT buffer");
  if (xTaskCreatePinnedToCore(networkTask, "network", 12288, nullptr, 1, &networkHandle, 0) !=
      pdPASS)
    fatal("network task");
  mountStorage();
  recoverTemporaryFiles();
  xSemaphoreTake(sensorMutex, portMAX_DELAY);
  bool tempOK = mlx.begin(0x5A, &Wire);
  maxReady = maxSensor.begin(Wire, I2C_SPEED_STANDARD);
  if (maxReady) {
    maxSensor.setup(60, 4, 2, 400, 411, 4096);
    maxSensor.shutDown();
    maxSensor.disableFIFORollover();
    maxSensor.clearFIFO();
    uint8_t fifo = 0, spo2 = 0, mode = 0;
    measurementSensorsOK = tempOK && readRegister(0x08, fifo) && readRegister(0x0A, spo2) &&
                           readRegister(0x09, mode) && (fifo & 0xE0) == 0x40 &&
                           (spo2 & 0x1F) == 0x0F && (mode & 0x07) == 0x03;
  }
  xSemaphoreGive(sensorMutex);
  Serial.printf("MEASUREMENT INIT: MAX=%d MLX=%d config100Hz=%d\n", maxReady, tempOK,
                measurementSensorsOK);
  if (!measurementSensorsOK)
    Serial.println("MEASUREMENT ERROR: kiem tra MAX30102/GY906; SOS/MPU van chay.");
  Serial.println("READY: RESET yeu cau 1 luot do; sau do giam sat lien tuc, khong deep sleep.");
}

void reportMeasurementWait() {
  static uint32_t last = 0;
  if (millis() - last < 5000)
    return;
  last = millis();
  if (!measurementRequested) {
    Serial.println(
        "MEASUREMENT DONE: da thu 1 luot; tiep tuc giam sat. RESET de yeu cau luot moi.");
    return;
  }
  uint8_t phase = 0, count = 0;
  xSemaphoreTake(alertMutex, portMAX_DELAY);
  phase = alertJournal.phase;
  count = alertJournal.count;
  xSemaphoreGive(alertMutex);
  if (flashProblem || wearableFault.load())
    Serial.printf("MEASUREMENT BLOCKED: rawFlashError=%d alertStorageError=%d; can sua luu tru, "
                  "RESET khong xoa loi.\n",
                  flashProblem, wearableFault.load());
  else if (!measurementSensorsOK)
    Serial.println("MEASUREMENT BLOCKED: MAX30102/MLX90614 init/config loi; xem MEASUREMENT INIT.");
  else if (!mpuHealthy.load())
    Serial.println("MEASUREMENT BLOCKED: MPU chua san sang; xem MPU ERROR.");
  else if (phase)
    Serial.printf("MEASUREMENT WAIT: alarm=%u; giu SOS 2 giay de huy/tat bao dong.\n", phase);
  else if (count)
    Serial.printf("MEASUREMENT WAIT: con %u su kien cho ACK; bat collector va kiem tra MQTT.\n",
                  count);
  else
    Serial.println(
        "MEASUREMENT REQUESTED: gui het raw backlog truoc, sau do thu MAX30102 + nhiet do.");
}

void loop() {
  serialWearable();
  reportMeasurementWait();
  if (flashProblem || wearableFault.load()) {
    sound.store(SoundMode::QUIET);
    delay(10);
    return;
  }
  String pending[MAX_SAVED_SESSIONS];
  uint8_t count = listPending(pending, MAX_SAVED_SESSIONS);
  if (count) {
    if (!lastReplayAttempt || millis() - lastReplayAttempt >= 30000UL) {
      sound.store(SoundMode::WAITING);
      Serial.println("REPLAY FIRST: gui phien cu; SOS/MPU van hoat dong.");
      bool sent = flushPending(REPLAY_BUDGET_MS);
      xSemaphoreTake(mqttMutex, portMAX_DELAY);
      expectedAckBatch = 0;
      packetWasSent = false;
      xSemaphoreGive(mqttMutex);
      sound.store(SoundMode::QUIET);
      lastReplayAttempt = millis();
      Serial.println(sent ? "REPLAY DONE" : "REPLAY PENDING: giu flash, tu thu lai; khong do moi.");
    }
    delay(10);
    return;
  }
  if (measurementRequested && !pendingAlerts() && measurementSensorsOK && mpuHealthy.load()) {
    if (LittleFS.totalBytes() - LittleFS.usedBytes() < sizeof(session) + 16384UL)
      fatal("Flash gan day; khong ghi de.");
    if (acquireSession()) {
      if (!commitSession()) {
        flashProblem = true;
        Serial.println("ERROR: khong luu duoc phien; giu file de kiem tra.");
      } else {
        measurementRequested = false;
        lastReplayAttempt = 0;
        Serial.println("FLASH SAVED. Gui truoc khi do luot moi.");
      }
    }
  }
  delay(10);
}
