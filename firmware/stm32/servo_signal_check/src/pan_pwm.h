#ifndef PAN_PWM_H
#define PAN_PWM_H

#include <stm32f1xx.h>

enum {
    timer_clock_hz = 8000000,
    counts_per_second = 1000000,
    frame_us = 3030,
    baseline_ticks = 1520,
};

static inline void start_pan_pwm(void) {
    RCC->APB2ENR |= RCC_APB2ENR_IOPAEN;
    RCC->APB1ENR |= RCC_APB1ENR_TIM3EN;
    (void)RCC->APB2ENR;
    (void)RCC->APB1ENR;

    // With the reset clock settings, one timer count is one nominal microsecond.
    TIM3->PSC = timer_clock_hz / counts_per_second - 1;
    TIM3->ARR = frame_us - 1;
    TIM3->CCR1 = baseline_ticks;
    TIM3->CCMR1 = TIM_CCMR1_OC1M_1 | TIM_CCMR1_OC1M_2 | TIM_CCMR1_OC1PE;
    TIM3->EGR = TIM_EGR_UG;
    TIM3->CCER = TIM_CCER_CC1E;

    // PA6 is TIM3 channel 1, configured as a 2 MHz alternate-function output.
    GPIOA->CRL = (GPIOA->CRL & ~(GPIO_CRL_MODE6 | GPIO_CRL_CNF6))
        | GPIO_CRL_MODE6_1 | GPIO_CRL_CNF6_1;
    TIM3->CR1 = TIM_CR1_CEN;
}

#endif
