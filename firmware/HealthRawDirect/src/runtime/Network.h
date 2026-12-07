#pragma once
// MQTT callbacks, reconnection, durable raw replay and the network task.

void ackCallback(char *topic, byte *bytes, unsigned int length) {
  if (reminderTopic == topic) {
    receiveReminder(bytes, length);
    return;
  }
  String own = String("iot/") + DEVICE_ID;
  if (length <= 768 && (String(topic) == own + "/event_ack" || String(topic) == own + "/command")) {
    JsonDocument d;
    if (deserializeJson(d, bytes, length) || strcmp(d["device_id"] | "", DEVICE_ID))
      return;
    if (String(topic) == own + "/event_ack") {
      if (d["saved"].is<bool>() && d["saved"].as<bool>() && d["revision"].is<uint32_t>())
        alertAck(d["event_id"] | "", d["revision"].as<uint32_t>());
    } else {
      if (strcmp(d["action"] | "", "clear_alarm") || !d["expires_at"].is<int64_t>() ||
          time(nullptr) < 1700000000 || d["expires_at"].as<int64_t>() < time(nullptr))
        return;
      const char *event = d["event_id"] | "", *id = d["command_id"] | "";
      if (!identifierValid(event, 40) || !identifierValid(id, 40))
        return;
      AlertCommand cmd{};
      snprintf(cmd.eventId, 40, "%s", event);
      snprintf(cmd.commandId, 40, "%s", id);
      if (xQueueSend(alertCommands, &cmd, 0) != pdTRUE)
        Serial.println("COMMAND queue full; web must retry.");
    }
    return;
  }
  if (ackTopic != topic || !packetWasSent || length > 512)
    return;
  JsonDocument ack;
  if (deserializeJson(ack, bytes, length))
    return;
  const char *id = ack["session_id"] | "";
  if (!ack["saved"].is<bool>() || !ack["saved"].as<bool>() ||
      !ack["batch_index"].is<unsigned int>() || !ack["sample_count"].is<unsigned int>() ||
      strcmp(id, session.sessionId) != 0 ||
      ack["batch_index"].as<unsigned int>() != expectedAckBatch ||
      ack["sample_count"].as<unsigned int>() != PAIRS_PER_BATCH)
    return;
  if (ack["device_id"].is<const char *>() &&
      strcmp(ack["device_id"].as<const char *>(), session.deviceId) != 0)
    return;
  ackReceived = true;
}

