"""
Launch File — يشغّل كل الـ 8 nodes دفعة واحدة
تشغيل: ros2 launch exam_proctoring proctoring_launch.py

بارامترات:
  camera_source : 0 = كاميرا الـ laptop, أو مسار فيديو مثل: /path/to/video.mp4
  frame_rate    : عدد الفريمات في الثانية
"""

from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration


def generate_launch_description():

    # ===== Arguments =====
    camera_src_arg = DeclareLaunchArgument(
        'camera_source',
        default_value='0',
        description='0 = laptop camera | /path/video.mp4 = video file'
    )
    frame_rate_arg = DeclareLaunchArgument(
        'frame_rate',
        default_value='10.0',
        description='Frames per second (minimum 5)'
    )

    camera_source = LaunchConfiguration('camera_source')
    frame_rate    = LaunchConfiguration('frame_rate')

    # ===== Nodes =====

    camera_node = Node(
        package='exam_proctoring',
        executable='camera_node',
        name='camera_stream_node',
        output='screen',
        parameters=[{
            'camera_source': camera_source,
            'frame_rate':    frame_rate,
        }]
    )

    face_node = Node(
        package='exam_proctoring',
        executable='face_node',
        name='face_detection_node',
        output='screen',
        parameters=[{
            'scale_factor':  1.1,
            'min_neighbors': 5,
        }]
    )

    object_node = Node(
        package='exam_proctoring',
        executable='object_node',
        name='object_detection_node',
        output='screen',
        parameters=[{
            'confidence_threshold': 0.45,
            'model_path':           'yolov8n.pt',
        }]
    )

    depth_node = Node(
        package='exam_proctoring',
        executable='depth_node',
        name='depth_estimation_node',
        output='screen',
        parameters=[{
            'depth_threshold':   1.5,
            'focal_length':      600.0,
            'known_face_width':  0.15,
        }]
    )

    behavior_node = Node(
        package='exam_proctoring',
        executable='behavior_node',
        name='behavior_analysis_node',
        output='screen',
        parameters=[{
            'attention_threshold': 3.0,
        }]
    )

    rule_node = Node(
        package='exam_proctoring',
        executable='rule_node',
        name='rule_evaluation_node',
        output='screen',
        parameters=[{
            'no_face_violation_sec':  3.0,
            'object_violation_sec':   0.5,
            'multi_face_violation':   True,
            'unusual_dist_violation': False,
        }]
    )

    alert_node = Node(
        package='exam_proctoring',
        executable='alert_node',
        name='alert_action_node',
        output='screen',
        parameters=[{
            'alert_level':  'medium',
            'log_to_file':  True,
        }]
    )

    monitor_node = Node(
        package='exam_proctoring',
        executable='monitor_node',
        name='system_monitor_node',
        output='screen',
    )

    return LaunchDescription([
        camera_src_arg,
        frame_rate_arg,
        camera_node,
        face_node,
        object_node,
        depth_node,
        behavior_node,
        rule_node,
        alert_node,
        monitor_node,
    ])
