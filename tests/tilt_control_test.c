// Native sign, saturation, motion and timing tests for the firmware math.
#include <assert.h>
#include "tilt_control.h"

int main(void) {
    struct tilt_control base = {0};
    for (int i = 0; i < 100; i++) assert(zero_sample(&base, 14560, -7430, 32));
    for (int sign = -1; sign <= 1; sign += 2) {
        struct tilt_control c = base;
        for (int i = 1; i <= 120; i++) {
            unsigned prior = c.command;
            uint32_t last = c.changed, now = i*16000u;
            // Positive Z rotates the measured gravity vector clockwise.
            assert(control_sample(&c, now, 16000, 14560 - sign*400, -7430 - sign*780, 32, false));
            assert(LOW <= c.command && c.command <= HIGH);
            if (c.command != prior) {
                assert((int)c.command - (int)prior == sign);
                assert(now - last >= 30000u);
            }
        }
        assert(c.command == (sign == 1 ? HIGH : LOW));
        assert(!control_sample(&c, 3000000, 51000, 14560, -7430, 32, false));
        assert(!control_sample(&c, 3000000, 14000, 14560, -7430, 15000, false));
    }
    assert(!zero_sample(&base, 0, 0, 32));
    assert(!zero_sample(&base, 14560, -7430, 1400));
    assert(control_sample(&base, 30000, 14000, 14560, -7430, 32, false));
    assert(base.command == MID);
    base.angle = 9;
    assert(!control_sample(&base, 50000, 14000, 14560, -7430, 32, false));
    return 0;
}