bool networkReady(uint32_t budgetStart, uint32_t budgetMs) {
  static uint32_t lastWifiTry = 0, lastMqttTry = 0, lastStatus = 0;
  static uint32_t lastNtpTry = 0;
  static bool wifiTried = false, mqttTried = false, ntpRequested = false;
  static bool wifiWasConnected = false;
  if (millis() - budgetStart >= budgetMs)
    return false;
  if (WiFi.status() != WL_CONNECTED) {
    wifiWasConnected = false;
    ntpRequested = false;
    // Give an association attempt time to finish before explicitly restarting it.
    if (!wifiTried || millis() - lastWifiTry >= 30000UL) {
      if (wifiTried)
        WiFi.disconnect(false, false);
      wifiTried = true;
      lastWifiTry = millis();
      WiFi.mode(WIFI_STA);
      WiFi.setAutoReconnect(true);
      WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
      Serial.println("WIFI: bat dau ket noi (mang 2.4 GHz, khong captive portal).");
    }
    if (millis() - lastStatus >= 5000UL) {
      lastStatus = millis();
      Serial.printf("WIFI WAIT: status=%d; kiem tra SSID/password/song Wi-Fi.\n",
                    int(WiFi.status()));
    }
    return false;
  }
  if (!wifiWasConnected) {
    wifiWasConnected = true;
    Serial.print("WIFI OK: IP=");
    Serial.print(WiFi.localIP());
    Serial.printf(" RSSI=%d\n", WiFi.RSSI());
  }
  // Certificate verification needs a valid clock. Never bypass TLS verification.
  if (time(nullptr) < 1700000000) {
    if (!ntpRequested || millis() - lastNtpTry >= 30000UL) {
      ntpRequested = true;
      lastNtpTry = millis();
      configTime(0, 0, "pool.ntp.org", "time.google.com", "time.cloudflare.com");
      Serial.println("TLS: dang dong bo gio NTP...");
    }
    if (millis() - lastStatus >= 5000UL) {
      lastStatus = millis();
      Serial.println("NTP WAIT: chua co gio; kiem tra Internet/UDP 123, thu hotspot dien thoai.");
    }
    return false;
  }
  if (!mqtt.connected()) {
    if (!mqttTried || millis() - lastMqttTry >= MQTT_RECONNECT_MS) {
      mqttTried = true;
      lastMqttTry = millis();
      char clientId[40];
      snprintf(clientId, sizeof(clientId), "slab-%08lx%08lx",
               (unsigned long)(ESP.getEfuseMac() >> 32), (unsigned long)ESP.getEfuseMac());
      uint32_t connectStarted = millis();
      Serial.printf("MQTT CONNECT: cho CONNACK toi da %us (SOS/MPU van chay).\n",
                    MQTT_RESPONSE_TIMEOUT_S);
      bool connected = strlen(MQTT_USER) ? mqtt.connect(clientId, MQTT_USER, MQTT_PASSWORD)
                                         : mqtt.connect(clientId);
      if (connected) {
        bool ok = true;
        if (ackTopic.length())
          ok = mqtt.subscribe(ackTopic.c_str(), 1);
        String own = String("iot/") + DEVICE_ID;
        ok = mqtt.subscribe((own + "/event_ack").c_str(), 1) && ok;
        ok = mqtt.subscribe((own + "/command").c_str(), 1) && ok;
        ok = mqtt.subscribe(reminderTopic.c_str(), 1) && ok;
        if (!ok)
          mqtt.disconnect();
        Serial.printf("MQTT connected=%d\n", mqtt.connected());
      } else {
        Serial.printf("MQTT state=%d server=%s:%u WiFi=%d RSSI=%d\n", mqtt.state(), MQTT_SERVER,
                      MQTT_PORT, int(WiFi.status()), int(WiFi.RSSI()));
        Serial.print("ESP_IP=");
        Serial.print(WiFi.localIP());
        Serial.print(" MASK=");
        Serial.print(WiFi.subnetMask());
        Serial.print(" GATEWAY=");
        Serial.println(WiFi.gatewayIP());
        char tlsError[192]{};
        int tlsCode = transport.lastError(tlsError, sizeof(tlsError));
        if (tlsCode < 0)
          Serial.printf("TLS ERROR: code=%d detail=%s\n", tlsCode, tlsError);
        else
          Serial.printf("TLS STATUS: result=%d (khong phai ma loi TLS).\n", tlsCode);
        if (mqtt.state() == -4)
          Serial.printf("MQTT CONNACK TIMEOUT: responseTimeout=%us totalAttemptMs=%lu; broker chua "
                        "tra loi CONNECT.\n",
                        MQTT_RESPONSE_TIMEOUT_S, (unsigned long)(millis() - connectStarted));
        static uint32_t lastProbe = 0;
        if (mqtt.state() == -2 && (!lastProbe || millis() - lastProbe >= 30000UL)) {
          lastProbe = millis();
          IPAddress brokerIP;
          if (!WiFi.hostByName(MQTT_SERVER, brokerIP)) {
            Serial.println("NET DIAG: DNS FAIL; chua phan giai duoc hostname broker.");
          } else {
            Serial.print("NET DIAG: DNS OK IP=");
            Serial.println(brokerIP);
            WiFiClient probe;
            errno = 0;
            bool tcpOK = probe.connect(brokerIP, MQTT_PORT, 5000);
            int socketError = errno;
            Serial.printf("NET DIAG: TCP8883=%s errno=%d epoch=%lld heap=%lu\n",
                          tcpOK ? "OK" : "FAIL", socketError, (long long)time(nullptr),
                          (unsigned long)ESP.getFreeHeap());
            probe.stop();
            Serial.println(
                tcpOK
                    ? "TCP OK: can kiem tra TLS/CA/gio/loi handshake tren ESP32."
                    : "TCP FAIL: duong mang ESP32 chua mo duoc socket den broker; thu mang khac.");
          }
        }
      }
      lastMqttTry = millis(); // Backoff starts after the attempt, not before a blocking handshake.
    }
    return mqtt.connected();
  }
  mqtt.loop();
  return mqtt.connected();
}

bool makePayload(uint16_t batch, char *output, size_t capacity) {
  uint16_t first = batch * PAIRS_PER_BATCH;
  const Temperature *temperature = &session.temperatures[0];
  for (uint16_t i = 1; i < session.temperatureCount; ++i)
    if (session.temperatures[i].sampleIndex < first + PAIRS_PER_BATCH)
      temperature = &session.temperatures[i];
  JsonDocument doc;
  doc["schema_version"] = 2;
  doc["device_id"] = session.deviceId;
  doc["session_id"] = session.sessionId;
  doc["batch_index"] = batch + 1;
  doc["batch_total"] = SESSION_BATCHES;
  doc["sample_start_index"] = first;
  doc["sample_count"] = PAIRS_PER_BATCH;
  doc["sample_rate_hz"] = session.sampleRate;
  doc["object_temp"] = temperature->objectC;
  doc["ambient_temp"] = temperature->ambientC;
  doc["temperature_at_ms"] = temperature->readMs;
  doc["start_read_us"] = session.batchStartUs[batch];
  doc["end_read_us"] = session.batchEndUs[batch];
  doc["clock"] = "device_uptime";
  doc["clock_synced"] = false;
  doc["gap_detected"] = false;
  JsonArray red = doc["red"].to<JsonArray>(), ir = doc["ir"].to<JsonArray>();
  for (uint16_t i = first; i < first + PAIRS_PER_BATCH; ++i) {
    red.add(session.pairs[i].red);
    ir.add(session.pairs[i].ir);
  }
  if (doc.overflowed() || measureJson(doc) + 1 > capacity)
    return false;
  serializeJson(doc, output, capacity);
  return true;
}

