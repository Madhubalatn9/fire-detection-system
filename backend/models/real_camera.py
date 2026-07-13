"""
Real Camera Feed Integration for Fire Detection System
Supports: Webcam, Video Files, and Raspberry Pi Camera
"""

import cv2
import numpy as np
import threading
import time
from dataclasses import dataclass
from typing import Dict, Optional, Tuple
from collections import deque
import base64
from io import BytesIO


@dataclass
class CameraConfig:
    """Camera configuration"""
    source: str = "0"  # "0" for webcam, file path, or rtsp stream
    resolution: Tuple[int, int] = (640, 480)
    fps: int = 30
    enable_preprocessing: bool = True
    brightness_threshold: int = 50  # For fire detection


class RealCameraFeed:
    """
    Manages real camera input from webcam, USB camera, or video file
    Provides frame capture and preprocessing for YOLO inference
    """
    
    def __init__(self, config: CameraConfig = None):
        self.config = config or CameraConfig()
        self.cap = None
        self.current_frame = None
        self.frame_lock = threading.Lock()
        self.is_running = False
        self.frame_count = 0
        self.fps_counter = deque(maxlen=30)
        self.last_time = time.time()
        self.init_error = None
        
        # Don't initialize camera in constructor - do it in start() instead
        # This prevents hanging the main thread
    
    def _init_camera(self):
        """Initialize camera source with timeout and multiple backends for Windows"""
        import platform
        is_windows = platform.system() == "Windows"
        
        try:
            # Parse source
            if str(self.config.source).isdigit():
                source = int(self.config.source)
            else:
                source = self.config.source
            
            print(f"Attempting to open camera source: {source}...")
            
            # List of backends to try on Windows
            backends = [None]
            if is_windows and isinstance(source, int):
                backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, None]
            
            self.cap = None
            for backend in backends:
                try:
                    print(f"Trying backend {backend} for source {source}...")
                    if backend is not None:
                        self.cap = cv2.VideoCapture(source, backend)
                    else:
                        self.cap = cv2.VideoCapture(source)
                    
                    if self.cap and self.cap.isOpened():
                        # Try a test read
                        ret, frame = self.cap.read()
                        if ret and frame is not None:
                            print(f"[OK] Camera opened successfully with backend: {backend}")
                            break
                        else:
                            print(f"[WARN] Backend {backend} opened but cannot read frames.")
                            self.cap.release()
                            self.cap = None
                except Exception as e:
                    print(f"[WARN] Backend {backend} failed: {e}")
                    if self.cap:
                        self.cap.release()
                        self.cap = None
            
            # FALLBACK: If index 1+ failed, try index 0 as a last resort
            if (self.cap is None or not self.cap.isOpened()) and isinstance(source, int) and source != 0:
                print(f"[RETRY] Source {source} failed. Trying fallback to source 0...")
                source = 0
                for backend in backends:
                    try:
                        if backend is not None:
                            self.cap = cv2.VideoCapture(source, backend)
                        else:
                            self.cap = cv2.VideoCapture(source)
                        if self.cap and self.cap.isOpened():
                            ret, frame = self.cap.read()
                            if ret and frame is not None:
                                print(f"[OK] Fallback to source 0 worked with backend: {backend}")
                                break
                            else:
                                self.cap.release()
                                self.cap = None
                    except:
                        if self.cap: self.cap.release()
                        self.cap = None
            
            if self.cap is None or not self.cap.isOpened():
                raise RuntimeError(f"Cannot open camera source: {source} after trying all available backends.")

            
            # Set resolution
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.config.resolution[0])
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config.resolution[1])
            self.cap.set(cv2.CAP_PROP_FPS, self.config.fps)
            
            self.init_error = None
            print(f"[OK] Camera initialized: {source}")
            print(f"   Resolution: {self.config.resolution[0]}x{self.config.resolution[1]}")
            print(f"   Target FPS: {self.config.fps}")
            
        except Exception as e:
            self.init_error = str(e)
            print(f"  Camera initialization error: {e}")
            if self.cap:
                try:
                    self.cap.release()
                except:
                    pass
                self.cap = None
    
    def start(self):
        """Start continuous frame capture in background thread"""
        if self.cap is None:
            # First time initialization - do it in a background thread to avoid blocking
            print("First time camera init - initializing...")
            self._init_camera()
            if self.cap is None:
                raise RuntimeError(f"Failed to initialize camera: {self.init_error}")
        
        self.is_running = True
        self.capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.capture_thread.start()
        print("[START] Camera capture started")
    
    def stop(self):
        """Stop camera capture"""
        self.is_running = False
        if self.cap:
            self.cap.release()
        print("[STOP] Camera capture stopped")
    
    def _capture_loop(self):
        """Continuous frame capture loop with auto-reconnect"""
        error_count = 0
        max_errors = 10
        
        while self.is_running:
            try:
                if self.cap is None or not self.cap.isOpened():
                    print("[RECONNECT] Camera lost. Attempting to reopen...")
                    self._init_camera()
                    if not (self.cap and self.cap.isOpened()):
                        time.sleep(2)
                        continue
                
                ret, frame = self.cap.read()
                
                if not ret:
                    error_count += 1
                    print(f"[WARN] Frame read failed ({error_count}/{max_errors})")
                    if error_count >= max_errors:
                        print("[RECONNECT] Too many failures. Resetting camera...")
                        if self.cap: self.cap.release()
                        self.cap = None
                        error_count = 0
                    time.sleep(0.5)
                    continue
                
                error_count = 0 # Reset on success
                self.frame_count += 1
                
                # Preprocess frame
                if self.config.enable_preprocessing:
                    frame = self._preprocess_frame(frame)
                
                # Update current frame with lock
                with self.frame_lock:
                    self.current_frame = frame
                
                # Update FPS counter
                current_time = time.time()
                delta = current_time - self.last_time
                if delta > 0:
                    fps = 1.0 / delta
                    self.fps_counter.append(fps)
                self.last_time = current_time
                
                # Heartbeat every 100 frames
                if self.frame_count % 100 == 0:
                    print(f"[HEARTBEAT] Camera alive - Frames captured: {self.frame_count} - Current FPS: {self.get_fps():.1f}")
                
            except Exception as e:
                print(f"[ERROR] Capture loop error: {e}")
                time.sleep(1)
            
            # Control capture rate to avoid CPU starvation
            time.sleep(1.0 / self.config.fps)
            
        # Cleanup when loop exits
        if self.cap:
            self.cap.release()
            self.cap = None
        print("[STOP] Camera capture thread finished")
    
    def _preprocess_frame(self, frame: np.ndarray) -> np.ndarray:
        """Apply preprocessing to enhance fire detection"""
        # Enhance brightness/contrast for fire regions
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l_channel, a_channel, b_channel = cv2.split(lab)
        
        # Apply CLAHE for better contrast
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l_channel = clahe.apply(l_channel)
        
        enhanced = cv2.merge((l_channel, a_channel, b_channel))
        enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
        
        return enhanced
    
    def get_frame(self) -> Optional[np.ndarray]:
        """Get latest frame"""
        with self.frame_lock:
            return self.current_frame.copy() if self.current_frame is not None else None
    
    def get_frame_base64(self) -> str:
        """Get current frame as base64 for web streaming"""
        frame = self.get_frame()
        if frame is None:
            return ""
        
        _, buffer = cv2.imencode('.jpg', frame)
        img_base64 = base64.b64encode(buffer).decode()
        return img_base64
    
    def get_fps(self) -> float:
        """Get current capture FPS"""
        if len(self.fps_counter) == 0:
            return 0
        return sum(self.fps_counter) / len(self.fps_counter)
    
    def detect_fire_region(self, frame) -> Dict:
        """
        Fire region detection using HSV color analysis.
        Returns confidence in 0-1 range suitable for gated fusion.
        """
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        frame_area = frame.shape[0] * frame.shape[1]

        # --- Mask 1: Classic red-orange flames (Hue 0-22) ---
        mask1 = cv2.inRange(hsv, np.array([0,   80, 100]), np.array([22,  255, 255]))
        # --- Mask 2: Red wrapping (Hue 160-180) ---
        mask2 = cv2.inRange(hsv, np.array([160,  80, 100]), np.array([180, 255, 255]))
        # --- Mask 3: Yellow-orange flame core (Hue 22-38, high brightness) ---
        mask3 = cv2.inRange(hsv, np.array([22,  80, 150]), np.array([38,  255, 255]))
        # --- Mask 4: Overexposed / white-hot flame (very bright, low saturation) ---
        mask4 = cv2.inRange(hsv, np.array([0,    0, 220]), np.array([30,   60, 255]))

        mask_combined = cv2.bitwise_or(
            cv2.bitwise_or(mask1, mask2),
            cv2.bitwise_or(mask3, mask4)
        )

        # Morphological cleanup to remove noise
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask_combined = cv2.morphologyEx(mask_combined, cv2.MORPH_OPEN,  kernel)
        mask_combined = cv2.morphologyEx(mask_combined, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(mask_combined, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        detections = []
        total_fire_area = 0
        min_contour_area = max(80, frame_area * 0.0002)  # at least 0.02% of frame

        for contour in contours:
            area = cv2.contourArea(contour)
            if area < min_contour_area:
                continue
            x, y, w, h = cv2.boundingRect(contour)
            total_fire_area += area

            # Per-region confidence: log scale so even tiny flames register
            region_ratio = area / frame_area
            region_conf = min(0.95, 0.3 + 0.7 * (region_ratio / 0.02))  # 2% area   ~0.98

            detections.append({
                "label": "fire",
                "confidence": round(region_conf, 3),
                "bbox": [int(x), int(y), int(x + w), int(y + h)],
                "area": int(area)
            })

        # Overall confidence: based on total fire-colored area fraction
        area_ratio = total_fire_area / frame_area
        # Log-like scale: 0.1% area   0.30, 0.5%   0.55, 2%   0.80, 5%   0.95
        import math
        if area_ratio > 0:
            overall_conf = min(0.97, 0.15 + 0.82 * math.log1p(area_ratio * 200) / math.log1p(40))
        else:
            overall_conf = 0.0

        return {
            "detections": detections,
            "fire_intensity": round(overall_conf, 3),
            "confidence": round(overall_conf, 3),
            "mask": mask_combined
        }


class RealYOLODetector:
    """
    Wrapper for real YOLOv8 model
    Can use actual YOLOv8 or custom fire-detection model
    Install: pip install ultralytics
    """
    
    def __init__(self, model_path: str = "yolov8n.pt", use_gpu: bool = False):
        """
        Initialize YOLO detector
        model_path: 'yolov8n.pt' (nano), 'yolov8s.pt' (small), etc.
        For custom fire model: point to custom weights
        """
        try:
            from ultralytics import YOLO
            
            print(f"Loading YOLO model: {model_path}")
            self.model = YOLO(model_path)
            self.device = "0" if use_gpu else "cpu"
            self.use_gpu = use_gpu
            print(f"[OK] YOLO model loaded (Device: {self.device})")
            
        except ImportError:
            print("[WARN] ultralytics not installed. Install with:")
            print("   pip install ultralytics torch torchvision")
            self.model = None
    
    def infer(self, frame: np.ndarray, conf_threshold: float = 0.5) -> Dict:
        """
        Run YOLO inference on frame
        Returns detections compatible with mock YOLO format
        """
        if self.model is None:
            return {
                "detections": [],
                "fire_conf": 0,
                "smoke_conf": 0,
                "spark_conf": 0,
                "has_detection": False,
                "inference_time_ms": 0,
                "error": "Model not loaded"
            }
        
        try:
            import time
            start = time.time()
            
            # Run inference
            results = self.model(frame, conf=conf_threshold, verbose=False)
            inference_time = (time.time() - start) * 1000
            
            detections = []
            fire_conf = 0
            
            # Parse YOLO detections
            for result in results:
                for box in result.boxes:
                    conf = float(box.conf[0])
                    cls = int(box.cls[0])
                    class_name = result.names[cls].lower()
                    
                    # Map common class names to fire/smoke/spark
                    label = "other"
                    if "fire" in class_name or "flame" in class_name:
                        label = "fire"
                        fire_conf = max(fire_conf, conf)
                    elif "smoke" in class_name:
                        label = "smoke"
                    elif "spark" in class_name or "spark" in class_name:
                        label = "spark"
                    
                    x1, y1, x2, y2 = box.xyxy[0]
                    detections.append({
                        "label": label,
                        "confidence": round(conf, 3),
                        "bbox": [float(x1), float(y1), float(x2), float(y2)],
                        "area": round((x2 - x1) * (y2 - y1), 0)
                    })
            
            return {
                "detections": detections,
                "fire_conf": round(fire_conf, 3),
                "smoke_conf": 0,  # Would need custom trained model
                "spark_conf": 0,
                "has_detection": len(detections) > 0,
                "inference_time_ms": inference_time,
                "timestamp": time.time()
            }
        
        except Exception as e:
            print(f"[ERROR] YOLO inference error: {e}")
            return {
                "detections": [],
                "fire_conf": 0,
                "smoke_conf": 0,
                "spark_conf": 0,
                "has_detection": False,
                "inference_time_ms": 0,
                "error": str(e)
            }


class VideoFilePlayer:
    """
    Play video files for testing
    Useful for testing with recorded fire videos
    """
    
    def __init__(self, video_path: str):
        self.video_path = video_path
        self.cap = cv2.VideoCapture(video_path)
        
        if not self.cap.isOpened():
            raise RuntimeError(f"Cannot open video file: {video_path}")
        
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        print(f"[OK] Video file loaded: {video_path}")
        print(f"   Resolution: {self.width}x{self.height}")
        print(f"   FPS: {self.fps}")
        print(f"   Total frames: {self.total_frames}")
        print(f"   Duration: {self.total_frames / self.fps:.1f}s")
    
    def __iter__(self):
        return self
    
    def __next__(self) -> np.ndarray:
        ret, frame = self.cap.read()
        if not ret:
            self.cap.release()
            raise StopIteration
        return frame
    
    def release(self):
        self.cap.release()


# Testing setup guide
if __name__ == "__main__":
    print("=" * 70)
    print("REAL CAMERA FEED INTEGRATION GUIDE")
    print("=" * 70)
    print("""
OPTION 1: WEBCAM (Easiest)
===========================
from backend.models.real_camera import RealCameraFeed, CameraConfig

config = CameraConfig(
    source="0",  # 0 = default webcam
    resolution=(640, 480),
    fps=30
)
camera = RealCameraFeed(config)
camera.start()

# Get frames
frame = camera.get_frame()


OPTION 2: USB CAMERA
=====================
config = CameraConfig(
    source="1",  # 1 = second camera device
    resolution=(1280, 720),
    fps=30
)
camera = RealCameraFeed(config)


OPTION 3: VIDEO FILE
=======================
from backend.models.real_camera import VideoFilePlayer

player = VideoFilePlayer("path/to/fire_video.mp4")
for frame in player:
    # Process frame
    pass


OPTION 4: REAL YOLO MODEL
===========================
from backend.models.real_camera import RealYOLODetector

# Download model: yolov8n.pt (nano, 3.2MB)
detector = RealYOLODetector("yolov8n.pt", use_gpu=False)
result = detector.infer(frame)


OPTION 5: RASPBERRY PI CAMERA (Picamera2)
===========================================
# Install: pip install picamera2
import picamera2

picam2 = picamera2.Picamera2()
config = picam2.create_preview_configuration()
picam2.configure(config)
picam2.start()

frame = picam2.capture_array()
    """)
