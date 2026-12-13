#include <chrono>
#include <memory>
#include "rclcpp/rclcpp.hpp"
#include "std_msgs/msg/float32.hpp"
#include "diagnostic_msgs/msg/diagnostic_array.hpp"
#include "diagnostic_msgs/msg/diagnostic_status.hpp"

using namespace std::chrono_literals;

class SystemWatchdog : public rclcpp::Node {
public:
  SystemWatchdog() : Node("system_watchdog"), has_received_(false) {
    sub_ = this->create_subscription<std_msgs::msg::Float32>(
      "/robot/telemetry", 10,
      [this](const std_msgs::msg::Float32::SharedPtr msg) {
        last_msg_time_ = this->now();
        last_temp_ = msg->data;
        has_received_ = true;
      });

    diag_pub_ = this->create_publisher<diagnostic_msgs::msg::DiagnosticArray>("/diagnostics", 10);
    timer_ = this->create_wall_timer(50ms, std::bind(&SystemWatchdog::check_health, this));
  }

private:
  void check_health() {
    diagnostic_msgs::msg::DiagnosticArray array_msg;
    array_msg.header.stamp = this->now();

    diagnostic_msgs::msg::DiagnosticStatus status;
    status.name = "robot_telemetry_watchdog";
    status.hardware_id = "hil_bench_01";

    if (!has_received_) {
      status.level = diagnostic_msgs::msg::DiagnosticStatus::WARN;
      status.message = "Waiting for initial telemetry";
    } else {
      const double age_sec = (this->now() - last_msg_time_).seconds();
      if (age_sec > 0.25) {
        status.level = diagnostic_msgs::msg::DiagnosticStatus::ERROR;
        status.message = "Telemetry timeout (>250ms)";
      } else if (last_temp_ > 85.0f) {
        status.level = diagnostic_msgs::msg::DiagnosticStatus::ERROR;
        status.message = "Thermal threshold exceeded";
      } else {
        status.level = diagnostic_msgs::msg::DiagnosticStatus::OK;
        status.message = "Nominal";
      }
    }

    array_msg.status.push_back(status);
    diag_pub_->publish(array_msg);
  }

  rclcpp::Subscription<std_msgs::msg::Float32>::SharedPtr sub_;
  rclcpp::Publisher<diagnostic_msgs::msg::DiagnosticArray>::SharedPtr diag_pub_;
  rclcpp::TimerBase::SharedPtr timer_;
  rclcpp::Time last_msg_time_;
  float last_temp_{0.0f};
  bool has_received_;
};

int main(int argc, char ** argv) {
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<SystemWatchdog>());
  rclcpp::shutdown();
  return 0;
}
