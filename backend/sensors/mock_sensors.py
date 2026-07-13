"""
Mock Sensor Module for Fire Detection System Testing
Simulates GPIO, IR Flame Sensors, and Gas Sensors without real hardware
"""

import random
import math
import time
from dataclasses import dataclass
from typing import Dict


@dataclass
class SensorConfig:
    """Mock sensor configuration"""
    noise_level: float = 0.05  # 5% noise
    enable_fire_simulation: bool = False


class MockGasSensor:
    """
    Simulates Gas Sensor (MQ-9 type for CO/Combustible gas)
    Real sensor: Detects combustible gases and CO
    """
    
    def __init__(self, pin: int = 27, config: SensorConfig = None):
        self.pin = pin
        self.config = config or SensorConfig()
        self.base_ppm = 0.0  # Base PPM reading (0-1 normalized)
        self.volatility = 0.02
        
    def read(self) -> float:
        """
        Read gas sensor intensity (0-1)
        Higher values indicate more combustible gas detected
        """
        
        # Simulate sensor drift and volatility
        drift = random.gauss(0, 0.01)
        volatility = random.gauss(0, self.volatility)
        
        self.base_ppm = max(0.0, min(1.0, self.base_ppm + drift))
        reading = self.base_ppm + volatility
        
        # Add realistic noise
        noise = random.gauss(0, self.config.noise_level)
        reading += noise
        
        return max(0.0, min(1.0, reading))
    
    def set_ppm_level(self, level: float):
        """Set the base PPM level for simulation"""
        self.base_ppm = max(0.0, min(1.0, level))
    
    def start_combustion_simulation(self):
        """Simulate gas sensor response to combustion"""
        self.base_ppm = 0.4
        self.volatility = 0.05


class MockTemperatureSensor:
    """
    Simulates Temperature Sensor (DHT22 type)
    Real sensor: Detects ambient and near-fire temperatures
    """
    
    def __init__(self, pin: int = 4, config: SensorConfig = None):
        self.pin = pin
        self.config = config or SensorConfig()
        self.ambient_temp = 25.0  # Celsius
        self.current_temp = 25.0
        
    def read(self) -> Dict[str, float]:
        """
        Read temperature and humidity
        Returns: {"temperature_c": float, "humidity_percent": float}
        """
        
        # Gradual temperature change
        drift = random.gauss(0, 0.5)
        self.current_temp = self.ambient_temp + drift
        
        # Clamp realistic temperature range
        self.current_temp = max(0, min(70, self.current_temp))
        
        # Humidity inverse to temperature
        humidity = max(20, min(95, 60 - (self.current_temp - 25)))
        
        # Add sensor noise
        temp_noise = random.gauss(0, 0.3)
        humidity_noise = random.gauss(0, 1)
        
        return {
            "temperature_c": round(self.current_temp + temp_noise, 1),
            "humidity_percent": round(humidity + humidity_noise, 1)
        }
    
    def simulate_heat_rise(self, rise_rate_per_sec: float = 5.0):
        """Simulate temperature rise (fire scenario)"""
        self.ambient_temp = 25.0
        self.current_temp = 25.0
        self.rise_rate = rise_rate_per_sec


class MockHardwareSensorArray:
    """
    Manages all mock hardware sensors
    Provides unified interface for sensor readings
    """
    
    def __init__(self, config: SensorConfig = None):
        self.config = config or SensorConfig()
        self.gas_sensor = MockGasSensor(config=self.config)
        self.temp_sensor = MockTemperatureSensor(config=self.config)
        self.simulation_active = False
        self.simulation_progress = 0.0
        
    def read_all(self) -> Dict:
        """
        Read all sensors
        Returns unified sensor data dictionary
        """
        
        return {
            "gas_sensor_intensity": self.gas_sensor.read(),
            "temperature_c": self.temp_sensor.read()["temperature_c"],
            "humidity_percent": self.temp_sensor.read()["humidity_percent"],
            "timestamp": time.time()
        }
    
    def start_fire_scenario(self, duration_sec: int = 30):
        """
        Start a realistic fire scenario simulation
        Gradually increases sensor readings
        """
        self.simulation_active = True
        self.simulation_progress = 0.0
        self.simulation_duration = duration_sec
        self.scenario_start_time = time.time()
        
        self.gas_sensor.start_combustion_simulation()
        self.temp_sensor.ambient_temp = 25.0
    
    def update_fire_scenario(self):
        """Update ongoing fire scenario simulation"""
        
        if not self.simulation_active:
            return
        
        elapsed = time.time() - self.scenario_start_time
        progress = min(1.0, elapsed / self.simulation_duration)
        self.simulation_progress = progress
        
        # Increase temperature
        target_temp = 25 + (progress * 60)  # Rise to 85 C
        self.temp_sensor.ambient_temp = target_temp
        
        # Increase gas sensor
        if progress < 0.5:
            self.gas_sensor.set_ppm_level(progress * 0.6)
        else:
            self.gas_sensor.set_ppm_level(0.3 + (progress - 0.5) * 1.4)
        
        if progress >= 1.0:
            self.simulation_active = False
    
    def stop_fire_scenario(self):
        """Stop fire scenario and cool down"""
        self.simulation_active = False
        self.temp_sensor.ambient_temp = 25.0
        self.gas_sensor.set_ppm_level(0.0)
