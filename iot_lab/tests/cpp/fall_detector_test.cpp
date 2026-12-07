#include <cassert>
#include "src/domain/FallDetector.h"
#include "src/domain/MpuProfile.h"
#include "src/domain/AlertJournal.h"
#include <vector>
#include <cstdio>
#include <cstring>
#include "src/config/WearableConfig.h"

static AlertRecord testRecord(unsigned i=0) {
  AlertRecord r{};
  snprintf(r.eventId,sizeof(r.eventId),"fall-%u",i);
  strcpy(r.kind,"fall"); strcpy(r.state,"active");
  r.revision=1; r.uptimeMs=1234; r.occurredAt=1790000000;
  return r;
}
static void legacyRecord(uint8_t* out,const AlertRecord& r) {
  uint8_t encoded[ALERT_RECORD_BYTES]; alertEncodeRecord(encoded,r);
  memcpy(out,encoded,108); memcpy(out+112,encoded+108,8);
}
static void testJournalCodec() {
  AlertJournal j{}; j.magic=ALERT_MAGIC; j.phase=2; j.current=testRecord();
  j.pending[0]=j.current; j.count=1; j.currentQueued=true;
  uint8_t wire[ALERT_READ_MAX]; size_t n=encodeAlertJournal(j,wire,sizeof(wire));
  assert(n==ALERT_HEADER_BYTES+2*ALERT_RECORD_BYTES+4);
  AlertJournal recovered{};
  assert(decodeAlertJournal(wire,n,recovered));
  assert(recovered.phase==2 && recovered.count==1 && recovered.currentQueued);
  assert(!strcmp(recovered.current.eventId,"fall-0"));
  wire[20]^=1; assert(!decodeAlertJournal(wire,n,recovered)); wire[20]^=1;
  assert(!decodeAlertJournal(wire,n-1,recovered));
  for(unsigned capacity:{16u,32u}) {
    size_t crcOffset=8+120*(capacity+1);
    std::vector<uint8_t> old(crcOffset+8,0xa5); // Nonzero ABI padding is covered by old CRC, never a bool.
    alertPut32(old.data(),ALERT_MAGIC); old[4]=capacity; old[5]=2;
    legacyRecord(old.data()+8,j.current);
    for(unsigned i=0;i<capacity;i++) legacyRecord(old.data()+8+120*(i+1),testRecord(i));
    alertPut32(old.data()+crcOffset,alertBytesCrc(old.data(),crcOffset));
    assert(decodeLegacyAlertJournal(old.data(),old.size(),recovered));
    assert(recovered.phase==2 && recovered.count==capacity && recovered.currentQueued);
    n=encodeAlertJournal(recovered,wire,sizeof(wire));
    assert(n && decodeAlertJournal(wire,n,j));
    assert(j.count==capacity); // No truncation of the old 32-entry outbox.
    for(unsigned i=0;i<capacity;i++) assert(!strcmp(j.pending[i].eventId,testRecord(i).eventId));
    old[24]^=1; assert(!decodeLegacyAlertJournal(old.data(),old.size(),recovered));
  }
  j={}; j.magic=ALERT_MAGIC;
  n=encodeAlertJournal(j,wire,sizeof(wire)); assert(n && decodeAlertJournal(wire,n,recovered));
  assert(!recovered.count && !recovered.phase);
  j.phase=1; j.current=testRecord(); strcpy(j.current.state,"pending");
  n=encodeAlertJournal(j,wire,sizeof(wire)); assert(n && decodeAlertJournal(wire,n,recovered));
  assert(recovered.phase==1);
  j.pending[0]=j.current; j.count=1;
  assert(!encodeAlertJournal(j,wire,sizeof(wire))); // Never publish a pending grace record as a confirmed event.
}

