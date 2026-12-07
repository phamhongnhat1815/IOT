#pragma once
// Durable alert journal state transitions, MQTT event replay and acknowledgements.

bool persistAlerts() {
  size_t length = encodeAlertJournal(alertJournal, alertCodecBuffer, sizeof(alertCodecBuffer));
  size_t written =
      alertStorageOK && length ? alertPrefs.putBytes("journal_v3", alertCodecBuffer, length) : 0;
  bool ok = alertStorageOK && length && written == length;
  if (!ok) {
    wearableFault = true;
    captureInterrupted = true;
    Serial.printf("ALERT STORAGE ERROR: storageReady=%d schemaValid=%d encoded=%u written=%u "
                  "freeEntries=%u phase=%u count=%u\n",
                  alertStorageOK, alertJournalValid(alertJournal), unsigned(length),
                  unsigned(written), unsigned(alertStorageOK ? alertPrefs.freeEntries() : 0),
                  alertJournal.phase, alertJournal.count);
    Serial.println(!alertStorageOK ? "JOURNAL BLOCKED: doc JOURNAL READ tu dau log; khong FORMAT."
                   : !length ? "JOURNAL INVALID: khong ghi de du lieu; can kiem tra schema/state."
                             : "NVS WRITE FAILED: kiem tra dung luong/NVS; khong xoa ban goc.");
  }
  return ok;
}
void loadAlerts() {
  alertStorageOK = alertPrefs.begin("wearable", false);
  if (!alertStorageOK) {
    wearableFault = true;
    Serial.println("ERROR: cannot open alert NVS namespace");
    return;
  }
  const char *key = alertPrefs.isKey("journal_v3") ? "journal_v3" : "journal";
  bool existing = alertPrefs.isKey(key);
  size_t length = alertPrefs.getBytesLength(key);
  if (!existing) {
    alertJournal.magic = ALERT_MAGIC;
    if (persistAlerts())
      Serial.println("JOURNAL V3: initialized (raw LittleFS unchanged).");
    return;
  }
  bool readOK = length && length <= sizeof(alertCodecBuffer) &&
                alertPrefs.getBytes(key, alertCodecBuffer, length) == length;
  bool legacy = !strcmp(key, "journal");
  bool valid = readOK && (legacy ? decodeLegacyAlertJournal(alertCodecBuffer, length, alertJournal)
                                 : decodeAlertJournal(alertCodecBuffer, length, alertJournal));
  Serial.printf("JOURNAL READ: key=%s bytes=%u decoded=%d\n", key, unsigned(length), valid);
  if (!valid) {
    memset(&alertJournal, 0, sizeof(alertJournal));
    alertStorageOK = false;
    wearableFault = true;
    Serial.println(
        "ERROR: alert journal CRC/schema; original NVS key preserved. Khong FORMAT/xoa NVS.");
    return;
  }
  if (legacy) {
    // Original journal key is retained as an exact backup. Only write the independent V3 key.
    if (persistAlerts())
      Serial.printf("JOURNAL MIGRATED V3: events=%u alarm=%u; giu ban goc journal.\n",
                    alertJournal.count, alertJournal.phase);
  } else
    Serial.printf("JOURNAL V3 OK: events=%u alarm=%u\n", alertJournal.count, alertJournal.phase);
}
bool appendAlert() {
  if (alertJournal.count >= EVENT_CAPACITY) {
    Serial.println("ALERT QUEUE FULL: giu cac su kien cu; can ket noi collector.");
    return false;
  }
  alertJournal.pending[alertJournal.count++] = alertJournal.current;
  alertJournal.currentQueued = true;
  return true;
}
void createAlert(const char *kind, bool grace) {
  xSemaphoreTake(alertMutex, portMAX_DELAY);
  if (alertJournal.phase == 2 || (alertJournal.phase == 1 && grace)) {
    xSemaphoreGive(alertMutex);
    return;
  }
  alertJournal.currentQueued = false;
  memset(&alertJournal.current, 0, sizeof(AlertRecord));
  snprintf(alertJournal.current.eventId, 40, "wm3-%08lx%08lx-%08lx", (unsigned long)esp_random(),
           (unsigned long)esp_random(), (unsigned long)millis());
  snprintf(alertJournal.current.kind, 8, "%s", kind);
  snprintf(alertJournal.current.state, 12, "%s", grace ? "pending" : "active");
  alertJournal.current.revision = 1;
  alertJournal.current.uptimeMs = millis();
  alertJournal.current.occurredAt = time(nullptr) >= 1700000000 ? time(nullptr) : 0;
  alertJournal.phase = grace ? 1 : 2;
  graceStarted = millis();
  emergency = true;
  captureInterrupted = true;
  if (!grace)
    appendAlert();
  persistAlerts();
  Serial.printf("ALERT %s: %s id=%s\n", kind, grace ? "cho huy 6 giay" : "BAO DONG",
                alertJournal.current.eventId);
  xSemaphoreGive(alertMutex);
}
void clearAlert(const char *commandId = "") {
  // Caller holds alertMutex. Clearing is an event, NOT deleting alarm history.
  bool wasActive = alertJournal.phase == 2;
  AlertRecord previous = alertJournal.current;
  uint8_t previousPhase = alertJournal.phase, previousCount = alertJournal.count;
  bool previousQueued = alertJournal.currentQueued;
  alertJournal.currentQueued = false;
  snprintf(alertJournal.current.state, 12, "cleared");
  snprintf(alertJournal.current.commandId, 40, "%s", commandId);
  alertJournal.current.revision++;
  alertJournal.current.uptimeMs = millis();
  alertJournal.current.occurredAt = time(nullptr) >= 1700000000 ? time(nullptr) : 0;
  if ((wasActive || *commandId) && !appendAlert()) {
    alertJournal.current = previous;
    alertJournal.count = previousCount;
    alertJournal.phase = previousPhase;
    alertJournal.currentQueued = previousQueued;
    return; // Never discard an unsent event to make room for a command response.
  }
  alertJournal.phase = 0;
  if (!persistAlerts()) {
    alertJournal.current = previous;
    alertJournal.count = previousCount;
    alertJournal.phase = previousPhase;
    alertJournal.currentQueued = previousQueued;
    return;
  }
  emergency = false;
  Serial.println("ALERT CLEARED: tiep tuc giam sat; khong tat nguon.");
}
bool pendingAlerts() {
  xSemaphoreTake(alertMutex, portMAX_DELAY);
  bool pending = alertJournal.count || alertJournal.phase || wearableFault.load();
  xSemaphoreGive(alertMutex);
  return pending;
}
void alertAck(const char *eventId, uint32_t revision) {
  xSemaphoreTake(alertMutex, portMAX_DELAY);
  if (alertJournal.count && !strcmp(eventId, alertJournal.pending[0].eventId) &&
      revision == alertJournal.pending[0].revision) {
    AlertRecord removed = alertJournal.pending[0];
    --alertJournal.count;
    memmove(alertJournal.pending, alertJournal.pending + 1,
            alertJournal.count * sizeof(AlertRecord));
    if (!persistAlerts()) {
      memmove(alertJournal.pending + 1, alertJournal.pending,
              alertJournal.count * sizeof(AlertRecord));
      alertJournal.pending[0] = removed;
      ++alertJournal.count;
    } else
      Serial.printf("EVENT ACK: id=%s revision=%lu pending=%u\n", eventId, (unsigned long)revision,
                    alertJournal.count);
  }
  xSemaphoreGive(alertMutex);
}
void publishAlert() {
  static uint32_t lastSend = 0;
  if (millis() - lastSend < 2000 || !mqtt.connected())
    return;
  AlertRecord record{};
  bool available = false;
  xSemaphoreTake(alertMutex, portMAX_DELAY);
  if (alertJournal.count) {
    record = alertJournal.pending[0];
    available = true;
  }
  xSemaphoreGive(alertMutex);
  if (!available)
    return;
  JsonDocument d;
  d["schema_version"] = 1;
  d["device_id"] = DEVICE_ID;
  d["event_id"] = record.eventId;
  d["revision"] = record.revision;
  d["kind"] = record.kind;
  d["state"] = record.state;
  d["uptime_ms"] = record.uptimeMs;
  d["occurred_at"] = record.occurredAt;
  d["command_id"] = record.commandId;
  d["detector"] = alertDetectorVersion(record);
  char payload[640];
  serializeJson(d, payload, sizeof(payload));
  lastSend = millis();
  if (mqtt.publish((String("iot/") + DEVICE_ID + "/event").c_str(), payload))
    Serial.printf("EVENT SENT: id=%s revision=%lu state=%s; cho collector ACK.\n", record.eventId,
                  (unsigned long)record.revision, record.state);
}
