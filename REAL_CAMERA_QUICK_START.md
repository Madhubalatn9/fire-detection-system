# 🎥 Real Camera Fire Detection - Quick Start Guide

## TL;DR - Test in 5 Minutes

### Step 1: Install OpenCV
```bash
pip install opencv-python
```

### Step 2: Run the Test
```bash
cd "c:\Users\acer\OneDrive\เอกสาร\web\fire-detection-system"
python test_real_camera.py
```

### Step 3: Choose Option
```
1) Webcam Real-Time Detection        ← Start here!
2) Video File Detection
3) Color-Based Detection (No YOLO)
4) Show Instructions
```

---

## Testing Options Comparison

| Option | Hardware | Speed | Accuracy | Install |
|--------|----------|-------|----------|---------|
| **Webcam (Option 1)** | Webcam | Real-time | Medium | Easy ✅ |
| **Video File (Option 2)** | .MP4 file | Flexible | Medium | Easy ✅ |
| **Color Detection (Option 3)** | Any | Fast | Low | Easy ✅ |
| **YOLO (Advanced)** | GPU optional | Real-time | High | Medium |

---

## Option 1: Webcam Testing (Easiest) 🎬

### What You Need:
- ✅ Webcam (laptop, USB, or Raspberry Pi camera)
- ✅ OpenCV: `pip install opencv-python`
- ✅ A light source (candle, match, lighter, red/orange object)

### How to Run:
```bash
python test_real_camera.py
# Select: 1
# Point webcam at fire source
# Watch terminal for detections
```

### What to Expect:
```
[T+ 0s] Monitoring... FPS: 30.1
[T+ 5s] 🔥 FIRE DETECTED! Confidence: 0.756
[T+10s] 🔥 FIRE DETECTED! Confidence: 0.823
[T+15s] Monitoring... FPS: 29.8
```

### Tips:
- Good lighting helps accuracy
- Distance from camera: 30-60cm optimal
- Red/orange objects work (candle flame is best)
- Press 'Q' to exit anytime

---

## Option 2: Video File Testing 🎥

### What You Need:
- ✅ Video file (.MP4, .AVI, etc.)
- ✅ OpenCV: `pip install opencv-python`

### Where to Get Fire Videos:
1. **Record your own:** Point webcam at candle → record 30 seconds
2. **YouTube:** Search "fire detection test video"
3. **Datasets:** Roboflow, Kaggle
4. **Local file:** Any video with orange/red content

### How to Test:
```bash
python test_real_camera.py
# Select: 2
# Enter video path: C:\Users\...\fire_test.mp4
# Wait for processing
```

### Example: Record Your Own Video
```python
# Quick script to record 10-second video with your webcam
import cv2

cap = cv2.VideoCapture(0)
fourcc = cv2.VideoWriter_fourcc(*'mp4v')
out = cv2.VideoWriter('fire_test.mp4', fourcc, 30.0, (640, 480))

for i in range(300):  # 10 seconds at 30 FPS
    ret, frame = cap.read()
    out.write(frame)
    cv2.imshow('Recording...', frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
out.release()
cv2.destroyAllWindows()
print("Video saved: fire_test.mp4")
```

---

## Option 3: Better Accuracy with YOLO ⭐

### Optional: Add YOLO for Better Detection

```bash
# Install YOLO
pip install ultralytics torch

# Model will auto-download on first use (3.2 MB)
python test_real_camera.py
Select: 1 (Webcam)
# YOLO will load automatically for better accuracy
```

### Performance:
- **Nano (yolov8n.pt):** 3.2 MB, fast on Pi Zero
- **Small (yolov8s.pt):** 22 MB, better accuracy, needs GPU
- **Medium (yolov8m.pt):** 49 MB, high accuracy

---

## Integrating with Backend (Advanced)

### Step 1: Check the Integration Example
```bash
# Read the example code
cat INTEGRATION_EXAMPLE.py
```

