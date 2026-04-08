# 🎓 Distributed Smart Exam Proctoring System
## نظام مراقبة امتحانات ذكي موزع باستخدام ROS2

---

## 📋 المحتويات

```
exam_proctoring/
├── exam_proctoring/
│   ├── camera_node.py     # Node 1: التقاط الكاميرا
│   ├── face_node.py       # Node 2: كشف الوجوه (Haar Cascade)
│   ├── object_node.py     # Node 3: كشف الأجهزة المحظورة (YOLO)
│   ├── depth_node.py      # Node 4: تقدير العمق
│   ├── behavior_node.py   # Node 5: تحليل السلوك
│   ├── rule_node.py       # Node 6: تقييم القواعد + Service
│   ├── alert_node.py      # Node 7: نظام التحذيرات + Action
│   └── monitor_node.py    # Node 8: مراقبة النظام
├── launch/
│   └── proctoring_launch.py   # تشغيل الكل دفعة واحدة
├── package.xml
├── setup.py
└── README.md
```

---

## 🗺️ معمارية النظام

```
┌─────────────────────────────────────────────────────────────┐
│                    DATA FLOW                                │
│                                                             │
│  [Camera] ──/camera_frames──→ [Face Detection]             │
│     │                              │ /face_data             │
│     │       ──────────────────────→ [Behavior Analysis]    │
│     │──/camera_frames──→ [Object Detection]                │
│     │                              │ /object_data           │
│     │       ──────────────────────→ [Behavior Analysis]    │
│     │──/camera_frames──→ [Depth Estimation]                │
│                                   │ /depth_data             │
│                    ───────────────→ [Behavior Analysis]     │
│                                   │ /behavior_state         │
│                    ───────────────→ [Rule Evaluation]       │
│                                   │ /violation_event        │
│                    ───────────────→ [Alert Action]          │
│                                   │ /alert_status           │
│                    ───────────────→ [System Monitor]        │
└─────────────────────────────────────────────────────────────┘
```

---

## ⚙️ التثبيت

### 1. تثبيت المتطلبات
```bash
pip install opencv-python ultralytics cv_bridge
sudo apt install ros-humble-cv-bridge ros-humble-vision-msgs
```

### 2. بناء الـ Package
```bash
# انسخ المجلد في الـ workspace بتاعك
cp -r exam_proctoring ~/ros2_ws/src/

cd ~/ros2_ws
colcon build --packages-select exam_proctoring
source install/setup.bash
```

---

## 🚀 تشغيل النظام

### الطريقة 1: تشغيل الكل دفعة واحدة (الأسهل)
```bash
# كاميرا الـ laptop
ros2 launch exam_proctoring proctoring_launch.py

# فيديو محدد
ros2 launch exam_proctoring proctoring_launch.py camera_source:=/path/to/video.mp4
```

### الطريقة 2: تشغيل كل node لوحده
```bash
# Terminal 1
ros2 run exam_proctoring camera_node

# Terminal 2
ros2 run exam_proctoring face_node

# Terminal 3
ros2 run exam_proctoring object_node

# Terminal 4
ros2 run exam_proctoring depth_node

# Terminal 5
ros2 run exam_proctoring behavior_node

# Terminal 6
ros2 run exam_proctoring rule_node

# Terminal 7
ros2 run exam_proctoring alert_node

# Terminal 8
ros2 run exam_proctoring monitor_node
```

---

## 🔍 أوامر مفيدة للـ Debug

```bash
# شوف كل الـ topics
ros2 topic list

# استمع على topic معين
ros2 topic echo /face_data
ros2 topic echo /violation_event
ros2 topic echo /behavior_state

# اعرف معدل الإرسال
ros2 topic hz /camera_frames

# استدعي الـ service
ros2 service call /check_violation std_srvs/srv/Trigger {}

# شوف الـ nodes الشغالة
ros2 node list

# رسم الـ graph
rqt_graph
```

---

## 📡 الـ ROS Communication

| Topic              | Type                  | Publisher       | Subscriber(s)           |
|--------------------|----------------------|-----------------|-------------------------|
| /camera_frames     | sensor_msgs/Image    | camera_node     | face, object, depth     |
| /face_data         | std_msgs/String (JSON) | face_node     | behavior_node, monitor  |
| /object_data       | std_msgs/String (JSON) | object_node   | behavior_node, monitor  |
| /depth_data        | std_msgs/String (JSON) | depth_node    | behavior_node, monitor  |
| /behavior_state    | std_msgs/String (JSON) | behavior_node | rule_node, monitor      |
| /violation_event   | std_msgs/String (JSON) | rule_node     | alert_node, monitor     |
| /alert_status      | std_msgs/String (JSON) | alert_node    | monitor                 |

| Service            | Type              | Server       |
|--------------------|-------------------|--------------|
| /check_violation   | std_srvs/Trigger  | rule_node    |

---

## ⚖️ ROS1 vs ROS2 الفروق

| الموضوع         | ROS1                      | ROS2                         |
|-----------------|---------------------------|------------------------------|
| Init            | `rospy.init_node()`       | `rclpy.init()` + `Node()`    |
| Publisher       | `rospy.Publisher()`       | `self.create_publisher()`    |
| Subscriber      | `rospy.Subscriber()`      | `self.create_subscription()` |
| Service         | `rospy.Service()`         | `self.create_service()`      |
| Parameters      | `rospy.get_param()`       | `self.declare_parameter()`   |
| Spin            | `rospy.spin()`            | `rclpy.spin(node)`           |
| Build System    | `catkin`                  | `colcon` + `ament_python`    |
| Master          | `roscore` مطلوب           | مش مطلوب في ROS2             |
| QoS             | غير موجود                 | موجود (Reliability, Durability)|

---

## 🎯 شرح كل Node

### Node 1: Camera Stream
- التقاط فريمات من الكاميرا أو فيديو
- نشرها على `/camera_frames`
- بارامتر `camera_source`: 0 للكاميرا، مسار للفيديو

### Node 2: Face Detection
- Haar Cascade من OpenCV
- بيكتشف بوكسات الوجوه
- بيبعت JSON فيه `face_count` و `faces`

### Node 3: Object Detection
- YOLOv8 nano (أسرع model)
- بيكتشف: موبايل، كتاب، لابتوب
- بيبعت `prohibited_objects`

### Node 4: Depth Estimation
- بيحسب المسافة من حجم الوجه في الصورة
- معادلة: `distance = (real_width × focal) / pixel_width`
- بيكتشف لو الطالب قريب أو بعيد جداً

### Node 5: Behavior Analysis
- بيدمج face + object + depth
- بيكتشف: no_face, object_usage, unusual_distance
- بيحسب severity: none/low/medium/high

### Node 6: Rule Evaluation
- بيطبق قواعد محددة على السلوك
- بيوفر `/check_violation` service
- بيبعت `violation_event` لو في مخالفة

### Node 7: Alert Action
- بيستقبل المخالفات وينفّذ تحذيرات
- بيسجل في `/tmp/exam_proctoring_alerts.log`
- محاكاة لـ ROS2 Action Server

### Node 8: System Monitor
- بيراقب كل الـ topics
- بيعرض dashboard في الـ terminal كل ثانية
- بيوضح حالة كل node (🟢 / 🔴)
