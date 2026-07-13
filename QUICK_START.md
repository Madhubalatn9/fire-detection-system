# Fire Detection System - Quick Start Guide

## Overview
Multimodal fire detection system for Raspberry Pi Zero 2W with real-time web dashboard monitoring.

**Features:**
- 🎯 YOLO-DKM vision model integration (mock for testing)
- 🔄 Gated Fusion algorithm combining visual + hardware data
- 🌡️ Mock hardware sensors (IR flame, gas, temperature)
- 📊 Real-time web dashboard
- ⚠️ Intelligent alert system (CRITICAL, WARNING, CHECK_REQUIRED, NORMAL)
- 📝 Alert history tracking
- 🧪 Test scenarios (fire, spark simulations)

## System Architecture

### Backend (Python/Flask)
```
fire-detection-system/
├── backend/
│   ├── app.py              # Main Flask application
│   ├── fusion/             # Gated Fusion algorithm
│   ├── sensors/            # Mock hardware sensors
│   ├── models/             # YOLO mock model
├── frontend/               # Web dashboard
└── requirements.txt        # Python dependencies
```

### Core Components

1. **Gated Fusion Engine** (`backend/fusion/gated_fusion.py`)
   - Combines visual (YOLO-DKM) and hardware sensor data
   - Three operational conditions:
     - **Condition A**: Clear visibility (high visual confidence)
     - **Condition B**: Occluded/dense smoke (activate hardware weighting)
     - **Condition C**: Early warning (spark detection)
   - Outputs: fused probability, alert level, active modules

2. **Mock Hardware Sensors** (`backend/sensors/mock_sensors.py`)
   - IR Flame Sensor (simulates infrared detection)
   - Gas Sensor (simulates combustible gas detection)
   - Temperature Sensor (DHT22-like simulation)
   - Includes realistic noise and drift

3. **Mock YOLO-DKM** (`backend/models/mock_yolo.py`)
   - Simulates YOLOv8 detection output
   - Detects: fire, smoke, spark
   - Provides confidence scores and bounding boxes

4. **Flask API** (`backend/app.py`)
   - RESTful endpoints for dashboard
   - Real-time data streaming
   - Scenario control (start fire/spark tests)

5. **Web Dashboard** (`frontend/`)
   - Real-time visualization
   - Alert monitoring
   - Sensor readings
   - System controls

## Installation

### Prerequisites
- Python 3.8+
- pip or conda
- Modern web browser

### Setup Steps

1. **Navigate to project directory:**
   ```bash
   cd fire-detection-system
   ```

2. **Create Python virtual environment:**
   ```bash
   python -m venv venv
   ```

3. **Activate virtual environment:**
   - **Windows:**
     ```bash
     venv\Scripts\activate
     ```
   - **Linux/Mac:**
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## Running the System

### Start the Backend Server

```bash
python backend/app.py
```

Expected output:
```
 * Serving Flask app 'app'
 * Debug mode: on
 * Running on http://0.0.0.0:5000
```

### Access Dashboard

Open your browser and navigate to:
```
http://localhost:5000
```

Or from a Raspberry Pi on the network:
```
http://<pi-ip-address>:5000
```

## API Endpoints

### Status & Monitoring
- `GET /api/status` - Current system status
- `GET /api/detections` - Current detections
- `GET /api/fusion-data` - Fusion algorithm results
- `GET /api/hardware` - Hardware sensor readings
- `GET /api/alerts?limit=20` - Alert history

### Control
- `POST /api/control/start` - Start system
- `POST /api/control/stop` - Stop system
- `POST /api/control/reset` - Reset system state

### Scenarios
- `POST /api/scenario/start` - Start test scenario
  ```json
  {"scenario": "fire", "duration": 30}
  ```
  Options: "fire", "spark"
- `POST /api/scenario/stop` - Stop current scenario

## Dashboard UI Guide

### Alert Panel
Shows current alert level with fused probability:
- 🔴 **CRITICAL** (prob > 0.90) - Fire detected with high confidence
- 🟡 **WARNING** (prob > 0.75) - Suspicious activity detected
- 🔵 **CHECK_REQUIRED** (prob > 0.60) - Requires human verification
- 🟢 **NORMAL** - No threat detected

### Metrics
- **FPS**: Frames per second (target: 10 FPS on Raspberry Pi)
- **Inference Time**: Model inference time (target: < 50ms)
- **Condition**: Current operational condition (A, B, or C)
- **Temperature**: Ambient temperature from sensor

