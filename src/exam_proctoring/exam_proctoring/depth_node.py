"""
Node 4: Depth Estimation Node
------------------------------
Responsibility: Estimate distance (Depth) from a standard (Monocular) camera
Subscribe: /camera_frames
Publish:   /depth_data (std_msgs/String in JSON format)

Method: Using the size of the face/object in the frame as a measure of distance.
         Larger object = Closer
         Smaller object = Farther

ROS2 vs ROS1:
  - ROS2: QoS, lifecycle nodes
  - ROS1: simple queue_size
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge
import cv2
import json
import numpy as np


class DepthEstimationNode(Node):

    def __init__(self):
        super().__init__('depth_estimation_node')

        # ===== Parameters =====
        self.declare_parameter('depth_threshold', 1.5)   # Meters — closer than this is suspicious
        self.declare_parameter('focal_length',    600.0) # Pixels (approximate for standard cameras)
        self.declare_parameter('known_face_width', 0.15) # 15 cm = Average real face width

        self.depth_threshold  = self.get_parameter('depth_threshold').value
        self.focal_length     = self.get_parameter('focal_length').value
        self.known_face_width = self.get_parameter('known_face_width').value

        # ===== Haar Cascade for Face Detection to calculate Depth =====
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.face_cascade = cv2.CascadeClassifier(cascade_path)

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
        self.publisher_ = self.create_publisher(String, '/depth_data', 10)

        self.get_logger().info('✅ Depth Estimation Node started')

    def estimate_distance(self, face_width_pixels: float) -> float:
        """
        Distance Formula:
        distance = (known_width × focal_length) / pixel_width
        """
        if face_width_pixels <= 0:
            return -1.0
        distance = (self.known_face_width * self.focal_length) / face_width_pixels
        return round(distance, 3)

    def analyze_frame_brightness(self, frame) -> str:
        """Analyze frame brightness as an additional environmental indicator"""
        gray      = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        mean_val  = np.mean(gray)
        if mean_val < 60:
            return 'dark'
        elif mean_val > 200:
            return 'bright'
        return 'normal'

    def image_callback(self, msg: Image):
        frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        faces = self.face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
        )

        depth_readings = []
        primary_distance = -1.0
        too_close = False
        too_far   = False

        for (x, y, w, h) in faces:
            dist = self.estimate_distance(float(w))
            depth_readings.append({
                'face_bbox':  [int(x), int(y), int(w), int(h)],
                'distance_m': dist,
                'status':     self._classify_distance(dist)
            })

        if depth_readings:
            primary_distance = depth_readings[0]['distance_m']
            too_close = primary_distance > 0 and primary_distance < 0.5
            too_far   = primary_distance > 0 and primary_distance > self.depth_threshold * 2

        lighting = self.analyze_frame_brightness(frame)

        data = {
            'face_count':       len(depth_readings),
            'primary_distance': primary_distance,   # In meters
            'depth_readings':   depth_readings,
            'too_close':        too_close,
            'too_far':          too_far,
            'unusual_distance': too_close or too_far,
            'depth_threshold':  self.depth_threshold,
            'lighting':         lighting
        }

        out_msg = String()
        out_msg.data = json.dumps(data)
        self.publisher_.publish(out_msg)

        if primary_distance > 0:
            self.get_logger().debug(
                f'📏 Distance: {primary_distance:.2f}m | lighting={lighting}'
            )

    def _classify_distance(self, dist: float) -> str:
        if dist < 0:
            return 'unknown'
        if dist < 0.5:
            return 'too_close'
        if dist < self.depth_threshold:
            return 'normal'
        return 'far'


def main(args=None):
    rclpy.init(args=args)
    node = DepthEstimationNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()