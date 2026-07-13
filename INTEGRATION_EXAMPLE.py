"""
Practical Integration Example: Real Camera with Fire Detection Backend
Shows how to integrate real camera into the Flask backend
"""

import cv2
import threading
import time
from flask import Flask, Response, jsonify
from datetime import datetime

# Example: Modifying backend/app.py to use real camera

# ============================================================
# ADD THESE IMPORTS AT THE TOP OF backend/app.py
# ============================================================

from backend.models.real_camera import (
    RealCameraFeed, 
    CameraConfig, 
    RealYOLODetector
)


# ============================================================
# INITIALIZATION (Add after existing imports/initialization)
# ============================================================

class RealCameraState:
    """Track real camera state"""
    def __init__(self):
        self.camera = None
        self.detector = None
        self.use_real_camera = False
        self.streaming_enabled = False


# Initialize at startup
camera_state = RealCameraState()


# ============================================================
# STARTUP FUNCTION (Call from main or __name__ == '__main__')
# ============================================================

def initialize_real_camera(use_camera=False, model_path="yolov8n.pt"):
    """
    Initialize real camera and YOLO detector
    
    Args:
        use_camera: Set to True to use real camera instead of mock
        model_path: Path to YOLO model (yolov8n.pt, yolov8s.pt, etc.)
    """
    
    global camera_state
    
    if not use_camera:
        print("ℹ️  Using mock sensors and YOLO model")
        return
    
    try:
        print("🎥 Initializing real camera...")
        
        # Configure camera
        config = CameraConfig(
            source="0",              # Webcam device
            resolution=(640, 480),
            fps=30,
            enable_preprocessing=True
        )
        
        # Initialize camera
        camera_state.camera = RealCameraFeed(config)
        camera_state.camera.start()
        
        # Try to load YOLO
        try:
            print("📦 Loading YOLO model...")
            camera_state.detector = RealYOLODetector(model_path, use_gpu=False)
            print("✅ YOLO model loaded")
        except Exception as e:
            print(f"⚠️  YOLO not available: {e}")
            print("   Using color-based fire detection instead")
            camera_state.detector = None
        
        camera_state.use_real_camera = True
        print("✅ Real camera initialized successfully")
        
    except Exception as e:
        print(f"❌ Real camera initialization failed: {e}")
        camera_state.use_real_camera = False


# ============================================================
# MODIFY THE FireDetectionProcessor CLASS
# ============================================================

# In the ProcessingLoop (around line 64-80), modify to:

"""
# OLD: Using mock YOLO
yolo_output = yolo_model.infer()

# NEW: Use real camera if available
if camera_state.use_real_camera and camera_state.camera:
    frame = camera_state.camera.get_frame()
    
    if frame is not None:
        # Use YOLO if available
        if camera_state.detector:
            yolo_output = camera_state.detector.infer(frame)
        else:
            # Fallback to color-based detection
            fire_regions = camera_state.camera.detect_fire_region(frame)
            yolo_output = {
                "detections": fire_regions["detections"],
                "fire_conf": max([d["confidence"] for d in fire_regions["detections"]], default=0),
                "smoke_conf": 0,
                "spark_conf": 0,
                "has_detection": len(fire_regions["detections"]) > 0,
                "inference_time_ms": 0,
                "timestamp": time.time()
            }
    else:
        # Camera not ready, use mock
        yolo_output = yolo_model.infer()
else:
    # Use mock YOLO
    yolo_output = yolo_model.infer()
"""


# ============================================================
# ADD NEW API ENDPOINTS
# ============================================================

@app.route('/api/camera/status', methods=['GET'])
def get_camera_status():
    """Get real camera status"""
    
    if not camera_state.use_real_camera or not camera_state.camera:
        return jsonify({
            "status": "disabled",
            "message": "Real camera not enabled"
        })
    
    return jsonify({
        "status": "active",
        "fps": camera_state.camera.get_fps(),
        "frame_count": camera_state.camera.frame_count,
        "detector": "yolo" if camera_state.detector else "color-based",
        "streaming_enabled": camera_state.streaming_enabled
    })


@app.route('/api/camera/start', methods=['POST'])
def start_camera():
    """Start real camera capture"""
    
    if not camera_state.use_real_camera:
        return jsonify({"error": "Real camera not initialized"}), 400
    
    if camera_state.camera and not camera_state.camera.is_running:
        camera_state.camera.start()
        return jsonify({"status": "camera_started"})
    
    return jsonify({"status": "camera_already_running"})


