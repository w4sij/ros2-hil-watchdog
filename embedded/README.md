# Minimal C Watchdog State Machine

A lightweight C software module modeling a watchdog Finite State Machine (FSM). It represents the basic timing logic used to monitor communication heartbeats (e.g., from a host or sensor bus), using fixed-width integer types and zero dynamic memory allocation (`malloc`).

*Note: This is a standalone software logic module with no direct hardware, RTOS, or bus driver integration (I2C/SPI/UART).*

## State Machine Diagram

```mermaid
stateDiagram-v2
    [*] --> OK : watchdog_init()

    OK --> WARN : elapsed >= warn_threshold_ms
    OK --> TIMEOUT : elapsed >= timeout_threshold_ms
    WARN --> TIMEOUT : elapsed >= timeout_threshold_ms

    OK --> OK : watchdog_kick()
    WARN --> OK : watchdog_kick()
    TIMEOUT --> OK : watchdog_kick()

    note right of TIMEOUT
        Signals fault state to caller
        (no built-in hardware stop)
    end note
```

## Architecture & Design Choices

* **Zero Heap Allocation:** All state lives in a caller-owned `watchdog_t` struct passed by pointer—suited for memory-constrained targets.
* **Fixed-Width Integer Types:** Uses `stdint.h` (`uint64_t`, `uint32_t`) for defined integer bit widths. *(Note: overall struct size/padding and enum width remain compiler- and platform-dependent.)*
* **Constant Time (O(1)):** `watchdog_update()` performs simple integer comparisons without loops.
* **Basic Clock Guard:** Ignores timestamps earlier than `last_heartbeat_ms` to avoid unsigned integer underflow.

## Known Limitations (Learning Backlog)

* **Timeout Latching:** A backward timestamp in `watchdog_update()` after a `TIMEOUT` currently relies on `last_heartbeat_ms` rather than tracking the last update timestamp.
* **ISR Safety:** 64-bit accesses (`uint64_t`) are not atomic on 32-bit MCUs; interrupt-safe critical sections would be required if `watchdog_kick()` is called from an ISR.
* **Input Validation:** Configuration thresholds (e.g., `warn_ms > timeout_ms`) are not validated at initialization.

## Files

* `watchdog_fsm.h` — Public API, `watchdog_state_t` enum, and `watchdog_t` struct.
* `watchdog_fsm.c` — FSM implementation (`init`, `kick`, `update`).
* `test_watchdog.c` — Standalone unit test covering thresholds, recovery, and clock-jump protection.

## Build & Run Unit Test

```bash
gcc -Wall -Wextra -Werror watchdog_fsm.c test_watchdog.c -o test_watchdog
./test_watchdog
rm test_watchdog
```

Expected output:

```text
All C watchdog tests passed.
```
