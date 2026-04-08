"""
Node 7: Alert Action Node
--------------------------
Responsibility: Execute alerts when a violation occurs
Subscribe: /violation_event
Publish:   /alert_status (std_msgs/String)
Action Server: /alert_action (Uses SimpleActionServer simulation)

Alert Levels:
  LOW    → Print warning to the terminal
  MEDIUM → Print + Record in log file
  HIGH   → Print + Record + Display on screen (simulation)

Note: ROS2 Actions use action files (.action).
      A simple simulation is used here because the task doesn't require a custom action type,
      but the code demonstrates the logic.

ROS2 vs ROS1:
  - ROS2: rclpy.action.ActionServer, Goal/Result/Feedback
  - ROS1: actionlib.SimpleActionServer
"""

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import json
import time
import os


ALERT_LOG_FILE = '/tmp/exam_proctoring_alerts.log'


class AlertActionNode(Node):

    def __init__(self):
        super().__init__('alert_action_node')

        # ===== Parameters =====
        self.declare_parameter('alert_level', 'medium')  # low / medium / high
        self.declare_parameter('log_to_file',  True)

        self.alert_level   = self.get_parameter('alert_level').value
        self.log_to_file   = self.get_parameter('log_to_file').value

        self.alert_counter = 0

        # ===== Subscriber =====
        self.sub = self.create_subscription(
            String, '/violation_event', self.violation_callback, 10)

        # ===== Publisher =====
        self.pub_status = self.create_publisher(String, '/alert_status', 10)

        # ===== Init log file =====
        if self.log_to_file:
            with open(ALERT_LOG_FILE, 'w') as f:
                f.write('=== Exam Proctoring Alert Log ===\n')
                f.write(f'Started: {time.strftime("%Y-%m-%d %H:%M:%S")}\n\n')

        self.get_logger().info(
            f'✅ Alert Action Node running | level={self.alert_level} | log={ALERT_LOG_FILE}'
        )

    def violation_callback(self, msg: String):
        try:
            event = json.loads(msg.data)
        except json.JSONDecodeError:
            return

        self.alert_counter += 1
        self.execute_alert(event)

    def execute_alert(self, event: dict):
        """
        Simulation of an Alert Action Server.
        In a real ROS2 implementation, this would be an ActionServer with Goal/Feedback/Result.
        """
        violation_id = event.get('violation_id', self.alert_counter)
        severity     = event.get('severity', 'low')
        violations   = event.get('violations', [])
        timestamp    = time.strftime('%H:%M:%S', time.localtime(event.get('timestamp', time.time())))

        # ── Determine Alert Level ──
        effective_level = severity  # Use severity as the alert level

        # ── Execute Alert ──
        alert_msg = (
            f"\n{'='*50}\n"
            f"🚨 ALERT #{violation_id} | {timestamp}\n"
            f"   Severity: {effective_level.upper()}\n"
        )
        for v in violations:
            alert_msg += f"   ⚠️  [{v.get('rule')}] {v.get('detail')}\n"
        alert_msg += '='*50

        # Always print to terminal
        self.get_logger().error(alert_msg)

        # Log to file
        if self.log_to_file:
            self._write_to_log(alert_msg)

        # Publish status
        status = {
            'alert_id':      violation_id,
            'level':         effective_level,
            'timestamp':     timestamp,
            'action_taken':  self._get_action_description(effective_level),
            'violations':    violations,
            'total_alerts':  self.alert_counter,
        }
        out_msg = String()
        out_msg.data = json.dumps(status)
        self.pub_status.publish(out_msg)

    def _get_action_description(self, level: str) -> str:
        actions = {
            'none':   'No action',
            'low':    'Logged warning',
            'medium': 'Logged warning + notified supervisor (simulated)',
            'high':   'Logged warning + notified supervisor + flagged student (simulated)',
        }
        return actions.get(level, 'Logged warning')

    def _write_to_log(self, message: str):
        try:
            with open(ALERT_LOG_FILE, 'a') as f:
                f.write(message + '\n')
        except IOError as e:
            self.get_logger().error(f'Unable to write to log file: {e}')


def main(args=None):
    rclpy.init(args=args)
    node = AlertActionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()