#include "eskf.h"
#include <libopencm3/stm32/rcc.h>
#include <libopencm3/stm32/gpio.h>
#include <libopencm3/stm32/usart.h>
#include <libopencm3/cm3/dwt.h>
#include <libopencm3/cm3/scs.h>
#include <stdio.h>
#include <math.h>
#include <libopencm3/stm32/timer.h>
#include <libopencm3/stm32/iwdg.h>
#include "feedback.h"
#include "prediction.h"
#include "extended.h"
#define SCL GPIO6
#define SDA GPIO7
#define BUS GPIOB
#define ADDRESS 0x68
static observer_t observer;
static void send(const char *p){while(*p)usart_send_blocking(USART1,*p++);}
// Extend nominal 8 MHz cycle counter into 32-bit microseconds.
static uint32_t micros(void){
    static uint32_t previous,elapsed,remainder;
    uint32_t now=DWT_CYCCNT,delta=now-previous;previous=now;
    elapsed+=delta/8;remainder+=delta%8;elapsed+=remainder/8;remainder%=8;
    return elapsed;
}
static void delay_us(uint32_t us){uint32_t s=micros();while(micros()-s<us){}}
static bool clock_high(void) {
    gpio_set(BUS, SCL);
    uint32_t start = micros();
    while (!gpio_get(BUS, SCL)) {
        if (micros() - start > 1000) return false;
    }
    delay_us(5);
    return true;
}
static bool start(void) {
    gpio_set(BUS, SDA);
    if (!clock_high() || !gpio_get(BUS, SDA)) return false;
    gpio_clear(BUS, SDA);
    delay_us(5);
    gpio_clear(BUS, SCL);
    return true;
}
static void stop(void) {
    gpio_clear(BUS, SCL | SDA);
    delay_us(5);
    clock_high();
    gpio_set(BUS, SDA);
    delay_us(5);
}
static bool write_byte(uint8_t value) {
    for (unsigned bit = 0; bit < 8; bit++) {
        if (value & 0x80) gpio_set(BUS, SDA); else gpio_clear(BUS, SDA);
        value <<= 1;
        delay_us(5);
        if (!clock_high()) return false;
        gpio_clear(BUS, SCL);
    }
    gpio_set(BUS, SDA);
    delay_us(5);
    if (!clock_high()) return false;
    bool ack = !gpio_get(BUS, SDA);
    gpio_clear(BUS, SCL);
    return ack;
}
static bool read_byte(uint8_t *value, bool ack) {
    *value = 0;
    gpio_set(BUS, SDA);
    for (unsigned bit = 0; bit < 8; bit++) {
        delay_us(5);
        if (!clock_high()) return false;
        *value = (*value << 1) | (gpio_get(BUS, SDA) != 0);
        gpio_clear(BUS, SCL);
    }
    if (ack) gpio_clear(BUS, SDA); else gpio_set(BUS, SDA);
    delay_us(5);
    if (!clock_high()) return false;
    gpio_clear(BUS, SCL);
    gpio_set(BUS, SDA);
    return true;
}
static bool read_registers(uint8_t reg, uint8_t *bytes, unsigned count) {
    bool ok = start() && write_byte(ADDRESS << 1) && write_byte(reg)
        && start() && write_byte((ADDRESS << 1) | 1);
    for (unsigned i = 0; ok && i < count; i++)
        ok = read_byte(&bytes[i], i + 1 < count);
    stop();
    return ok;
}
static bool write_register(uint8_t reg, uint8_t value) {
    bool ok = start() && write_byte(ADDRESS << 1) && write_byte(reg) && write_byte(value);
    stop();
    return ok;
}
static bool initialize(void) {
    uint8_t identity;
    if (!read_registers(0x75, &identity, 1)) return false;
    char line[64];
    snprintf(line, sizeof line, "# address=0x68 WHO_AM_I=0x%02X\n", identity);
    send(line);
    if (identity != 0x70 || !write_register(0x6B, 0x80)) return false;
    delay_us(100000);
    const uint8_t settings[][2] = {
        {0x6B, 0x01}, {0x6C, 0x00}, {0x1A, 0x03}, {0x19, 9},
        {0x1B, 0}, {0x1C, 0}, {0x1D, 3}, {0x37, 0}, {0x38, 1},
    };
    for (unsigned i = 0; i < sizeof settings / sizeof settings[0]; i++) {
        uint8_t observed;
        if (!write_register(settings[i][0], settings[i][1]) ||
            !read_registers(settings[i][0], &observed, 1) || observed != settings[i][1]) return false;
    }
    return true;
}
static int word(const uint8_t *bytes) {
    return (int16_t)((uint16_t)bytes[0] << 8 | bytes[1]);
}



