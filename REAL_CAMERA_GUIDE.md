# Real Camera Fire Detection Testing Guide

## Overview

This guide explains how to test the fire detection system with **real camera feeds** instead of mock sensors. Multiple options are available depending on your hardware.

---

## Quick Start Options

### Option 1: Webcam (Easiest - Start Here! 🎬)

**Requirements:**
- USB webcam or built-in laptop camera
- OpenCV: `pip install opencv-python`

**Test it:**
```bash
python test_real_camera.py
# Select option 1: Webcam Real-Time Detection
```

**What happens:**
- Opens webcam feed in a window
- Detects fire using color analysis (works without YOLO)
- Shows confidence scores in real-time
- Press 'Q' to exit

**Test with:**
- Light a candle near your webcam
- Use a lighter or matches
- Point at a red/orange object


### Option 2: Video File (Best for Reproducible Testing 🎥)

**Requirements:**
- Fire detection video file (MP4, AVI, etc.)
- OpenCV: `pip install opencv-python`

**Test it:**
```bash
python test_real_camera.py
# Select option 2: Video File Detection
# Enter path to video file
```

**Where to get fire videos:**
- Record your own with webcam
- Search "fire detection video" online
- YouTube fire safety videos
- Open-source datasets

**Example:**
```bash
python test_real_camera.py
# Option 2
# /path/to/fire_video.mp4
```

---

## Installation Steps

### Step 1: Install Required Packages

```bash
# Core dependencies (already installed)
pip install opencv-python

# Optional: YOLOv8 for better accuracy
pip install ultralytics torch
```

### Step 2: Test Camera Access

**Windows:**
```bash
python -c "import cv2; cap = cv2.VideoCapture(0); print('Camera OK' if cap.isOpened() else 'Camera Failed')"
```

**Linux/Raspberry Pi:**
```bash
ls /dev/video*
python -c "import cv2; cap = cv2.VideoCapture(0); print('OK' if cap.isOpened() else 'Failed')"
```

### Step 3: Download YOLO Model (Optional)

```bash
# Downloads 3.2 MB model automatically on first use
python -c "from ultralytics import YOLO; model = YOLO('yolov8n.pt')"
```

---

## Testing Methods

### Method A: Real-Time Webcam Detection

```python
from backend.models.real_camera import RealCameraFeed, CameraConfig

# Configure camera
config = CameraConfig(
    source="0",           # 0 = default webcam, 1 = second camera, etc.
    resolution=(640, 480),
    fps=30,
    enable_preprocessing=True
)

# Initialize and start
camera = RealCameraFeed(config)
camera.start()

# Get frames in your loop
while True:
    frame = camera.get_frame()
    if frame is None:
        continue
    
    # Process with your detection model
    # ...
    
    fps = camera.get_fps()

camera.stop()
```

### Method B: Video File Processing

```python
from backend.models.real_camera import VideoFilePlayer

# Play video file
player = VideoFilePlayer("fire_video.mp4")

for frame in player:
    # Process each frame
    # ...
    pass

player.release()
```

### Method C: Real YOLO Detection

```python
from backend.models.real_camera import RealYOLODetector

# Load model
detector = RealYOLODetector("yolov8n.pt")  # nano model

# Inference
result = detector.infer(frame)

print(f"Fire confidence: {result['fire_conf']}")
for detection in result['detections']:
    print(f"  - {detection['label']}: {detection['confidence']}")
```

### Method D: Color-Based Detection (No ML Required)

```python
from backend.models.real_camera import RealCameraFeed

camera = RealCameraFeed()

# Simple color-based fire detection
regions = camera.detect_fire_region(frame)
if regions['detections']:
    print(f"Fire detected! Intensity: {regions['fire_intensity']:.3f}")
```

---

## Advanced: Integrate with Backend API

### Step 1: Modify `backend/app.py`

```python
from backend.models.real_camera import RealCameraFeed, CameraConfig, RealYOLODetector

# At initialization:
camera_config = CameraConfig(source="0", resolution=(640, 480))
camera = RealCameraFeed(camera_config)
detector = RealYOLODetector("yolov8n.pt")

@app.route('/api/camera/start', methods=['POST'])
def start_camera():
    camera.start()
    return jsonify({"status": "camera_started"})

@app.route('/api/camera/frame', methods=['GET'])
def get_camera_frame():
    frame = camera.get_frame()
    if frame is None:
        return jsonify({"error": "No frame"}), 400
    
    # Run detection
    result = detector.infer(frame)
    return jsonify(result)
```

### Step 2: Stream to Dashboard

```python
import base64

@app.route('/api/stream')
def video_feed():
    def generate():
        while True:
            frame = camera.get_frame()
            if frame is None:
                continue
            
            _, buffer = cv2.imencode('.jpg', frame)
            frame_b64 = base64.b64encode(buffer).decode()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + 
                   buffer + b'\r\n')
    
    return Response(generate(),
                   mimetype='multipart/x-mixed-replace; boundary=frame')
```

