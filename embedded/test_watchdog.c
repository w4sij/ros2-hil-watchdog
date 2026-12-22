#include <assert.h>
#include <stdio.h>
#include "watchdog_fsm.h"

/* Standalone unit test verifying thresholds, recovery, and clock guard. */
int main(void) {
    watchdog_t wd;
    watchdog_init(&wd, 0, 500, 1000);

    assert(watchdog_update(&wd, 200) == WD_STATE_OK);
    assert(watchdog_update(&wd, 500) == WD_STATE_WARN);
    assert(watchdog_update(&wd, 999) == WD_STATE_WARN);
    assert(watchdog_update(&wd, 1000) == WD_STATE_TIMEOUT);

    /* Recovery after a new heartbeat arrives */
    watchdog_kick(&wd, 1050);
    assert(watchdog_update(&wd, 1200) == WD_STATE_OK);

    /* Backward clock jump must not trigger a false timeout */
    assert(watchdog_update(&wd, 1000) == WD_STATE_OK);

    printf("All C watchdog tests passed.\n");
    return 0;
}