enum { OFF=0,CENTER=1,FIXED=2,DONE=3,FAULT=4,FEEDBACK=5,PREDICT=6,EXTENDED=7 };
static unsigned mode,pw,tw,stable,quiet,fault_code;
static uint32_t applied_us,heartbeat,centered_us,last_decision;
static float ref_pan,ref_tilt,err_pan,err_tilt;
static local_model model;
static extended_t ext;
static char requested_run;
static int32_t mdeg(float x){return (int32_t)(x*1000.f+(x<0?-.5f:.5f));}

static void pwm_init(void){
    rcc_periph_clock_enable(RCC_TIM3);
    timer_set_prescaler(TIM3,7);
    timer_set_period(TIM3,3029);
    timer_set_oc_mode(TIM3,TIM_OC1,TIM_OCM_PWM1);
    timer_set_oc_mode(TIM3,TIM_OC2,TIM_OCM_PWM1);
    timer_enable_oc_preload(TIM3,TIM_OC1);
    timer_enable_oc_preload(TIM3,TIM_OC2);
    timer_set_oc_value(TIM3,TIM_OC1,0);
    timer_set_oc_value(TIM3,TIM_OC2,0);
    timer_generate_event(TIM3,TIM_EGR_UG);
    timer_enable_oc_output(TIM3,TIM_OC1);
    timer_enable_oc_output(TIM3,TIM_OC2);
    timer_enable_counter(TIM3);
    gpio_set_mode(GPIOA,GPIO_MODE_OUTPUT_2_MHZ,GPIO_CNF_OUTPUT_ALTFN_PUSHPULL,GPIO6|GPIO7);
}
static bool commit(unsigned p,unsigned t){
    if ((p==0)!=(t==0))return false;
    if(p && (mode==EXTENDED?!extended_bounds(p,t):(p<PAN_MIN||p>PAN_MAX||t<TILT_MIN||t>TILT_MAX)))return false;
    TIM_CR1(TIM3)|=TIM_CR1_UDIS;
    timer_set_oc_value(TIM3,TIM_OC1,p);
    timer_set_oc_value(TIM3,TIM_OC2,t);
    timer_clear_flag(TIM3,TIM_SR_UIF);
    TIM_CR1(TIM3)&=~TIM_CR1_UDIS;
    uint32_t start=micros();
    while (!timer_get_flag(TIM3,TIM_SR_UIF)){
        if (micros()-start>5000u) return false;
    }
    uint32_t observed=micros();
    applied_us=observed-TIM_CNT(TIM3);
    if(TIM_CNT(TIM3)>=100u)return false;
    if((gpio_get(GPIOA,GPIO6)!=0)!=(p!=0) ||
       (gpio_get(GPIOA,GPIO7)!=0)!=(t!=0))return false;
    if(p||t){
        uint32_t deadline=micros();
        while(TIM_CNT(TIM3)<(p>t?p:t)+20u){if(micros()-deadline>3000u)return false;}
        if(gpio_get(GPIOA,GPIO6)||gpio_get(GPIOA,GPIO7))return false;
    }
    pw=p;tw=t;
    return true;
}

