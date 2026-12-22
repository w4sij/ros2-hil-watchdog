# Minimal C Watchdog State Machine

A lightweight, hardware-near C module implementing a deterministic watchdog Finite State Machine (FSM). It models low-level communication supervision (e.g., I2C, SPI, or UART heartbeats) using fixed-width integers and zero dynamic memory allocation (`malloc`).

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
        Triggers safe stop or
        recovery procedure
    end note
```

## Architecture & Design Choices

* **Zero Heap Allocation:** All state is stored in a caller-owned `watchdog_t` struct passed by pointer—suited for constrained microcontrollers.
* **Portable Fixed-Width Types:** Uses `stdint.h` (`uint64_t`, `uint32_t`) for consistent memory layout across architectures.
* **Constant Time (O(1)):** `watchdog_update()` performs simple integer comparisons with no loops.
* **Clock Guard:** Ignores backward timestamp jumps (`now_ms < last_heartbeat_ms`) to prevent unsigned integer underflow.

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
