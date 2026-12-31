#include <assert.h>
#include <stdio.h>
#include <math.h>
#include "src/extended.h"
#include "src/prediction.h"

static void test_map(void){
    for(unsigned u=1070;u<=1820;u++){
        unsigned r=curve_pulse(pan_curve,PAN_N,pan_angle(u));
        assert(r==u);
        if(u>1070)assert(pan_angle(u)>pan_angle(u-1));
    }
    for(unsigned u=1060;u<=1710;u++){
        unsigned r=curve_pulse(tilt_curve,TILT_N,tilt_angle(u));
        assert(r==u);
        if(u>1060)assert(tilt_angle(u)>tilt_angle(u-1));
    }
    assert(extended_bounds(1495,1510));
    assert(extended_bounds(1120,1510));
    assert(extended_bounds(1770,1510));
    assert(extended_bounds(1495,1110));
    assert(extended_bounds(1495,1660));
    assert(!extended_bounds(1120,1110));
    assert(!extended_bounds(1119,1510));
    assert(!extended_bounds(1495,1661));
}
static void test_constraints(void){
    extended_t s={0}; unsigned p=1495,t=1510;
    unsigned seed=1234;
    for(unsigned i=0;i<100000;i++){
        seed=1664525u*seed+1013904223u;
        float ep=((float)(seed%1601)-800.f)/100.f;
        seed=1664525u*seed+1013904223u;
        float et=((float)(seed%2801)-1400.f)/100.f;
        unsigned a,b;
        assert(extended_step(&s,.04f,ep,et,.2f,-.3f,p,t,&a,&b));
        assert(extended_bounds(a,b));
        assert(offset(a,p)<=6 && offset(b,t)<=6);
        p=a;t=b;
    }
    unsigned a,b;
    assert(!extended_step(&s,.1f,0,0,0,0,p,t,&a,&b));
    assert(!extended_step(&s,.04f,NAN,0,0,0,p,t,&a,&b));
}
static void test_saturation(void){
    extended_t s={0};unsigned p=1495,t=1510;
    for(unsigned phase=0;phase<4;phase++){
        float ep=phase&1?7.f:-7.f,et=phase&2?12.f:-12.f;
        for(unsigned k=0;k<2000;k++){
            unsigned a,b;
            assert(extended_step(&s,.04f,ep,et,0,0,p,t,&a,&b));
            assert(extended_bounds(a,b));
            assert(offset(a,p)<=6&&offset(b,t)<=6);
            p=a;t=b;
        }
    }
}
static float base(float target,unsigned k){
    if(k<50)return 0;
    if(k<550)return target*(k-50)/500.f;
    if(k<850)return target;
    if(k<1350)return target*(1350-k)/500.f;
    return 0;
}
/* Synthetic independent-axis plant only, with varied lag and gain.
 * Not a demonstration of actual gimbal dynamics or combined clearance. */
static void sim(float targetp,float targett,float gain,float taup,float taut){
    extended_t s={0};local_model model;model_reset(&model,0);model.wide=true;
    unsigned p=1495,t=1510,ph[3]={1495,1495,1495},th[3]={1510,1510,1510};
    float q=0,r=0,peakp=0,peakt=0,holdp=0,holdt=0;
    for(unsigned k=1;k<1701;k++){
        unsigned i=k%3;
        q+=.04f/(taup+.04f)*(gain*pan_angle(ph[i])-q);
        r+=.04f/(taut+.04f)*(gain*tilt_angle(th[i])-r);
        float ep=base(targetp,k)+q,et=base(targett,k)+r;
        assert(model_update(&model,k*40000u,ep,et));
        unsigned a,b;
        assert(extended_step(&s,.04f,ep,et,model.lp,model.lt,p,t,&a,&b));
        assert(extended_bounds(a,b));
        if(a!=p||b!=t)assert(model_event(&model,k*40000u+2000u,a,b));
        p=a;t=b;
        ph[i]=p;th[i]=t;
        peakp=fmaxf(peakp,fabsf(ep));peakt=fmaxf(peakt,fabsf(et));
        if(k==840){holdp=fabsf(ep);holdt=fabsf(et);}
    }
    printf("Synthetic ramp %.0f/%.0f deg, gain %.2f: peak %.2f/%.2f deg, late hold %.3f/%.3f, end %.3f/%.3f\n",targetp,targett,gain,peakp,peakt,holdp,holdt,q,r);
    assert(peakp<8.f && peakt<14.f);
    assert(holdp<1.5f && holdt<1.5f);
    assert(fabsf(q)<1.5f && fabsf(r)<1.5f);
}
int main(void){
    test_map();test_constraints();test_saturation();
    sim(30,0,.9f,.38f,.22f);
    sim(-25,0,1.05f,.35f,.24f);
    sim(0,35,.9f,.35f,.23f);
    sim(0,-15,.95f,.35f,.23f);
    sim(12,12,.9f,.37f,.24f);
    sim(-10,-8,1.05f,.38f,.24f);
    puts("PASS map, bounds, 100000 randomized updates, 8000 saturated updates, timing/nonfinite rejection, six synthetic ramp cases");
    return 0;
}
