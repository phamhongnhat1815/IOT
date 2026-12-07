#pragma once
#include "../domain/StepDetector.h"
#include "../domain/FirmwareTypes.h"

// Independent NVS snapshot; never writes raw sessions or the alarm journal.
// Retains eight UTC+7 day buckets. No attribution of unsynchronized steps to today.
#pragma pack(push, 1)
struct StepBucket {
  uint32_t day = 0, total = 0;
};
struct StepSnapshot {
  uint32_t magic = 0x53545031;
  char epoch[17]{};
  StepBucket days[8]{};
  uint32_t unassigned = 0;
  uint32_t crc = 0;
};
#pragma pack(pop)
Preferences stepPrefs;
SemaphoreHandle_t stepMutex = nullptr;
StepSnapshot stepState{};
bool stepStorageReady = false;
uint32_t stepPersistedCrc = 0;
std::atomic<bool> stepStorageFault{false};
uint32_t stepCrc(const StepSnapshot &state) {
  return crc32Update(0xFFFFFFFFUL, reinterpret_cast<const uint8_t *>(&state),
                     offsetof(StepSnapshot, crc)) ^
         0xFFFFFFFFUL;
}
bool validStepSnapshot(const StepSnapshot &s) {
  if (s.magic != 0x53545031 || s.epoch[16] != 0 || s.crc != stepCrc(s))
    return false;
  for (int i = 0; i < 16; ++i)
    if (!((s.epoch[i] >= '0' && s.epoch[i] <= '9') || (s.epoch[i] >= 'a' && s.epoch[i] <= 'f')))
      return false;
  for (int i = 0; i < 8; ++i)
    if ((s.days[i].day &&
         (s.days[i].day < 19000 || s.days[i].day > 50000 || s.days[i].day % 8 != uint32_t(i))) ||
        s.days[i].total > 1000000 || (!s.days[i].day && s.days[i].total))
      return false;
  return true;
}
void initSteps() {
  stepMutex = xSemaphoreCreateMutex();
  if (!stepMutex || !stepPrefs.begin("slab-steps", false)) {
    stepStorageFault = true;
    return;
  }
  if (stepPrefs.isKey("snapshot")) {
    stepStorageReady =
        stepPrefs.getBytesLength("snapshot") == sizeof(stepState) &&
        stepPrefs.getBytes("snapshot", &stepState, sizeof(stepState)) == sizeof(stepState) &&
        validStepSnapshot(stepState);
  } else {
    snprintf(stepState.epoch, sizeof(stepState.epoch), "%08lx%08lx", (unsigned long)esp_random(),
             (unsigned long)esp_random());
    stepState.crc = stepCrc(stepState);
    stepStorageReady =
        stepPrefs.putBytes("snapshot", &stepState, sizeof(stepState)) == sizeof(stepState);
  }
  if (stepStorageReady)
    stepPersistedCrc = stepState.crc;
  stepStorageFault = !stepStorageReady;
  Serial.println(stepStorageReady
                     ? "STEPS: trial detector ready; checkpoint 30s; UTC+7; 8 day buffer."
                     : "STEPS ERROR: NVS invalid/unavailable, preserved; counting disabled.");
}
// Called only by wearable task. No NVS writes and no MQTT in the sampling path.
void observeSteps(uint8_t count) {
  if (!stepStorageReady || stepStorageFault.load())
    return;
  int64_t epoch = time(nullptr);
  uint32_t day =
      epoch >= 1700000000LL && epoch <= 4102444800LL ? uint32_t((epoch + 25200) / 86400) : 0;
  xSemaphoreTake(stepMutex, portMAX_DELAY);
  uint32_t newest = 0;
  for (const auto &b : stepState.days)
    if (b.day > newest)
      newest = b.day;
  if (day < newest)
    day = 0; // Backward clock correction must not replace newer buckets.
  if (day) {
    auto &bucket = stepState.days[day % 8];
    if (bucket.day != day)
      bucket = {day, 0};
    if (bucket.total <= 1000000 - count)
      bucket.total += count;
  } else if (UINT32_MAX - stepState.unassigned >= count)
    stepState.unassigned += count;
  uint32_t total = day ? stepState.days[day % 8].total : stepState.unassigned;
  xSemaphoreGive(stepMutex);
  if (count)
    Serial.printf("STEPS +%u day=%lu total=%lu%s\n", unsigned(count), (unsigned long)day,
                  (unsigned long)total, day ? "" : " (clock unknown)");
}
// Caller owns mqttMutex. Persistence runs on network task, away from IMU sampling.
void publishSteps() {
  static uint32_t lastCheckpoint = 0;
  if (!stepStorageReady || stepStorageFault.load() || millis() - lastCheckpoint < 30000)
    return;
  lastCheckpoint = millis();
  StepSnapshot snapshot;
  xSemaphoreTake(stepMutex, portMAX_DELAY);
  snapshot = stepState;
  xSemaphoreGive(stepMutex);
  snapshot.crc = stepCrc(snapshot);
  if (snapshot.crc != stepPersistedCrc &&
      stepPrefs.putBytes("snapshot", &snapshot, sizeof(snapshot)) != sizeof(snapshot)) {
    stepStorageFault = true;
    Serial.println("STEPS ERROR: checkpoint failed; counting/publish stopped until restart.");
    return;
  }
  stepPersistedCrc = snapshot.crc;
  if (!mqtt.connected())
    return;
  JsonDocument d;
  d["schema_version"] = 1;
  d["device_id"] = DEVICE_ID;
  d["counter_epoch"] = snapshot.epoch;
  d["algorithm"] = "magnitude_rhythm_trial_v1";
  d["unassigned"] = snapshot.unassigned;
  d["sensor_ok"] = mpuHealthy.load() && millis() - mpuLastSample.load() <= 100;
  JsonArray days = d["days"].to<JsonArray>();
  for (const auto &b : snapshot.days)
    if (b.day) {
      JsonObject row = days.add<JsonObject>();
      row["day"] = b.day;
      row["total"] = b.total;
    }
  char payload[1024];
  if (measureJson(d) >= sizeof(payload))
    return;
  serializeJson(d, payload, sizeof(payload));
  mqtt.publish((String("iot/") + DEVICE_ID + "/steps").c_str(), payload, false);
}
