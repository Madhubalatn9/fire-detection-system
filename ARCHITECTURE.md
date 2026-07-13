# Fire Detection System - Architecture & Technical Design

## System Design Principles

1. **Modularity**: Independent components (vision, sensors, fusion, API, UI)
2. **Real-time Processing**: Low-latency inference and fusion (<200ms)
3. **Edge Computing**: Optimized for Raspberry Pi Zero 2W constraints
4. **Safety-First**: Human-in-the-loop design with CHECK_REQUIRED fallback
5. **Testability**: Mock sensors enable testing without hardware

## Component Architecture

### 1. Vision Module (YOLO-DKM)

**File**: `backend/models/mock_yolo.py`

**Responsibilities**:
- Fire detection: Localize flame boundaries
- Smoke detection: Identify diffuse smoke regions  
- Spark detection: Detect pre-combustion sparks (SKAttention)
- Frame-by-frame inference

**Input**:
```python
{
    "frame": np.ndarray (640x480x3),
    "inference_mode": "normal|spark_focus"
}
```

**Output**:
```python
{
    "detections": [
        {"label": "fire", "confidence": 0.856, "bbox": [...], "area": ...},
        {"label": "smoke", "confidence": 0.623, "bbox": [...], "area": ...},
    ],
    "fire_conf": 0.856,
    "smoke_conf": 0.623,
    "spark_conf": 0.0,
    "inference_time_ms": 42.5,
    "fps": 10.2
}
```

**Active Modules**:
- **YOLOv8-DKM**: Base multi-scale detection
- **SKAttention**: Spark keypoint attention mechanism
- **DSConv**: Deformable convolution for tubular shapes

### 2. Sensor Module (Hardware Interface)

**File**: `backend/sensors/mock_sensors.py`

**Classes**:

#### MockIRFlammeSensor
```python
ir_sensor = MockIRFlammeSensor(pin=17)
ir_intensity = ir_sensor.read()  # Returns 0.0-1.0
```
- Simulates infrared flame detection
- Realistic noise & trends
- Response simulation

#### MockGasSensor
```python
gas_sensor = MockGasSensor(pin=27)
gas_intensity = gas_sensor.read()  # Returns 0.0-1.0
```
- Simulates combustible gas detection
- Ppm-based readings
- Environmental volatility

#### MockTemperatureSensor
```python
temp_sensor = MockTemperatureSensor(pin=4)
data = temp_sensor.read()  # {"temperature_c": ..., "humidity_percent": ...}
```
- DHT22-like readings
- Temperature drift simulation
- Humidity inverse to temperature

#### MockHardwareSensorArray
```python
sensor_array = MockHardwareSensorArray()
all_data = sensor_array.read_all()  # All sensors at once
sensor_array.start_fire_scenario(duration_sec=30)
```

**Combined Output**:
```json
{
  "ir_sensor_intensity": 0.75,
  "gas_sensor_intensity": 0.45,
  "temperature_c": 28.5,
  "humidity_percent": 65.3,
  "timestamp": 1708519845.123
}
```

### 3. Gated Fusion Engine

**File**: `backend/fusion/gated_fusion.py`

**Core Algorithm**:

```python
# Step 1: Determine Operational Condition
if visual_conf > 0.85 AND smoke_conf < 0.5:
    condition = "A"  # Clear visibility
elif smoke_conf > 0.5 OR visual_conf < 0.7:
    condition = "B"  # Dense smoke (activate hardware)
else:
    condition = "C"  # Early warning (spark focus)

# Step 2: Calculate Adaptive Weights
if condition == "A":
    w_visual = 0.8, w_hardware = 0.2
elif condition == "B":
    w_visual = 0.3-0.5, w_hardware = 0.5-0.7
else:  # C
    w_visual = 0.6, w_hardware = 0.4

# Step 3: Apply Background Noise Correction
if condition == "B":
    sigma = 0.7  # 30% noise reduction
else:
    sigma = 0.85  # 15% noise reduction

# Step 4: Fuse Probabilities
P_hw = (ir_intensity * 0.6 + gas_intensity * 0.4) * sigma
P_fused = w_visual * P_visual + w_hardware * P_hw

# Step 5: Determine Alert Level
if P_fused > 0.90:
    alert = "CRITICAL"
elif spark_conf > 0.75 AND condition == "C":
    alert = "WARNING"  # Spark pre-combustion
elif inference_time > 100ms OR P_fused > 0.65:
    if spark_conf > 0.5 OR P_fused > 0.65:
        alert = "CHECK_REQUIRED"
elif P_fused > 0.6:
    alert = "WARNING"
else:
    alert = "NORMAL"
```

