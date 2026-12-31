#ifndef LOCAL_PREDICTION_H
#define LOCAL_PREDICTION_H
#include <stdint.h>
#include <stdbool.h>
#include "wide_map.h"
typedef struct {uint32_t at; unsigned p,t;} motion_event;
typedef struct {
    motion_event event[8]; unsigned head,count,dp,dt;
    uint32_t last; bool wide; float qp,qt,bp,bt,rp,rt,lp,lt;
} local_model;
static inline float clampf_local(float x,float lo,float hi){return x<lo?lo:(x>hi?hi:x);}
static inline void model_reset(local_model *m,uint32_t at){
    *m=(local_model){0};m->last=at;m->dp=PAN_CENTER;m->dt=TILT_CENTER;
}
static inline bool model_event(local_model *m,uint32_t at,unsigned p,unsigned t){
    if(m->count==8)return false;
    unsigned i=(m->head+m->count)%8;m->event[i]=(motion_event){at,p,t};m->count++;
    return true;
}
static inline bool model_update(local_model *m,uint32_t sample,float ep,float et){
    uint32_t elapsed=sample-m->last;
    if(elapsed==0)return true;
    if(elapsed>50000u)return false;
    m->last=sample;
    while(m->count){
        motion_event a=m->event[m->head];
        if((int32_t)(sample-(a.at+60000u))<0)break;
        m->dp=a.p;m->dt=a.t;m->head=(m->head+1)%8;m->count--;
    }
    float dt=elapsed*0.000001f;
    // Effective local first-order approximation; discrete delayed input.
    m->qp+=dt/(.29f+dt)*((m->wide?pan_angle(m->dp):.10f*((float)m->dp-PAN_CENTER))-m->qp);
    m->qt+=dt/(.16f+dt)*((m->wide?tilt_angle(m->dt):.13f*((float)m->dt-TILT_CENTER))-m->qt);
    float bp=ep-m->qp,bt=et-m->qt;
    float rp=clampf_local((bp-m->bp)/dt,-30.f,30.f);
    float rt=clampf_local((bt-m->bt)/dt,-30.f,30.f);
    m->rp+=dt/(.20f+dt)*(rp-m->rp);
    m->rt+=dt/(.20f+dt)*(rt-m->rt);
    m->bp=bp;m->bt=bt;
    m->lp=clampf_local(.12f*m->rp,-1.5f,1.5f);
    m->lt=clampf_local(.10f*m->rt,-1.5f,1.5f);
    return true;
}
#endif
