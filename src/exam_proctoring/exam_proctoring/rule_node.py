"""
Node 6: Rule Evaluation Node
------------------------------
Responsibility: Decide if a violation occurred based on specific rules
Subscribe: /behavior_state
Publish:   /violation_event (std_msgs/String in JSON format)
Service:   /check_violation (Receives behavior_state and returns violation decision)

Rules:
  Rule 1: If no face > 3 seconds → VIOLATION
  Rule 2: If a prohibited object is found → VIOLATION
  Rule 3: If an unusual distance is detected → WARNING
  Rule 4: If more than one face is detected → VIOLATION

ROS2 vs ROS1:
  - ROS2: services use srv files + rclpy.Service
  - ROS1: services use rospy.Service (same concept)
  (Here we use std_srvs/Trigger as a simple service)
"""

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from std_srvs.srv import Trigger
import json
import time


class RuleEvaluationNode(Node):

    def __init__(self):
        super().__init__('rule_evaluation_node')

        # ===== Parameters =====
        self.declare_parameter('no_face_violation_sec',    3.0)
        self.declare_parameter('object_violation_sec',     0.5)
        self.declare_parameter('multi_face_violation',     True)
        self.declare_parameter('unusual_dist_violation',   False)

        self.no_face_limit      = self.get_parameter('no_face_violation_sec').value
        self.object_limit       = self.get_parameter('object_violation_sec').value
        self.multi_face_rule    = self.get_parameter('multi_face_violation').value
        self.dist_rule          = self.get_parameter('unusual_dist_violation').value

        # ===== State =====
        self.latest_behavior   = {}
        self.violation_counter = 0

        # ===== Subscriber =====
        self.sub_behavior = self.create_subscription(
            String, '/behavior_state', self.behavior_callback, 10)

        # ===== Publisher =====
        self.pub_violation = self.create_publisher(String, '/violation_event', 10)

        # ===== Service /check_violation =====
        # Any other node can call this service to verify a violation status
        self.srv = self.create_service(
            Trigger, '/check_violation', self.check_violation_service)

        self.get_logger().info('✅ Rule Evaluation Node running | service=/check_violation')

    def behavior_callback(self, msg: String):
        try:
            self.latest_behavior = json.loads(msg.data)
        except json.JSONDecodeError:
            return

        violations = self.evaluate_rules(self.latest_behavior)

        if violations:
            self.violation_counter += 1
            event = {
                'violation_id':     self.violation_counter,
                'timestamp':        time.time(),
                'violations':       violations,
                'severity':         self.latest_behavior.get('severity', 'low'),
                'behaviors':        self.latest_behavior.get('behaviors', []),
                'prohibited_objs':  self.latest_behavior.get('prohibited_objects', []),
            }
            out_msg = String()
            out_msg.data = json.dumps(event)
            self.pub_violation.publish(out_msg)

            self.get_logger().error(
                f'🚨 VIOLATION #{self.violation_counter} | rules={violations}'
            )

    def evaluate_rules(self, behavior: dict) -> list:
        """Applies rules and returns a list of violations"""
        violations = []

        # Rule 1: No face for a long duration
        no_face_dur = behavior.get('no_face_duration', 0.0)
        if not behavior.get('face_detected', True) and no_face_dur >= self.no_face_limit:
            violations.append({
                'rule':    'NO_FACE_TIMEOUT',
                'detail':  f'Face not visible for {no_face_dur:.1f}s',
                'level':   'high'
            })

        # Rule 2: Prohibited object usage
        objs = behavior.get('prohibited_objects', [])
        obj_dur = behavior.get('object_duration', 0.0)
        if objs and obj_dur >= self.object_limit:
            violations.append({
                'rule':    'PROHIBITED_OBJECT',
                'detail':  f'Prohibited item detected: {objs}',
                'level':   'high'
            })

        # Rule 3: Multiple faces detected
        if self.multi_face_rule and behavior.get('face_count', 0) > 1:
            violations.append({
                'rule':    'MULTIPLE_FACES',
                'detail':  f"{behavior.get('face_count')} faces in frame",
                'level':   'medium'
            })

        # Rule 4: Unusual distance (Warning only)
        if self.dist_rule and behavior.get('unusual_distance', False):
            violations.append({
                'rule':    'UNUSUAL_DISTANCE',
                'detail':  'Abnormal distance detected',
                'level':   'low'
            })

        return violations

    def check_violation_service(self, request, response):
        """
        Service handler for /check_violation
        Other nodes can ask: Is there a violation occurring right now?
        """
        violations = self.evaluate_rules(self.latest_behavior)
        response.success = len(violations) > 0
        response.message = json.dumps(violations) if violations else 'No violations detected'
        return response


def main(args=None):
    rclpy.init(args=args)
    node = RuleEvaluationNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()