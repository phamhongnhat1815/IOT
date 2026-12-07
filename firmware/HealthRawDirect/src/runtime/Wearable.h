#pragma once
#include <Preferences.h>
#include "../config/WearableConfig.h"
#include "../domain/MpuProfile.h"
#include "../domain/AlertJournal.h"
#include <sys/time.h>

SemaphoreHandle_t sensorMutex = nullptr, alertMutex = nullptr;
TaskHandle_t wearableHandle = nullptr;
std::atomic<bool> emergency{false}, captureInterrupted{false}, wearableFault{false};
std::atomic<bool> mpuHealthy{false};
std::atomic<uint32_t> mpuLastSample{0};
std::atomic<int> mpuBusError{-1}, mpuIdentity{-1};
#include "Steps.h"
std::atomic<bool> ledTesting{false};
std::atomic<uint32_t> ledTestStarted{0};
void writeIndicator(uint8_t pin, bool on, uint8_t activeLevel) {
  digitalWrite(pin, on ? activeLevel : !activeLevel);
}
AlertJournal alertJournal{};
Preferences alertPrefs;
bool alertStorageOK = false;
uint32_t graceStarted = 0;
struct AlertCommand {
  char eventId[40], commandId[40];
};
QueueHandle_t alertCommands = nullptr, simulationCommands = nullptr;

// Access to this shared scratch buffer is protected by alertMutex (or startup before tasks).
uint8_t alertCodecBuffer[ALERT_READ_MAX];
#include "Alerts.h"

#include "Mpu.h"

