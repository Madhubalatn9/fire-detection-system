# Fire Detection System - Comprehensive Documentation

## Project Overview

**Multimodal Early-Stage Combustion Detection System** powered by:
- 🎥 **YOLO-DKM Vision Model** - Real-time fire/smoke/spark detection
- 🔄 **Gated Fusion Algorithm** - Intelligent multi-modal data fusion
- 🌡️ **Hardware Sensors** - IR flame, gas, and temperature detection
- 💻 **Raspberry Pi Zero 2W** - Lightweight edge computing platform
- 🌐 **Web Dashboard** - Real-time monitoring and control

## Core Features

### 1. Gated Fusion Algorithm
**Multi-modal data combination** with three operational conditions:

| Condition | Description | Visual Confidence | Smoke Level | Primary Data |
|-----------|-------------|------------------|------------|--------------|
| **A** | Clear Visibility | > 0.85 | < 0.5 | Visual (80%) + Hardware (20%) |
| **B** | Dense Smoke | < 0.85 | > 0.5 | Visual (30-50%) + Hardware (50-70%) |
| **C** | Early Warning | Variable | Variable | Visual focus on sparks + Hardware |

**Mathematical Model:**
$$P_{fused} = w_{visual} \cdot P_{visual} + w_{hardware} \cdot \sigma \cdot P_{hardware}$$

Where:
- $w_{visual}, w_{hardware}$ = Learned fusion weights
- $\sigma$ = Background interference correction factor (0.7-0.85)
- $P_{visual}$ = YOLO-DKM confidence score
- $P_{hardware}$ = Normalized hardware sensor reading

### 2. Alert System

```
Fused Probability  →  Alert Level
─────────────────────────────────
> 0.90            →  🔴 CRITICAL
> 0.75            →  🟡 WARNING
> 0.60            →  🔵 CHECK_REQUIRED
≤ 0.60            →  🟢 NORMAL
```

**Safety Protocol**: In cases of extreme sensor noise or model uncertainty, default to "CHECK_REQUIRED" status to ensure human-in-the-loop safety.

### 3. Vision Model (YOLO-DKM)

**Detection Capabilities:**
- **Fire Detection**: Flame boundary localization
- **Smoke Detection**: Diffuse smoke regions
- **Spark Detection**: Tiny granular pre-combustion sparks (with SKAttention)

**Inference Specs:**
- Input: 640×480 RGB frames
- Output: Bounding boxes + confidence scores
- Target Inference Time: < 50ms (30-50ms on Raspberry Pi Zero 2W)
- Target FPS: 10 FPS

**Active Modules:**
- **YOLOv8-DKM**: Base detection model
- **SKAttention**: Spark attention mechanism
- **DSConv**: Tubular flame shape tracking

### 4. Hardware Sensors (Mock for Testing)

#### IR Flame Sensor
- **Detects**: Infrared radiation (flame signature)
- **Range**: 0-1 (normalized)
- **Noise**: ±5%
- **Response**: Microseconds to 100ms

#### Gas Sensor (MQ-9 type)
- **Detects**: CO, combustible gases
- **Range**: 0-1000 ppm (normalized 0-1)
- **Sensitivity**: Increases with combustion
- **Response Time**: 10-30 seconds

#### Temperature Sensor (DHT22-like)
- **Range**: -40°C to 80°C
- **Accuracy**: ±0.5°C
- **Humidity**: 0-100%

### 5. Real-time Dashboard

**Monitoring Panels:**
- ⚠️ Alert Status (live probability)
- 📊 Real-time Metrics (FPS, inference time, condition, temperature)
- 🔧 Active Modules (visual indicator)
- 🎯 Confidence Breakdown (per-detector scores)
- 🎬 Current Detections (active fire/smoke/spark)
- ⚙️ Fusion Weights (visual vs hardware balance)
- 🌡️ Hardware Sensors (raw sensor values)
- 📜 Alert History (last 20 alerts)
- 🎮 Control Panel (start/stop/reset, test scenarios)

## System Architecture