struct Trace {
  FallDetector d;
  uint32_t now=0;
  Trace(uint32_t start=0):now(start) { d.config=trialFallConfig(); }
  bool sample(float ax=0,float ay=0,float az=1,float gx=0,float gy=0,float gz=0,unsigned dt=10) {
    now+=dt; return d.update(now,ax,ay,az,gx,gy,gz);
  }
  void rest(unsigned ms=1100,float x=0,float y=0,float z=1) {
    for(unsigned t=0;t<ms;t+=10) assert(!sample(x,y,z));
  }
  void walk(unsigned ms=3000) {
    for(unsigned t=0;t<ms;t+=10) assert(!sample(0,0,1+.25f*sinf(t*.01256637f),0,35,0));
  }
  void motion(float a=.4f,float gyro=0,unsigned ms=100) {
    for(unsigned t=0;t<ms;t+=10) assert(!sample(0,0,a,0,gyro,0));
    assert(d.stage==FallDetector::MOVEMENT);
  }
  void impact() { assert(!sample(0,0,3)); }
  void finish(float x=0,float y=0,float z=1) {
    assert(d.stage==FallDetector::POST_IMPACT);
    rest(800,x,y,z); assert(sample(x,y,z));
    assert(d.stage==FallDetector::IDLE); assert(!sample(x,y,z));
  }
};
static void testFallSequences() {
  assert(trialFallConfig().valid());
  // No initial rest, including startup in motion and genuine zero-g.
  { Trace t; t.motion(); t.impact(); t.finish(); }
  { Trace t; t.walk(); t.motion(); t.impact(); t.finish(); }
  { Trace t; t.walk(); t.motion(1,180); t.impact(); t.finish(); }
  { Trace t; t.motion(0); t.impact(); t.finish(); }
  // Sensor orientation need not be earth-up or match the final resting pose.
  { Trace t; for(int i=0;i<10;i++) assert(!t.sample(.4f,0,0));
    assert(!t.sample(3,0,0)); t.finish(1,0,0); }
  // Ordinary walking, sitting down, rotation alone and isolated knocks don't alert.
  { Trace t; t.walk(20000); t.rest(); }
  { Trace t; for(int i=0;i<50;i++) assert(!t.sample(0,0,.8f,0,60,0));
    assert(!t.sample(0,0,1.8f)); t.rest(); }
  { Trace t; t.impact(); t.rest(); }
  { Trace t; assert(!t.sample(0,0,3,0,200,0)); t.rest(); }
  { Trace t; t.motion(1,180); t.rest(2500); t.impact(); t.rest(); }
  // Brief/interrupted evidence must not accumulate across quiet intervals.
  { Trace t; for(int i=0;i<8;i++) assert(!t.sample(0,0,.4f)); t.impact(); t.rest(); }
  { Trace t; for(int i=0;i<4;i++) assert(!t.sample(0,0,.4f));
    assert(!t.sample()); for(int i=0;i<5;i++) assert(!t.sample(0,0,.4f)); t.impact(); t.rest(); }
  { Trace t; for(int i=0;i<8;i++) assert(!t.sample(0,0,1,0,180,0)); t.impact(); t.rest(); }
  // Expired candidates, stale input, reset and nonfinite values cannot qualify an impact.
  { Trace t; t.motion(); t.rest(1250); t.impact(); t.rest(); }
  { Trace t; t.motion(); assert(!t.sample(0,0,3,0,0,0,110)); t.rest(); }
  { Trace t; t.motion(); t.d.reset(); t.impact(); t.rest(); }
  for(unsigned field=0;field<6;field++) {
    Trace t; t.motion(); float v[6]={0,0,1,0,0,0}; v[field]=NAN;
    assert(!t.sample(v[0],v[1],v[2],v[3],v[4],v[5])); t.impact(); t.rest();
  }
  { Trace t; assert(!t.sample(0,0,INFINITY)); t.impact(); t.rest(); }
  // Quiet must be continuous, end within the window, and have a stable vector.
  { Trace t; t.motion(); t.impact();
    for(int i=0;i<310;i++) assert(!t.sample(0,0,1,0,40,0)); t.rest(); }
  { Trace t; t.motion(); t.impact(); t.rest(500);
    assert(!t.sample(0,0,1,0,40,0)); t.finish(); }
  { Trace t; t.motion(); t.impact();
    for(int i=0;i<250;i++) assert(!t.sample(0,0,1,0,40,0)); t.rest(); }
  { Trace t; t.motion(); t.impact();
    for(int i=0;i<310;i++) assert(!t.sample(i%2?1:0,0,i%2?0:1)); t.rest(); }
  { Trace t; t.motion(); t.impact(); t.rest(500);
    assert(!t.sample(0,0,1,0,0,0,110)); t.rest(); }
  // Duplicate timestamps cannot advance either evidence or quiet timers.
  { Trace t; assert(!t.sample(0,0,.4f));
    for(int i=0;i<100;i++) assert(!t.sample(0,0,.4f,0,0,0,0)); t.impact(); t.rest(); }
  { Trace t; t.motion(); t.impact(); assert(!t.sample());
    for(int i=0;i<100;i++) assert(!t.sample(0,0,1,0,0,0,0));
    t.rest(790); assert(t.sample()); }
  // Exact window and elapsed-time wrap behavior.
  { Trace t; t.motion(); t.rest(1180); t.impact(); t.finish(); }
  { Trace t(UINT32_MAX-50); t.motion(); t.impact(); t.finish(); }
  { Trace t(UINT32_MAX-500); t.motion(); t.impact(); t.finish(); }
  { Trace t; t.d.config=FallConfig{}; t.rest(); t.impact(); t.rest(); }
  { auto c=trialFallConfig(); c.motionWindowMs=3000; assert(!c.valid());
    c=trialFallConfig(); c.lowMs=0; assert(!c.valid());
    c=trialFallConfig(); c.lowG=1; assert(!c.valid()); }
  // Generation labels survive NVS round trip for all three firmware versions.
  for(const char* id:{"fall-0","sd2-123","wm3-123"}) {
    AlertJournal j{}; j.magic=ALERT_MAGIC; j.phase=2; j.current=testRecord();
    strcpy(j.current.eventId,id); j.pending[0]=j.current; j.count=1;
    uint8_t out[ALERT_READ_MAX]; auto n=encodeAlertJournal(j,out,sizeof(out));
    AlertJournal recovered{}; assert(n && decodeAlertJournal(out,n,recovered));
    const char* label=!strncmp(id,"wm3-",4)?"pendant_motion_impact_trial_v3":
      !strncmp(id,"sd2-",4)?"pendant_still_drop_trial_v2":"pendant_sequence_trial_v1";
    assert(!strcmp(alertDetectorVersion(recovered.current),label));
    assert(!strcmp(alertDetectorVersion(recovered.pending[0]),label));
  }
}

int main() {
  testJournalCodec();
  assert(!strcmp(mpuModelName(0x68),"MPU6050"));
  assert(!strcmp(mpuModelName(116),"MPU6515"));
  assert(!strcmp(mpuModelName(0x70),"MPU6500"));
  assert(mpuHasAccelFilter(116) && !mpuHasAccelFilter(0x68));
  assert(!mpuModelName(0x00) && !mpuModelName(0xff));
  testFallSequences();
}
