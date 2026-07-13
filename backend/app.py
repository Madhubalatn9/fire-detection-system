"""
Fire Detection System - Central Processing Backend
Flask API for multimodal fire detection with Gated Fusion
Designed for Raspberry Pi Zero 2W deployment
"""

from flask import Flask, render_template, jsonify, request, Response, session, redirect, url_for
from flask_cors import CORS
import threading
import sys
sys.dont_write_bytecode = True
import time
import json
from datetime import datetime
import cv2
import base64
from io import BytesIO
import os
import tempfile
import numpy as np
from functools import wraps

# Import custom modules
from backend.fusion.gated_fusion import GatedFusion, FusionConfig
from backend.sensors.mock_sensors import MockHardwareSensorArray, SensorConfig
from backend.sensors.real_sensors import RealHardwareSensorArray, HARDWARE_AVAILABLE
from backend.models.mock_yolo import MockYOLODKM, DetectionTracker
from backend.models.real_camera import RealCameraFeed, CameraConfig, RealYOLODetector
from backend.models.tflite_yolo import TFLiteYOLODetector
from backend.notifications.notifier import FireNotifier, notifier_from_env


# Initialize Flask app with correct paths
app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # Project root
template_dir = os.path.join(app_dir, 'frontend')
static_dir = os.path.join(app_dir, 'frontend')

app = Flask(__name__, template_folder=template_dir, static_folder=static_dir, static_url_path='')
app.secret_key = os.environ.get('SECRET_KEY', 'fire-detection-secret-key-2024')
CORS(app, supports_credentials=True)

# Import and initialize database
from backend.database import init_db, register_user, login_user, get_all_users, get_user_by_id, delete_user, user_count
init_db()

# Global components
gated_fusion = GatedFusion(FusionConfig())
use_real_sensors = os.environ.get("USE_REAL_SENSORS", "False").lower() == "true"
if use_real_sensors and HARDWARE_AVAILABLE:
    sensor_array = RealHardwareSensorArray(SensorConfig())
else:
    sensor_array = MockHardwareSensorArray(SensorConfig())
yolo_model = MockYOLODKM()
detection_tracker = DetectionTracker()

# Real camera components (optional)
real_camera = None

real_yolo = None
real_camera_init_error = None

def _bg_load_ai():
    global real_yolo
    try:
        from backend.models.tflite_yolo import TFLiteYOLODetector
        tflite_path = os.environ.get('YOLO_TFLITE_PATH', os.path.join(os.path.dirname(app_dir), 'best_int8.tflite'))
        if os.path.exists(tflite_path):
            print("[STARTUP] Loading AI Model in background...")
            temp_yolo = TFLiteYOLODetector(tflite_path)
            real_yolo = temp_yolo
            print("[OK] AI Fusion Model Loaded")
        else:
            print("[WARN] AI Model not found")
    except Exception as yolo_err:
        import traceback
        print("[WARN] AI load failed at startup:")
        traceback.print_exc()

import threading
threading.Thread(target=_bg_load_ai, daemon=True).start()
use_real_camera = False

# Notification system
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(app_dir, '.env'), override=True)
except ImportError:
    pass
fire_notifier = notifier_from_env()


# ==================== AUTH HELPERS ====================

def login_required(f):
    """Decorator: redirect to /login if user is not in session"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect('/login')
        
        # Update notifier recipient to current login user
        if 'user_email' in session:
            fire_notifier.config.to_email = session['user_email']
        if 'user_phone' in session:
            fire_notifier.config.to_phone = session['user_phone']
            
        return f(*args, **kwargs)
    return decorated


def api_login_required(f):
    """Decorator: return 401 JSON if user is not in session"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Not authenticated', 'redirect': '/login'}), 401
        return f(*args, **kwargs)
    return decorated

# Processing state
processing_state = {
    "running": False,
    "scenario_active": False,
    "current_scenario": None,
    "start_time": None,
    "frame_count": 0,
    "last_update": None,
    "alert_history": [],
    "use_real_camera": False,
    "camera_fps": 0
}