void wearableTask(void *) {
  FallDetector detector;
  detector.config = trialFallConfig();
  StepDetector stepDetector;
  bool stablePressed = false, rawPrevious = false, holdDone = false;
  uint32_t changed = millis(), pressedAt = 0, lastMpuTry = 0, lastLog = 0;
  uint32_t lastFaultLog = 0;
  bool justCleared = false;
  uint32_t clearedAt = 0;
  TickType_t tick = xTaskGetTickCount();
  for (;;) {
    uint32_t now = millis();
    bool pressed = digitalRead(SOS_PIN) == LOW;
    if (pressed != rawPrevious) {
      rawPrevious = pressed;
      changed = now;
    }
    if (now - changed >= 30 && pressed != stablePressed) {
      stablePressed = pressed;
      if (pressed) {
        pressedAt = now;
        holdDone = false;
      } else if (!holdDone && now - pressedAt >= 30)
        createAlert("sos", false);
    }
    if (stablePressed && !holdDone && now - pressedAt >= CANCEL_HOLD_MS) {
      holdDone = true;
      xSemaphoreTake(alertMutex, portMAX_DELAY);
      if (alertJournal.phase) {
        clearAlert();
        justCleared = true;
        clearedAt = now;
        detector.reset();
      }
      xSemaphoreGive(alertMutex);
    }
    AlertCommand cmd{};
    if (xQueueReceive(alertCommands, &cmd, 0) == pdTRUE) {
      xSemaphoreTake(alertMutex, portMAX_DELAY);
      if (alertJournal.phase && !strcmp(cmd.eventId, alertJournal.current.eventId)) {
        clearAlert(cmd.commandId);
        justCleared = true;
        clearedAt = now;
        detector.reset();
      }
      xSemaphoreGive(alertMutex);
    }
    char simulation = 0;
    if (ENABLE_SERIAL_SIMULATION && xQueueReceive(simulationCommands, &simulation, 0) == pdTRUE)
      createAlert(simulation == 'F' ? "fall" : "sos", simulation == 'F');
    now = millis(); // NVS writes may advance time; avoid unsigned grace underflow.
    xSemaphoreTake(alertMutex, portMAX_DELAY);
    if (alertJournal.phase == 1 && now - graceStarted >= FALL_CANCEL_MS) {
      snprintf(alertJournal.current.state, 12, "active");
      alertJournal.current.uptimeMs = now;
      alertJournal.current.occurredAt = time(nullptr) >= 1700000000 ? time(nullptr) : 0;
      alertJournal.phase = 2;
      appendAlert();
      persistAlerts();
      Serial.println("FALL CONFIRMED: LED do + coi; cho ACK luu su kien.");
    }
    if (alertJournal.phase == 2 && !alertJournal.currentQueued &&
        alertJournal.count < EVENT_CAPACITY) {
      appendAlert();
      persistAlerts();
    }
    uint8_t phase = alertJournal.phase;
    xSemaphoreGive(alertMutex);
    bool blink = now % 1000 < 150;
    bool sending = sound.load() == SoundMode::WAITING || eventSending.load();
    // Alarm > sending > measuring. Green/blue must never accompany an active alarm.
    bool redOn = phase && now % 500 < 250;
    bool greenOn = !phase && sending && blink;
    bool blueOn = !phase && !sending && sound.load() == SoundMode::MEASURING && mpuHealthy.load();
    static int previousTestStep = -1;
    if (phase && ledTesting.exchange(false))
      Serial.println("LED_TEST ABORT: bao dong uu tien LED do.");
    if (ledTesting.load()) {
      uint32_t testStarted = ledTestStarted.load();
      uint32_t step = (millis() - testStarted) / 1000;
      if (step < 5) {
        redOn = step == 1;
        greenOn = step == 2;
        blueOn = step == 3;
        if (int(step) != previousTestStep) {
          previousTestStep = step;
          Serial.printf("LED_TEST step=%lu %s RED26=%d GREEN27=%d BLUE32=%d\n", (unsigned long)step,
                        step == 1   ? "RED_ONLY"
                        : step == 2 ? "GREEN_ONLY"
                        : step == 3 ? "BLUE_ONLY"
                                    : "ALL_OFF",
                        redOn, greenOn, blueOn);
        }
      } else {
        ledTesting = false;
        previousTestStep = -1;
        Serial.println("LED_TEST DONE: tro ve trang thai do/gui/bao dong.");
      }
    } else
      previousTestStep = -1;
    writeIndicator(LED_RED_PIN, redOn, LED_RED_ON_LEVEL);
    uint32_t reminder = reminderSound.load();
    uint32_t reminderNow =
        millis(); // Read after the atomic command, not the loop's older timestamp.
    if ((reminder & Reminder::SOUND_ACTIVE) &&
        Reminder::soundElapsed(reminderNow, reminder) >= 10000UL)
      reminderSound.compare_exchange_strong(reminder, 0);
    bool reminderOn = (reminder & Reminder::SOUND_ACTIVE) &&
                      Reminder::buzzerOn(Reminder::soundElapsed(reminderNow, reminder),
                                         bool(reminder & Reminder::SOUND_MISSED), phase);
    // Keep emergency/grace priority; this task remains the sole buzzer writer.
    buzzerWrite(phase ? (phase == 2 && now % 500 < 250) : reminderOn);
    writeIndicator(LED_BLUE_PIN, blueOn, LED_BLUE_ON_LEVEL);
    writeIndicator(LED_GREEN_PIN, greenOn, LED_GREEN_ON_LEVEL);
    static uint32_t lastLedLog = 0;
    if (now - lastLedLog >= 5000) {
      lastLedLog = now;
      Serial.printf("LED STATUS: red=%d green=%d blue=%d alarm=%u measure=%d sending=%d; pin26=%d "
                    "pin27=%d pin32=%d\n",
                    redOn, greenOn, blueOn, phase, sound.load() == SoundMode::MEASURING, sending,
                    digitalRead(LED_RED_PIN), digitalRead(LED_GREEN_PIN),
                    digitalRead(LED_BLUE_PIN));
    }
    float v[6];
    bool readOK = false, attemptedRead = false;
    if (xSemaphoreTake(sensorMutex, pdMS_TO_TICKS(2)) == pdTRUE) {
      attemptedRead = true;
      if (!mpuHealthy.load() && now - lastMpuTry >= 1000) {
        lastMpuTry = now;
        mpuHealthy = initMpu();
      }
      if (mpuHealthy.load())
        readOK = mpuRead(v);
      xSemaphoreGive(sensorMutex);
      if (!readOK)
        mpuHealthy = false;
    }
    if (readOK) {
      mpuLastSample = now;
      if (phase || justCleared)
        stepDetector.reset();
      else
        observeSteps(stepDetector.update(now, v[0], v[1], v[2]));
      if (justCleared && now - clearedAt >= FALL_CANCEL_MS)
        justCleared = false;
      if (!phase && !justCleared && detector.update(now, v[0], v[1], v[2], v[3], v[4], v[5]))
        createAlert("fall", true);
      else if (phase || justCleared)
        detector.reset();
      if (now - lastLog >= 1000) {
        lastLog = now;
        Serial.printf("IMU g=%.2f,%.2f,%.2f dps=%.1f,%.1f,%.1f stage=%d alarm=%u\n", v[0], v[1],
                      v[2], v[3], v[4], v[5], int(detector.stage), phase);
      }
    } else {
      if (attemptedRead || now - mpuLastSample.load() > 100) {
        detector.reset();
        stepDetector.reset();
      }
      if (now - mpuLastSample.load() > 100 && now - lastFaultLog >= 5000) {
        lastFaultLog = now;
        Serial.printf("MPU ERROR: addr=0x%02X bus=%d WHO_AM_I=%d age_ms=%lu; SOS van hoat dong.\n",
                      MPU_ADDRESS, mpuBusError.load(), mpuIdentity.load(),
                      (unsigned long)(now - mpuLastSample.load()));
        Serial.printf(
            "LED OUT: RED26=%d GREEN27=%d BLUE32=%d (1=sang neu LED noi GPIO->R->LED->GND).\n",
            redOn, greenOn, blueOn);
      }
    }
    vTaskDelayUntil(&tick, pdMS_TO_TICKS(10));
  }
}
void startWearable() {
  sensorMutex = xSemaphoreCreateMutex();
  alertMutex = xSemaphoreCreateMutex();
  alertCommands = xQueueCreate(4, sizeof(AlertCommand));
  simulationCommands = xQueueCreate(4, sizeof(char));
  for (uint8_t pin : {LED_RED_PIN, LED_GREEN_PIN, LED_BLUE_PIN})
    pinMode(pin, OUTPUT);
  writeIndicator(LED_RED_PIN, false, LED_RED_ON_LEVEL);
  writeIndicator(LED_GREEN_PIN, false, LED_GREEN_ON_LEVEL);
  writeIndicator(LED_BLUE_PIN, false, LED_BLUE_ON_LEVEL);
  pinMode(SOS_PIN, INPUT_PULLUP);
  if (!sensorMutex || !alertMutex || !alertCommands || !simulationCommands) {
    Serial.println("ERROR: wearable task resources");
    while (true)
      delay(1000);
  }
  loadAlerts();
  initSteps();
  emergency = alertJournal.phase != 0;
  graceStarted = millis();
  scanWearableBus();
  mpuHealthy = initMpu();
  if (xTaskCreatePinnedToCore(wearableTask, "wearable", 8192, nullptr, 2, &wearableHandle, 1) !=
      pdPASS) {
    Serial.println("ERROR: wearable task");
    while (true)
      delay(1000);
  }
  Serial.println(
      "WEARABLE: giam sat lien tuc; fall thresholds EXPERIMENTAL. Serial SIM disabled by default.");
}
void serialWearable() {
  static String command;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      command.trim();
      if (command == "LED_TEST") {
        if (emergency.load())
          Serial.println("LED_TEST blocked: giu SOS 2 giay de huy bao dong truoc.");
        else {
          ledTestStarted = millis();
          ledTesting = true;
          Serial.println("LED_TEST: ALL_OFF -> RED26 -> GREEN27 -> BLUE32 -> ALL_OFF, moi buoc 1s; "
                         "SOS van hoat dong.");
        }
      } else if (command.startsWith("TIME ")) {
        const char *text = command.c_str() + 5;
        char *end = nullptr;
        errno = 0;
        long long epoch = strtoll(text, &end, 10);
        if (!errno && end != text && *end == '\0' && epoch >= 1700000000LL &&
            epoch <= 4102444800LL) {
          timeval clockValue{};
          clockValue.tv_sec = epoch;
          if (!settimeofday(&clockValue, nullptr))
            Serial.printf("TIME SET manually: %lld; TLS CA/hostname van duoc kiem tra.\n", epoch);
          else
            Serial.println("TIME SET failed");
        } else
          Serial.println("TIME invalid: use TIME <Unix seconds from trusted computer>.");
      } else if (command == "SIM_FALL" || command == "SIM_SOS") {
        if (ENABLE_SERIAL_SIMULATION) {
          char mode = command == "SIM_FALL" ? 'F' : 'S';
          if (xQueueSend(simulationCommands, &mode, 0) != pdTRUE)
            Serial.println("SIM queue full");
        } else
          Serial.println("SIM disabled: set ENABLE_SERIAL_SIMULATION=true for bench tests only.");
      }
      command = "";
    } else if (command.length() < 32)
      command += c;
  }
}
