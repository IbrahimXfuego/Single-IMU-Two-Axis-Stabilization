#ifndef EXTENDED_H
#define EXTENDED_H
#include <stdbool.h>
#include <math.h>
#include "feedback.h"
#include "wide_map.h"
/* Conservative joint-command budget; not a mechanical collision proof.
 * Single-axis caps leave 50 ticks margin to the last settled measurements. */
typedef struct {float ip,it;} extended_t;
static inline unsigned offset(unsigned u,unsigned c){return u>c?u-c:c-u;}
static inline unsigned pspan(unsigned p){return p<PAN_CENTER?PAN_CENTER-W_PMIN:W_PMAX-PAN_CENTER;}
static inline unsigned tspan(unsigned t){return t<TILT_CENTER?TILT_CENTER-W_TMIN:W_TMAX-TILT_CENTER;}
static inline bool extended_bounds(unsigned p,unsigned t){
    if(p<W_PMIN||p>W_PMAX||t<W_TMIN||t>W_TMAX)return false;
    unsigned a=offset(p,PAN_CENTER), b=offset(t,TILT_CENTER), x=pspan(p),y=tspan(t);
    return a*y+b*x<=x*y;
}
static inline float ext_clamp(float a,float lo,float hi){return a<lo?lo:(a>hi?hi:a);}
static inline unsigned ext_slew(unsigned u,unsigned prev){
    return u>prev+6u?prev+6u:(prev>u+6u?prev-6u:u);
}
static inline float ext_dead(float e){return fabsf(e)<.12f?0.f:e;}
static inline bool extended_step(extended_t *s,float dt,float ep,float et,float lp,float lt,
                                 unsigned oldp,unsigned oldt,unsigned *p,unsigned *t){
    if(!isfinite(dt)||dt<=0.f||dt>.065f||!isfinite(ep)||!isfinite(et)||
       !isfinite(lp)||!isfinite(lt)||!isfinite(s->ip)||!isfinite(s->it)||
       !extended_bounds(oldp,oldt))return false;
    const float kp=.65f,ki=.9f;
    const float plo=pan_angle(W_PMIN),phi=pan_angle(W_PMAX),
                tlo=tilt_angle(W_TMIN),thi=tilt_angle(W_TMAX);
    float pe=ext_dead(ep),te=ext_dead(et);
    float pp=kp*(pe+lp),tp=.80f*(te+lt);
    float ip=ext_clamp(s->ip-ki*pe*dt,plo,phi);
    float it=ext_clamp(s->it-ki*te*dt,tlo,thi);
    /* Experimental wide pan only. Unwind stored correction if the
       estimated base rate calls for a return. Limit to 6 deg/s.
       Keep the existing slew limiter and joint budget downstream. */
    if(ip*lp>0.f && fabsf(lp)>.4f && fabsf(ip)>2.f){
        float release=4.f*ext_clamp(lp,-1.5f,1.5f)*dt;
        ip-=release;
    }
    if(it*lt>0.f && fabsf(lt)>.4f && fabsf(it)>2.f){
    it-=4.f*ext_clamp(lt,-1.5f,1.5f)*dt;
    }
    float rawp=ip-pp,rawt=it-tp;
    unsigned u=curve_pulse(pan_curve,PAN_N,ext_clamp(rawp,plo,phi));
    unsigned v=curve_pulse(tilt_curve,TILT_N,ext_clamp(rawt,tlo,thi));
    if(u<W_PMIN)u=W_PMIN;
    if(u>W_PMAX)u=W_PMAX;
    if(v<W_TMIN)v=W_TMIN;
    if(v>W_TMAX)v=W_TMAX;
    bool limited=!extended_bounds(u,v);
    if(limited){
        float fraction=(float)offset(u,PAN_CENTER)/pspan(u)+(float)offset(v,TILT_CENTER)/tspan(v);
        unsigned a=(unsigned)(offset(u,PAN_CENTER)/fraction);
        unsigned b=(unsigned)(offset(v,TILT_CENTER)/fraction);
        u=u<PAN_CENTER?PAN_CENTER-a:PAN_CENTER+a;
        v=v<TILT_CENTER?TILT_CENTER-b:TILT_CENTER+b;
        if(!extended_bounds(u,v))return false;
    }
    /* Anti-windup tracking at hard bounds; rounding alone doesn't stop integration. */
    s->ip=limited||rawp<plo||rawp>phi?ext_clamp(pan_angle(u)+pp,plo,phi):ip;
    s->it=limited||rawt<tlo||rawt>thi?ext_clamp(tilt_angle(v)+tp,tlo,thi):it;
    *p=ext_slew(u,oldp);*t=ext_slew(v,oldt);
    if(!extended_bounds(*p,*t)){
        /* Let inward moves free budget before taking outward moves. */
        if(offset(*p,PAN_CENTER)>offset(oldp,PAN_CENTER))*p=oldp;
        if(offset(*t,TILT_CENTER)>offset(oldt,TILT_CENTER))*t=oldt;
    }
    return extended_bounds(*p,*t);
}
#endif
