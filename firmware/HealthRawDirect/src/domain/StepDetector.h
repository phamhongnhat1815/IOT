#pragma once
#include <math.h>
#include <stdint.h>

// Trial walking detector. Inputs in g; returns confirmed steps (0, 1 or 3).
// Three rhythmic cycles confirm a bout, including its first two candidates.
struct StepConfig {
  float thresholdG = .10f, releaseG = .02f, maxG = 2.5f;
  uint32_t minIntervalMs = 300, maxIntervalMs = 1500, warmupMs = 1000;
  bool valid() const {
    return isfinite(thresholdG) && isfinite(releaseG) && isfinite(maxG) && thresholdG > 0 &&
           releaseG >= 0 && releaseG < thresholdG && maxG > 1 && minIntervalMs >= 200 &&
           maxIntervalMs > minIntervalMs && maxIntervalMs <= 2500 && warmupMs >= 100;
  }
};
class StepDetector {
public:
  StepConfig config;
  void reset() {
    initialized = false;
    armed = false;
    candidates = 0;
    havePeak = false;
  }
  uint8_t update(uint32_t now, float ax, float ay, float az) {
    float magnitude = sqrtf(ax * ax + ay * ay + az * az);
    if (!config.valid() || !isfinite(magnitude) || magnitude < .2f || magnitude >= config.maxG) {
      reset();
      return 0;
    }
    uint32_t elapsed = now - lastSample;
    if (!initialized || elapsed > 100) {
      reset();
      initialized = true;
      lastSample = started = now;
      baseline = filtered = magnitude;
      return 0;
    }
    if (!elapsed)
      return 0;
    lastSample = now;
    float dt = elapsed * .001f;
    baseline += dt / (.8f + dt) * (magnitude - baseline);
    filtered += dt / (.04f + dt) * (magnitude - filtered);
    float signal = filtered - baseline;
    if (now - started < config.warmupMs)
      return 0;
    if (havePeak && now - lastPeak > config.maxIntervalMs) {
      candidates = 0;
      havePeak = false;
    }
    if (signal <= config.releaseG)
      armed = true;
    if (!armed || signal < config.thresholdG)
      return 0;
    armed = false;
    if (havePeak && now - lastPeak < config.minIntervalMs)
      return 0;
    uint32_t interval = now - lastPeak;
    // Reject large cadence changes, starting a new unconfirmed bout.
    if (havePeak && candidates >= 2 &&
        (interval * 100 < previousInterval * 60 || interval * 100 > previousInterval * 160))
      candidates = 0;
    previousInterval = interval;
    lastPeak = now;
    havePeak = true;
    if (candidates < 3) {
      ++candidates;
      return candidates == 3 ? 3 : 0;
    }
    return 1;
  }

private:
  bool initialized = false, armed = false, havePeak = false;
  uint8_t candidates = 0;
  uint32_t lastSample = 0, started = 0, lastPeak = 0, previousInterval = 0;
  float baseline = 1, filtered = 1;
};
