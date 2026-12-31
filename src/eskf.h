#ifndef ESKF_H
#define ESKF_H
#include <stdbool.h>
#include <stdint.h>
typedef struct {
    float q[4], b[3], up[3], forward[3], left[3], g, P[6][6];
} eskf_t;
typedef struct {
    eskf_t f;
    uint32_t elapsed, n;
    float mean[6], m2[6], last_g[3];
    bool ready, fault;
} observer_t;
void observer_reset(observer_t *s);
int observer_sample(observer_t *s, const int16_t counts[7], uint32_t dt_us,
                    float *pan, float *tilt, int *used);
#endif