### Step 2: Simple 3-Line Integration
```python
# In backend/app.py, add these imports:
from backend.models.real_camera import RealCameraFeed, CameraConfig

# Initialize camera:
config = CameraConfig(source="0")
camera = RealCameraFeed(config)
camera.start()

# In your detection loop:
frame = camera.get_frame()
# Process frame...
```

### Step 3: Stream to Dashboard
```python
@app.route('/api/stream')
def video_stream():
    return Response(generate_video_frames(), 
                   mimetype='multipart/x-mixed-replace; boundary=frame')
```

---

## Troubleshooting

### "Camera not found"
```bash
# Check camera device
python -c "import cv2; print('OK' if cv2.VideoCapture(0).isOpened() else 'FAILED')"

# If failed:
# - Windows: Check Device Manager
# - Linux: ls /dev/video*
# - Try different source: source="1", source="2", etc.
```

### "YOLO import error"
```bash
# Install YOLOv8
pip install ultralytics

# If still fails, use color-based detection (works fine!)
python test_real_camera.py
# Option 3: Color-Based Detection
```

### "Low FPS / Lag"
```python
# Use faster settings
config = CameraConfig(
    resolution=(320, 240),  # Lower resolution
    fps=15,                 # Lower FPS
    enable_preprocessing=False  # Skip processing
)
```

### "Video file not found"
```bash
# Use absolute path or check path exists
import os
print(os.path.exists('your_video.mp4'))

# Use forward slashes
"C:/Users/acer/Videos/fire.mp4"
```

---

## Files Created for You

| File | Purpose |
|------|---------|
| `backend/models/real_camera.py` | Real camera integration module |
| `test_real_camera.py` | Easy testing script |
| `REAL_CAMERA_GUIDE.md` | Detailed documentation |
| `INTEGRATION_EXAMPLE.py` | Code examples |

---

## Next Steps

### ✅ Complete One Test:
1. Run Option 1 (Webcam) - Fastest
2. OR Run Option 2 (Video) - Most Reproducible
3. OR Run Option 3 (Color) - No ML Required

### ✅ Then Try YOLO:
```bash
pip install ultralytics
python test_real_camera.py  # Auto-detects YOLO
```

### ✅ Finally Integrate with Backend:
- Read `INTEGRATION_EXAMPLE.py`
- Add camera to `backend/app.py`
- Test with `pytest` or manually

### ✅ Deploy to Raspberry Pi:
- Copy code to Pi
- Use Pi camera or USB camera
- Run same Python scripts

---

## Quick Commands

### Start Testing Right Now:
```bash
cd "c:\Users\acer\OneDrive\เอกสาร\web\fire-detection-system"
python test_real_camera.py
# Pick option 1
```

### Test Your Camera First:
```bash
python -c "import cv2; cap = cv2.VideoCapture(0); print('Ready!' if cap.isOpened() else 'No camera')"
```

### Install Everything:
```bash
pip install opencv-python ultralytics torch
```

### Use Video File:
```bash
python test_real_camera.py
# Option 2, then enter path to your MP4
```

---

## Success Indicators

✅ **Working correctly when you see:**
- Window showing camera feed
- FPS counter updating (>15 FPS)
- "FIRE DETECTED!" messages in terminal
- Confidence scores changing

❌ **Issues if you see:**
- Black/blank window → Camera not detected
- 0 FPS → Camera frozen
- No detections → Try closer to fire or adjust threshold
- "Module not found" → Missing pip install

---

## Support Resources

1. **OpenCV:** https://docs.opencv.org/
2. **YOLO:** https://github.com/ultralytics/ultralytics
3. **Main Documentation:** See README.md and ARCHITECTURE.md
4. **Test Files:** Check test_fire_scenario.py for examples

---

## Real-World Testing Checklist

- [ ] Test with webcam (Option 1)
- [ ] Test with video file (Option 2)
- [ ] Test with YOLO installed
- [ ] Verify dashboard shows detections
- [ ] Test alert escalation
- [ ] Measure FPS on your hardware
- [ ] Verify Raspberry Pi camera (if using Pi)
- [ ] Test in different lighting conditions

---

**Start testing now:** `python test_real_camera.py` 🎥🔥

