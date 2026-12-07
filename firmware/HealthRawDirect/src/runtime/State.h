#pragma once
// Shared hardware instances and task state. Included once by the main sketch.

MAX30105 maxSensor;
Adafruit_MLX90614 mlx;
// PubSubClient waits synchronously for CONNACK/packet bytes. Yield while empty so
// a slow broker cannot spin a CPU core and starve its idle task/watchdog.
class CooperativeSecureClient : public WiFiClientSecure {
public:
  int available() override {
    int bytes = WiFiClientSecure::available();
    if (bytes <= 0)
      delay(1);
    return bytes;
  }
};
CooperativeSecureClient transport;
PubSubClient mqtt(transport);
RawSession session{};
bool maxReady = false, filesystemReady = false, capturing = false;
bool flashProblem = false;
float objectTemp = NAN, ambientTemp = NAN;
uint32_t lastTemperatureMs = 0, lastDrainUs = 0, lastSampleMs = 0;
uint32_t contactSince = 0, lastLog = 0, attempts = 0, latestIR = 0;
uint32_t lostEvents = 0;
String rawTopic, ackTopic;
String reminderTopic, reminderAckTopic;
Preferences reminderPrefs;
Reminder::Cache reminderCache;
bool reminderStorageReady = false;
// One 32-bit atomic snapshot; no 64-bit atomic dependency on ESP32.
std::atomic<uint32_t> reminderSound{0};
std::atomic<uint16_t> expectedAckBatch{0};
std::atomic<bool> ackReceived{false}, packetWasSent{false};
std::atomic<SoundMode> sound{SoundMode::QUIET};
void buzzerWrite(bool on) {
  digitalWrite(BUZZER_PIN, on ? BUZZER_ON_LEVEL : !BUZZER_ON_LEVEL);
}
std::atomic<bool> eventSending{false};
SemaphoreHandle_t mqttMutex = nullptr;
TaskHandle_t networkHandle = nullptr;
