// Alternate bench image. No step or round-trip commands are accepted.
#include "tilt_control.h"

enum loop_mode { IDLE, REFERENCE, ZEROING, SHADOW, FIXED, FEEDBACK };
static enum loop_mode mode, selected;
static struct tilt_control control;
static uint32_t started;

static void finish_loop(const char *message) {
    if (active_ticks) tilt_off();
    mode = IDLE;
    selected = IDLE;
    control = (struct tilt_control){0};
    send(message);
}

static void tilt_fault(void) {
    good_samples = 0;
    pending = NONE;
    used = 0;
    if (mode != IDLE) finish_loop("# loop=fault\n");
}

static bool set_output(unsigned width) {
    if (width < LOW || width > HIGH) return false;
    uint16_t phase = tilt_commit(width);
    bool high = phase < 100 && gpio_get(GPIOA, GPIO7);
    while (TIM_CNT(TIM3) < width + 20) {}
    return high && !gpio_get(GPIOA, GPIO7);
}

static void loop_service(uint32_t now, uint32_t dt, int ax, int ay, int gz) {
    iwdg_reset();
    if (!dt || dt > 50000) { tilt_fault(); return; }
    if (good_samples < 25) good_samples++;
    enum command cmd = take_command();
    if (cmd == STOP) { finish_loop("# loop=off\n"); return; }
    if (mode != IDLE && now - started >= (mode == REFERENCE ? 60000000u : 36000000u)) {
        finish_loop("# loop=timeout\n");
        return;
    }
    if (cmd == INFO) {
        send("# loop=v1\n");
    } else if (cmd == CENTER && mode == IDLE && good_samples >= 25) {
        iwdg_set_period_ms(500);
        started = now;
        mode = REFERENCE;
        if (!set_output(MID)) tilt_fault();
        return;
    } else if ((cmd == DRY_RUN && mode == IDLE && good_samples >= 25) ||
               ((cmd == FIXED_RUN || cmd == CLOSED_RUN) && mode == REFERENCE &&
                active_ticks == MID && now - started >= 1500000u)) {
        selected = cmd == DRY_RUN ? SHADOW : (cmd == FIXED_RUN ? FIXED : FEEDBACK);
        mode = ZEROING;
        started = now;
        control = (struct tilt_control){0};
    } else if (cmd != NONE) {
        finish_loop("# loop=rejected\n");
        return;
    }
    if (mode == ZEROING) {
        if (!zero_sample(&control, ax, ay, gz)) { tilt_fault(); return; }
        if (now - started >= 1600000u && control.n >= 50) mode = selected;
    } else if (mode >= SHADOW) {
        if (!control_sample(&control, now, dt, ax, ay, gz, mode == SHADOW)) {
            tilt_fault();
            return;
        }
        if (mode == FEEDBACK && active_ticks != control.command &&
            !set_output(control.command)) tilt_fault();
    }
}

static void loop_sample(uint32_t seq, uint32_t now, uint32_t dt,
                        int ax, int ay, int az, int gx, int gy, int gz, int temp) {
    loop_service(now, dt, ax, ay, gz);
    char line[148];
    snprintf(line, sizeof line, "%lu,%lu,%d,%d,%d,%d,%d,%d,%d,112,%u,%d,%u,%u,%lu,%u\n",
        (unsigned long)seq, (unsigned long)now, ax, ay, az, gx, gy, gz, temp,
        (unsigned)mode, (int)(control.angle*1000.0f), control.command,
        active_ticks, (unsigned long)applied_us, gpio_get(GPIOA, GPIO7) != 0);
    send(line);
}
