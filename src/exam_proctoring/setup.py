import os # Added
from glob import glob # Added
from setuptools import setup

package_name = 'exam_proctoring'

setup(
    name=package_name,
    version='0.0.1',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # --- ADDED THIS LINE ---
        (os.path.join('share', package_name, 'launch'), glob(os.path.join('launch', '*launch.[pxy][yma]*'))),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='student',
    maintainer_email='student@example.com',
    description='Distributed Smart Exam Proctoring System using ROS2',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'camera_node    = exam_proctoring.camera_node:main',
            'face_node      = exam_proctoring.face_node:main',
            'object_node    = exam_proctoring.object_node:main',
            'depth_node     = exam_proctoring.depth_node:main',
            'behavior_node  = exam_proctoring.behavior_node:main',
            'rule_node      = exam_proctoring.rule_node:main',
            'alert_node     = exam_proctoring.alert_node:main',
            'monitor_node   = exam_proctoring.monitor_node:main',
        ],
    },
)