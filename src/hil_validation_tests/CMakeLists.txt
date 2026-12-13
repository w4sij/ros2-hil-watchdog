cmake_minimum_required(VERSION 3.8)
project(hil_validation_tests)

find_package(ament_cmake REQUIRED)

if(BUILD_TESTING)
  find_package(launch_testing_ament_cmake REQUIRED)
  add_launch_test(test/test_hil_watchdog.py)
endif()

ament_package()
