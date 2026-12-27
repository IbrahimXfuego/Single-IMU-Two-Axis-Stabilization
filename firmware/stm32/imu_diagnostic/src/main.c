#include <libopencm3/stm32/rcc.h>
#include <libopencm3/stm32/gpio.h>
#include <libopencm3/stm32/usart.h>
#include <libopencm3/stm32/timer.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>

#define SCL GPIO6
#define SDA GPIO7
#define BUS GPIOB
#define ADDRESS 0x68

#ifdef IMU_SWD
// SWD reads SRAM while the CPU keeps sampling. Each slot is 24 bytes;
// the producer publishes its count only after writing the whole slot.
#define RING_CAPACITY 256u
struct imu_record {
    uint32_t sequence, timestamp_us;
    int16_t counts[7]; // accel XYZ, gyro XYZ, temperature
    uint16_t reserved;
};
_Static_assert(sizeof(struct imu_record) == 24, "Unexpected record layout");
volatile struct imu_record imu_ring[RING_CAPACITY];
volatile uint32_t imu_published;
volatile uint32_t imu_identity;
volatile uint32_t imu_ready;
volatile uint32_t imu_errors;

static void publish(uint32_t sequence, uint32_t timestamp, const uint8_t *bytes) {
    volatile struct imu_record *slot = &imu_ring[imu_published % RING_CAPACITY];
    slot->sequence = sequence;
    slot->timestamp_us = timestamp;
    const unsigned offsets[] = {0, 2, 4, 8, 10, 12, 6};
    for (unsigned i = 0; i < 7; i++) {
        unsigned offset = offsets[i];
        slot->counts[i] = (int16_t)((uint16_t)bytes[offset] << 8 | bytes[offset + 1]);
    }
    slot->reserved = 0;
    __asm__ volatile ("dmb" ::: "memory");
    imu_published++;
}
#endif

// TIM2 runs at 1 MHz. Poll often enough to extend its 16-bit counter.
static uint32_t micros(void) {
    static uint16_t previous;
    static uint32_t elapsed;
    uint16_t now = timer_get_counter(TIM2);
    elapsed += (uint16_t)(now - previous);
    previous = now;
    return elapsed;
}
static void delay_us(uint32_t duration) {
    uint32_t start = micros();
    while (micros() - start < duration) {}
}
static void send(const char *text) {
#ifdef IMU_SWD
    (void)text;
#else
    while (*text) usart_send_blocking(USART1, *text++);
#endif
}
#ifdef TILT_BENCH
#include "tilt_bench.h"
#endif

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
#ifdef IMU_SWD
    imu_identity = identity;
#endif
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
#ifndef IMU_SWD
static int word(const uint8_t *bytes) {
    return (int16_t)((uint16_t)bytes[0] << 8 | bytes[1]);
}
#endif
int main(void) {
    rcc_periph_clock_enable(RCC_GPIOA);
    rcc_periph_clock_enable(RCC_GPIOB);
#ifndef IMU_SWD
    rcc_periph_clock_enable(RCC_USART1);
#endif
    rcc_periph_clock_enable(RCC_TIM2);
    // Both pins start inactive. Only the tilt images configure TIM3 CH2.
    gpio_set_mode(GPIOA, GPIO_MODE_INPUT, GPIO_CNF_INPUT_FLOAT, GPIO6 | GPIO7);
#ifndef IMU_SWD
    gpio_set_mode(GPIOA, GPIO_MODE_OUTPUT_2_MHZ, GPIO_CNF_OUTPUT_ALTFN_PUSHPULL, GPIO9);
#endif
    gpio_set_mode(BUS, GPIO_MODE_OUTPUT_2_MHZ, GPIO_CNF_OUTPUT_OPENDRAIN, SCL | SDA);
    gpio_set(BUS, SCL | SDA);
    timer_set_prescaler(TIM2, 7);
    timer_set_period(TIM2, 0xffff);
    timer_generate_event(TIM2, TIM_EGR_UG);
    timer_enable_counter(TIM2);
#ifndef IMU_SWD
    usart_set_baudrate(USART1, 115200);
    usart_set_databits(USART1, 8);
    usart_set_stopbits(USART1, USART_STOPBITS_1);
    usart_set_parity(USART1, USART_PARITY_NONE);
    usart_set_flow_control(USART1, USART_FLOWCONTROL_NONE);
#ifdef TILT_BENCH
    usart_set_mode(USART1, USART_MODE_TX_RX);
    tilt_init();
#else
    usart_set_mode(USART1, USART_MODE_TX);
#endif
    usart_enable(USART1);
#endif
    uint32_t sequence = 0;
    for (;;) {
#ifdef IMU_SWD
        imu_ready = 0;
        imu_identity = 0;
#endif
        while (!initialize()) {
            send("# error=IMU initialization failed\n");
            delay_us(1000000);
        }
#ifdef IMU_SWD
        imu_ready = 1;
#endif
        send("# stream=mpu6500_raw_v1\n");
#ifdef TILT_LOOP
        send("# firmware=tilt_loop_v1 pin=PA7 state=off\n");
#elif defined(TILT_BENCH)
        send("# firmware=tilt_bench_v3 pin=PA7 state=off\n");
#endif
        uint32_t last_sample = micros();
        unsigned errors = 0;
        while (errors < 3) {
            uint8_t status, bytes[14];
            uint32_t poll = micros();
            if (!read_registers(0x3A, &status, 1)) {
                send("# error=I2C status read failed\n");
                errors++;
#ifdef IMU_SWD
                imu_errors++;
#endif
            } else if (status & 1) {
                uint32_t sample = micros();
                uint32_t index = sequence++;
                if (!read_registers(0x3B, bytes, sizeof bytes)) {
                    send("# error=I2C sample read failed\n");
                    errors++;
#ifdef IMU_SWD
                imu_errors++;
#endif
                } else {
#ifdef IMU_SWD
                    publish(index, sample, bytes);
#else
#ifdef TILT_LOOP
                    loop_sample(index, sample, sample - last_sample, word(bytes), word(bytes+2),
                                word(bytes+4), word(bytes+8), word(bytes+10), word(bytes+12),
                                word(bytes+6));
#else
                    char line[96];
                    snprintf(line, sizeof line, "%lu,%lu,%d,%d,%d,%d,%d,%d,%d,112\n",
                        (unsigned long)index, (unsigned long)sample,
                        word(bytes), word(bytes+2), word(bytes+4), word(bytes+8),
                        word(bytes+10), word(bytes+12), word(bytes+6));
                    send(line);
#endif
#endif
#if defined(TILT_BENCH) && !defined(TILT_LOOP)
                    tilt_service(sample - last_sample);
#endif
                    last_sample = sample;
                    errors = 0;
                }
            } else if (micros() - last_sample > 100000) {
                send("# error=IMU data-ready timeout\n");
                errors++;
#ifdef IMU_SWD
                imu_errors++;
#endif
            }
#ifdef TILT_BENCH
            if (errors || micros() - last_sample > 50000) tilt_fault();
#endif
            while (micros() - poll < 1000) {}
        }
    }
}
