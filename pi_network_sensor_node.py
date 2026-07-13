import time
import requests
import json
import socket
import logging

# --- STANDALONE HARDWARE SENSOR DEFINITIONS ---
try:
    import board
    import busio
    import adafruit_ads1x15.ads1115 as ADS
    from adafruit_ads1x15.analog_in import AnalogIn
    HARDWARE_AVAILABLE = True
except (ImportError, NotImplementedError):
    HARDWARE_AVAILABLE = False
    logging.warning("Raspberry Pi hardware libraries not found.")

class SensorConfig:
    mq2_analog_port: int = 0
    i2c_address: int = 0x48

class RealHardwareSensorArray:
    def __init__(self, config=None):
        self.config = config or SensorConfig()
        self.chan = None
        self.ads = None
        self.i2c = None
        if not HARDWARE_AVAILABLE:
            return
        self._initialize_sensors()

    def _initialize_sensors(self):
        """Attempt to initialize the I2C bus and ADS1115 sensor"""
        try:
            if self.i2c is not None:
                try:
                    self.i2c.deinit()
                except:
                    pass
            
            self.i2c = busio.I2C(board.SCL, board.SDA)
            self.ads = ADS.ADS1115(self.i2c, address=self.config.i2c_address)
            # Choose port based on configuration
            if self.config.mq2_analog_port == 0:
                self.chan = AnalogIn(self.ads, 0)
            else:
                self.chan = AnalogIn(self.ads, 1)
            logging.info(f"ADS1115 initialized on port {self.config.mq2_analog_port}")
        except Exception as e:
            logging.error(f"Hardware init failed: {e}")
            self.chan = None

    def read_all(self):
        gas_intensity = 0.0
        voltage_val = 0.0
        
        if not HARDWARE_AVAILABLE:
            return {"gas_sensor_intensity": 0.0, "temperature_c": 25.0}

        # Handle potential I2C communication glitches with retries
        max_retries = 3
        for attempt in range(max_retries):
            try:
                if self.chan is None:
                    self._initialize_sensors()
                    if self.chan is None:
                        break
                        
                base_voltage, max_voltage = 0.5, 3.3
                voltage_val = self.chan.voltage
                
                # Sanitize value
                voltage = max(base_voltage, min(max_voltage, voltage_val))
                gas_intensity = round((voltage - base_voltage) / (max_voltage - base_voltage), 3)
                
                # If we got here, it's a successful read
                return {
                    "gas_sensor_intensity": gas_intensity,
                    "voltage": round(voltage_val, 3),
                    "temperature_c": 25.0
                }
            except (OSError, Exception) as e:
                logging.warning(f"I2C Read Attempt {attempt+1}/{max_retries} failed: {e}")
                self.chan = None # Trigger re-init on next attempt
                time.sleep(0.1) # Short pause before retry
                
        # If all retries fail, return zeroed data
        return {"gas_sensor_intensity": 0.0, "temperature_c": 25.0, "error": "I2C_FAIL"}

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# --- BUZZER HARDWARE SETUP ---
BUZZER_PIN = 17  # GPIO 17 (Physical Pin 11)
buzzer_obj = None


try:
    import RPi.GPIO as GPIO
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    GPIO.setup(BUZZER_PIN, GPIO.OUT)
    buzzer_obj = "RPi.GPIO"
except ImportError:
    pass

def _hardware_buzzer_on():
    if buzzer_obj == "RPi.GPIO":
        GPIO.output(BUZZER_PIN, GPIO.HIGH)

def _hardware_buzzer_off():
    if buzzer_obj == "RPi.GPIO":
        GPIO.output(BUZZER_PIN, GPIO.LOW)


# --- PI CAMERA HANDLER ---
try:
    import picamera2
    PI_CAMERA_AVAILABLE = True
except ImportError:
    try:
        import cv2
        PI_CAMERA_AVAILABLE = True
    except ImportError:
        PI_CAMERA_AVAILABLE = False