bool uploadSession(uint32_t budgetStart, uint32_t budgetMs) {
  xSemaphoreTake(mqttMutex, portMAX_DELAY);
  rawTopic = String("iot/") + session.deviceId + "/raw";
  ackTopic = String("iot/") + session.deviceId + "/ack";
  // A new file may have another device_id. Reconnect to guarantee the right subscription.
  mqtt.disconnect();
  xSemaphoreGive(mqttMutex);
  for (uint16_t batch = 0; batch < SESSION_BATCHES; ++batch) {
    char payload[MQTT_BYTES];
    if (!makePayload(batch, payload, sizeof(payload))) {
      flashProblem = true;
      return false;
    }
    xSemaphoreTake(mqttMutex, portMAX_DELAY);
    expectedAckBatch = batch + 1;
    ackReceived = packetWasSent = false;
    xSemaphoreGive(mqttMutex);
    uint32_t lastSend = 0, batchWaitStart = millis();
    bool attempted = false;
    while (!ackReceived && millis() - budgetStart < budgetMs &&
           (!packetWasSent || millis() - batchWaitStart < ACK_WAIT_MS)) {
      serialWearable();
      reportMeasurementWait();
      xSemaphoreTake(mqttMutex, portMAX_DELAY);
      if (networkReady(budgetStart, budgetMs) &&
          (!attempted || millis() - lastSend >= ACK_RETRY_MS)) {
        attempted = true;
        lastSend = millis();
        if (mqtt.publish(rawTopic.c_str(), payload)) {
          if (!packetWasSent) {
            batchWaitStart = millis();
            Serial.printf("SENT batch=%u; cho collector luu MongoDB va tra ACK.\n",
                          expectedAckBatch.load());
          }
          packetWasSent = true;
        }
      }
      publishAlert();
      publishSteps();
      xSemaphoreGive(mqttMutex);
      delay(5);
    }
    if (!ackReceived) {
      xSemaphoreTake(mqttMutex, portMAX_DELAY);
      Serial.printf("UPLOAD STOP: WiFi=%d timeReady=%d MQTT=%d sent=%d; %s\n", int(WiFi.status()),
                    time(nullptr) >= 1700000000, mqtt.connected(), packetWasSent.load(),
                    packetWasSent ? "Kiem tra collector/MongoDB/ACK topic."
                                  : "Chua gui: kiem tra Wi-Fi/NTP/MQTT.");
      Serial.printf("UPLOAD PAUSED: batch=%u, elapsed=%lu ms; giu file flash.\n",
                    expectedAckBatch.load(), (unsigned long)(millis() - budgetStart));
      xSemaphoreGive(mqttMutex);
      return false;
    }
    Serial.printf("ACK %s %u/30 (%u cap)\n", session.sessionId, expectedAckBatch.load(),
                  PAIRS_PER_BATCH);
  }
  xSemaphoreTake(mqttMutex, portMAX_DELAY);
  expectedAckBatch = 0;
  packetWasSent = false;
  xSemaphoreGive(mqttMutex);
  return true;
}

bool flushPending(uint32_t budgetMs) {
  String paths[MAX_SAVED_SESSIONS];
  uint8_t count = listPending(paths, MAX_SAVED_SESSIONS);
  if (!count)
    return true;
  uint32_t started = millis();
  Serial.printf("UPLOAD: %u phien dang cho\n", count);
  for (uint8_t i = 0; i < count; ++i) {
    if (!loadSession(paths[i])) {
      flashProblem = true;
      Serial.println("ERROR: file flash loi CRC/schema, giu file de kiem tra.");
      continue;
    }
    if (!uploadSession(started, budgetMs))
      return false;
    // All 30 application ACKs matched this file. A power loss before remove only causes safe
    // retries.
    if (!LittleFS.remove(paths[i])) {
      flashProblem = true;
      return false;
    }
    Serial.println("Da xac nhan du 1500 cap; xoa file da gui.");
  }
  String remaining[MAX_SAVED_SESSIONS];
  return listPending(remaining, MAX_SAVED_SESSIONS) == 0 && !flashProblem;
}

void networkTask(void *) {
  for (;;) {
    if (xSemaphoreTake(mqttMutex, pdMS_TO_TICKS(20)) == pdTRUE) {
      networkReady(millis(), 1000);
      publishAlert();
      publishSteps();
      xSemaphoreGive(mqttMutex);
    }
    xSemaphoreTake(alertMutex, portMAX_DELAY);
    eventSending = alertJournal.count > 0;
    xSemaphoreGive(alertMutex);
    vTaskDelay(pdMS_TO_TICKS(20));
  }
}