static void stop_pwm(unsigned state,unsigned reason){
    fault_code=reason;
    if(!commit(0,0)){
        gpio_set_mode(GPIOA,GPIO_MODE_INPUT,GPIO_CNF_INPUT_FLOAT,GPIO6|GPIO7);
        mode=FAULT;fault_code=8;return;
    }
    mode=state;
}
static void service(uint32_t sample,int state,const int16_t c[7],float pan,float tilt){
    if(state!=1){stable=quiet=0;if(mode!=OFF)stop_pwm(FAULT,1);return;}
    if(stable<25)stable++;
    uint32_t now=micros();
    float rate2=0;
    for(unsigned i=0;i<3;i++){float x=c[3+i]/131.f-observer.f.b[i]*57.2957795f;rate2+=x*x;}
    if(rate2<1.f){if(quiet<25)quiet++;}else quiet=0;
    err_pan=angle_error(pan,ref_pan);err_tilt=tilt-ref_tilt;
    if(mode==CENTER||mode==FIXED||mode==FEEDBACK||mode==PREDICT||mode==EXTENDED){
        float pan_lim=mode==CENTER?15.f:8.f;
        float tilt_lim=mode==CENTER?15.f:14.f;
        if(rate2>60.f*60.f){stop_pwm(FAULT,3);return;}
        if(fabsf(err_pan)>pan_lim||fabsf(err_tilt)>tilt_lim){stop_pwm(FAULT,4);return;}
        if(now-heartbeat>600000u){stop_pwm(FAULT,5);return;}
    }
    uint32_t sr=USART_SR(USART1);
    if(sr & (USART_SR_ORE|USART_SR_FE|USART_SR_NE|USART_SR_PE)){
        (void)USART_DR(USART1);stop_pwm(FAULT,6);return;
    }
    if(sr & USART_SR_RXNE){
        char cmd=(char)USART_DR(USART1);
        if(cmd=='S'){stop_pwm(DONE,0);return;}
        if(cmd=='K'){heartbeat=now;}
        else if(cmd=='C'&&mode==OFF&&stable>=25&&quiet>=10){
            ref_pan=pan;ref_tilt=tilt;err_pan=err_tilt=0;
            if(!commit(PAN_CENTER,TILT_CENTER)){stop_pwm(FAULT,8);return;}
            mode=CENTER;centered_us=applied_us;heartbeat=micros();quiet=0;requested_run=0;
        }else if((cmd=='F'||cmd=='L'||cmd=='P'||cmd=='W')&&mode==CENTER&&!requested_run){
            /* Latch one operator GO; wait for quiet instead of faulting on a transient. */
            requested_run=cmd;
        }else{stop_pwm(FAULT,7);return;}
    }
    now=micros();
    if(mode==CENTER && now-centered_us>=60000000u){stop_pwm(FAULT,9);return;}
    if(mode==CENTER && requested_run && now-centered_us>=1500000u && quiet>=10){
        ref_pan=pan;ref_tilt=tilt;err_pan=err_tilt=0;
        heartbeat=now;
        mode=requested_run=='F'?FIXED:(requested_run=='L'?FEEDBACK:(requested_run=='W'?EXTENDED:PREDICT));
        requested_run=0;
        /* Wide PI evolves on the IMU timebase; local modes retain prior scheduling. */
        last_decision=mode==EXTENDED?sample:now;
        model_reset(&model,sample);
        model.wide=mode==EXTENDED;ext=(extended_t){0};
    }
    /* Active sessions end on STOP or a fault, not elapsed run time. */
    if((mode==FIXED||mode==FEEDBACK||mode==PREDICT||mode==EXTENDED)&&!model_update(&model,sample,err_pan,err_tilt)){stop_pwm(FAULT,2);return;}
    /* Varying ESKF execution time (gravity accepted/rejected) must not
     * change the wide controller integration interval. */
    uint32_t decision_at=mode==EXTENDED?sample:now;
    if((mode==FEEDBACK||mode==PREDICT||mode==EXTENDED) && decision_at-last_decision>=35000u){
        float dt=(decision_at-last_decision)*1e-6f;
        last_decision=decision_at;
        unsigned p,t;
        if(mode==EXTENDED){
            if(!extended_step(&ext,dt,err_pan,err_tilt,model.lp,model.lt,pw,tw,&p,&t)){
                stop_pwm(FAULT,10);return;
            }
        }else{
            p=bounded_command(err_pan+(mode==PREDICT?model.lp:0.f),pw,PAN_CENTER,PAN_MIN,PAN_MAX,9.f,6);
            t=bounded_command(err_tilt+(mode==PREDICT?model.lt:0.f),tw,TILT_CENTER,TILT_MIN,TILT_MAX,8.f,6);
        }
        if(p!=pw||t!=tw){
            if(!commit(p,t)){stop_pwm(FAULT,8);return;}
            if(!model_event(&model,applied_us,p,t)){stop_pwm(FAULT,2);return;}
        }
    }
}