**Input**:
```python
visual_data = {
    "fire_conf": 0.856,
    "smoke_conf": 0.623,
    "spark_conf": 0.0,
    "has_detection": True,
    "inference_time_ms": 42.5
}

hardware_data = {
    "ir_sensor_intensity": 0.75,
    "gas_sensor_intensity": 0.45,
    "temperature_c": 28.5
}
```

**Output**:
```python
{
    "fused_probability": 0.7823,
    "condition": "B",
    "alert_level": "WARNING",
    "active_modules": ["YOLOv8-DKM", "HW-Sensors", "GatedFusion", "DSConv"],
    "fusion_weights": {"visual": 0.5, "hardware": 0.5},
    "confidence_breakdown": {
        "visual_fire": 0.856,
        "smoke": 0.623,
        "spark": 0.0,
        "hw_ir": 0.75,
        "hw_gas": 0.45
    },
    "inference_time_ms": 42.5,
    "timestamp": 1708519845.123
}
```

**History Management**:
- Maintains last 30 detection results
- Provides statistics: avg, min, max probabilities
- Tracks maximum alert level in recent history

### 4. Detection Tracker

**File**: `backend/models/mock_yolo.py`

**Purpose**: Filter noise and provide temporal smoothing

```python
tracker = DetectionTracker(max_history=10)
result = tracker.update(raw_detections)
```

**Features**:
- Temporal smoothing of confidence scores
- Tracking consistency metrics
- Noise filtering across frames

### 5. Flask Backend API

**File**: `backend/app.py`

**Architecture**:
```
Flask App (port 5000)
├── ProcessingThread (daemon)
│   ├── YOLO inference loop (10 FPS)
│   ├── Sensor reading loop
│   ├── Gated fusion algorithm
│   └── State management
└── RESTful API Endpoints
    ├── Status & monitoring
    ├── Detections
    ├── System control
    └── Test scenarios
```

**Processing Thread**:
```python
class FireDetectionProcessor(threading.Thread):
    def run(self):
        while self.running:
            # 1. Run YOLO inference
            yolo_output = yolo_model.infer()
            
            # 2. Update simulation scenarios
            if processing_state["scenario_active"]:
                sensor_array.update_fire_scenario()
            
            # 3. Read hardware sensors
            hw_data = sensor_array.read_all()
            
            # 4. Apply gated fusion
            fusion_result = gated_fusion.fuse(visual_data, hw_data)
            
            # 5. Track detections
            tracker_result = detection_tracker.update(yolo_output["detections"])
            
            # 6. Store results
            processing_state["last_update"] = {timestamp, results}
            
            # 7. Log alerts
            if fusion_result["alert_level"] != "NORMAL":
                processing_state["alert_history"].append(alert)
            
            time.sleep(0.1)  # 100ms = ~10 FPS
```

**API Response Flow**:
```
HTTP Request
    ↓
Flask Route Handler
    ↓
Access processing_state (thread-safe)
    ↓
Format JSON response
    ↓
HTTP Response (JSON)
```

### 6. Web Dashboard

**Files**: 
- `frontend/index.html` - UI structure
- `frontend/css/styles.css` - Styling (dark theme, responsive)
- `frontend/js/api.js` - API client
- `frontend/js/dashboard.js` - Dashboard logic

**Architecture**:

```
Dashboard (Browser)
├── API Client
│   └── FireDetectionAPI class
│       ├── getStatus()
│       ├── getDetections()
│       ├── getFusionData()
│       ├── getHardwareData()
│       └── getAlerts()
├── Dashboard Controller
│   ├── Monitoring Loop (500ms)
│   ├── updateAlert()
│   ├── updateMetrics()
│   ├── updateDetections()
│   ├── updateFusionData()
│   └── updateAlertHistory()
└── UI Panels
    ├── Alert Status
    ├── Real-time Metrics
    ├── Active Modules
    ├── Confidence Breakdown
    ├── Detections
    ├── Fusion Weights
    ├── Hardware Sensors
    ├── Control Panel
    ├── Alert History
    └── System Info
```

**Update Cycle**:
```
500ms Interval
    ↓
getStatus() → updateAlert(), updateMetrics(), updateModules()
getDetections() → updateDetections(), updateConfidenceBars()
getFusionData() → updateFusionWeights()
getHardwareData() → updateSensorValues()
getAlerts() → updateAlertHistory()
    ↓
DOM Updates
    ↓
Visual Feedback
```

