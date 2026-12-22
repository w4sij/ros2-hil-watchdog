#ifndef WATCHDOG_FSM_H
#define WATCHDOG_FSM_H

#include <stdint.h> /* Fixed-width integer types for portable embedded code */

/* Finite state machine (FSM) states instead of raw magic numbers. */
typedef enum {
    WD_STATE_OK = 0,       /* Heartbeat arrived within expected window */
    WD_STATE_WARN = 1,     /* Delayed heartbeat; early warning */
    WD_STATE_TIMEOUT = 2   /* Connection lost; safe stop required */
} watchdog_state_t;

/* Encapsulates one watchdog instance (avoids global variables). */
typedef struct {
    uint64_t last_heartbeat_ms;    /* Timestamp of last valid signal */
    uint32_t warn_threshold_ms;    /* Elapsed ms before entering WARN */
    uint32_t timeout_threshold_ms; /* Elapsed ms before entering TIMEOUT */
    watchdog_state_t state;        /* Current FSM state */
} watchdog_t;

/* Pointer arguments modify the struct directly with zero heap allocation. */
void watchdog_init(watchdog_t *wd, uint64_t now_ms, uint32_t warn_ms, uint32_t timeout_ms);
void watchdog_kick(watchdog_t *wd, uint64_t now_ms);
watchdog_state_t watchdog_update(watchdog_t *wd, uint64_t now_ms);

#endif