### Active Modules
Displays which detection modules are currently active:
- YOLOv8-DKM: Vision model
- HW-Sensors: Hardware sensors
- GatedFusion: Multi-modal fusion
- SKAttention: Spark detection enhancement
- DSConv: Tubular flame shape tracking

### Confidence Breakdown
Real-time confidence scores:
- Fire: Visual fire detection
- Smoke: Smoke detection
- Spark: Spark/pre-combustion detection
- Hardware IR: Infrared sensor intensity
- Hardware Gas: Gas sensor intensity

### Test Scenarios

**Fire Scenario:**
- Triggers fire detection simulation
- Gradually increases sensor readings
- Temperature rises from 25°C to 85°C
- Gas sensor activates
- IR sensor detects simulated flame
- Duration: 30 seconds (configurable)

**Spark Scenario:**
- Simulates early-stage spark detection
- Activates SKAttention module
- Low smoke, granular detection
- Useful for pre-combustion warnings

## Configuration

### Gated Fusion Config (`backend/fusion/gated_fusion.py`)

```python
FusionConfig(
    visual_confidence_threshold=0.85,    # Condition A threshold
    smoke_threshold=0.5,                  # Condition B activation
    fused_alert_threshold=0.90,           # CRITICAL alert level
    hw_sensor_weight=0.4,                 # Hardware weighting
    visual_weight=0.6                     # Visual weighting
)
```

### Sensor Config (`backend/sensors/mock_sensors.py`)

```python
SensorConfig(
    noise_level=0.05,                     # 5% noise
    enable_fire_simulation=False          # Enable/disable scenarios
)
```

## Development & Testing

### Mock Data Flow
1. **Mock YOLO** generates random detections
2. **Mock Sensors** generate environmental readings
3. **Gated Fusion** combines data with weighted algorithm
4. **Flask API** serves results to dashboard
5. **Dashboard** displays real-time updates

### Performance Targets (Raspberry Pi Zero 2W)
- FPS: 10 FPS
- Inference Time: 30-50ms
- Memory: < 512MB
- CPU: < 70%

## Troubleshooting

### Dashboard not connecting
- Check if Flask server is running
- Verify correct IP/port in browser
- Check firewall settings
- Use `http://` not `https://`

### High inference time
- Expected on Raspberry Pi Zero 2W (lower hardware)
- Optimize YOLO model for edge deployment
- Consider quantization or pruning

### Sensors not responding
- Mock sensors are always available
- Check sensor initialization in `app.py`
- Verify no serial/GPIO conflicts

## Deployment on Raspberry Pi Zero 2W

### Hardware Requirements
- Raspberry Pi Zero 2W
- Micro SD card (16GB+ recommended)
- Power supply (2.5A+ for Pi Zero 2W)

### Optional Hardware
- PiCamera Module (for real YOLO inference)
- MQ-9 Gas Sensor
- ML8511 UV Sensor
- DHT22 Temperature/Humidity Sensor

### Setup
1. Install Raspberry Pi OS Lite
2. Follow installation steps above
3. Run backend with:
   ```bash
   python backend/app.py
   ```
4. Access dashboard from any device on network

### Service Setup (systemd)
Create `/etc/systemd/system/fire-detection.service`:
```ini
[Unit]
Description=Fire Detection System
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/fire-detection-system
ExecStart=/home/pi/fire-detection-system/venv/bin/python backend/app.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable fire-detection
sudo systemctl start fire-detection
```

## API Response Examples

### Status Response
```json
{
  "status": "running",
  "alert_level": "WARNING",
  "fused_probability": 0.7823,
  "condition": "B",
  "fps": 9.5,
  "inference_time_ms": 42.3,
  "temperature_c": 28.5,
  "active_modules": ["YOLOv8-DKM", "DSConv"]
}
```

### Fusion Data Response
```json
{
  "fused_probability": 0.7823,
  "condition": "B",
  "alert_level": "WARNING",
  "confidence_breakdown": {
    "visual_fire": 0.45,
    "smoke": 0.62,
    "spark": 0.0,
    "hw_ir": 0.85,
    "hw_gas": 0.72
  },
  "fusion_weights": {
    "visual": 0.5,
    "hardware": 0.5
  }
}
```

## References

- YOLO-DKM: Multi-scale fire detection model
- Gated Fusion: Multi-modal data fusion technique
- SKAttention: Spark detection enhancement
- DSConv: Tubular flame shape tracking

## License
Proprietary - Fire Detection System

## Support
For issues or questions, review the system logs in the Flask console.

---
**Last Updated:** February 2026
**Version:** 1.0.0