class PiCameraHandler:
    def __init__(self, resolution=(640, 480)):
        self.resolution = resolution
        self.picam2 = None
        self.cap = None
        self.use_picamera2 = False
        
        if not PI_CAMERA_AVAILABLE:
            logging.warning("No camera libraries found (picamera2 or opencv).")
            return

        try:
            import picamera2
            self.picam2 = picamera2.Picamera2()
            config = self.picam2.create_preview_configuration(main={"size": self.resolution, "format": "RGB888"})
            self.picam2.configure(config)
            self.picam2.start()
            self.use_picamera2 = True
            logging.info("PiCamera2 initialized.")
        except Exception as e:
            logging.warning(f"picamera2 initialization failed, trying OpenCV: {e}")
            try:
                import cv2
                self.cap = cv2.VideoCapture(0)
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
                if self.cap.isOpened():
                    logging.info("OpenCV Camera initialized.")
                else:
                    logging.error("OpenCV Camera failed to open.")
            except Exception as e2:
                logging.error(f"All camera initializations failed: {e2}")

    def capture_base64(self):
        if not PI_CAMERA_AVAILABLE:
            return None
            
        try:
            import cv2
            import base64
            
            frame = None
            if self.use_picamera2 and self.picam2:
                frame = self.picam2.capture_array()
                # picamera2 returns RGB, OpenCV needs BGR for encoding usually
                frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            elif self.cap and self.cap.isOpened():
                ret, frame = self.cap.read()
                if not ret:
                    return None

            if frame is not None:
                # Resize to save bandwidth
                small_frame = cv2.resize(frame, (320, 240))
                _, buffer = cv2.imencode('.jpg', small_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
                return base64.b64encode(buffer).decode('utf-8')
        except Exception as e:
            logging.error(f"Camera capture error: {e}")
        return None

    def close(self):
        if self.picam2:
            self.picam2.stop()
        if self.cap:
            self.cap.release()

# --- CONFIGURATION ---
import os
# The laptop IP often changes with DHCP. You can set it as an environment variable:
# export LAPTOP_IP=172.23.33.111
DEFAULT_LAPTOP_IP = "172.23.33.111"
LAPTOP_IP = os.environ.get("LAPTOP_IP", DEFAULT_LAPTOP_IP)
LAPTOP_API_URL = f"http://{LAPTOP_IP}:5000/api/sensors/update_network"


def get_local_ip():
    """Get the IP address of the Raspberry Pi"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP


def main():
    print("="*60)
    print("🔥 Raspberry Pi Remote Sensor Node (with Camera) 🔥")
    print(f"Pi IP Address: {get_local_ip()}")
    print("="*60)
    
    if not HARDWARE_AVAILABLE:
        logging.warning("Hardware libraries missing! Running in sensor-mock mode (camera might still work).")

    # Initialize the real sensors
    config = SensorConfig()
    sensor_array = RealHardwareSensorArray(config)
    
    # Initialize camera
    camera_handler = PiCameraHandler()
    
    logging.info(f"Targeting Laptop API: {LAPTOP_API_URL}")
    logging.info("Starting sensor loop... Press Ctrl+C to stop.")
    
    try:
        while True:
            # Read real hardware data
            data = sensor_array.read_all()
            
            # Capture frame from Pi Camera
            image_b64 = camera_handler.capture_base64()
            
            payload = {
                "gas_sensor_intensity": data.get("gas_sensor_intensity", 0.0),
                "temperature_c": data.get("temperature_c", 25.0),
                "image_b64": image_b64
            }
            
            # Send to Windows Laptop API
            try:
                # Increased timeout for image upload
                response = requests.post(LAPTOP_API_URL, json=payload, timeout=3.0)
                if response.status_code == 200:
                    res_data = response.json()
                    alert = res_data.get("alert_level", "NORMAL")
                    voltage = data.get("voltage", 0.0)
                    cam_status = "📷 OK" if image_b64 else "📷 NO"
                    logging.info(f"API OK. {cam_status} | Voltage: {voltage:.3f}V | Gas: {payload['gas_sensor_intensity']:.3f} | Alert: {alert}")
                    
                    # Trigger Buzzer if Fire is Detected
                    if alert in ["CRITICAL", "WARNING"]:
                        _hardware_buzzer_on()
                    else:
                        _hardware_buzzer_off()
                else:
                    logging.warning(f"Failed to send. Server returned: {response.status_code}")
                    _hardware_buzzer_off()
            except requests.exceptions.RequestException as e:
                logging.error(f"Cannot reach Windows Laptop! Make sure the firewall allows port 5000 and the IP is correct. Error: {e}")
                _hardware_buzzer_off()
                
            time.sleep(0.5) # Read sensors twice a second
            
    except KeyboardInterrupt:
        print("\nStopping sensor node...")
    finally:
        _hardware_buzzer_off()
        if buzzer_obj == "RPi.GPIO":
            GPIO.cleanup()


if __name__ == "__main__":
    main()
