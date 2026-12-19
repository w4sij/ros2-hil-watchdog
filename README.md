# ROS 2 HIL Telemetry & Watchdog Pipeline

[![ROS 2 HIL CI](https://github.com/w4sij/ros2-hil-watchdog/actions/workflows/hil_ci.yml/badge.svg)](https://github.com/w4sij/ros2-hil-watchdog/actions/workflows/hil_ci.yml)

A containerized **ROS 2 (Jazzy)** telemetry and diagnostics pipeline designed for reliable Hardware-in-the-Loop (HIL) testing. It combines a **Python** hardware bridge (`hw_telemetry_bridge`), a low-latency **C++** safety watchdog (`system_watchdog_cpp`), and automated `launch_testing` fault-injection validation (`hil_validation_tests`) running on a **self-hosted GitHub Actions runner**.

---

## System Architecture

```mermaid
flowchart LR
    subgraph Hardware / Simulation
        HW[MCU / Deterministic Mock]
    end

    subgraph Docker Runtime [ROS 2 Jazzy Container]
        BR[hw_telemetry_bridge<br/>Python Node @ 25 Hz]
        WD[system_watchdog_cpp<br/>C++ Node @ 20 Hz]
        BR -- "/robot/telemetry (Float32)" --> WD
        WD -- "/diagnostics (DiagnosticArray)" --> DIAG[(Lab Monitoring / CI)]
    end

    subgraph CI/CD Infrastructure
        GH[GitHub Push / PR] --> RUN[Self-Hosted Linux Runner]
        RUN --> TEST[launch_testing<br/>Fault-Injection Suite]
    end

    HW --> BR
```

---

## Engineering Decisions & Design Goals

* **C++ / Python Hybrid Architecture:** Hardware interfaces and mock generators are written in Python (`rclpy`) for rapid prototyping and easy sensor adaptation. Safety-critical timeout and threshold monitoring runs in C++ (`rclcpp`) to ensure deterministic, low-latency detection (< 250 ms dropout threshold).
* **Reproducible Lab Environment:** A multi-stage `Dockerfile` and `docker-compose.yml` eliminate *"works on my machine"* issues across developer workstations, CI runners, and robot onboard PCs.
* **Automated Fault-Injection (CI/CD):** Rather than testing only nominal paths, the `hil_validation_tests` suite dynamically toggles the `fault_inject` ROS parameter at runtime and asserts that the C++ watchdog transitions from `OK` (0) to `ERROR` (2) within 600 ms.
* **Self-Hosted Runner Readiness:** The GitHub Actions workflow targets `[self-hosted, linux, hil-bench]` so the exact same pipeline can validate against physical USB/Serial/CAN hardware connected to a lab test bench.

---

## Repository Structure

```text
.
├── .github/workflows/hil_ci.yml   # Self-hosted CI pipeline (build + HIL fault-injection)
├── docker/Dockerfile              # Multi-stage ROS 2 Jazzy build & runtime image
├── docker-compose.yml             # One-command local deployment (bridge + watchdog)
└── src/
    ├── hw_telemetry_bridge/       # Python node publishing telemetry (supports fault injection)
    ├── system_watchdog_cpp/       # C++ node monitoring heartbeat (>250ms) & thermal (>85°C)
    └── hil_validation_tests/      # Automated launch_testing integration & timing assertions
```

---

## Quickstart

### 1. Run the full stack locally (Docker Compose)
```bash
docker compose up --build
```

### 2. Inspect live diagnostics (in a second terminal)
```bash
docker exec -it hil_system_watchdog bash -c \
  "source /opt/ros/jazzy/setup.bash && ros2 topic echo /diagnostics"
```

### 3. Trigger a manual fault injection (simulate sensor dropout)
```bash
docker exec -it hil_telemetry_bridge bash -c \
  "source /opt/ros/jazzy/setup.bash && ros2 param set /telemetry_bridge fault_inject true"
```
*Expected result:* Within 250 ms, `/diagnostics` switches from `level: 0 (Nominal)` to `level: 2 (Telemetry timeout (>250ms))`. Set `fault_inject false` to recover.

### 4. Run the automated HIL test suite
```bash
docker build -f docker/Dockerfile -t ros2-hil-watchdog:local .
docker run --rm ros2-hil-watchdog:local bash -c \
  "source /opt/ros/jazzy/setup.bash && \
   source /ros2_ws/install/setup.bash && \
   colcon test --packages-select hil_validation_tests && \
   colcon test-result --verbose"
```

---

## Lab Operations & Commissioning (SOP)

### Pre-Flight Checklist (Self-Hosted HIL Bench)
1. **Runner Service:** Verify the GitHub Actions runner is active (`sudo ./svc.sh status` in the runner directory).
2. **Docker Permissions:** Ensure the runner user is in the `docker` group (`groups $USER`).
3. **Hardware Permissions (when using physical MCU):** Verify the user is in the `dialout` group and the device is mapped via `/dev/ttyUSB*` or `/dev/ttyACM*` in `docker-compose.yml`.

### Troubleshooting

| Symptom | Likely Cause | Fix |
| :--- | :--- | :--- |
| Watchdog stays in `WARN` ("Waiting for initial telemetry") | Bridge not running or `ROS_DOMAIN_ID` mismatch | Check `docker ps` and verify both containers share `network_mode: host` and the same `ROS_DOMAIN_ID`. |
| `colcon test` fails on timeout assertion | Host CPU overloaded during container startup | Re-run with `--event-handlers console_direct+` to inspect exact detection latency in ms. |
| CI job stays queued on GitHub | Self-hosted runner offline or missing labels | Confirm runner is online in *Repo Settings → Actions → Runners* with labels `self-hosted`, `linux`, `hil-bench`. |

---

## Roadmap
- [ ] Connect physical AVR/ESP32 UART telemetry stream (`mock_mode:=false`)
- [ ] Add `systemd` unit file for automatic stack startup on robot onboard PCs
- [ ] Extend watchdog to monitor host CPU temperature and disk usage

---

## System Logic & Validation Flow

### Watchdog State Machine
```mermaid
stateDiagram-v2
    [*] --> WARN: Node Startup
    WARN --> OK: First /robot/telemetry received
    OK --> ERROR: Timeout > 250 ms
    OK --> ERROR: Temp > 85.0 °C
    ERROR --> OK: Valid telemetry restored (< 250 ms & <= 85 °C)
```

### CI Fault-Injection Sequence
```mermaid
sequenceDiagram
    participant Test as launch_testing (CI)
    participant Bridge as hw_telemetry_bridge (Py)
    participant WD as system_watchdog (C++)

    Bridge->>WD: /robot/telemetry (25 Hz)
    WD-->>Test: /diagnostics [OK (0)]
    Test->>Bridge: SetParameters (fault_inject=true)
    Note over Bridge: Stops publishing telemetry
    Note over WD: 250 ms timeout elapsed
    WD-->>Test: /diagnostics [ERROR (2)]
    Note over Test: Assert detection_ms < 600 ms (PASS)
```
