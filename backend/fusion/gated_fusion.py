"""
Gated Fusion Module for Multimodal Fire Detection
Combines Visual (YOLO-DKM) and Hardware sensor data with intelligent gating
"""

from dataclasses import dataclass
from typing import Dict, Tuple
import time


@dataclass
class FusionConfig:
    """Configuration for gated fusion algorithm"""
    # Lowered from 0.85   0.40: color detection gives 0.3 0.8 for real flames
    visual_confidence_threshold: float = 0.40
    smoke_threshold: float = 0.5
    # Lowered from 0.90   0.55: achievable with color detection
    fused_alert_threshold: float = 0.55
    hw_sensor_weight: float = 0.4
    visual_weight: float = 0.6
    min_inference_time_ms: float = 10
    

class GatedFusion:
    """
    Gated Fusion Engine for combining visual and hardware sensor data
    
    Conditions:
    - Condition A: Clear Visibility (high visual confidence, low smoke)
    - Condition B: Occluded/Dense Smoke (visual degraded, activate hardware weighting)
    - Condition C: Early Warning (monitor sparks for pre-combustion detection)
    """
    
    def __init__(self, config: FusionConfig = None):
        self.config = config or FusionConfig()
        self.last_inference_time = None
        self.detection_history = []
        self.max_history = 30  # Keep last 30 detections
        
    def fuse(self, visual_data: Dict, hardware_data: Dict) -> Dict:
        """
        Main fusion function combining visual and hardware data
        
        Args:
            visual_data: {
                "fire_conf": float,
                "smoke_conf": float,
                "spark_conf": float,
                "has_detection": bool,
                "inference_time_ms": float
            }
                "gas_sensor_intensity": float (0-1),
                "temperature_c": float
            }
        
        Returns:
            {
                "fused_probability": float,
                "condition": str,    # A, B, or C
                "alert_level": str,  # CRITICAL, WARNING, CHECK_REQUIRED, NORMAL
                "active_modules": list,
                "fusion_weights": dict
            }
        """
        
        # Extract data
        visual_conf = visual_data.get("fire_conf", 0)
        smoke_conf = visual_data.get("smoke_conf", 0)
        spark_conf = visual_data.get("spark_conf", 0)
        inference_time = visual_data.get("inference_time_ms", 0)
        
        gas_intensity = hardware_data.get("gas_sensor_intensity", 0)
        gas_intensity = hardware_data.get("gas_sensor_intensity", 0)
        
        self.last_inference_time = inference_time
        
        # Determine condition and apply gating logic
        condition, active_modules = self._determine_condition(visual_conf, smoke_conf, gas_intensity)
        
        # Calculate fusion weights based on condition
        weights = self._calculate_weights(condition, smoke_conf)
        
        # Fuse probabilities
        fused_prob = self._fuse_probabilities(
            visual_conf, gas_intensity,
            weights, condition
        )
        
        # Determine alert level
        alert_level = self._determine_alert_level(fused_prob, condition, spark_conf, inference_time)
        
        result = {
            "fused_probability": round(fused_prob, 4),
            "condition": condition,
            "alert_level": alert_level,
            "active_modules": active_modules,
            "fusion_weights": weights,
            "confidence_breakdown": {
                "visual_fire": round(visual_conf, 3),
                "smoke": round(smoke_conf, 3),
                "spark": round(spark_conf, 3),
                "hw_gas": round(gas_intensity, 3)
            },
            "inference_time_ms": inference_time,
            "timestamp": time.time()
        }
        
        # Maintain history
        self.detection_history.append(result)
        if len(self.detection_history) > self.max_history:
            self.detection_history.pop(0)
        
        return result
    
    def _determine_condition(self, visual_conf: float, smoke_conf: float, 
                             gas_intensity: float) -> Tuple[str, list]:
        """
        Determine operational condition (A, B, or C)
        
        Condition A: Clear Visibility - High visual confidence, low smoke
        Condition B: Occluded/Dense Smoke - Visual degraded, activate hardware
        Condition C: Early Warning - Monitor sparks before full combustion
        """
        
        active_modules = []
        
        if visual_conf > self.config.visual_confidence_threshold and smoke_conf < self.config.smoke_threshold:
            condition = "A"  # Clear Visibility
            active_modules.append("YOLOv8-DKM")
        elif smoke_conf > self.config.smoke_threshold or visual_conf < 0.7:
            condition = "B"  # Occluded/Dense Smoke
            active_modules.extend(["YOLOv8-DKM", "HW-Sensors", "GatedFusion"])
        else:
            condition = "C"  # Early Warning/Spark detection
            active_modules.extend(["SKAttention", "YOLOv8-DKM"])
        
        # Add DSConv module for tubular flame shapes
        if visual_conf > 0.7:
            active_modules.append("DSConv")
        
        return condition, list(set(active_modules))
    
    def _calculate_weights(self, condition: str, smoke_conf: float) -> Dict[str, float]:
        """
        Calculate fusion weights based on condition and smoke level
        """
        
        if condition == "A":
            # Clear visibility: prioritize visual data
            return {
                "visual": 0.8,
                "hardware": 0.2
            }
        elif condition == "B":
            # Dense smoke: weight hardware more heavily
            hw_weight = min(0.7, self.config.hw_sensor_weight + smoke_conf * 0.2)
            return {
                "visual": 1 - hw_weight,
                "hardware": hw_weight
            }
        else:  # Condition C
            # Early warning: balanced approach
            return {
                "visual": 0.6,
                "hardware": 0.4
            }
    
    def _fuse_probabilities(self, visual_conf: float, 
                           gas_intensity: float, weights: Dict, condition: str) -> float:
        """
        Fuse visual and hardware probabilities using weighted combination
        including background interference correction (sigma)
        """
        
        # Hardware sensor fusion with background noise correction
        hw_prob = gas_intensity
        
        # Background interference correction factor (sigma)
        # For condition B, reduce background interference impact
        if condition == "B":
            sigma = 0.7  # 30% reduction in background noise
        else:
            sigma = 0.85  # 15% reduction
        
        hw_prob_corrected = hw_prob * sigma
        
        # Weighted fusion
        fused = (visual_conf * weights["visual"] + 
                hw_prob_corrected * weights["hardware"])
        
        return min(1.0, max(0.0, fused))
    
    def _determine_alert_level(self, fused_prob: float, condition: str, 
                              spark_conf: float, inference_time: float) -> str:
        """
        Determine alert level based on fused probability and conditions
        
        CRITICAL: fused_prob > 0.90
        WARNING: fused_prob > 0.75 or high spark detection
        CHECK_REQUIRED: sensor uncertainty or extreme noise
        NORMAL: all clear
        """
        
        # Critical alert threshold
        if fused_prob > self.config.fused_alert_threshold:
            return "CRITICAL"
        
        # Early warning for sparks (pre-combustion)
        if spark_conf > 0.75 and condition == "C":
            return "WARNING"
        
        # Check required for sensor uncertainty
        if inference_time > self.config.min_inference_time_ms * 2 or fused_prob > 0.65:
            if spark_conf > 0.5 or fused_prob > 0.65:
                return "CHECK_REQUIRED"
        
        # Warning for sustained medium probability
        if fused_prob > 0.6:
            return "WARNING"
        
        return "NORMAL"
    
    def get_history_stats(self) -> Dict:
        """Get statistical summary of recent detections"""
        
        if not self.detection_history:
            return {"count": 0, "avg_fused_prob": 0, "max_alert": "NORMAL"}
        fused_probs = [d["fused_probability"] for d in self.detection_history]
        alerts = [d["alert_level"] for d in self.detection_history]

        alert_priority = {"CRITICAL": 3, "WARNING": 2, "CHECK_REQUIRED": 1, "NORMAL": 0}
        max_alert = max(alerts, key=lambda x: alert_priority.get(x, 0))

        avg_fused = round(sum(fused_probs) / len(fused_probs), 4)
        return {
            "count": len(self.detection_history),
            "avg_fused_prob": avg_fused,
            "max_fused_prob": round(max(fused_probs), 4),
            "min_fused_prob": round(min(fused_probs), 4),
            "max_alert": max_alert
        }
