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
        parameters=[{'mock_mode': True, 'fault_inject': False, 'temp_offset': 0.0}],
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
        self.latest_msg = ''
        self.sub = self.node.create_subscription(
            DiagnosticArray, '/diagnostics', self._diag_cb, 10
        )
        self.param_client = self.node.create_client(
            SetParameters, '/telemetry_bridge/set_parameters'
        )
        self.assertTrue(self.param_client.wait_for_service(timeout_sec=3.0))

    def tearDown(self):
        self.node.destroy_node()

    def _diag_cb(self, msg):
        if msg.status:
            self.latest_level = _level_to_int(msg.status[0].level)
            self.latest_msg = msg.status[0].message

    def _wait_for_level(self, target_level, timeout_sec=2.0):
        t0 = time.monotonic()
        deadline = t0 + timeout_sec
        while time.monotonic() < deadline and self.latest_level != target_level:
            rclpy.spin_once(self.node, timeout_sec=0.02)
        return (time.monotonic() - t0) * 1000.0

    def _set_bridge_param(self, name, value):
        req = SetParameters.Request()
        if isinstance(value, bool):
            pv = ParameterValue(type=ParameterType.PARAMETER_BOOL, bool_value=value)
        else:
            pv = ParameterValue(type=ParameterType.PARAMETER_DOUBLE, double_value=float(value))
        req.parameters = [Parameter(name=name, value=pv)]
        future = self.param_client.call_async(req)
        rclpy.spin_until_future_complete(self.node, future, timeout_sec=2.0)

    def test_01_dropout_and_recovery(self):
        self._wait_for_level(0, timeout_sec=4.0)
        self.assertEqual(self.latest_level, 0, 'Watchdog did not reach OK state')

        self._set_bridge_param('fault_inject', True)
        detection_ms = self._wait_for_level(2, timeout_sec=1.0)
        self.assertEqual(self.latest_level, 2, 'Watchdog did not trigger ERROR on dropout')
        self.assertLess(detection_ms, 600.0, f'Dropout detection too slow: {detection_ms:.1f} ms')

        self._set_bridge_param('fault_inject', False)
        self._wait_for_level(0, timeout_sec=1.0)
        self.assertEqual(self.latest_level, 0, 'Watchdog did not recover to OK after dropout')

    def test_02_thermal_threshold_and_recovery(self):
        self._wait_for_level(0, timeout_sec=2.0)
        self.assertEqual(self.latest_level, 0)

        self._set_bridge_param('temp_offset', 50.0)
        detection_ms = self._wait_for_level(2, timeout_sec=1.0)
        self.assertEqual(self.latest_level, 2, 'Watchdog did not trigger ERROR on thermal spike')
        self.assertIn('Thermal', self.latest_msg)
        self.assertLess(detection_ms, 600.0, f'Thermal detection too slow: {detection_ms:.1f} ms')

        self._set_bridge_param('temp_offset', 0.0)
        self._wait_for_level(0, timeout_sec=1.0)
        self.assertEqual(self.latest_level, 0, 'Watchdog did not recover to OK after thermal fault')