---

## Raspberry Pi Integration

### Option 1: USB Camera

```python
from backend.models.real_camera import RealCameraFeed, CameraConfig

# Same as desktop, just point to /dev/video0
config = CameraConfig(source="/dev/video0")
camera = RealCameraFeed(config)
```

### Option 2: Raspberry Pi Camera Module

```bash
pip install picamera2
```

```python
import picamera2
import numpy as np

picam2 = picamera2.Picamera2()
config = picam2.create_preview_configuration(
    main={"size": (640, 480), "format": "RGB888"}
)
picam2.configure(config)
picam2.start()

# Get frames
frame = picam2.capture_array()  # numpy array (RGB)

picam2.stop()
```

### Option 3: Web Camera via IP

```python
config = CameraConfig(source="rtsp://192.168.1.100:554/stream")
camera = RealCameraFeed(config)
```

---

## Performance Optimization

### For Raspberry Pi Zero 2W

```python
# Use lightweight model
detector = RealYOLODetector("yolov8n.pt")  # Nano, ~3MB

# Lower resolution, higher speed
config = CameraConfig(
    resolution=(320, 240),  # Quarter resolution
    fps=10,                  # Slower frame rate
    enable_preprocessing=False  # Skip preprocessing
)

# Process every Nth frame
frame_skip = 3
if frame_count % frame_skip == 0:
    result = detector.infer(frame)
```

### For Desktop/High-End Hardware

```python
# Use more accurate model
detector = RealYOLODetector("yolov8m.pt")  # Medium, ~49MB

# Higher resolution, real-time
config = CameraConfig(
    resolution=(1280, 720),  # HD
    fps=30,
    enable_preprocessing=True
)

# Process every frame
result = detector.infer(frame)
```

---

## Troubleshooting

### Camera Not Detected

```bash
# Windows: Check device manager for cameras
# Linux: List video devices
ls /dev/video*

# Test with OpenCV
python -c "
import cv2
for i in range(10):
    cap = cv2.VideoCapture(i)
    if cap.isOpened():
        print(f'Camera found at device {i}')
        cap.release()
"
```

### YOLO Model Download Issues

```bash
# Manual download
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"

# Check installation
pip show ultralytics torch torchvision

# If missing dependencies
pip install --upgrade torch torchvision
```

### Low Frame Rate

- Use lighter YOLO model (nano vs small)
- Reduce resolution
- Process every Nth frame
- Disable preprocessing
- Use GPU if available

### Camera Freezes or Lags

- Check USB connection
- Reduce resolution
- Check camera buffer: `cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)`
- Use separate thread for capture (already done in RealCameraFeed)

---

## Testing Scenarios

### Scenario 1: Candle Fire (Steady Heat)

```bash
# Steady heat signature
python test_real_camera.py
# Option 1: Webcam
# Light a candle 30cm from camera
# Should detect consistently high confidence
```

**Expected results:**
- IR sensor: 0.7-0.9
- Gas sensor: 0.2-0.5
- Fused probability: 0.7+
- Alert: CHECK_REQUIRED

### Scenario 2: Match/Ignition (Quick Flash)

- Brief high confidence spike
- Should trigger alert
- Temperature spike

### Scenario 3: Smoke Only

- IR sensor: Low (<0.3)
- Gas sensor: High (>0.6)
- Fused probability: Medium
- Should differentiate from fire

### Scenario 4: False Positive Testing

- Red/orange objects (not burning)
- Sunset lighting
- Red walls or furniture
- Good for tuning thresholds

---

## Custom Fire Detection Model

### Option 1: Use Roboflow Dataset

```bash
# Download fire detection dataset
# https://universe.roboflow.com/search?q=fire

# Install Roboflow CLI
pip install roboflow

# Train custom model
# (Advanced: beyond this guide)
```

### Option 2: Fine-tune YOLOv8

```python
from ultralytics import YOLO

# Load pretrained model
model = YOLO('yolov8n.pt')

# Train on custom dataset
results = model.train(
    data='path/to/fire_dataset.yaml',
    epochs=50,
    imgsz=640,
    device=0  # GPU device
)

# Use custom model
custom_detector = RealYOLODetector('runs/detect/train/weights/best.pt')
```

---

## API Endpoints Reference

```
GET  /api/camera/frame       - Get latest frame as JSON
GET  /api/stream             - Video stream (MJPEG)
GET  /api/detections         - Latest detections
GET  /api/fusion-data        - Fusion algorithm results
POST /api/camera/start       - Start camera capture
POST /api/camera/stop        - Stop camera capture
POST /api/scenario/start     - Start test scenario
```

---

## Next Steps

1. ✅ Test with webcam (Option 1)
2. ✅ Record fire video for offline testing
3. ✅ Integrate with backend API
4. ✅ Deploy to Raspberry Pi
5. ✅ Deploy to production/field

**Questions?** Check the main README.md or test files for examples.