```
┌─────────────────────────────────────────────┐
│         Raspberry Pi Zero 2W                │
├─────────────────────────────────────────────┤
│                                             │
│  ┌──────────────┐      ┌──────────────┐   │
│  │  Camera      │      │ GPIO Sensors │   │
│  │ (optional)   │      │ (optional)   │   │
│  └──────┬───────┘      └──────┬───────┘   │
│         │                      │            │
│  ┌──────▼──────────────────────▼─────┐    │
│  │   Backend (Flask + Python)        │    │
│  │                                   │    │
│  │  ┌─────────────────────────────┐ │    │
│  │  │  Vision Model (YOLO-DKM)  │ │    │
│  │  │  - Fire detection          │ │    │
│  │  │  - Smoke detection         │ │    │
│  │  │  - Spark detection (SK)    │ │    │
│  │  │  - Inference: 30-50ms      │ │    │
│  │  └────────┬────────────────────┘ │    │
│  │           │                       │    │
│  │  ┌────────▼────────┐             │    │
│  │  │ Sensor Input    │             │    │
│  │  │ - Mock IR       │             │    │
│  │  │ - Mock Gas      │             │    │
│  │  │ - Mock Temp     │             │    │
│  │  └────────┬────────┘             │    │
│  │           │                       │    │
│  │  ┌────────▼──────────────────────┐    │
│  │  │  Gated Fusion Engine          │    │
│  │  │                               │    │
│  │  │  Visual Confidence ─┐         │    │
│  │  │                     ├─→ Fusion│    │
│  │  │  Hardware Data ────┘          │    │
│  │  │                               │    │
│  │  │  Output:                      │    │
│  │  │  - Fused Probability          │    │
│  │  │  - Alert Level                │    │
│  │  │  - Condition (A/B/C)          │    │
│  │  │  - Active Modules             │    │
│  │  └────────┬────────────────────┘    │
│  │           │                         │    │
│  │  RESTful API (Flask)                │    │
│  └───────────┼─────────────────────────┘   │
│              │                              │
└──────────────┼──────────────────────────────┘
               │ HTTP
               │ WebSocket (future)
               ▼
      ┌────────────────┐
      │  Web Dashboard │
      │                │
      │ Browser UI     │
      │ - Real-time    │
      │ - Responsive   │
      │ - Controls     │
      └────────────────┘
```

## Data Flow

```
Frame Capture (10 FPS)
        ↓
┌─────────────────────┐
│  YOLO-DKM Inference │ → Fire/Smoke/Spark confidence
└─────────┬───────────┘
          ↓
┌─────────────────────┐
│  Sensor Reading     │ → IR, Gas, Temperature values
└─────────┬───────────┘
          ↓
┌─────────────────────┐
│  Gated Fusion       │
│  - Determine Cond.  │ → Fused Prob, Alert, Modules
│  - Calculate Weights│
│  - Fuse Data        │
└─────────┬───────────┘
          ↓
┌─────────────────────┐
│  Alert Handler      │
│  - Log Alert        │ → History, Notifications
│  - Track State      │
└─────────┬───────────┘
          ↓
┌─────────────────────┐
│  Flask API          │ → JSON responses
└─────────┬───────────┘
          ↓
┌─────────────────────┐
│  Dashboard UI       │ → Real-time visualization
└─────────────────────┘
```

## Performance Specifications

### Raspberry Pi Zero 2W
- **Processor**: ARM Cortex-A53 (1GHz, 4 cores)
- **RAM**: 512MB
- **Storage**: MicroSD (16GB+ recommended)

### Inference Performance
| Metric | Target | Actual (Simulated) |
|--------|--------|-------------------|
| FPS | 10 | 10-15 |
| Inference Time | 50ms | 30-50ms |
| Memory Usage | 512MB | 200-250MB |
| CPU Usage | 70% | 40-60% |

### Latency Budget
```
Total Latency = Frame Capture + Inference + Fusion + Processing + Network

Frame Capture: ~100ms (10 FPS)
Inference: 30-50ms
Fusion: 5-10ms
Processing: 10-20ms
Network: 10-50ms (depending on connection)
────────────────────
Total: ~155-230ms (reasonable for early warning system)
```

## API Documentation

### Authentication
Current version: No authentication (add security for production)

