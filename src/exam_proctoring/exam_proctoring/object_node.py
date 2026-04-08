"""
Node 3: Object Detection Node
------------------------------
Responsibility: Detect prohibited devices (mobile, book) using YOLOv8
Subscribe: /camera_frames
Publish:   /object_data (std_msgs/String in JSON format)

ROS2 vs ROS1:
  - ROS2: rclpy + ament build system
  - ROS1: rospy + catkin build system
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge
import json

# YOLO from ultralytics library
try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False


# Prohibited classes in COCO dataset (used by YOLOv8)
PROHIBITED_CLASSES = {
    67: 'cell phone',
    73: 'book',
    63: 'laptop',
    76: 'remote',
}


class ObjectDetectionNode(Node):

    def __init__(self):
        super().__init__('object_detection_node')

        # ===== Parameters =====
        self.declare_parameter('confidence_threshold', 0.45)
        self.declare_parameter('model_path', 'yolov8n.pt')  # nano = fastest

        self.conf_threshold = self.get_parameter('confidence_threshold').value
        model_path          = self.get_parameter('model_path').value

        # ===== Load YOLO =====
        if YOLO_AVAILABLE:
            try:
                self.model = YOLO(model_path)
                self.get_logger().info(f'✅ YOLO model loaded: {model_path}')
            except Exception as e:
                self.get_logger().error(f'❌ Failed to load YOLO: {e}')
                self.model = None
        else:
            self.get_logger().warn('⚠️ ultralytics not installed — running in mock mode')
            self.model = None

        # ===== Bridge =====
        self.bridge = CvBridge()

        # ===== Subscriber =====
        self.subscription = self.create_subscription(
            Image,
            '/camera_frames',
            self.image_callback,
            10
        )

        # ===== Publisher =====
        self.publisher_ = self.create_publisher(String, '/object_data', 10)

        self.get_logger().info('✅ Object Detection Node is running (YOLOv8)')

    def image_callback(self, msg: Image):
        frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')

        detected_objects = []

        if self.model is not None:
            results = self.model(frame, conf=self.conf_threshold, verbose=False)

            for result in results:
                for box in result.boxes:
                    class_id   = int(box.cls[0])
                    class_name = self.model.names[class_id]
                    confidence = float(box.conf[0])
                    x1, y1, x2, y2 = [int(v) for v in box.xyxy[0]]

                    # Is it a prohibited object?
                    is_prohibited = (
                        class_id in PROHIBITED_CLASSES or
                        any(p in class_name.lower() for p in ['phone', 'book', 'laptop', 'cell'])
                    )

                    obj = {
                        'class_id':     class_id,
                        'class_name':   class_name,
                        'confidence':   round(confidence, 3),
                        'bbox':         [x1, y1, x2, y2],
                        'is_prohibited': is_prohibited
                    }
                    detected_objects.append(obj)
        else:
            # Mock mode — if YOLO is unavailable
            detected_objects = []

        prohibited = [o for o in detected_objects if o['is_prohibited']]

        data = {
            'total_objects':      len(detected_objects),
            'prohibited_count':   len(prohibited),
            'prohibited_objects': prohibited,
            'all_objects':        detected_objects,
            'violation_detected': len(prohibited) > 0
        }

        out_msg = String()
        out_msg.data = json.dumps(data)
        self.publisher_.publish(out_msg)

        if prohibited:
            names = [o['class_name'] for o in prohibited]
            self.get_logger().warn(f'🚨 Prohibited object detected: {names}')
        else:
            self.get_logger().debug('✅ No prohibited objects detected')


def main(args=None):
    rclpy.init(args=args)
    node = ObjectDetectionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()