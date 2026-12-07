#pragma once
// Persisted reminder deduplication, sound requests and application acknowledgements.

void initReminders() {
  reminderTopic = String("iot/") + DEVICE_ID + "/control";
  reminderAckTopic = String("iot/") + DEVICE_ID + "/control_ack";
  if (!reminderPrefs.begin("slab-reminder", false)) {
    Serial.println("REMINDER: NVS unavailable; reminders disabled, measurement unchanged.");
    return;
  }
  uint8_t snapshot[Reminder::SNAPSHOT_BYTES];
  if (!reminderPrefs.isKey("cache")) {
    Reminder::encode(reminderCache, snapshot);
    reminderStorageReady =
        reminderPrefs.putBytes("cache", snapshot, sizeof(snapshot)) == sizeof(snapshot);
  } else if (reminderPrefs.getBytesLength("cache") == sizeof(snapshot) &&
             reminderPrefs.getBytes("cache", snapshot, sizeof(snapshot)) == sizeof(snapshot)) {
    reminderStorageReady = Reminder::decode(snapshot, sizeof(snapshot), reminderCache);
  }
  Serial.println(
      reminderStorageReady
          ? "REMINDER: ready (sound only, no automatic measurement)."
          : "REMINDER: NVS invalid; preserved, no reminder ACK/sound. Do not erase NVS.");
}

void receiveReminder(byte *bytes, unsigned int length) {
  if (!reminderStorageReady || length > 512)
    return;
  JsonDocument d;
  if (deserializeJson(d, bytes, length) || !d.is<JsonObject>())
    return;
  if (strcmp(d["device_id"] | "", DEVICE_ID) || !d["expires_at"].is<uint64_t>())
    return;
  const char *id = d["event_id"] | "", *kind = d["event"] | "";
  bool missed = !strcmp(kind, "measurement_missed");
  if (!Reminder::Cache::validId(id) || (!missed && strcmp(kind, "measurement_due")))
    return;
  int64_t now = time(nullptr);
  uint64_t expires = d["expires_at"].as<uint64_t>();
  if (now < 1700000000LL || expires <= uint64_t(now) || expires > 4102444800ULL)
    return;
  if (!reminderCache.contains(id)) {
    Reminder::Cache candidate = reminderCache;
    if (!candidate.add(id, expires, uint64_t(now))) {
      Serial.println("REMINDER: unexpired ID cache full; wait for retry.");
      return;
    }
    uint8_t snapshot[Reminder::SNAPSHOT_BYTES];
    Reminder::encode(candidate, snapshot);
    if (reminderPrefs.putBytes("cache", snapshot, sizeof(snapshot)) != sizeof(snapshot)) {
      // A failed/uncertain write must not produce an application ACK or sound.
      reminderStorageReady = false;
      Serial.println("REMINDER: persistence failed; disabled until restart.");
      return;
    }
    reminderCache = candidate;
    reminderSound.store(Reminder::soundWord(millis(), missed));
    Serial.println(missed ? "REMINDER: missed measurement (sound only)."
                          : "REMINDER: measurement due (sound only).");
  }
  JsonDocument ack;
  ack["device_id"] = DEVICE_ID;
  ack["event_id"] = id;
  ack["received"] = true;
  char payload[192];
  serializeJson(ack, payload, sizeof(payload));
  mqtt.publish(reminderAckTopic.c_str(), payload, false);
}
