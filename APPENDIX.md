# Appendix

## Appendix A: System Data Flow Architecture

The following diagram illustrates the frame-by-frame processing loop and data flow between the vision model, hardware sensors, fusion engine, and the web dashboard.

```mermaid
graph TD
    A[Processing Loop 10 FPS] --> B(Vision Model YOLO-DKM)
    A --> C(Hardware Sensors)
    B -->|Fire/Smoke/Spark Confidence| D(Detection Tracker)
    C -->|IR, Gas, Temp| E(Gated Fusion Engine)
    D --> E
    E -->|Condition & Weights| F{Alert Level Decision}
    F -->|CRITICAL / WARNING / NORMAL| G[Result Storage & Logging]
    G --> H((Flask API / Dashboard))
```

*Latency Breakdown:*
- **YOLO Inference:** 30-50ms
- **Sensor Read:** <1ms
- **Fusion:** 5-10ms
- **Total Latency:** ~50-115ms (frame to API response)

## Appendix B: Hardware Configuration & Pinout

The system utilizes a Raspberry Pi Zero 2W connected to multiple hardware components. Below is the configuration and GPIO mapping.

### Sensor Mappings
| Component | Interface / Pin | Description |
| :--- | :--- | :--- |
| **ADS1115 ADC** | I2C (SDA, SCL) | Address `0x48`. Used to convert analog signals from the MQ-2 Gas Sensor. |
| **MQ-2 Gas Sensor** | ADS1115 Analog Port | Analog Port 0 or 1. Detects combustible gas intensity. |
| **Buzzer** | GPIO 17 (Pin 11) | Hardware alarm triggered on `WARNING` or `CRITICAL` alerts. |
| **Pi Camera** | CSI Port / USB | Captures real-time video feed for YOLO-DKM inference. |

## Appendix C: Environment Configuration (`.env`)

The system uses environment variables for configuration. Below is a sample configuration representing the variables used to tune the system:

```ini
# Flask Configuration
FLASK_ENV=development
FLASK_HOST=0.0.0.0
FLASK_PORT=5000

# Gated Fusion Configuration
FUSION_VISUAL_CONFIDENCE_THRESHOLD=0.85
FUSION_SMOKE_THRESHOLD=0.5
FUSION_ALERT_THRESHOLD=0.90
FUSION_HW_WEIGHT=0.4
FUSION_VISUAL_WEIGHT=0.6

# Camera Configuration
CAMERA_WIDTH=640
CAMERA_HEIGHT=480
CAMERA_FPS=10

# Raspberry Pi GPIO Pins
GPIO_IR_SENSOR_PIN=17
GPIO_GAS_SENSOR_PIN=27
GPIO_TEMP_SENSOR_PIN=4

# Dashboard Configuration
DASHBOARD_UPDATE_INTERVAL_MS=500

# Notification Configuration (Email & SMS)
NOTIFY_EMAIL_ENABLED=False
NOTIFY_SMS_ENABLED=False
NOTIFY_ON_ALERT_LEVEL=CRITICAL
```

## Appendix D: Software Dependencies

The backend is built with Python. Below is the list of primary dependencies required to run the system (`requirements.txt`).

```text
Flask==2.3.3
Flask-CORS==4.0.0
numpy==1.24.3
Pillow==10.0.0
opencv-python==4.8.0.76
ultralytics==8.0.200
torch==2.0.1
torchvision==0.15.2
python-dotenv==1.0.0
RPi.GPIO==0.7.1
adafruit-circuitpython-dht==4.0.2
requests==2.31.0
```
