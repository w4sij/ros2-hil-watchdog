#include "watchdog_fsm.h"

/* Initialize all fields explicitly to avoid uninitialized memory values. */
void watchdog_init(watchdog_t *wd, uint64_t now_ms, uint32_t warn_ms, uint32_t timeout_ms) {
    wd->last_heartbeat_ms = now_ms;
    wd->warn_threshold_ms = warn_ms;
    wd->timeout_threshold_ms = timeout_ms;
    wd->state = WD_STATE_OK;
}

/* Reset the watchdog timer when a valid heartbeat arrives (e.g., I2C/UART). */
void watchdog_kick(watchdog_t *wd, uint64_t now_ms) {
    wd->last_heartbeat_ms = now_ms;
    wd->state = WD_STATE_OK;
}

/* Evaluate elapsed time and update FSM state in O(1) time. */
watchdog_state_t watchdog_update(watchdog_t *wd, uint64_t now_ms) {
    /* Ignore backward timestamps to prevent unsigned integer underflow. */
    if (now_ms < wd->last_heartbeat_ms) {
        return wd->state;
    }

    uint64_t elapsed_ms = now_ms - wd->last_heartbeat_ms;

    /* Check stricter TIMEOUT threshold before WARN. */
    if (elapsed_ms >= wd->timeout_threshold_ms) {
        wd->state = WD_STATE_TIMEOUT;
    } else if (elapsed_ms >= wd->warn_threshold_ms) {
        wd->state = WD_STATE_WARN;
    } else {
        wd->state = WD_STATE_OK;
    }

    return wd->state;
}