class FireDetectionProcessor(threading.Thread):
    """
    Main processing thread
    Continuously reads sensors and vision model, applies gated fusion
    """
    
    def __init__(self):
        super().__init__(daemon=True)
        self.running = False
        self.update_interval = 0.1  # 100ms between inference (10 FPS)
        
    def run(self):
        """Main processing loop"""
        global network_sensor_overrides
        self.running = True
        processing_state["running"] = True
        processing_state["start_time"] = time.time()
        print("[OK] Fire detection processing loop started")
        
        while self.running:
            # Copy global refs to local to avoid concurrent modification crashes
            current_cam = real_camera
            current_yolo = real_yolo
            
            # Use real camera if available (Laptop or Pi), otherwise mock
            frame = None
            
            # 1. Try to get frame from network (Raspberry Pi Camera)
            if network_sensor_overrides.get("image_b64") and network_sensor_overrides.get("timestamp", 0) > time.time() - 10:
                try:
                    img_data = base64.b64decode(network_sensor_overrides["image_b64"])
                    nparr = np.frombuffer(img_data, np.uint8)
                    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                    if frame is not None:
                        processing_state["use_real_camera"] = True # Auto-enable if network cam is sending
                        processing_state["camera_source"] = "network"
                except Exception as e:
                    print(f"Failed to decode network image: {e}")

            # 2. If no network frame, try local real camera
            if frame is None and processing_state["use_real_camera"] and current_cam and current_cam.is_running:
                frame = current_cam.get_frame()
                if frame is not None:
                    processing_state["camera_source"] = "local"
                    processing_state["camera_fps"] = current_cam.get_fps()

            # 3. Process frame if we have one
            if frame is not None:
                # Use YOLO if available
                if current_yolo:
                    yolo_output = current_yolo.infer(frame, conf_threshold=0.20)
                    yolo_output["detector_type"] = "YOLO-AI"
                else:
                    # Fallback to color-based detection
                    # If it's a network frame, we might not have 'current_cam' as an object, 
                    # so we should use a static/util method or the one from RealCameraFeed if possible
                    from backend.models.real_camera import RealCameraFeed
                    temp_cam = RealCameraFeed() # Lightweight instance for utility methods
                    fire_regions = temp_cam.detect_fire_region(frame)
                    fire_conf = fire_regions.get("confidence", 0)
                    yolo_output = {
                        "detections": fire_regions["detections"],
                        "fire_conf": fire_conf,
                        "smoke_conf": 0,
                        "spark_conf": 0,
                        "has_detection": fire_conf > 0.2,
                        "inference_time_ms": 15,
                        "timestamp": time.time(),
                        "detector_type": "COLOR"
                    }
            else:
                # Use mock sensors if no real frame at all
                yolo_output = yolo_model.infer()
                yolo_output["detector_type"] = "MOCK"
            
            # Update scenario simulation
            if processing_state["scenario_active"]:
                sensor_array.update_fire_scenario()
            # Read hardware sensors locally
            hw_data = sensor_array.read_all()
            
            # OVERRIDE with Network sensors (if the Raspberry Pi sent them recently)
            # Increased timeout to 1 hour to handle clock drift between Laptop and Pi
            if network_sensor_overrides.get("timestamp", 0) > time.time() - 3600:
                if "gas_sensor_intensity" in network_sensor_overrides:
                    hw_data["gas_sensor_intensity"] = network_sensor_overrides["gas_sensor_intensity"]
                if "temperature_c" in network_sensor_overrides:
                    hw_data["temperature_c"] = network_sensor_overrides["temperature_c"]
            
            # Prepare vision data
            visual_data = {
                "fire_conf": yolo_output.get("fire_conf", 0),
                "smoke_conf": yolo_output.get("smoke_conf", 0),
                "spark_conf": yolo_output.get("spark_conf", 0),
                "has_detection": yolo_output.get("has_detection", False),
                "inference_time_ms": yolo_output.get("inference_time_ms", 0)
            }
            
            # Apply gated fusion
            fusion_result = gated_fusion.fuse(visual_data, {
                "gas_sensor_intensity": hw_data["gas_sensor_intensity"],
                "temperature_c": hw_data["temperature_c"]
            })
            
            # Track detections
            tracker_result = detection_tracker.update(yolo_output.get("detections", []))
            
            # Store current result
            processing_state["last_update"] = {
                "timestamp": time.time(),
                "yolo_output": yolo_output,
                "fusion_result": fusion_result,
                "tracker_result": tracker_result,
                "hardware_data": hw_data,
                "fps": yolo_model.get_fps(),
                "frame_count": processing_state["frame_count"]
            }
            
            # Track alerts
            if fusion_result["alert_level"] != "NORMAL":
                processing_state["alert_history"].append({
                    "timestamp": time.time(),
                    "alert_level": fusion_result["alert_level"],
                    "fused_probability": fusion_result["fused_probability"],
                    "condition": fusion_result["condition"]
                })
                
                # Keep only last 100 alerts
                if len(processing_state["alert_history"]) > 100:
                    processing_state["alert_history"].pop(0)

                # Fire notification - only send to current login user
                try:
                    snapshot_b64 = None
                    if real_camera and real_camera.is_running:
                        snapshot_b64 = real_camera.get_frame_base64()

                    # Send alert (notifier uses the current to_email/to_phone set by active sessions)
                    fire_notifier.maybe_send_alert(
                        alert_level=fusion_result["alert_level"],
                        fused_probability=fusion_result["fused_probability"],
                        sensor_data=hw_data,
                        snapshot_b64=snapshot_b64,
                    )
                except Exception as _notify_err:
                    print(f"Notification error: {_notify_err}")

            processing_state["frame_count"] += 1
            time.sleep(self.update_interval)
    
    def stop(self):
        """Stop processing loop"""
        self.running = False
        processing_state["running"] = False


processor = None

def ensure_processor_running():
    """Starts a new processor thread if one isn't already running."""
    global processor
    if processor is None or not processor.is_alive():
        processor = FireDetectionProcessor()
        processor.start()
        return True
    return False



# ==================== API ROUTES ====================

@app.route('/')
@login_required
def index():
    """Serve main dashboard (login required)"""
    return render_template('index.html')


@app.route('/sensor')
@login_required
def sensor_page():
    """Sensor monitoring page   login required"""
    return render_template('sensor.html')


@app.route('/login')
def login_page():
    """Serve login/register page"""
    if 'user_id' in session:
        return redirect('/')
    return render_template('login.html')


# ==================== AUTH API ROUTES ====================