### Base URL
```
http://localhost:5000    (local development)
http://<pi-ip>:5000     (remote Raspberry Pi)
```

### Endpoints

#### 1. GET /api/status
**Get current system status**

Response:
```json
{
  "status": "running",
  "timestamp": "2026-02-21T15:30:45.123456",
  "uptime_seconds": 3600,
  "frame_count": 36000,
  "fps": 10.2,
  "inference_time_ms": 42.5,
  "alert_level": "WARNING",
  "fused_probability": 0.7823,
  "condition": "B",
  "active_modules": ["YOLOv8-DKM", "HW-Sensors", "GatedFusion", "DSConv"],
  "temperature_c": 28.5,
  "humidity_percent": 65.3,
  "scenario_active": false
}
```

#### 2. GET /api/detections
**Get current detections from vision model**

Response:
```json
{
  "detections": [
    {
      "label": "fire",
      "confidence": 0.856,
      "bbox": [150, 200, 350, 400],
      "area": 40000
    },
    {
      "label": "smoke",
      "confidence": 0.623,
      "bbox": [100, 50, 550, 300],
      "area": 112500
    }
  ],
  "detection_count": 2,
  "timestamp": 1708519845.123,
  "confidence_breakdown": {
    "visual_fire": 0.856,
    "smoke": 0.623,
    "spark": 0.0,
    "hw_ir": 0.75,
    "hw_gas": 0.45
  }
}
```

#### 3. GET /api/fusion-data
**Get detailed fusion algorithm results**

Response:
```json
{
  "fused_probability": 0.7823,
  "condition": "B",
  "alert_level": "WARNING",
  "active_modules": ["YOLOv8-DKM", "HW-Sensors", "GatedFusion", "DSConv"],
  "fusion_weights": {
    "visual": 0.5,
    "hardware": 0.5
  },
  "confidence_breakdown": {
    "visual_fire": 0.856,
    "smoke": 0.623,
    "spark": 0.0,
    "hw_ir": 0.75,
    "hw_gas": 0.45
  },
  "inference_time_ms": 42.5,
  "history_stats": {
    "count": 30,
    "avg_fused_prob": 0.65,
    "max_fused_prob": 0.85,
    "min_fused_prob": 0.12,
    "max_alert": "WARNING"
  }
}
```

#### 4. GET /api/hardware
**Get hardware sensor readings**

Response:
```json
{
  "ir_sensor_intensity": 0.75,
  "gas_sensor_intensity": 0.45,
  "temperature_c": 28.5,
  "humidity_percent": 65.3,
  "timestamp": 1708519845.123
}
```

#### 5. GET /api/alerts?limit=20
**Get alert history**

Response:
```json
{
  "alerts": [
    {
      "timestamp": 1708519845.123,
      "alert_level": "WARNING",
      "fused_probability": 0.7823,
      "condition": "B"
    }
  ],
  "total_alerts": 45
}
```

#### 6. POST /api/control/start
**Start the fire detection system**

Request: `{}`

Response:
```json
{
  "status": "system_started"
}
```

#### 7. POST /api/control/stop
**Stop the fire detection system**

Request: `{}`

Response:
```json
{
  "status": "system_stopped"
}
```

#### 8. POST /api/control/reset
**Reset system state**

Request: `{}`

Response:
```json
{
  "status": "system_reset"
}
```

#### 9. POST /api/scenario/start
**Start a test scenario**

Request:
```json
{
  "scenario": "fire",
  "duration": 30
}
```

Options:
- `scenario`: "fire" or "spark"
- `duration`: seconds (default 30)

Response:
```json
{
  "status": "fire_scenario_started",
  "duration": 30
}
```

#### 10. POST /api/scenario/stop
**Stop current scenario**

Request: `{}`

Response:
```json
{
  "status": "scenario_stopped"
}
```

## Installation & Deployment

### Local Development

