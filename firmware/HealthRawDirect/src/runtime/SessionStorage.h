#pragma once
// Raw session validation, LittleFS recovery, queue and atomic commit.

bool identifierValid(const char *value, size_t capacity) {
  size_t length = strnlen(value, capacity);
  if (length == 0 || length >= capacity)
    return false;
  for (size_t i = 0; i < length; ++i) {
    char c = value[i];
    if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '-' ||
          c == '_'))
      return false;
  }
  return true;
}

bool sessionValid() {
  if (session.magic != SESSION_MAGIC || session.version != SESSION_VERSION ||
      session.sampleRate != SAMPLE_HZ || session.batchSize != PAIRS_PER_BATCH ||
      session.pairCount != SESSION_PAIRS || session.temperatureCount < MIN_TEMPERATURES ||
      session.temperatureCount > MAX_TEMPERATURES ||
      !identifierValid(session.deviceId, sizeof(session.deviceId)) ||
      !identifierValid(session.sessionId, sizeof(session.sessionId)) ||
      session.crc != sessionCrc(session))
    return false;
  for (uint16_t i = 0; i < SESSION_PAIRS; ++i)
    if (session.pairs[i].ir > 262143 || session.pairs[i].red > 262143)
      return false;
  for (uint16_t i = 0; i < session.temperatureCount; ++i) {
    const Temperature &t = session.temperatures[i];
    if (t.sampleIndex >= SESSION_PAIRS || !isfinite(t.objectC) || !isfinite(t.ambientC) ||
        t.objectC < -70 || t.objectC > 380 || t.ambientC < -40 || t.ambientC > 125 ||
        (i == 0 && t.sampleIndex != 0) ||
        (i && t.sampleIndex <= session.temperatures[i - 1].sampleIndex))
      return false;
  }
  return true;
}

bool loadSession(const String &path) {
  File file = LittleFS.open(path, FILE_READ);
  if (!file || file.size() != sizeof(session)) {
    if (file)
      file.close();
    return false;
  }
  size_t count = file.read(reinterpret_cast<uint8_t *>(&session), sizeof(session));
  file.close();
  return count == sizeof(session) && sessionValid();
}

String rootPath(const char *name) {
  String path(name);
  return path.startsWith("/") ? path : String("/") + path;
}

void mountStorage() {
  filesystemReady = LittleFS.begin(false); // NEVER auto-format pending data on mount failure.
  if (filesystemReady)
    return;
  Serial.println("LittleFS chua mount duoc.");
  Serial.println("LAN DAU: gui FORMAT trong Serial Monitor de khoi tao phan vung file.");
  Serial.println("Neu da co du lieu cho gui: KHONG FORMAT; kiem tra partition/flash truoc.");
  String command;
  while (!filesystemReady) {
    while (Serial.available()) {
      char c = Serial.read();
      if (c == '\r' || c == '\n') {
        command.trim();
        if (command == "FORMAT") {
          if (LittleFS.format())
            filesystemReady = LittleFS.begin(false);
          Serial.println(filesystemReady ? "LittleFS OK" : "FORMAT/MOUNT failed");
        }
        command = "";
      } else if (command.length() < 16)
        command += c;
    }
    delay(10);
  }
}

void recoverTemporaryFiles() {
  // Read directory names first; do not mutate an active directory iterator.
  String paths[16];
  uint8_t count = 0;
  File root = LittleFS.open("/");
  for (File file = root.openNextFile(); file; file = root.openNextFile()) {
    String path = rootPath(file.name());
    if (path.startsWith("/raw_") && path.endsWith(".tmp")) {
      if (count < 16)
        paths[count++] = path;
      else
        flashProblem = true;
    }
    file.close();
  }
  root.close();
  for (uint8_t i = 0; i < count; ++i) {
    String ready = paths[i].substring(0, paths[i].length() - 4) + ".ready";
    if (loadSession(paths[i]) && !LittleFS.exists(ready) && LittleFS.rename(paths[i], ready))
      Serial.println("Recovered complete session after interrupted commit");
    else {
      flashProblem = true;
      Serial.println("ERROR: giu nguyen file .tmp khong hop le; khong tu xoa/bao thanh cong.");
    }
  }
}

uint8_t listPending(String *paths, uint8_t capacity) {
  uint8_t count = 0;
  File root = LittleFS.open("/");
  for (File file = root.openNextFile(); file; file = root.openNextFile()) {
    String path = rootPath(file.name());
    if (path.startsWith("/raw_") && path.endsWith(".ready")) {
      if (count < capacity)
        paths[count++] = path;
      else
        flashProblem = true;
    }
    file.close();
  }
  root.close();
  return count;
}

bool commitSession() {
  session.crc = sessionCrc(session);
  if (!sessionValid())
    return false;
  String path = String("/raw_") + session.sessionId;
  String tempPath = path + ".tmp", readyPath = path + ".ready";
  if (LittleFS.exists(tempPath) || LittleFS.exists(readyPath))
    return false;
  File file = LittleFS.open(tempPath, FILE_WRITE);
  if (!file)
    return false;
  size_t written = file.write(reinterpret_cast<const uint8_t *>(&session), sizeof(session));
  file.flush();
  file.close();
  if (written != sizeof(session) || !loadSession(tempPath))
    return false;
  return LittleFS.rename(tempPath, readyPath);
}
