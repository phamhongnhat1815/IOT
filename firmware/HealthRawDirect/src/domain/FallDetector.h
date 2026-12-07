#pragma once
#include <math.h>
#include <stdint.h>

// Trial continuous detector: sustained low-g OR fast rotation, then impact,
// then quiet. No initial rest, altitude, velocity or displacement integration.
// Inputs: specific force in g, angular rates in deg/s, monotonic millis().
struct FallConfig {
  float lowG = NAN, impactG = NAN, rotationDps = NAN;
  float stillAccelG = NAN, stillGyroDps = NAN;
  uint32_t lowMs = 0, rotationMs = 0, motionWindowMs = 0, settleWindowMs = 0, stillMs = 0;
  bool valid() const {
    return positive(lowG) && lowG < 1 && positive(impactG) && impactG > 1 &&
           positive(rotationDps) && positive(stillAccelG) && stillAccelG < 1 &&
           positive(stillGyroDps) && lowMs > 0 && rotationMs > 0 && lowMs <= motionWindowMs &&
           rotationMs <= motionWindowMs && motionWindowMs > 0 && motionWindowMs <= 2000 &&
           stillMs > 0 && settleWindowMs >= stillMs && settleWindowMs <= 10000;
  }

private:
  static bool positive(float v) {
    return isfinite(v) && v > 0;
  }
};

class FallDetector {
public:
  FallConfig config;
  enum Stage { IDLE, MOVEMENT, POST_IMPACT } stage = IDLE;
  void reset() {
    stage = IDLE;
    haveSample = false;
    lowTracking = rotationTracking = stillTracking = false;
  }
  bool update(uint32_t now, float ax, float ay, float az, float gx, float gy, float gz) {
    if (!config.valid() || !isfinite(ax) || !isfinite(ay) || !isfinite(az) || !isfinite(gx) ||
        !isfinite(gy) || !isfinite(gz)) {
      reset();
      return false;
    }
    float a = norm(ax, ay, az), w = norm(gx, gy, gz);
    if (!isfinite(a) || !isfinite(w)) {
      reset();
      return false;
    }
    if (haveSample) {
      uint32_t elapsed = now - lastSample;
      if (!elapsed)
        return false;
      if (elapsed > 100)
        reset(); // Never bridge missing samples, including during quiet.
    }
    haveSample = true;
    lastSample = now;
    if (stage == POST_IMPACT) {
      if (now - started > config.settleWindowMs) {
        reset();
        return false;
      }
      bool quiet = fabsf(a - 1) < config.stillAccelG && w < config.stillGyroDps;
      if (!quiet)
        stillTracking = false;
      else if (!stillTracking ||
               norm(ax - stillX, ay - stillY, az - stillZ) >= config.stillAccelG) {
        // Keep the vector stable too: equal magnitude alone is not stillness.
        stillTracking = true;
        stillSince = now;
        stillX = ax;
        stillY = ay;
        stillZ = az;
      } else if (now - stillSince >= config.stillMs) {
        reset();
        return true;
      }
      return false;
    }
    if (stage == MOVEMENT && now - started > config.motionWindowMs) {
      reset();
      return false;
    }
    // The impact sample cannot also create its own pre-impact evidence.
    if (a > config.impactG) {
      if (stage == MOVEMENT) {
        stage = POST_IMPACT;
        started = now;
        stillTracking = false;
      } else {
        lowTracking = rotationTracking = false;
      }
      return false;
    }
    if (stage == MOVEMENT)
      return false;
    if (a < config.lowG) {
      if (!lowTracking) {
        lowTracking = true;
        lowSince = now;
      }
    } else
      lowTracking = false;
    if (w >= config.rotationDps) {
      if (!rotationTracking) {
        rotationTracking = true;
        rotationSince = now;
      }
    } else
      rotationTracking = false;
    if ((lowTracking && now - lowSince >= config.lowMs) ||
        (rotationTracking && now - rotationSince >= config.rotationMs)) {
      stage = MOVEMENT;
      started = now;
      lowTracking = rotationTracking = false;
    }
    return false;
  }

private:
  bool haveSample = false, lowTracking = false, rotationTracking = false, stillTracking = false;
  uint32_t lastSample = 0, started = 0, lowSince = 0, rotationSince = 0, stillSince = 0;
  float stillX = 0, stillY = 0, stillZ = 1;
  static float norm(float x, float y, float z) {
    return sqrtf(x * x + y * y + z * z);
  }
};
