import math
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32


class TelemetryBridge(Node):
    def __init__(self):
        super().__init__('telemetry_bridge')
        self.declare_parameter('mock_mode', True)
        self.declare_parameter('fault_inject', False)
        self.declare_parameter('publish_rate_hz', 25.0)
        self.declare_parameter('temp_offset', 0.0)

        rate = self.get_parameter('publish_rate_hz').value
        self.pub = self.create_publisher(Float32, '/robot/telemetry', 10)
        self.t = 0.0
        self.timer = self.create_timer(1.0 / rate, self.on_timer)
        self.get_logger().info('TelemetryBridge started (mock_mode=True)')

    def on_timer(self):
        if self.get_parameter('fault_inject').value:
            return
        offset = float(self.get_parameter('temp_offset').value)
        msg = Float32()
        msg.data = 42.0 + 2.5 * math.sin(self.t) + offset
        self.pub.publish(msg)
        self.t += 0.04


def main(args=None):
    rclpy.init(args=args)
    node = TelemetryBridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
