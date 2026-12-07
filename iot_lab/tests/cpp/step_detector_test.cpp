#include "src/domain/StepDetector.h"
#include <assert.h>
#include <stdio.h>

int walk(StepDetector& d,uint32_t& now,int duration,float amplitude=.25f,float hz=2,float x=0,float y=0,float z=1) {
  int count=0;
  for (int t=0;t<duration;t+=10,now+=10) {
    float a=1+amplitude*sinf(6.2831853f*hz*t/1000);
    count+=d.update(now,x*a,y*a,z*a);
  }
  return count;
}
int main() {
  StepDetector d; uint32_t now=0;
  assert(walk(d,now,10000,0)==0);
  int count=walk(d,now,10000);
  assert(count>=18 && count<=21);
  // Orientation invariance, low-amplitude noise, and slow walking.
  d.reset(); now=0; walk(d,now,1200,0);
  assert(walk(d,now,10000,.25f,2,.6f,.8f,0)>=18);
  d.reset(); now=0; assert(walk(d,now,20000,.025f)==0);
  d.reset(); now=0; walk(d,now,1200,0);
  count=walk(d,now,15000,.25f,1); assert(count>=13 && count<=16);
  // One isolated motion is not a walking bout.
  d.reset(); now=0; walk(d,now,1200,0);
  assert(walk(d,now,500)==0); assert(walk(d,now,2000,0)==0);
  // Invalid samples / impacts / scheduling gaps discard unconfirmed steps.
  assert(d.update(now,NAN,0,1)==0); now+=10;
  assert(d.update(now,0,0,4)==0); now+=200;
  assert(d.update(now,0,0,1)==0);
  // millis wrap-around preserves intervals.
  d.reset(); now=UINT32_MAX-3000; walk(d,now,1200,0);
  count=walk(d,now,10000); assert(count>=18 && count<=21);
  puts("step detector tests passed");
}
