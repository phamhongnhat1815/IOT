#pragma once
// Device identity, sensor pins, timing and upload limits. Secrets stay in root config headers.

const char *MQTT_SERVER = CLOUD_HOST;
const char *MQTT_USER = CLOUD_USER;
const char *MQTT_PASSWORD = CLOUD_PASSWORD;
const char *DEVICE_ID = "esp32-01"; // letters, digits, '-' or '_'; max 31 characters
constexpr uint16_t MQTT_PORT = CLOUD_PORT;
constexpr uint32_t FINGER_THRESHOLD = 50000;
constexpr uint8_t BUZZER_ON_LEVEL = LOW;
constexpr uint8_t BUZZER_PIN = 25;
constexpr uint8_t SDA_PIN = 21, SCL_PIN = 22, MAX_ADDRESS = 0x57;
constexpr uint8_t MAX_SAVED_SESSIONS = 8;
constexpr uint32_t CONTACT_STABLE_MS = 1000;
constexpr uint32_t ACK_RETRY_MS = 2000;
constexpr uint16_t MQTT_RESPONSE_TIMEOUT_S = 15;
constexpr uint32_t MQTT_RECONNECT_MS = 10000;
// A full cloud backlog needs more than 20s; do not starve at batch 25 on every boot.
constexpr uint32_t REPLAY_BUDGET_MS = 300000;
constexpr uint32_t UPLOAD_BUDGET_MS = 300000;
constexpr uint32_t ACK_WAIT_MS = 120000; // Stop early when one batch makes no progress.
constexpr uint32_t MAX_DRAIN_GAP_US = 100000;
constexpr size_t MQTT_BYTES = 2304;
