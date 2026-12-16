#include <stm32f1xx.h>

enum {
    timer_clock_hz = 8000000,
    counts_per_second = 1000000,
    frame_us = 3030,
    pulse_us = 1520,
};

// Inspect these live over SWD with PA8 wired directly to PA0.
volatile uint32_t measured_frame_ticks;
volatile uint32_t measured_high_ticks;

int main(void) {
    // CMSIS startup keeps the reset clock settings: HSI and undivided APB buses.
    RCC->APB2ENR |= RCC_APB2ENR_IOPAEN | RCC_APB2ENR_TIM1EN;
    RCC->APB1ENR |= RCC_APB1ENR_TIM2EN;
    (void)RCC->APB2ENR;
    (void)RCC->APB1ENR;

    // PA0 is TIM2's input, held low when the loopback jumper is absent.
    GPIOA->BRR = GPIO_BRR_BR0;
    GPIOA->CRL = (GPIOA->CRL & ~(GPIO_CRL_MODE0 | GPIO_CRL_CNF0)) | GPIO_CRL_CNF0_1;

    // Both capture channels see PA0. The rising edge captures the period and
    // resets the counter. The falling edge captures the elapsed high time.
    TIM2->PSC = timer_clock_hz / counts_per_second - 1;
    TIM2->ARR = 0xFFFF;
    TIM2->CCMR1 = TIM_CCMR1_CC1S_0 | TIM_CCMR1_CC2S_1;
    TIM2->CCER = TIM_CCER_CC1E | TIM_CCER_CC2E | TIM_CCER_CC2P;
    TIM2->SMCR = TIM_SMCR_TS_2 | TIM_SMCR_TS_0 | TIM_SMCR_SMS_2;
    TIM2->EGR = TIM_EGR_UG;
    TIM2->CR1 = TIM_CR1_CEN;

    // One timer count per nominal microsecond. PWM mode 1 drives high below CCR1.
    TIM1->PSC = timer_clock_hz / counts_per_second - 1;
    TIM1->ARR = frame_us - 1;
    TIM1->CCR1 = pulse_us;
    TIM1->CCMR1 = TIM_CCMR1_OC1M_1 | TIM_CCMR1_OC1M_2 | TIM_CCMR1_OC1PE;
    TIM1->EGR = TIM_EGR_UG;
    TIM1->CCER = TIM_CCER_CC1E;
    TIM1->BDTR = TIM_BDTR_MOE;

    // Route the initialized TIM1 channel to PA8 as a 2 MHz alternate-function output.
    GPIOA->CRH = (GPIOA->CRH & ~(GPIO_CRH_MODE8 | GPIO_CRH_CNF8))
        | GPIO_CRH_MODE8_1 | GPIO_CRH_CNF8_1;
    TIM1->CR1 = TIM_CR1_CEN;

    for (;;) {
        const uint32_t status = TIM2->SR;
        if ((status & TIM_SR_CC1IF) == 0) {
            continue;
        }

        const uint32_t period = TIM2->CCR1;
        if (status & TIM_SR_CC2IF) {
            const uint32_t high_time = TIM2->CCR2;
            if (high_time > 0 && high_time < period) {
                measured_frame_ticks = period;
                measured_high_ticks = high_time;
            }
        }
    }
}