1. **Clone/Extract project**
2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   venv\Scripts\activate     # Windows
   ```
3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
4. **Run backend**
   ```bash
   python backend/app.py
   ```
5. **Access dashboard**
   ```
   Open http://localhost:5000 in browser
   ```

### Raspberry Pi Zero 2W Deployment

1. **Install OS**
   ```bash
   Download Raspberry Pi OS Lite
   Use Balena Etcher to write to MicroSD
   ```

2. **Enable SSH & WiFi**
   ```bash
   Create empty ssh file in boot partition
   Create wpa_supplicant.conf for WiFi
   ```

3. **SSH into Pi**
   ```bash
   ssh pi@raspberrypi.local
   ```

4. **Install dependencies**
   ```bash
   sudo apt update
   sudo apt install python3 python3-pip git
   sudo apt install libatlas-base0 libjasper-dev libharfbuzz0b libwebp6 libtiff5 libopenjp2-7
   ```

5. **Clone project and setup**
   ```bash
   git clone <repo> fire-detection-system
   cd fire-detection-system
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

6. **Run as service**
   ```bash
   Create systemd service file
   sudo systemctl enable fire-detection
   sudo systemctl start fire-detection
   ```

7. **Access from network**
   ```
   http://<pi-ip>:5000
   ```

## Advanced Configuration

### Custom Fusion Weights
Edit `backend/fusion/gated_fusion.py`:
```python
FusionConfig(
    visual_confidence_threshold=0.85,
    smoke_threshold=0.5,
    fused_alert_threshold=0.90,
    hw_sensor_weight=0.4,      # Adjust hardware weight
    visual_weight=0.6           # Adjust visual weight
)
```

### Sensor Noise Adjustment
Edit `backend/sensors/mock_sensors.py`:
```python
SensorConfig(
    noise_level=0.05  # Increase for more realistic noise
)
```

### Flask Production Setup
Replace `app.run()` with production WSGI:
```bash
pip install gunicorn
gunicorn -w 2 -b 0.0.0.0:5000 backend.app:app
```

## Testing & Scenarios

### Fire Scenario
- Simulates realistic fire detection
- Temperature rises over 30 seconds
- Gas sensor readings increase
- IR sensor detects flame
- Smoke gradually visible

### Spark Scenario
- Early detection of sparks
- High SKAttention module activation
- Lower overall confidence (pre-combustion)
- Useful for early warning validation

### Manual Testing
1. Start system: Click "Start System"
2. Select scenario: "Fire Test" or "Spark Test"
3. Monitor dashboard in real-time
4. Check alert progression
5. View alert history
6. Stop scenario when complete

## Troubleshooting

| Issue | Cause | Solution |
|-------|-------|----------|
| Dashboard won't load | Flask not running | `python backend/app.py` |
| Connection refused | Wrong IP/port | Check server address |
| High inference time | Expected on Pi Zero | This is normal (30-50ms acceptable) |
| Memory issues | Large models | Use quantized models, reduce batch size |
| Sensor not updating | API not responding | Check Flask logs |

## Future Enhancements

1. **Real YOLO-DKM Integration**
   - Replace mock model with actual ultralytics YOLO
   - Optimize for edge deployment
   - Quantization & pruning

2. **Real Hardware Support**
   - GPIO integration for actual sensors
   - PiCamera module integration
   - Sensor calibration routines

3. **Cloud Integration**
   - Alert notifications (email, SMS, push)
   - Cloud data logging
   - Remote monitoring

4. **Advanced Analytics**
   - Historical trend analysis
   - False positive reduction
   - ML-based alert tuning

5. **Security Enhancement**
   - API authentication (JWT)
   - Dashboard password protection
   - Encrypted communication

6. **UI Improvements**
   - Real-time video stream
   - Historical charts
   - Heatmaps
   - Mobile app

## Technical References

- **YOLO**: https://github.com/ultralytics/yolov8
- **Gated Fusion**: Multi-modal learning paper
- **Raspberry Pi Zero 2W**: https://www.raspberrypi.com/products/raspberry-pi-zero-2-w/
- **Flask**: https://flask.palletsprojects.com/

## License
Proprietary - Early-Stage Combustion Detection System

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | Feb 2026 | Initial release with mock sensors |
| Future | TBD | Real hardware integration |

---

**Last Updated**: February 21, 2026  
**Maintained By**: Fire Detection Team  
**Support**: Refer to QUICK_START.md
