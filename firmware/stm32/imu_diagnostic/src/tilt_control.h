// Pure controller shared by target and native replay. Inputs use MPU-6500 counts.
#pragma once
#include <stdbool.h>
#include <stdint.h>

enum { MID = 1510, LOW = 1500, HIGH = 1520 };
struct tilt_control {
    float x0, y0, bias, angle, previous_rate;
    unsigned n, command;
    uint32_t changed;
};

static float absf_local(float x) { return x < 0 ? -x : x; }

// December 27 accelerometer calibration. The reference is local to each run.
static float accel_x(int x) { return (x/16384.0f - 0.01222773145f)*1.010522948f; }
static float accel_y(int y) { return (y/16384.0f - 0.00592987238f)*1.006024961f; }

static bool zero_sample(struct tilt_control *c, int ax, int ay, int gz) {
    float x = accel_x(ax), y = accel_y(ay), rate = gz/131.0f;
    float mag2 = x*x + y*y;
    if (mag2 < 0.81f || mag2 > 1.21f || absf_local(rate) > 2.0f) return false;
    c->n++;
    c->x0 += (x - c->x0)/c->n;
    c->y0 += (y - c->y0)/c->n;
    c->bias += (rate - c->bias)/c->n;
    c->command = MID;
    return true;
}

static bool control_sample(struct tilt_control *c, uint32_t now, uint32_t dt_us,
                           int ax, int ay, int gz, bool dry) {
    if (dt_us == 0 || dt_us > 50000 || c->n < 50) return false;
    float dt = dt_us * 1.0e-6f;
    float rate = gz/131.0f - c->bias;
    float x = accel_x(ax), y = accel_y(ay);
    float mag2 = x*x + y*y;
    float dot = c->x0*x + c->y0*y;
    if (dot < 0.65f || mag2 > 1.69f || absf_local(rate) > 60.0f) return false;
    c->angle += 0.5f * dt * (rate + c->previous_rate);
    c->previous_rate = rate;
    // Gravity rotates opposite the housing. Use tan(theta) ~ theta locally.
    if (mag2 > 0.81f && mag2 < 1.21f) {
        float gravity = 57.29578f * (c->y0*x - c->x0*y)/dot;
        c->angle += dt/(0.65f + dt) * (gravity - c->angle);
    }
    if (absf_local(c->angle) > (dry ? 20.0f : 8.0f)) return false;
    // Measured gain is negative. Positive Z needs a longer pulse.
    float target = MID + 6.0f*c->angle;
    if (now - c->changed >= 30000u) {
        unsigned old = c->command;
        if (target > old + 0.7f && old < HIGH) c->command++;
        if (target < old - 0.7f && old > LOW) c->command--;
        if (c->command != old) c->changed = now;
    }
    return true;
}