int main(void){
    rcc_periph_clock_enable(RCC_GPIOA);rcc_periph_clock_enable(RCC_GPIOB);
    rcc_periph_clock_enable(RCC_USART1);
    gpio_set_mode(GPIOA,GPIO_MODE_INPUT,GPIO_CNF_INPUT_FLOAT,GPIO6|GPIO7);
    gpio_set_mode(GPIOA,GPIO_MODE_OUTPUT_2_MHZ,GPIO_CNF_OUTPUT_ALTFN_PUSHPULL,GPIO9);
    gpio_set(GPIOA,GPIO10);gpio_set_mode(GPIOA,GPIO_MODE_INPUT,GPIO_CNF_INPUT_PULL_UPDOWN,GPIO10);
    usart_set_baudrate(USART1,115200);usart_set_databits(USART1,8);
    usart_set_stopbits(USART1,USART_STOPBITS_1);usart_set_parity(USART1,USART_PARITY_NONE);
    usart_set_flow_control(USART1,USART_FLOWCONTROL_NONE);usart_set_mode(USART1,USART_MODE_TX_RX);usart_enable(USART1);
    SCS_DEMCR|=SCS_DEMCR_TRCENA;DWT_CYCCNT=0;DWT_CTRL|=DWT_CTRL_CYCCNTENA;
    uint32_t check=DWT_CYCCNT;for(unsigned volatile i=0;i<200;i++){}
    if(DWT_CYCCNT==check){send("# error=DWT unavailable\n");for(;;){}}
    gpio_set_mode(BUS,GPIO_MODE_OUTPUT_2_MHZ,GPIO_CNF_OUTPUT_OPENDRAIN,SCL|SDA);gpio_set(BUS,SCL|SDA);
    send("# firmware=dual_extended_v2\n");
    while(usart_recv_blocking(USART1)!='R'){}
    if(!initialize()){send("# error=IMU initialization failed\n");for(;;){}}
    delay_us(2000000u);
    observer_reset(&observer);pwm_init();
    iwdg_set_period_ms(500);iwdg_start();
    send("# dual_extended_v2=ready\n");
    uint32_t seq=0,previous=micros();
    for(;;){
        if(seq)while(micros()-previous<39000u){}
        uint8_t status,bytes[14];uint32_t poll=micros();
        if(!read_registers(0x3A,&status,1))break;
        if(status&1){
            uint32_t sample=micros();
            if(!read_registers(0x3B,bytes,sizeof bytes))break;
            int16_t c[7]={word(bytes),word(bytes+2),word(bytes+4),word(bytes+8),word(bytes+10),word(bytes+12),word(bytes+6)};
            uint32_t dt=seq?sample-previous:0;
            float pan,tilt;int used;
            uint32_t start=DWT_CYCCNT;
            int state=observer_sample(&observer,c,dt,&pan,&tilt,&used);
            service(sample,state,c,pan,tilt);
            uint32_t calc=(DWT_CYCCNT-start)/8u;
            if(state<0){stop_pwm(FAULT,1);send("# error=observer rejected sample or reference\n");break;}
            char line[240];
            snprintf(line,sizeof line,"D2,%lu,%lu,%d,%d,%d,%d,%d,%d,%d,%d,%d,%ld,%ld,%u,%u,%u,%lu,%ld,%ld,%u,%lu,%ld,%ld,%ld,%ld,%ld,%ld\n",
                (unsigned long)seq++,(unsigned long)sample,c[0],c[1],c[2],c[3],c[4],c[5],c[6],state,used,
                (long)mdeg(pan),(long)mdeg(tilt),mode,pw,tw,(unsigned long)applied_us,(long)mdeg(err_pan),(long)mdeg(err_tilt),fault_code,(unsigned long)calc,
                (long)mdeg(model.qp),(long)mdeg(model.qt),(long)mdeg(model.bp),(long)mdeg(model.bt),(long)mdeg(model.lp),(long)mdeg(model.lt));
            send(line);previous=sample;iwdg_reset();
            if(mode==FAULT||mode==DONE)break;
        }else if(micros()-previous>50000u)break;
        while(micros()-poll<1000u){}
    }
    if(mode!=DONE && mode!=FAULT){stop_pwm(FAULT,2);send("# error=acquisition stopped\n");}
    /* Watchdog reset eventually; no automatic arm. */
    for(;;){}
}