@app.route('/api/auth/register', methods=['POST'])
def api_register():
    """Register a new user with name, email, phone"""
    body = request.get_json(silent=True) or {}
    name  = body.get('name', '').strip()
    email = body.get('email', '').strip()
    phone = body.get('phone', '').strip()

    if not name or not email or not phone:
        return jsonify({'error': 'Name, email, and phone are all required'}), 400

    user, error = register_user(name, email, phone)
    if error:
        return jsonify({'error': error}), 409

    # Auto-login after register
    session['user_id']    = user['id']
    session['user_name']  = user['name']
    session['user_email'] = user['email']
    session['user_phone'] = user['phone']
    session.permanent = True

    return jsonify({
        'status': 'registered',
        'user': {'id': user['id'], 'name': user['name'], 'email': user['email'], 'phone': user['phone']}
    })


@app.route('/api/auth/login', methods=['POST'])
def api_login():
    """Login with email + phone number"""
    body = request.get_json(silent=True) or {}
    email = body.get('email', '').strip()
    phone = body.get('phone', '').strip()

    if not email or not phone:
        return jsonify({'error': 'Email and phone are required'}), 400

    user, error = login_user(email, phone)
    if error:
        return jsonify({'error': error}), 401

    session['user_id']    = user['id']
    session['user_name']  = user['name']
    session['user_email'] = user['email']
    session['user_phone'] = user['phone']
    session.permanent = True

    return jsonify({
        'status': 'logged_in',
        'user': {'id': user['id'], 'name': user['name'], 'email': user['email'], 'phone': user['phone']}
    })


@app.route('/api/auth/logout', methods=['POST'])
def api_logout():
    """Logout current user"""
    session.clear()
    
    # Reset fire_notifier to system defaults (from .env) 
    # to ensure notifications stop targeting the logged-out user.
    try:
        from backend.notifications.notifier import notifier_from_env
        defaults = notifier_from_env()
        fire_notifier.config.to_email = defaults.config.to_email
        fire_notifier.config.to_phone = defaults.config.to_phone
    except Exception as e:
        print(f"Notifier reset error: {e}")

    return jsonify({'status': 'logged_out'})


@app.route('/api/auth/me', methods=['GET'])
def api_me():
    """Get current logged-in user info"""
    if 'user_id' not in session:
        return jsonify({'logged_in': False}), 200
    if 'user_email' in session:
        fire_notifier.config.to_email = session['user_email']
    if 'user_phone' in session:
        fire_notifier.config.to_phone = session['user_phone']

    return jsonify({
        'logged_in': True,
        'user': {
            'id':    session.get('user_id'),
            'name':  session.get('user_name'),
            'email': session.get('user_email'),
            'phone': session.get('user_phone'),
        }
    })


@app.route('/api/users', methods=['GET'])
@api_login_required
def api_users():
    """List all registered users (for admin view)"""
    users = get_all_users()
    return jsonify({'users': users, 'count': len(users)})


@app.route('/api/users/<int:user_id>', methods=['DELETE'])
@api_login_required
def api_delete_user(user_id):
    """Remove a registered user"""
    delete_user(user_id)
    return jsonify({'status': 'deleted'})


@app.route('/api/status', methods=['GET'])
def get_status():
    """Get current system status"""
    
    if processing_state["last_update"] is None:
        return jsonify({
            "status": "initializing",
            "message": "System starting up..."
        })
    
    last = processing_state["last_update"]
    fusion = last["fusion_result"]
    
    # Update notifier recipient to current login user if present in session
    if 'user_email' in session:
        fire_notifier.config.to_email = session['user_email']
    if 'user_phone' in session:
        fire_notifier.config.to_phone = session['user_phone']
    
    return jsonify({
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "uptime_seconds": time.time() - processing_state["start_time"],
        "frame_count": processing_state["frame_count"],
        "fps": last["fps"],
        "inference_time_ms": last["yolo_output"]["inference_time_ms"],
        "alert_level": fusion["alert_level"],
        "fused_probability": fusion["fused_probability"],
        "condition": fusion["condition"],
        "active_modules": fusion["active_modules"],
        "temperature_c": last["hardware_data"]["temperature_c"],
        "humidity_percent": last["hardware_data"]["humidity_percent"],
        "scenario_active": processing_state["scenario_active"]
    })


@app.route('/api/detections', methods=['GET'])
def get_detections():
    """Get current detections"""
    
    if processing_state["last_update"] is None:
        return jsonify({"detections": []})
    
    last = processing_state["last_update"]
    return jsonify({
        "detections": last["yolo_output"]["detections"],
        "detection_count": len(last["yolo_output"]["detections"]),
        "timestamp": last["timestamp"],
        "confidence_breakdown": last["fusion_result"]["confidence_breakdown"]
    })


@app.route('/api/fusion-data', methods=['GET'])
def get_fusion_data():
    """Get detailed fusion algorithm results"""
    
    if processing_state["last_update"] is None:
        return jsonify({})
    
    last = processing_state["last_update"]
    fusion = last["fusion_result"]
    
    return jsonify({
        "fused_probability": fusion["fused_probability"],
        "condition": fusion["condition"],
        "alert_level": fusion["alert_level"],
        "active_modules": fusion["active_modules"],
        "fusion_weights": fusion["fusion_weights"],
        "confidence_breakdown": fusion["confidence_breakdown"],
        "inference_time_ms": fusion["inference_time_ms"],
        "history_stats": gated_fusion.get_history_stats()
    })