@app.route('/api/camera/stop', methods=['POST'])
def stop_camera():
    """Stop real camera capture"""
    
    if camera_state.camera and camera_state.camera.is_running:
        camera_state.camera.stop()
        return jsonify({"status": "camera_stopped"})
    
    return jsonify({"status": "camera_not_running"})


def generate_video_frames():
    """Generate video frames for streaming to frontend"""
    
    if not camera_state.use_real_camera or not camera_state.camera:
        yield b''
        return
    
    while camera_state.streaming_enabled:
        frame = camera_state.camera.get_frame()
        
        if frame is None:
            continue
        
        # Add detection visualization if YOLO is available
        if camera_state.detector:
            display_frame = frame.copy()
            # Could add bounding boxes here
        else:
            display_frame = frame
        
        # Encode frame
        ret, buffer = cv2.imencode('.jpg', display_frame)
        frame_bytes = buffer.tobytes()
        
        # Yield frame in MJPEG format
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n'
               b'Content-Length: ' + str(len(frame_bytes)).encode() + b'\r\n\r\n' +
               frame_bytes + b'\r\n')
        
        time.sleep(0.033)  # ~30 FPS


@app.route('/api/stream')
def video_stream():
    """
    Stream video frames as MJPEG
    Access from browser: http://localhost:5000/api/stream
    """
    
    if not camera_state.use_real_camera:
        return jsonify({"error": "Real camera not enabled"}), 400
    
    camera_state.streaming_enabled = True
    
    return Response(
        generate_video_frames(),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


@app.route('/api/stream/stop', methods=['POST'])
def stop_video_stream():
    """Stop video streaming"""
    camera_state.streaming_enabled = False
    return jsonify({"status": "stream_stopped"})


# ============================================================
# DASHBOARD INTEGRATION (Update frontend/index.html)
# ============================================================

"""
HTML Example:

<!-- Add this to show camera feed -->
<div id="camera-feed">
    <h2>Live Camera Feed</h2>
    <img id="video-stream" src="/api/stream" width="100%">
    <button onclick="startStream()">Start Stream</button>
    <button onclick="stopStream()">Stop Stream</button>
</div>

<!-- JavaScript -->
<script>
function startStream() {
    document.getElementById('video-stream').src = '/api/stream';
}

function stopStream() {
    fetch('/api/stream/stop', {method: 'POST'})
        .then(r => r.json())
        .then(data => console.log(data));
}

// Check camera status
fetch('/api/camera/status')
    .then(r => r.json())
    .then(data => {
        console.log('Camera Status:', data);
        if (data.status === 'active') {
            console.log('Real camera is running at ' + data.fps + ' FPS');
        }
    });
</script>
"""


# ============================================================
# USAGE: Run the backend with real camera
# ============================================================

"""
# At the bottom of backend/app.py, modify:

if __name__ == '__main__':
    # Option 1: Use mock sensors
    processor.start()
    app.run(host='0.0.0.0', port=5000, debug=False)
    
    # Option 2: Use real camera
    initialize_real_camera(use_camera=True, model_path="yolov8n.pt")
    processor.start()
    app.run(host='0.0.0.0', port=5000, debug=False)
"""


# ============================================================
# TESTING THE INTEGRATION
# ============================================================

def test_integration():
    """Test the real camera integration"""
    
    print("Testing Real Camera Integration\n")
    
    # Initialize camera
    initialize_real_camera(use_camera=True)
    
    if not camera_state.use_real_camera:
        print("❌ Camera initialization failed")
        return
    
    print("✅ Camera initialized")
    print(f"   Current FPS: {camera_state.camera.get_fps()}")
    
    # Test detection
    print("\n🔍 Testing fire detection...")
    for i in range(10):
        frame = camera_state.camera.get_frame()
        
        if frame is not None:
            if camera_state.detector:
                result = camera_state.detector.infer(frame)
            else:
                result = camera_state.camera.detect_fire_region(frame)
            
            print(f"  Frame {i}: {len(result['detections'])} detections")
        
        time.sleep(0.1)
    
    print("\n✅ Integration test complete")
    camera_state.camera.stop()


if __name__ == "__main__":
    test_integration()
