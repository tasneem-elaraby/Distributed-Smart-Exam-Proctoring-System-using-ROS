"""
Node 1: Camera Stream Node
--------------------------
Responsibility: Capture frames from a camera or video file and publish them to the topic /camera_frames
ROS2 vs ROS1: In ROS2 we use rclpy + sensor_msgs/Image
               In ROS1 we used rospy + sensor_msgs/Image
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2


class CameraStreamNode(Node):

    def __init__(self):
        super().__init__('camera_stream_node')

        # ===== Parameters =====
        # camera_source: 0 = laptop camera, or a path to a video file
        self.declare_parameter('camera_source', 0)
        self.declare_parameter('frame_rate', 10.0)

        camera_source = self.get_parameter('camera_source').value
        frame_rate    = self.get_parameter('frame_rate').value

        # If the source is a digit, treat as camera index; otherwise, treat as video path string
        try:
            camera_source = int(camera_source)
        except (ValueError, TypeError):
            pass  # Keep as string (video path)

        # ===== Publisher =====
        self.publisher_ = self.create_publisher(Image, '/camera_frames', 10)

        # ===== OpenCV & CvBridge =====
        self.bridge = CvBridge()
        self.cap    = cv2.VideoCapture(camera_source)

        if not self.cap.isOpened():
            self.get_logger().error(f'❌ Unable to open source: {camera_source}')
            return

        self.get_logger().info(f'✅ Camera Node started | source={camera_source} | fps={frame_rate}')

        # ===== Timer =====
        period = 1.0 / frame_rate
        self.timer = self.create_timer(period, self.timer_callback)

    def timer_callback(self):
        ret, frame = self.cap.read()

        if not ret:
            self.get_logger().warn('⚠️ No frame captured — either video ended or camera is disconnected')
            return

        # Convert the frame from OpenCV (BGR) to a ROS Image message
        msg = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
        msg.header.stamp    = self.get_clock().now().to_msg()
        msg.header.frame_id = 'camera_frame'

        self.publisher_.publish(msg)

    def destroy_node(self):
        if self.cap.isOpened():
            self.cap.release()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = CameraStreamNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()