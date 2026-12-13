import time
import unittest
import launch
import launch_ros.actions
import launch_testing
import launch_testing.actions
import rclpy
from diagnostic_msgs.msg import DiagnosticArray
from rcl_interfaces.msg import Parameter, ParameterType, ParameterValue
from rcl_interfaces.srv import SetParameters


def generate_test_description():
    bridge = launch_ros.actions.Node(
        package='hw_telemetry_bridge',
        executable='telemetry_bridge',
        name='telemetry_bridge',
        parameters=[{'mock_mode': True, 'fault_inject': False}],
    )
    watchdog = launch_ros.actions.Node(
        package='system_watchdog_cpp',
        executable='watchdog_node',
        name='system_watchdog',
    )
    return launch.LaunchDescription([
        bridge,
        watchdog,
        launch_testing.actions.ReadyToTest(),
    ])


def _level_to_int(level):
    return int.from_bytes(level, 'big') if isinstance(level, bytes) else int(level)


class TestHilWatchdog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rclpy.init()

    @classmethod
    def tearDownClass(cls):
        rclpy.shutdown()

    def setUp(self):
        self.node = rclpy.create_node('hil_test_observer')
        self.latest_level = None
        self.sub = self.node.create_subscription(
            DiagnosticArray, '/diagnostics', self._diag_cb, 10
        )

    def tearDown(self):
        self.node.destroy_node()

    def _diag_cb(self, msg):
        if msg.status:
            self.latest_level = _level_to_int(msg.status[0].level)

    def test_01_nominal_then_fault_injection(self):
        deadline = time.monotonic() + 4.0
        while time.monotonic() < deadline and self.latest_level != 0:
            rclpy.spin_once(self.node, timeout_sec=0.05)
        self.assertEqual(self.latest_level, 0, 'Watchdog did not reach OK state')

        client = self.node.create_client(SetParameters, '/telemetry_bridge/set_parameters')
        self.assertTrue(client.wait_for_service(timeout_sec=3.0))

        req = SetParameters.Request()
        req.parameters = [Parameter(
            name='fault_inject',
            value=ParameterValue(type=ParameterType.PARAMETER_BOOL, bool_value=True),
        )]
        t_fault = time.monotonic()
        future = client.call_async(req)
        rclpy.spin_until_future_complete(self.node, future, timeout_sec=2.0)

        deadline = t_fault + 1.0
        while time.monotonic() < deadline and self.latest_level != 2:
            rclpy.spin_once(self.node, timeout_sec=0.02)
        detection_ms = (time.monotonic() - t_fault) * 1000.0

        self.assertEqual(self.latest_level, 2, 'Watchdog did not trigger ERROR on dropout')
        self.assertLess(detection_ms, 600.0, f'Detection too slow: {detection_ms:.1f} ms')