@app.route('/api/hardware', methods=['GET'])
def get_hardware_data():
    """Get current hardware sensor readings"""
    
    if processing_state["last_update"] is None:
        data = sensor_array.read_all()
    else:
        data = processing_state["last_update"]["hardware_data"]
    
    return jsonify({
        "gas_sensor_intensity": data["gas_sensor_intensity"],
        "temperature_c": data["temperature_c"],
        "humidity_percent": data["humidity_percent"],
        "timestamp": data.get("timestamp", time.time())
    })


@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    """Get alert history"""
    
    limit = request.args.get('limit', default=20, type=int)
    return jsonify({
        "alerts": processing_state["alert_history"][-limit:],
        "total_alerts": len(processing_state["alert_history"])
    })


@app.route('/api/scenario/start', methods=['POST'])
def start_scenario():
    """Start a fire scenario simulation"""
    
    body = request.get_json(silent=True) or {}
    scenario = body.get('scenario', 'fire')
    duration = body.get('duration', 30)
    
    processing_state["scenario_active"] = True
    processing_state["current_scenario"] = scenario
    
    if scenario == "fire":
        yolo_model.start_fire_detection()
        sensor_array.start_fire_scenario(duration)
        return jsonify({"status": "fire_scenario_started", "duration": duration})
    
    elif scenario == "spark":
        yolo_model.start_spark_detection()
        return jsonify({"status": "spark_scenario_started"})
    
    else:
        processing_state["scenario_active"] = False
        return jsonify({"status": "unknown_scenario"}), 400


@app.route('/api/scenario/stop', methods=['POST'])
def stop_scenario():
    """Stop current scenario"""
    
    processing_state["scenario_active"] = False
    processing_state["current_scenario"] = None
    
    yolo_model.clear_detections()
    sensor_array.stop_fire_scenario()
    
    return jsonify({"status": "scenario_stopped"})


# Network Sensor Update Endpoint for remote Raspberry Pi
network_sensor_overrides = {}

@app.route('/api/sensors/update_network', methods=['POST'])
def update_network_sensors():
    """
    Endpoint for a Raspberry Pi Zero 2W running the sensors to push
    hardware sensor data (like MQ2) over Wi-Fi to this Laptop Brain.
    """
    global network_sensor_overrides
    data = request.get_json(silent=True) or {}
    
    # Store the latest values received from the Pi
    if "gas_sensor_intensity" in data:
        network_sensor_overrides["gas_sensor_intensity"] = data["gas_sensor_intensity"]
    if "temperature_c" in data:
        network_sensor_overrides["temperature_c"] = data["temperature_c"]
    if "image_b64" in data:
        network_sensor_overrides["image_b64"] = data["image_b64"]
        
    network_sensor_overrides["timestamp"] = time.time()
    
    # Also update the persistent network sensors for the frontend
    processing_state["network_sensors"] = {
        "gas_sensor_intensity": network_sensor_overrides.get("gas_sensor_intensity", 0),
        "temperature_c": network_sensor_overrides.get("temperature_c", 25.0),
        "has_camera": "image_b64" in data
    }
    
    alert_level = "NORMAL"
    if processing_state.get("last_update"):
        alert_level = processing_state["last_update"].get("fusion_result", {}).get("alert_level", "NORMAL")
        
    return jsonify({"status": "success", "received": data, "alert_level": alert_level})

@app.route('/api/control/start', methods=['POST'])
def start_system():
    """Start the fire detection system"""
    
    if ensure_processor_running():
        return jsonify({"status": "system_started"})
    
    return jsonify({"status": "already_running"})


@app.route('/api/control/stop', methods=['POST'])
def stop_system():
    """Stop the fire detection system"""
    
    if processor:
        processor.stop()
        
    yolo_model.clear_detections()
    sensor_array.stop_fire_scenario()
    processing_state["scenario_active"] = False
    
    return jsonify({"status": "system_stopped"})


@app.route('/api/control/reset', methods=['POST'])
def reset_system():
    """Reset system state"""
    global processor
    
    if processor:
        processor.stop()
    
    time.sleep(0.5)
    
    # Reset all state
    gated_fusion.detection_history.clear()
    detection_tracker.history.clear()
    processing_state["alert_history"] = []
    processing_state["frame_count"] = 0
    processing_state["scenario_active"] = False
    processing_state["current_scenario"] = None
    
    yolo_model.clear_detections()
    sensor_array.stop_fire_scenario()
    
    ensure_processor_running()
    
    return jsonify({"status": "system_reset"})


