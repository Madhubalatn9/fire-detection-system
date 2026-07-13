"""
Real Camera Fire Detection Test
Test with webcam or video file instead of mock sensors
"""

import cv2
import time
import requests
import numpy as np
from pathlib import Path

# Import real camera modules
from backend.models.real_camera import (
    RealCameraFeed, 
    CameraConfig, 
    VideoFilePlayer,
    RealYOLODetector
)
from backend.sensors.mock_sensors import MockHardwareSensorArray, SensorConfig


def print_header(title):
    print(f"\n{'='*75}")
    print(f"  {title}")
    print(f"{'='*75}\n")


def test_webcam_feed():
    """Test fire detection with real webcam"""
    
    print_header("CAMERA: REAL CAMERA - WEBCAM FIRE DETECTION TEST")
    
    print("  Configuration:")
    print("   Source: Webcam (Device 0)")
    print("   Resolution: 640x480")
    print("   FPS: 30")
    print("   Duration: 30 seconds")
    
    # Initialize camera
    config = CameraConfig(
        source="0",  # Default webcam
        resolution=(640, 480),
        fps=30,
        enable_preprocessing=True
    )
    
    print("\n  Initializing webcam...")
    try:
        camera = RealCameraFeed(config)
        camera.start()
    except Exception as e:
        print(f"  Camera initialization failed: {e}")
        print("\n  Troubleshooting:")
        print("     Make sure a webcam is connected")
        print("     Try: python -c \"import cv2; print(cv2.CAP_PROP_FRAME_WIDTH)\"")
        print("     Check device permission: ls /dev/video*")
        return
    
    # Initialize YOLO (optional, use color-based detection as fallback)
    yolo = None
    try:
        print("\n  Attempting to load YOLOv8 model...")
        yolo = RealYOLODetector("yolov8n.pt", use_gpu=False)
    except Exception as e:
        print(f"    YOLO not available: {e}")
        print("   Falling back to color-based fire detection")
    
    # Warm up camera
    print("\n  Warming up camera (5 seconds)...")
    time.sleep(5)
    
    print_header("Starting Fire Detection (30 seconds)")
    print("Point your webcam at a fire source (candle, lighter, etc.)")
    print("Watch the terminal output for detections\n")
    
    start_time = time.time()
    max_duration = 30
    detection_count = 0
    max_confidence = 0
    
    while (time.time() - start_time) < max_duration:
        frame = camera.get_frame()
        
        if frame is None:
            continue
        
        elapsed = int(time.time() - start_time)
        
        # Use YOLO if available, otherwise color-based detection
        if yolo:
            detections = yolo.infer(frame)
            fire_conf = detections.get("fire_conf", 0)
        else:
            fire_regions = camera.detect_fire_region(frame)
            if fire_regions["detections"]:
                fire_conf = fire_regions["detections"][0]["confidence"]
            else:
                fire_conf = 0
        
        if fire_conf > 0:
            detection_count += 1
            max_confidence = max(max_confidence, fire_conf)
            status = "  FIRE DETECTED!" if fire_conf > 0.5 else "    POSSIBLE FIRE"
            print(f"[T+{elapsed:2d}s] {status} Confidence: {fire_conf:.3f}")
        
        # Show frame every 5 seconds
        if elapsed % 5 == 0:
            print(f"[T+{elapsed:2d}s] Monitoring... FPS: {camera.get_fps():.1f}")
        
        # Display frame in window
        display_frame = frame.copy()
        cv2.putText(display_frame, f"Fire Confidence: {fire_conf:.2f}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(display_frame, f"FPS: {camera.get_fps():.1f}", (10, 70),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)
        
        cv2.imshow("Fire Detection - Press 'Q' to Quit", display_frame)
        
        # Allow early exit with 'Q' key
        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("\n    Test interrupted by user")
            break
        
        time.sleep(0.033)  # ~30 FPS
    
    # Cleanup
    camera.stop()
    cv2.destroyAllWindows()
    
    # Summary
    print_header("Test Summary")
    print(f"  Duration: {max_duration}s")
    print(f"  Detections: {detection_count}")
    print(f"  Max Confidence: {max_confidence:.3f}")
    print(f"  Camera FPS: {camera.get_fps():.1f}")


def test_video_file_feed(video_path: str = None):
    """Test fire detection with video file"""
    
    if video_path is None:
        print("\nERROR: No video file provided")
        print("Usage: test_video_file_feed('path/to/fire_video.mp4')")
        return
    
    if not Path(video_path).exists():
        print(f"  Video file not found: {video_path}")
        return
    
    print_header("VIDEO: REAL CAMERA - VIDEO FILE FIRE DETECTION TEST")
    
    print(f"  Video File: {video_path}")
    
    try:
        player = VideoFilePlayer(video_path)
    except Exception as e:
        print(f"  Error loading video: {e}")
        return
    
    # Initialize YOLO
    yolo = None
    try:
        print("\n  Loading YOLOv8 model...")
        yolo = RealYOLODetector("yolov8n.pt", use_gpu=False)
    except Exception as e:
        print(f"    YOLO not available: {e}")
    
    print_header("Processing Video")
    
    start_time = time.time()
    frame_count = 0
    detection_count = 0
    max_confidence = 0
    
    for frame in player:
        frame_count += 1
        
        # Use YOLO if available
        if yolo and frame_count % 5 == 0:  # Process every 5 frames for speed
            detections = yolo.infer(frame)
            fire_conf = detections.get("fire_conf", 0)
            
            if fire_conf > 0.3:
                detection_count += 1
                max_confidence = max(max_confidence, fire_conf)
                print(f"Frame {frame_count:4d}: FIRE DETECTED! Confidence: {fire_conf:.3f}")
        
        # Display frame
        display_frame = frame.copy()
        cv2.putText(display_frame, f"Frame: {frame_count}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        cv2.imshow("Fire Detection Video - Press 'Q' to Quit", display_frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("\n    Playback interrupted")
            break
    
    player.release()
    cv2.destroyAllWindows()
    
    elapsed = time.time() - start_time
    
    # Summary
    print_header("Test Summary")
    print(f"  Total Frames: {frame_count}")
    print(f"  Processing Time: {elapsed:.1f}s")
    print(f"  Avg FPS: {frame_count / elapsed:.1f}")
    print(f"  Fire Detections: {detection_count}")
    print(f"  Max Confidence: {max_confidence:.3f}")


def test_color_based_detection(image_path: str = None):
    """Test color-based fire detection without YOLO"""
    
    print_header("DETECT: COLOR-BASED FIRE DETECTION TEST (No YOLO Required)")
    
    # Create test image if none provided
    if image_path is None:
        print("Creating test image with orange/red region...")
        test_img = np.zeros((480, 640, 3), dtype=np.uint8)
        # Add orange/red region (simulating fire)
        cv2.circle(test_img, (320, 240), 100, (0, 165, 255), -1)  # Orange in BGR
        cv2.circle(test_img, (320, 240), 80, (0, 100, 255), -1)   # Darker orange
    else:
        test_img = cv2.imread(image_path)
        if test_img is None:
            print(f"  Cannot load image: {image_path}")
            return
    
    # Initialize camera for detection
    config = CameraConfig(enable_preprocessing=True)
    camera = RealCameraFeed(config)
    
    result = camera.detect_fire_region(test_img)
    
    print(f"\n  Detection Results:")
    print(f"   Fire Detections: {len(result['detections'])}")
    print(f"   Fire Intensity: {result['fire_intensity']:.3f}")
    
    for i, det in enumerate(result['detections'], 1):
        print(f"   Detection {i}: Confidence {det['confidence']:.3f}, Area {det['area']}")
    
    # Display results
    display_img = test_img.copy()
    for det in result['detections']:
        x1, y1, x2, y2 = det['bbox']
        cv2.rectangle(display_img, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
        cv2.putText(display_img, f"Fire: {det['confidence']:.2f}", 
                   (int(x1), int(y1) - 5),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    
    cv2.imshow("Fire Detection Result - Press 'Q' to Close", display_img)
    print("\n  Shows detected fire regions with bounding boxes")
    print("   Press 'Q' to close the window")
    
    while True:
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cv2.destroyAllWindows()


def main():
    print("""
+======================================================================+
|          REAL CAMERA FIRE DETECTION - TESTING OPTIONS               |
+======================================================================+
    """)
    
    print("Choose a testing option:")
    print("  1) Webcam Real-Time Detection")
    print("  2) Video File Detection")
    print("  3) Color-Based Detection (No YOLO)")
    print("  4) Show Instructions")
    
    choice = input("\nEnter option (1-4): ").strip()
    
    if choice == "1":
        test_webcam_feed()
    
    elif choice == "2":
        video_path = input("Enter video file path: ").strip()
        test_video_file_feed(video_path)
    
    elif choice == "3":
        image_path = input("Enter image path (or press Enter for test image): ").strip()
        image_path = image_path if image_path else None
        test_color_based_detection(image_path)
    
    elif choice == "4":
        print_instructions()
    
    else:
        print("  Invalid option")


def print_instructions():
    print_header("INSTALLATION & SETUP INSTRUCTIONS")
    
    print("""
1    INSTALL OPENCV
   Windows: pip install opencv-contrib-python
   Linux:   sudo apt-get install python3-opencv

2    INSTALL YOLO (Optional but recommended)
   pip install ultralytics

3    DOWNLOAD YOLO WEIGHTS
   # Automatic on first use, or manually:
   python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"

4    TEST WEBCAM
   python -c "import cv2; print(cv2.VideoCapture(0).isOpened())"

5    FOR RASPBERRY PI CAMERA
   pip install picamera2
   
   Usage:
       import picamera2
       cam = picamera2.Picamera2()
       cam.start()
       frame = cam.capture_array()

6    INTEGRATE WITH BACKEND
   # Modify backend/app.py to use real camera:
   
   from backend.models.real_camera import RealCameraFeed
   
   camera = RealCameraFeed(config)
   camera.start()
   
   # In processing loop:
   frame = camera.get_frame()
   detections = yolo.infer(frame)

7    STREAM TO DASHBOARD
   # Add to /api/frame endpoint:
   return Response(
       gen_frames(camera),
       mimetype='multipart/x-mixed-replace; boundary=frame'
   )
    """)


if __name__ == "__main__":
    main()
