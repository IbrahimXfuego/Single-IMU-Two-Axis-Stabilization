// Included only by the UART tilt bench image. No control loop or pan output.
#include <libopencm3/cm3/nvic.h>
#include <libopencm3/stm32/iwdg.h>
#include <string.h>

enum { FRAME = 3030, HOLD = 1520, STEP = 1500 };
enum command { NONE, INFO, START_HOLD, SINGLE_STEP, RETURN_HOLD, STOP,
               CENTER, DRY_RUN, FIXED_RUN, CLOSED_RUN };
static volatile enum command pending;
static volatile unsigned used;
static unsigned active_ticks, good_samples;
#ifndef TILT_LOOP
static unsigned steps;
#endif
static uint32_t applied_us;

// A single mailbox prevents queued moves. Reject partial, malformed or
// overlapping requests. The main loop alone calls micros() and touches PWM.
void usart1_isr(void) {
    static char line[5];
    static uint16_t last;
    uint32_t sr = USART_SR(USART1);
    uint8_t c = USART_DR(USART1);
    uint16_t now = TIM_CNT(TIM2);
    if (sr & (USART_SR_ORE | USART_SR_NE | USART_SR_FE | USART_SR_PE)) {
        used = 0;
        pending = STOP;
        return;
    }
    if ((uint16_t)(now - last) > 5000) used = 0;
    last = now;
    if (c == '\n') {
        enum command cmd = STOP;
        if (used == sizeof line) {
            if (!memcmp(line, "!INFO", 5)) cmd = INFO;
#ifdef TILT_LOOP
            if (!memcmp(line, "!CENT", 5)) cmd = CENTER;
            if (!memcmp(line, "!TEST", 5)) cmd = DRY_RUN;
            if (!memcmp(line, "!FIXD", 5)) cmd = FIXED_RUN;
            if (!memcmp(line, "!LOOP", 5)) cmd = CLOSED_RUN;
#else
            if (!memcmp(line, "!HOLD", 5)) cmd = START_HOLD;
            if (!memcmp(line, "!STEP", 5)) cmd = SINGLE_STEP;
            if (!memcmp(line, "!BACK", 5)) cmd = RETURN_HOLD;
#endif
        }
        pending = pending == NONE ? cmd : STOP;
        used = 0;
    } else if (used < sizeof line) {
        line[used++] = c;
    } else {
        used = sizeof line + 1;
    }
}

static void tilt_init(void) {
    rcc_periph_clock_enable(RCC_TIM3);
    timer_set_prescaler(TIM3, 7);
    timer_set_period(TIM3, FRAME - 1);
    timer_set_oc_mode(TIM3, TIM_OC2, TIM_OCM_PWM1);
    timer_enable_oc_preload(TIM3, TIM_OC2);
    timer_set_oc_value(TIM3, TIM_OC2, 0);
    timer_generate_event(TIM3, TIM_EGR_UG);
    timer_enable_oc_output(TIM3, TIM_OC2);
    timer_enable_counter(TIM3);
    gpio_set_mode(GPIOA, GPIO_MODE_OUTPUT_2_MHZ, GPIO_CNF_OUTPUT_ALTFN_PUSHPULL, GPIO7);
    gpio_set(GPIOA, GPIO10);
    gpio_set_mode(GPIOA, GPIO_MODE_INPUT, GPIO_CNF_INPUT_PULL_UPDOWN, GPIO10);
    nvic_enable_irq(NVIC_USART1_IRQ);
    usart_enable_rx_interrupt(USART1);
}

#ifndef TILT_LOOP
static void tilt_report(const char *event) {
    char line[128];
    snprintf(line, sizeof line, "# tilt=%s ticks=%u update_us=%lu now_us=%lu ready=%u v=3 pa7=%u\n",
        event, active_ticks, (unsigned long)applied_us, (unsigned long)micros(),
        good_samples >= 25, gpio_get(GPIOA, GPIO7) != 0);
    send(line);
}

#endif

// Stage every change, including zero, for a natural frame boundary.
// Forcing UG on a running channel can truncate a high pulse.
static uint16_t tilt_commit(unsigned width) {
    TIM_CR1(TIM3) |= TIM_CR1_UDIS;
    timer_set_oc_value(TIM3, TIM_OC2, width);
    timer_clear_flag(TIM3, TIM_SR_UIF);
    TIM_CR1(TIM3) &= ~TIM_CR1_UDIS;
    while (!timer_get_flag(TIM3, TIM_SR_UIF)) {}
    // TIM2 and TIM3 share the nominal 1 MHz tick.
    uint32_t observed = micros();
    uint16_t phase = TIM_CNT(TIM3);
    applied_us = observed - phase;
    active_ticks = width;
    return phase;
}

static void tilt_off(void) {
    tilt_commit(0);
}

static enum command take_command(void) {
    nvic_disable_irq(NVIC_USART1_IRQ);
    // Discard unfinished packets after a full sample period, including a
    // gap that wrapped the 16-bit microsecond counter in the RX interrupt.
    static bool partial;
    if (partial && used) used = 0;
    partial = used != 0;
    enum command cmd = pending;
    pending = NONE;
    nvic_enable_irq(NVIC_USART1_IRQ);
    return cmd;
}

#ifdef TILT_LOOP
#include "tilt_loop.h"
#else
static void tilt_fault(void) {
    good_samples = 0;
    pending = NONE;
    used = 0;
    if (active_ticks) {
        tilt_off();
        tilt_report("fault");
    }
}

static void tilt_apply(unsigned width) {
    uint16_t phase = tilt_commit(width);
    // Sample the pad at the beginning and just after the high interval.
    bool high = phase < 100 && gpio_get(GPIOA, GPIO7);
    while (TIM_CNT(TIM3) < width + 20) {}
    if (!high || gpio_get(GPIOA, GPIO7)) {
        tilt_fault();
        return;
    }
    tilt_report(width == STEP ? "step" : (steps ? "back" : "hold"));
}

static void tilt_service(uint32_t interval_us) {
    if (interval_us > 50000) {
        tilt_fault();
        return;
    }
    if (good_samples < 25) good_samples++;
    enum command cmd = take_command();
    iwdg_reset();
    uint32_t age = micros() - applied_us;
    // Only the initial reference gets a long window for manual power-up.
    // Each subsequent position expires independently if the host disappears.
    if (active_ticks && age >= (steps ? 3000000u : 60000000u)) {
        tilt_off();
        tilt_report("timeout");
    } else if (cmd == STOP) {
        tilt_off();
        tilt_report("off");
    } else if (cmd == INFO) {
        tilt_report("info");
    } else if (cmd == START_HOLD && !active_ticks && good_samples >= 25) {
        steps = 0;
        iwdg_set_period_ms(500);
        tilt_apply(HOLD);
    } else if (cmd == SINGLE_STEP && active_ticks == HOLD && steps < 3 && age >= 1000000u) {
        steps++;
        tilt_apply(STEP);
    } else if (cmd == RETURN_HOLD && active_ticks == STEP && age >= 1000000u) {
        tilt_apply(HOLD);
    } else if (cmd != NONE) {
        tilt_report("rejected");
    }
}
#endif
