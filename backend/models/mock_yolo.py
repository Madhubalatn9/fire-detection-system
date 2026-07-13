"""
Mock YOLO-DKM Vision Model
Simulates YOLOv8 Detect-Keypoint-Medical model for fire detection
"""

import random
import time
import math
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class DetectionBox:
    """Represents a detection bounding box"""
    label: str  # "fire", "smoke", "spark"
    confidence: float
    x1: float
    y1: float
    x2: float
    y2: float
    
    def to_dict(self) -> Dict:
        return {
            "label": self.label,
            "confidence": round(self.confidence, 3),
            "bbox": [self.x1, self.y1, self.x2, self.y2],
            "area": round((self.x2 - self.x1) * (self.y2 - self.y1), 0)
        }


class MockYOLODKM:
    """
    Mock YOLO-DKM model for testing
    Simulates detection output without requiring actual ML inference
    """
    
    def __init__(self, img_width: int = 640, img_height: int = 480):
        self.img_width = img_width
        self.img_height = img_height
        self.fire_present = False
        self.fire_intensity = 0.0
        self.spark_present = False
        self.smoke_intensity = 0.0
        self.last_inference_time = 0
        
    def infer(self) -> Dict:
        """
        Simulate YOLO inference
        Returns detection results with confidence scores
        """
        
        start_time = time.time()
        
        detections = []
        
        # Simulate fire detection
        if self.fire_present:
            fire_conf = min(0.95, random.gauss(0.85, 0.05))
            fire_det = self._generate_fire_detection(fire_conf)
            detections.append(fire_det)
        else:
            # Low probability false positive chance
            if random.random() < 0.05:
                fake_fire_conf = random.uniform(0.1, 0.4)
                fire_det = self._generate_fire_detection(fake_fire_conf)
                detections.append(fire_det)
        
        # Simulate smoke detection
        smoke_conf = self.smoke_intensity + random.gauss(0, 0.1)
        if smoke_conf > 0.3:
            smoke_det = self._generate_smoke_detection(min(0.95, smoke_conf))
            detections.append(smoke_det)
        
        # Simulate spark detection (early warning)
        if self.spark_present:
            spark_conf = min(0.95, random.gauss(0.7, 0.1))
            spark_det = self._generate_spark_detection(spark_conf)
            detections.append(spark_det)
        
        # Calculate inference time (target < 50ms)
        inference_time = (time.time() - start_time) * 1000
        # Simulate realistic inference time (30-50ms on Raspberry Pi Zero 2W)
        simulated_time = random.uniform(30, 50)
        
        result = {
            "detections": [d.to_dict() for d in detections],
            "fire_conf": detections[0].confidence if detections and detections[0].label == "fire" else 0,
            "smoke_conf": max([d.confidence for d in detections if d.label == "smoke"], default=0),
            "spark_conf": max([d.confidence for d in detections if d.label == "spark"], default=0),
            "has_detection": len(detections) > 0,
            "inference_time_ms": simulated_time,
            "timestamp": time.time()
        }
        
        self.last_inference_time = simulated_time
        return result
    
    def _generate_fire_detection(self, confidence: float) -> DetectionBox:
        """Generate a fire detection with random bbox"""
        
        # Fire typically in center-lower region
        x1 = random.randint(100, self.img_width - 200)
        y1 = random.randint(100, self.img_height - 150)
        x2 = x1 + random.randint(80, 200)
        y2 = y1 + random.randint(80, 200)
        
        return DetectionBox("fire", confidence, x1, y1, x2, y2)
    
    def _generate_smoke_detection(self, confidence: float) -> DetectionBox:
        """Generate a smoke detection (larger, diffuse)"""
        
        x1 = random.randint(50, self.img_width - 150)
        y1 = random.randint(20, self.img_height - 100)
        x2 = x1 + random.randint(150, 300)
        y2 = y1 + random.randint(100, 250)
        
        return DetectionBox("smoke", confidence, x1, y1, x2, y2)
    
    def _generate_spark_detection(self, confidence: float) -> DetectionBox:
        """Generate a spark detection (small, granular)"""
        
        x1 = random.randint(50, self.img_width - 50)
        y1 = random.randint(50, self.img_height - 50)
        x2 = x1 + random.randint(10, 40)
        y2 = y1 + random.randint(10, 40)
        
        return DetectionBox("spark", confidence, x1, y1, x2, y2)
    
    def start_fire_detection(self, intensity: float = 0.85):
        """Start simulating fire detection"""
        self.fire_present = True
        self.fire_intensity = intensity
        self.smoke_intensity = 0.2
    
    def start_spark_detection(self):
        """Start simulating spark (early warning) detection"""
        self.spark_present = True
        self.smoke_intensity = 0.1
    
    def increase_smoke(self, rate: float = 0.1):
        """Gradually increase smoke detection"""
        self.smoke_intensity = min(0.95, self.smoke_intensity + rate)
    
    def clear_detections(self):
        """Clear all detections"""
        self.fire_present = False
        self.spark_present = False
        self.smoke_intensity = 0.0
        self.fire_intensity = 0.0
    
    def get_fps(self) -> float:
        """Calculate FPS based on inference time"""
        if self.last_inference_time > 0:
            return round(1000 / self.last_inference_time, 2)
        return 0


class DetectionTracker:
    """
    Tracks detections across frames
    Filters noise and provides temporal smoothing
    """
    
    def __init__(self, max_history: int = 10):
        self.max_history = max_history
        self.history = []
    
    def update(self, detections: List[Dict]) -> Dict:
        """
        Update tracker with new detections
        Returns smoothed detection results
        """
        
        self.history.append(detections)
        if len(self.history) > self.max_history:
            self.history.pop(0)
        
        # Compute smoothed confidence scores
        smoothed = self._smooth_detections()
        
        return {
            "raw_detections": detections,
            "smoothed_detections": smoothed,
            "tracking_confidence": self._calculate_tracking_confidence(),
            "detection_count": len(detections),
            "timestamp": time.time()
        }
    
    def _smooth_detections(self) -> Dict:
        """Apply temporal smoothing to detection confidence"""
        
        smoothed = {
            "fire_conf": 0,
            "smoke_conf": 0,
            "spark_conf": 0
        }
        
        if not self.history:
            return smoothed
        
        # Average recent detections
        for i, frame_dets in enumerate(self.history):
            weight = (i + 1) / len(self.history)  # Recent frames weighted higher
            
            for det in frame_dets:
                label = det.get("label")
                conf = det.get("confidence", 0)
                
                if label == "fire":
                    smoothed["fire_conf"] = max(smoothed["fire_conf"], conf * weight)
                elif label == "smoke":
                    smoothed["smoke_conf"] = max(smoothed["smoke_conf"], conf * weight)
                elif label == "spark":
                    smoothed["spark_conf"] = max(smoothed["spark_conf"], conf * weight)
        
        return smoothed
    
    def _calculate_tracking_confidence(self) -> float:
        """Calculate confidence in tracking consistency"""
        
        if len(self.history) < 2:
            return 0.5
        
        # Stability: consistent detections = higher confidence
        recent = sum(1 for f in self.history[-3:] if len(f) > 0) / min(3, len(self.history))
        return min(1.0, recent)