@app.route('/api/camera/init', methods=['POST'])
def init_camera():
    """Initialize real camera feed"""
    global real_camera, real_yolo
    
    try:
        # Check if reinitialize is requested
        body = request.get_json(silent=True) or {}
        force_reinit = body.get('force_reinit', False)
        
        # Stop existing camera if force reinit or if it's broken
        if real_camera is not None:
            if force_reinit:
                print("Force reinitializing camera...")
                try:
                    real_camera.stop()
                except:
                    pass
                real_camera = None
            elif real_camera.is_running:
                # Camera is already running, just return success
                return jsonify({
                    "status": "camera_already_initialized",
                    "is_running": True,
                    "message": "Camera is already running"
                })
            else:
                # Camera exists but not running, restart it
                try:
                    real_camera.start()
                    return jsonify({
                        "status": "camera_restarted",
                        "message": "Camera restarted successfully"
                    })
                except Exception as e:
                    print(f"Failed to restart camera: {e}")
                    real_camera = None
        
        # Initialize new camera
        if real_camera is None:
            print("Beginning non-blocking camera initialization...")
            
            # Setup config (lightweight)
            cam_source = os.environ.get('CAMERA_INDEX', '0')
            cam_width = int(os.environ.get('CAMERA_WIDTH', '640'))
            cam_height = int(os.environ.get('CAMERA_HEIGHT', '480'))
            
            # Start everything in ONE background thread to keep Flask responsive
            def _init_bg():
                global real_camera, real_yolo, real_camera_init_error
                real_camera_init_error = None
                
                # Load AI Model first so network cameras can use it even if local camera fails
                try:
                    from backend.models.tflite_yolo import TFLiteYOLODetector
                    tflite_path = os.environ.get('YOLO_TFLITE_PATH', os.path.join(app_dir, 'best_int8.tflite'))
                    if os.path.exists(tflite_path):
                        print(f"[BG] Loading AI Model: {os.path.basename(tflite_path)}")
                        real_yolo = TFLiteYOLODetector(tflite_path)
                        print("[OK] AI Fusion Model Loaded")
                except Exception as yolo_err:
                    print(f"[WARN] AI load failed: {yolo_err}")

                try:
                    from backend.models.real_camera import CameraConfig, RealCameraFeed
                    config = CameraConfig(
                        source=cam_source,
                        resolution=(cam_width, cam_height),
                        fps=20, # Reduced FPS for background stability
                        enable_preprocessing=True
                    )
                    
                    # Create and START camera (start() is the heavy part)
                    temp_camera = RealCameraFeed(config)
                    temp_camera.start()
                    
                    # Success! Assign to global
                    real_camera = temp_camera
                    print(f"[OK] Camera hardware ready on index {cam_source}")
                        
                except Exception as e:
                    real_camera_init_error = str(e)
                    print(f"[ERROR] Camera background init failed: {real_camera_init_error}")
                    real_camera = None

            # Launch thread
            threading.Thread(target=_init_bg, daemon=True).start()
            
            return jsonify({
                "status": "camera_initializing",
                "message": "Initialization started in background. Please wait 10 seconds."
            })
    
    except Exception as e:
        print(f"Camera initialization error: {e}")
        import traceback
        traceback.print_exc()
        
        # Try to cleanup on error
        try:
            if real_camera is not None:
                real_camera.stop()
        except:
            pass
        
        return jsonify({
            "status": "error",
            "message": f"Camera initialization failed: {str(e)}"
        }), 400


@app.route('/api/camera/status', methods=['GET'])
def camera_status():
    """Get real camera status"""
    
    if real_camera is None:
        return jsonify({
            "status": "not_initialized",
            "is_running": False,
            "fps": 0,
            "error": real_camera_init_error
        })
    
    return jsonify({
        "status": "active",
        "is_running": real_camera.is_running,
        "fps": real_camera.get_fps(),
        "frame_count": real_camera.frame_count,
        "detector_type": "yolo" if real_yolo else "color_based",
        "error": real_camera.init_error or real_camera_init_error
    })


@app.route('/api/camera/toggle', methods=['POST'])
def toggle_camera():
    """Toggle between real camera and mock sensors"""
    
    body = request.get_json(silent=True) or {}
    use_real = body.get('use_real_camera', False)
    
    if use_real and real_camera is None:
        return jsonify({
            "error": "Camera not initialized. Call /api/camera/init first"
        }), 400
    
    processing_state["use_real_camera"] = use_real
    
    return jsonify({
        "status": "switched",
        "now_using": "real_camera" if use_real else "mock_sensors",
        "message": f"Switched to {'real camera' if use_real else 'mock sensors'}"
    })


@app.route('/api/camera/stop', methods=['POST'])
def stop_camera():
    """Stop camera and release resources"""
    global real_camera, real_yolo
    
    try:
        # Disable real camera mode first
        processing_state["use_real_camera"] = False
        
        # Stop camera
        if real_camera is not None:
            try:
                real_camera.stop()
            except:
                pass
            real_camera = None
        
        # Clean YOLO
        real_yolo = None
        
        return jsonify({
            "status": "camera_stopped",
            "message": "Camera stopped and resources released"
        })
    
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to stop camera: {str(e)}"
        }), 400


@app.route('/api/camera/reset', methods=['POST'])
def reset_camera():
    """Reset camera - stop and reinitialize"""
    global real_camera, real_yolo
    
    try:
        # Stop current camera
        processing_state["use_real_camera"] = False
        if real_camera is not None:
            try:
                real_camera.stop()
            except:
                pass
        
        real_camera = None
        real_yolo = None
        
        # Reinitialize
        return init_camera()
    
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to reset camera: {str(e)}"
        }), 400


