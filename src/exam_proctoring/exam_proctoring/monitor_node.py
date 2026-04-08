import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from sensor_msgs.msg import Image
import json
import time


class SystemMonitorNode(Node):

    def __init__(self):
        super().__init__('system_monitor_node')

        # ===== System State Tracking =====
        self.status = {
            'camera':    {'active': False, 'last_time': 0, 'info': 'Waiting...'},
            'face':      {'active': False, 'last_time': 0, 'info': 'Waiting...'},
            'objects':   {'active': False, 'last_time': 0, 'info': 'Waiting...'},
            'depth':     {'active': False, 'last_time': 0, 'info': 'Waiting...'},
            'behavior':  {'active': False, 'last_time': 0, 'info': 'Waiting...'},
            'violation': {'active': False, 'last_time': 0, 'info': 'No violations'},
            'alert':     {'active': False, 'last_time': 0, 'info': 'No alerts'},
        }

        self.total_alerts = 0
        self.total_violations = 0
        self.start_time = time.time()

        # ===== Subscribers =====
        self.create_subscription(Image,  '/camera_frames',   self.camera_cb,   10)
        self.create_subscription(String, '/face_data',        self.face_cb,     10)
        self.create_subscription(String, '/object_data',      self.object_cb,   10)
        self.create_subscription(String, '/depth_data',       self.depth_cb,    10)
        self.create_subscription(String, '/behavior_state',   self.behavior_cb, 10)
        self.create_subscription(String, '/violation_event',  self.violation_cb,10)
        self.create_subscription(String, '/alert_status',     self.alert_cb,    10)

        # ===== Dashboard update every second =====
        self.timer = self.create_timer(1.0, self.display_dashboard)

        self.get_logger().info(' System Monitor Node is running')

    # ================= CALLBACKS =================

    def camera_cb(self, msg: Image):
        self.status['camera'].update({
            'active': True,
            'last_time': time.time(),
            'info': f'{msg.width}x{msg.height}'
        })

    def face_cb(self, msg: String):
        try:
            data = json.loads(msg.data)
            count = data.get('face_count', 0)

            self.status['face'].update({
                'active': True,
                'last_time': time.time(),
                'info': f"{count} face(s)" if count else "No face detected"
            })
        except:
            pass

    def object_cb(self, msg: String):
        try:
            data = json.loads(msg.data)
            prohibited = data.get('prohibited_objects', [])

            info = f" Prohibited: {[o.get('class_name') for o in prohibited]}" \
                if prohibited else " No violations"

            self.status['objects'].update({
                'active': True,
                'last_time': time.time(),
                'info': info
            })
        except:
            pass

    def depth_cb(self, msg: String):
        try:
            data = json.loads(msg.data)
            dist = data.get('primary_distance', -1)

            info = f"{dist:.2f} m" if dist > 0 else "Unknown"

            self.status['depth'].update({
                'active': True,
                'last_time': time.time(),
                'info': info
            })
        except:
            pass

    def behavior_cb(self, msg: String):
        try:
            data = json.loads(msg.data)
            behaviors = data.get('behaviors', [])

            info = f" {behaviors}" if behaviors else "Normal"

            self.status['behavior'].update({
                'active': True,
                'last_time': time.time(),
                'info': info
            })
        except:
            pass

    def violation_cb(self, msg: String):
        try:
            data = json.loads(msg.data)
            self.total_violations += 1

            self.status['violation'].update({
                'active': True,
                'last_time': time.time(),
                'info': f"Violation #{data.get('violation_id')}"
            })
        except:
            pass

    def alert_cb(self, msg: String):
        try:
            data = json.loads(msg.data)
            self.total_alerts += 1

            self.status['alert'].update({
                'active': True,
                'last_time': time.time(),
                'info': f"Alert #{data.get('alert_id')} | Total={self.total_alerts}"
            })
        except:
            pass

    # ================= DASHBOARD =================

    def display_dashboard(self):
        now = time.time()
        uptime = int(now - self.start_time)

        TIMEOUT = 3.0

        print("\n" + "="*55)
        print(f"🖥️  EXAM MONITOR | Uptime: {uptime}s")
        print("="*55)

        for key, value in self.status.items():
            alive = value['active'] and (now - value['last_time']) < TIMEOUT
            status_icon = "🟢" if alive else "🔴"
            print(f"{status_icon} {key.upper():<10} : {value['info']}")

        print("-"*55)
        print(f"Violations: {self.total_violations} | Alerts: {self.total_alerts}")
        print("="*55)