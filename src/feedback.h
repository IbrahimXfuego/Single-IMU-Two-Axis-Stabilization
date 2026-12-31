#ifndef FEEDBACK_H
#define FEEDBACK_H
/* Bounded local controller; both measured world-relative signs positive.
 * No extrapolation outside the measured pulse intervals. */
enum { PAN_MIN=1450, PAN_MAX=1540, PAN_CENTER=1495,
       TILT_MIN=1420, TILT_MAX=1600, TILT_CENTER=1510 };
static inline float angle_error(float angle,float ref){
    float x=angle-ref;
    if(x>180.f)x-=360.f;
    if(x< -180.f)x+=360.f;
    return x;
}
static inline unsigned bounded_command(float err,unsigned old,unsigned center,unsigned lo,unsigned hi,float gain,unsigned slew){
    float x=(float)center-gain*err;
    if(x<(float)lo)x=lo;
    if(x>(float)hi)x=hi;
    unsigned target=(unsigned)(x+.5f);
    if(target>old && target-old>slew)return old+slew;
    if(target<old && old-target>slew)return old-slew;
    return target;
}
#endif
