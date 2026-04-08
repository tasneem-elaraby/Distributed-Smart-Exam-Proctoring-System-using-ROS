"""
Node 2: Face Detection Node
----------------------------
Responsibility: Detect faces using Haar Cascade
Subscribe: /camera_frames
Publish:   /face_data (std_msgs/String in JSON format)

ROS2 vs ROS1:
  - ROS2: rclpy, QoS profiles
  - ROS1: rospy, queue_size
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge
import cv2
import json


class FaceDetectionNode(Node):

    def __init__(self):
        super().__init__('face_detection_node')

        # ===== Parameters =====
        self.declare_parameter('scale_factor',  1.1)
        self.declare_parameter('min_neighbors', 5)

        self.scale_factor  = self.get_parameter('scale_factor').value
        self.min_neighbors = self.get_parameter('min_neighbors').value

        # ===== Haar Cascade =====
        # Included automatically with OpenCV
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.face_cascade = cv2.CascadeClassifier(cascade_path)

        if self.face_cascade.empty():
            self.get_logger().error('❌ Could not find Haar Cascade file!')
            return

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
        self.publisher_ = self.create_publisher(String, '/face_data', 10)

        self.get_logger().info('✅ Face Detection Node is running (Haar Cascade)')

    def image_callback(self, msg: Image):
        # Convert ROS Image to OpenCV format
        frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Detect faces
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=self.scale_factor,
            minNeighbors=self.min_neighbors,
            minSize=(30, 30)
        )

        # Convert results to a serializable list
        face_list = []
        for (x, y, w, h) in faces:
            face_list.append({'x': int(x), 'y': int(y), 'w': int(w), 'h': int(h)})

        # Send as JSON string
        data = {
            'face_count': len(face_list),
            'faces':      face_list,
            'face_detected': len(face_list) > 0
        }

        out_msg = String()
        out_msg.data = json.dumps(data)
        self.publisher_.publish(out_msg)

        if len(face_list) > 0:
            self.get_logger().debug(f'👤 Detected {len(face_list)} face(s)')
        else:
            self.get_logger().debug('🚫 No face in frame')


def main(args=None):
    rclpy.init(args=args)
    node = FaceDetectionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()