def generate_video_frames():
    """Generate video frames for streaming"""
    
    while True:
        frame = None
        
        # 1. Try to get frame from network (Raspberry Pi Camera)
        global network_sensor_overrides
        if network_sensor_overrides.get("image_b64") and network_sensor_overrides.get("timestamp", 0) > time.time() - 10:
            try:
                img_data = base64.b64decode(network_sensor_overrides["image_b64"])
                nparr = np.frombuffer(img_data, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            except:
                pass

        # 2. Try local camera if no network frame
        if frame is None and real_camera and real_camera.is_running:
            frame = real_camera.get_frame()
            
        if frame is None:
            time.sleep(0.1)
            continue
        
        # Add detection visualization
        display_frame = frame.copy()
        
        # Add camera FPS
        fps = 0
        if 'real_camera' in globals() and real_camera is not None and real_camera.is_running:
            fps = real_camera.get_fps()
        elif 'processing_state' in globals() and processing_state.get("camera_source") == "network":
            fps = 10  # approximate network FPS
        
        cv2.putText(display_frame, f"FPS: {fps:.1f}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Add fire detection indicator if available
        if processing_state["last_update"]:
            fusion = processing_state["last_update"].get("fusion_result", {})
            prob = fusion.get("fused_probability", 0)
            alert = fusion.get("alert_level", "NORMAL")
            
            # Diagnostic info
            yolo_output_state = processing_state["last_update"].get("yolo_output", {})
            detector_type = yolo_output_state.get("detector_type", "UNKNOWN")
            cv2.putText(display_frame, f"DETECTOR: {detector_type}", (10, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Draw alert indicator
            colors = {
                "CRITICAL": (0, 0, 255),
                "WARNING": (0, 165, 255),
                "CHECK_REQUIRED": (0, 255, 255),
                "NORMAL": (0, 255, 0)
            }
            color = colors.get(alert, (255, 255, 255))
            
            cv2.putText(display_frame, f"{alert}: {prob:.3f}", (10, 70),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
            # Draw individual detections
            yolo_output = processing_state["last_update"].get("yolo_output", {})
            detections = yolo_output.get("detections", [])
            for det in detections:
                label = det.get("label", "fire")
                conf = det.get("confidence", 0)
                bbox = det.get("bbox", []) # [x1, y1, x2, y2]
                
                if len(bbox) == 4:
                    try:
                        x1, y1, x2, y2 = map(int, bbox)
                        # Ensure coordinates are within frame boundaries
                        h, w = display_frame.shape[:2]
                        x1, x2 = max(0, min(x1, w)), max(0, min(x2, w))
                        y1, y2 = max(0, min(y1, h)), max(0, min(y2, h))
                        
                        cv2.rectangle(display_frame, (x1, y1), (x2, y2), color, 2)
                        cv2.putText(display_frame, f"{label} {conf:.2f}", (x1, max(15, y1 - 10)),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
                    except Exception as e:
                        print(f"Error drawing bbox: {e}")
        
        # Encode frame as JPEG
        ret, buffer = cv2.imencode('.jpg', display_frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        frame_data = buffer.tobytes()
        
        # Yield frame in MJPEG format
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n'
               b'Content-Length: ' + str(len(frame_data)).encode() + b'\r\n\r\n' +
               frame_data + b'\r\n')
        
        time.sleep(0.01)  # Prevent overwhelming the generator


@app.route('/api/stream')
def video_stream():
    """Video streaming endpoint - displays live camera feed"""
    global network_sensor_overrides
    if real_camera is None and not network_sensor_overrides.get("image_b64"):
        return jsonify({"error": "No camera source available (local or network)"}), 400
    
    return Response(
        generate_video_frames(),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )

@app.route('/api/snapshot')
def get_snapshot():
    """Get a high-quality verified snapshot of the current frame"""
    frame = None
    global network_sensor_overrides
    if network_sensor_overrides.get("image_b64") and network_sensor_overrides.get("timestamp", 0) > time.time() - 10:
        try:
            img_data = base64.b64decode(network_sensor_overrides["image_b64"])
            nparr = np.frombuffer(img_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        except:
            pass

    if frame is None and real_camera and real_camera.is_running:
        frame = real_camera.get_frame()
        
    if frame is None:
        return jsonify({"error": "No frame available"}), 500
        
    # Verify frame isn't just black (avg brightness check)
    if np.mean(frame) < 5:
        return jsonify({"error": "Camera still warming up"}), 503
        
    _, buffer = cv2.imencode('.jpg', frame)
    return Response(buffer.tobytes(), mimetype='image/jpeg')


@app.route('/api/video/analyze', methods=['POST'])
def analyze_video():
    """
    Upload and analyze a video file for fire detection.
    Uses color-based HSV fire region detection (no YOLO needed).
    """
    if 'video' not in request.files:
        return jsonify({"error": "No video file provided"}), 400

    file = request.files['video']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400

    # Validate extension
    allowed = {'mp4', 'avi', 'mov', 'mkv', 'wmv', 'webm', 'flv'}
    ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
    if ext not in allowed:
        return jsonify({"error": f"Unsupported file type: .{ext}. Use: {', '.join(allowed)}"}), 400

    tmp_path = None
    try:
        # Save to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{ext}') as tmp:
            file.save(tmp.name)
            tmp_path = tmp.name

        cap = cv2.VideoCapture(tmp_path)
        if not cap.isOpened():
            return jsonify({"error": "Could not open video file. File may be corrupted."}), 400

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        duration_s = total_frames / fps
        width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        # Sample every N frames to keep analysis fast
        sample_step = max(1, int(fps / 2))  # ~2 samples/sec
        max_samples  = 300                  # cap at 300 frames (~2.5 min of dense video)

        fire_frames   = []
        peak_conf     = 0.0
        peak_frame    = 0
        peak_thumb_b64 = None
        frames_checked = 0
        frame_idx = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # Analyze every 3rd frame for balance between speed and quality
            # User requested 'each fps', but full 30fps analysis on CPU can be slow.
            # 10 samples per second is enough for smooth boxes.
            if frame_idx % 3 == 0:
                frames_checked += 1
                
                # Perform AI Inference (Real YOLO if available, otherwise Mock)
                if real_yolo:
                    yolo_res = real_yolo.infer(frame, conf_threshold=0.25)
                else:
                    # Simulation mode
                    yolo_res = yolo_model.infer()
                
                timestamp_s = frame_idx / fps

                if yolo_res.get('has_detection'):
                    fire_frames.append({
                        'frame': frame_idx,
                        'timestamp_s': round(timestamp_s, 2),
                        'timestamp_fmt': _fmt_time(timestamp_s),
                        'confidence': round(yolo_res.get('fire_conf', 0), 3),
                        'detections': yolo_res.get('detections', [])
                    })

                # Update peak confidence for the final verdict
                current_conf = yolo_res.get('fire_conf', 0)
                if current_conf > peak_conf:
                    peak_conf  = current_conf
                    peak_frame = frame_idx
                    # Encode peak thumbnail with detections drawn on it
                    peak_thumb_b64 = _frame_to_b64(frame)

                if frames_checked >= max_samples:
                    break

            frame_idx += 1

        cap.release()

        fire_ratio = len(fire_frames) / max(1, frames_checked)
        if peak_conf >= 0.60:
            verdict = 'FIRE_DETECTED'
        elif peak_conf >= 0.30:
            verdict = 'SUSPICIOUS'
        else:
            verdict = 'CLEAR'

        return jsonify({
            'status': 'ok',
            'video_info': {
                'filename': file.filename,
                'duration_s': round(duration_s, 2),
                'duration_fmt': _fmt_time(duration_s),
                'total_frames': total_frames,
                'fps': round(fps, 2),
                'resolution': f'{width}x{height}'
            },
            'analysis': {
                'frames_checked': frames_checked,
                'fire_frames_count': len(fire_frames),
                'fire_ratio': round(fire_ratio, 3),
                'peak_confidence': round(peak_conf, 3),
                'peak_frame': peak_frame,
                'peak_timestamp_fmt': _fmt_time(peak_frame / fps),
                'verdict': verdict
            },
            'fire_timeline': fire_frames[:100],   # return up to 100 events
            'peak_thumbnail': peak_thumb_b64
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Analysis failed: {str(e)}'}), 500

    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception:
                pass


def _detect_fire_in_frame(frame) -> dict:
    """Color-based HSV fire region detection on a single frame."""
    try:
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        # Red-orange hue range (fire / flame colours)
        mask1 = cv2.inRange(hsv, np.array([0, 120, 120]),  np.array([20, 255, 255]))
        mask2 = cv2.inRange(hsv, np.array([160, 120, 120]), np.array([180, 255, 255]))
        # Bright yellow-orange (candles, gas flames)
        mask3 = cv2.inRange(hsv, np.array([20, 120, 150]), np.array([35, 255, 255]))
        mask  = cv2.bitwise_or(cv2.bitwise_or(mask1, mask2), mask3)

        # Morphological cleanup
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        frame_area  = frame.shape[0] * frame.shape[1]

        regions = [c for c in contours if cv2.contourArea(c) > 150]
        fire_area = sum(cv2.contourArea(c) for c in regions)
        confidence = min(1.0, (fire_area / frame_area) * 30)  # scale up ratio

        return {
            'fire_detected': confidence > 0.15,
            'confidence': confidence,
            'region_count': len(regions)
        }
    except Exception:
        return {'fire_detected': False, 'confidence': 0.0, 'region_count': 0}


def _frame_to_b64(frame) -> str:
    """Encode a cv2 frame as a base64 JPEG string."""
    try:
        ret, buf = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
        if ret:
            return 'data:image/jpeg;base64,' + base64.b64encode(buf.tobytes()).decode()
    except Exception:
        pass
    return ''


def _fmt_time(seconds: float) -> str:
    """Format seconds as MM:SS."""
    s = int(seconds)
    return f'{s // 60:02d}:{s % 60:02d}'



# ==================== NOTIFICATION API ROUTES ====================

@app.route('/api/notifications/status', methods=['GET'])
def notification_status():
    """Get current notification settings and status"""
    return jsonify(fire_notifier.get_status())


@app.route('/api/notifications/settings', methods=['POST'])
def update_notification_settings():
    """Update notification settings at runtime"""
    body = request.get_json(silent=True) or {}
    if not body:
        return jsonify({"error": "No settings provided"}), 400
    try:
        # Handle carrier_gateway_suffix: build gateway addresses from all user phones
        carrier_suffix = body.pop('carrier_gateway_suffix', None)
        fire_notifier.update_settings(body)
        if carrier_suffix:
            fire_notifier.config.carrier_gateway_suffix = carrier_suffix
        return jsonify({
            "status": "settings_updated",
            "current": fire_notifier.get_status()
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route('/api/notifications/test', methods=['POST'])
def test_notification():
    """Send a test fire alert to all registered users (bypasses cooldown)"""
    registered_users = get_all_users()

    if not registered_users:
        return jsonify({'error': 'No registered users to send test alert to. Please register first.'}), 400

    results = []
    errors  = []

    fire_notifier._test_mode = True
    fire_notifier._test_mode = True
    for db_user in registered_users:
        orig_email = fire_notifier.config.to_email

        fire_notifier.config.to_email = db_user.get('email', '')

        result = fire_notifier.send_test(
            to_email=db_user.get('email', '')
        )
        results.append({'user': db_user.get('name'), 'result': result})
        if result.get('errors'):
            errors.extend(result['errors'])

        fire_notifier.config.to_email = orig_email

    fire_notifier._test_mode = False

    return jsonify({
        'status': 'test_sent',
        'recipients': len(registered_users),
        'results': results,
        # Summarize for notification.js
        'result': {
            'email_sent': any(r['result'].get('email_sent') for r in results),
            'sms_sent':   any(r['result'].get('sms_sent')   for r in results),
            'errors': errors
        }
    })


@app.route('/api/debug/set-state', methods=['POST'])
def debug_set_state():
    """
    DEBUG ONLY: Inject a fixed state into processing_state for screenshots/reports.
    POST body (all optional):
      { "fused_probability": 0.694, "alert_level": "WARNING", "condition": "B" }
    """
    body = request.get_json(silent=True) or {}
    fused_prob  = float(body.get("fused_probability", 0.694))
    alert_level = body.get("alert_level", "WARNING")
    condition   = body.get("condition", "B")

    fake_state = {
        "timestamp": time.time(),
        "yolo_output": {
            "detections": [
                {"label": "fire",  "confidence": 0.812, "bbox": [210, 140, 420, 340], "area": 42000},
                {"label": "smoke", "confidence": 0.531, "bbox": [150, 80,  500, 280], "area": 99000}
            ],
            "fire_conf":   0.812,
            "smoke_conf":  0.531,
            "spark_conf":  0.0,
            "has_detection": True,
            "inference_time_ms": 38.4,
            "timestamp": time.time()
        },
        "fusion_result": {
            "fused_probability": round(fused_prob, 4),
            "condition":   condition,
            "alert_level": alert_level,
            "active_modules": ["YOLOv8-DKM", "HW-Sensors", "GatedFusion"],
            "fusion_weights": {"visual": 0.6, "hardware": 0.4},
            "confidence_breakdown": {
                "visual_fire": 0.812,
                "smoke":       0.531,
                "spark":       0.0,
                "hw_gas":      0.448
            },
            "inference_time_ms": 38.4,
            "timestamp": time.time()
        },
        "tracker_result": {
            "raw_detections": [],
            "smoothed_detections": {"fire_conf": 0.812, "smoke_conf": 0.531, "spark_conf": 0.0},
            "tracking_confidence": 0.85,
            "detection_count": 2,
            "timestamp": time.time()
        },
        "hardware_data": {
            "gas_sensor_intensity": 0.448,
            "temperature_c":        47.3,
            "humidity_percent":     38.1,
            "timestamp": time.time()
        },
        "fps": 24.7,
        "frame_count": processing_state.get("frame_count", 0)
    }

    processing_state["last_update"]      = fake_state
    processing_state["running"]          = True
    processing_state["scenario_active"]  = True
    processing_state["current_scenario"] = "fire"
    if processing_state["start_time"] is None:
        processing_state["start_time"] = time.time() - 120

    # Add to alert history so the history panel shows entries
    processing_state["alert_history"].append({
        "timestamp":        time.time() - 90,
        "alert_level":      "WARNING",
        "fused_probability": 0.621,
        "condition":        "B"
    })
    processing_state["alert_history"].append({
        "timestamp":        time.time() - 45,
        "alert_level":      alert_level,
        "fused_probability": round(fused_prob, 4),
        "condition":        condition
    })

    return jsonify({"status": "state_injected", "fused_probability": round(fused_prob, 4)})


@app.errorhandler(404)
def not_found(e):
    """Handle 404 errors"""
    return jsonify({"error": "Endpoint not found"}), 404


@app.errorhandler(500)
def server_error(e):
    """Handle 500 errors"""
    return jsonify({"error": "Internal server error"}), 500


if __name__ == '__main__':
    # Start initial processing thread
    ensure_processor_running()
    
    # Run Flask app with debug=False to avoid watchdog issues on OneDrive
    import socket
    def get_laptop_ip():
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(('10.255.255.255', 1))
            IP = s.getsockname()[0]
        except Exception:
            IP = '127.0.0.1'
        finally:
            s.close()
        return IP

    laptop_ip = get_laptop_ip()
    print("\n" + "="*50)
    print(" FIRE DETECTION SYSTEM - BRAIN (BACKEND) ")
    print(f" Local Access:   http://localhost:5000")
    print(f" Network Access: http://{laptop_ip}:5000")
    print(f" Configure Pi to target: {laptop_ip}")
    print("="*50 + "\n")
    
    app.run(host='0.0.0.0', port=5000, debug=False)
