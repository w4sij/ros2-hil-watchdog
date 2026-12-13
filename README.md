# ROS 2 HIL Telemetry & Watchdog Pipeline

[![ROS 2 HIL CI](https://github.com/w4sij/ros2-hil-watchdog/actions/workflows/hil_ci.yml/badge.svg)](https://github.com/w4sij/ros2-hil-watchdog/actions/workflows/hil_ci.yml)

Containerized **ROS 2** telemetry and diagnostics pipeline combining a **Python** hardware bridge (`hw_telemetry_bridge`) with a low-latency **C++** watchdog (`system_watchdog_cpp`) and automated `launch_testing` fault-injection validation (`hil_validation_tests`), executed on a **self-hosted GitHub Actions runner**.
