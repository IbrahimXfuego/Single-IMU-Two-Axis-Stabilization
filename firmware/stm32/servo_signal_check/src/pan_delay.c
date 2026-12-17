#include "pan_pwm.h"

enum { alternate_ticks = 1470 };

// Set the request over SWD while the target is running.
volatile uint32_t requested_high_ticks = baseline_ticks;
volatile uint32_t applied_high_ticks = baseline_ticks;
volatile uint32_t marker_after_update_ticks;

int main(void) {
    // On boards with an active-low PC13 LED, open drain sinks the onboard LED current.
    RCC->APB2ENR |= RCC_APB2ENR_IOPCEN;
    (void)RCC->APB2ENR;
    GPIOC->BSRR = GPIO_BSRR_BS13;
    GPIOC->CRH = (GPIOC->CRH & ~(GPIO_CRH_MODE13 | GPIO_CRH_CNF13))
        | GPIO_CRH_MODE13_1 | GPIO_CRH_CNF13_0;
    start_pan_pwm();

    for (;;) {
        const uint32_t requested = requested_high_ticks;
        if (requested == applied_high_ticks
            || (requested != baseline_ticks && requested != alternate_ticks)) {
            continue;
        }

        // Stage the new compare value and clear the old event before arming the rollover.
        TIM3->CR1 |= TIM_CR1_UDIS;
        TIM3->CCR1 = requested;
        TIM3->SR = 0;
        TIM3->CR1 &= ~TIM_CR1_UDIS;
        while ((TIM3->SR & TIM_SR_UIF) == 0) {
        }

        // The rollover transfers CCR1 into the active register and starts the new pulse.
        GPIOC->BSRR = requested == alternate_ticks ? GPIO_BSRR_BR13 : GPIO_BSRR_BS13;
        (void)GPIOC->ODR;
        marker_after_update_ticks = TIM3->CNT;
        applied_high_ticks = requested;
    }
}
