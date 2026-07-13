"""
Real Hardware Sensor Module for Fire Detection System
Implementation for Raspberry Pi using real hardware like MQ-2 and ADS1115
"""

import time
import logging
from dataclasses import dataclass
from typing import Dict

# Attempt to import Raspberry Pi libraries
try:
    import board
    import busio
    import adafruit_ads1x15.ads1115 as ADS
    from adafruit_ads1x15.analog_in import AnalogIn
    # import RPi.GPIO as GPIO  # For IR flame sensor if used later
    HARDWARE_AVAILABLE = True
except (ImportError, NotImplementedError):
    HARDWARE_AVAILABLE = False
    logging.warning("Raspberry Pi hardware libraries not found. Real sensors won't work on this OS.")


@dataclass
class SensorConfig:
    """Hardware sensor configuration"""
    mq2_analog_port: int = 0  # A0 port on ADS1115
    i2c_address: int = 0x48   # Default ADS1115 I2C address
    mq2_threshold: float = 1.5 # Voltage above which we consider it "smoke detected"


class RealMQ2SensorADS1115:
    """
    Real MQ-2 gas/smoke sensor connected via ADS1115 I2C ADC.
    Since Raspberry Pi lacks analog pins, the ADS1115 reads the analog voltage.
    """
    
    def __init__(self, config: SensorConfig = None):
        self.config = config or SensorConfig()
        self.ads = None
        self.chan = None
        
        if not HARDWARE_AVAILABLE:
            logging.error("Cannot initialize RealMQ2: missing adafruit_ads1x15 or board.")
            return
            
        try:
            # Initialize I2C bus
            i2c = busio.I2C(board.SCL, board.SDA)
            
            # Initialize ADS1115
            self.ads = ADS.ADS1115(i2c, address=self.config.i2c_address)
            
            # Map the config port (0-3) to the correct ADC channel
            if self.config.mq2_analog_port == 0:
                self.chan = AnalogIn(self.ads, ADS.P0)
            elif self.config.mq2_analog_port == 1:
                self.chan = AnalogIn(self.ads, ADS.P1)
            elif self.config.mq2_analog_port == 2:
                self.chan = AnalogIn(self.ads, ADS.P2)
            else:
                self.chan = AnalogIn(self.ads, ADS.P3)
                
            logging.info(f"Initialized ADS1115 MQ-2 Sensor on Port A{self.config.mq2_analog_port}")
        except Exception as e:
            logging.error(f"Failed to initialize ADS1115: {e}")
            self.chan = None

    def read(self) -> float:
        """
        Read the gas sensor and normalize to a 0.0 - 1.0 intensity scale
        """
        if not self.chan:
            return 0.0
            
        try:
            voltage = self.chan.voltage
            # Normalization logic:
            # Clean air is usually ~0.4V to 0.8V. Smoke/gas can spike it to 2.0V - 3.3V.
            # Normalize so anything above threshold is highly dangerous (close to 1.0)
            base_voltage = 0.5
            max_voltage = 3.3
            
            # Clamp to limits
            volts_clamped = max(base_voltage, min(max_voltage, voltage))
            
            # Create a 0.0 to 1.0 scale
            normalized = (volts_clamped - base_voltage) / (max_voltage - base_voltage)
            return round(normalized, 3)
            
        except OSError as e:
            logging.error(f"I2C Read Error on ADS1115: {e}")
            return 0.0


class RealHardwareSensorArray:
    """
    Manages all real hardware sensors.
    Currently implements MQ-2 via ADS1115. Other sensors return 0 for now.
    """
    
    def __init__(self, config: SensorConfig = None):
        self.config = config or SensorConfig()
        self.mq2_sensor = RealMQ2SensorADS1115(self.config)
        
    def read_all(self) -> Dict:
        """
        Read all sensors connected to the Pi.
        Returns a dictionary compatible with the mock hardware array.
        """
        gas_intensity = self.mq2_sensor.read()
        
        return {
            "gas_sensor_intensity": gas_intensity,
            "temperature_c": 25.0,        # Dummy temp
            "humidity_percent": 50.0,     # Dummy humidity
            "timestamp": time.time()
        }