## Data Flow Diagram

```
┌─────────────────────────────────────────────────────┐
│               PROCESSING LOOP (10 FPS)              │
│                                                     │
│  Frame 0        Frame 1        Frame 2       ...   │
│  100ms          100ms          100ms               │
│                                                     │
│  ┌──────────────────────────────────────────┐     │
│  │ 1. Vision Model (YOLO-DKM)               │     │
│  │    Filter: fire, smoke, spark            │     │
│  │    Output: confidence scores             │     │
│  └──────────────┬───────────────────────────┘     │
│                 │                                  │
│  ┌──────────────▼───────────────────────────┐     │
│  │ 2. Hardware Sensors                      │     │
│  │    - IR Flame: 0.75                      │     │
│  │    - Gas: 0.45                           │     │
│  │    - Temp: 28.5°C                        │     │
│  └──────────────┬───────────────────────────┘     │
│                 │                                  │
│  ┌──────────────▼───────────────────────────┐     │
│  │ 3. Detection Tracker                     │     │
│  │    - Temporal smoothing                  │     │
│  │    - Noise filtering                     │     │
│  └──────────────┬───────────────────────────┘     │
│                 │                                  │
│  ┌──────────────▼───────────────────────────┐     │
│  │ 4. Gated Fusion Engine                   │     │
│  │    - Determine condition (A/B/C)         │     │
│  │    - Calculate weights                   │     │
│  │    - Fuse probabilities                  │     │
│  │    - Apply noise correction              │     │
│  │    - Determine alert level               │     │
│  └──────────────┬───────────────────────────┘     │
│                 │                                  │
│  ┌──────────────▼───────────────────────────┐     │
│  │ 5. Result Storage                        │     │
│  │    - Update processing_state             │     │
│  │    - Log alerts if needed                │     │
│  │    - Update history                      │     │
│  └──────────────┬───────────────────────────┘     │
│                 │                                  │
└─────────────────┼──────────────────────────────────┘
                  │
                  │ /api/status
                  ├────→ Dashboard (Browser)
                  │ /api/detections
                  ├────→ UI Update Loop (500ms)
                  │ /api/fusion-data
                  └────→ Visual Feedback
```

## State Management

### Processing State
```python
processing_state = {
    "running": bool,           # System active
    "scenario_active": bool,   # Test running
    "current_scenario": str,   # "fire" or "spark"
    "start_time": timestamp,   # When system started
    "frame_count": int,        # Total frames processed
    "last_update": {...},      # Latest results (thread-safe)
    "alert_history": [...]     # Last 100 alerts
}
```

### Thread Safety
- Processing thread writes to `processing_state["last_update"]`
- Flask API reads from `processing_state`
- No locks needed (simple reads/writes, Python GIL)
- For production: use threading.Lock() or queue.Queue()

## Performance Characteristics

### Memory Usage
```
YOLO Model: ~100-150MB
Sensor Mock: ~5MB
Fusion Engine: ~1MB
Flask App: ~30MB
—————————————
Total: ~150-200MB (out of 512MB available)
```

### Latency Breakdown
```
YOLO Inference: 30-50ms
Sensor Read: <1ms
Fusion: 5-10ms
Flask Processing: <5ms
Network: 10-50ms
—————————————
Total: ~50-115ms (frame to API response)
```

### CPU Usage (Pi Zero 2W)
```
YOLO: 30-40%
Sensors: <1%
Fusion: <1%
Flask: 5-10%
—————————————
Total: ~45-60%
```

## Error Handling Strategy

```
Error Detection
    ↓
├─ Inference Error
│  └─ Default to hardware data
├─ Sensor Error
│  └─ Use last known good value
├─ Network Error (dashboard)
│  └─ Reconnect attempt (exponential backoff)
├─ Model Uncertainty
│  └─ Alert → "CHECK_REQUIRED"
└─ System Failure
   └─ Safety shutdown, alert admin
```

## Safety & Reliability

1. **Redundancy**: Multiple detection modalities (vision + hardware)
2. **Fallback**: Hardware sensors if vision fails
3. **Conservative**: Default to CHECK_REQUIRED when uncertain
4. **Monitoring**: Human-in-the-loop required for CRITICAL
5. **Logging**: Track all alerts in history
6. **Testing**: Scenario-based validation

---

**Last Updated**: February 21, 2026
