#!/usr/bin/env python
"""Quick test of TFLite model loading and inference"""

from backend.models.tflite_yolo import TFLiteYOLODetector
import numpy as np
import os

# Test model loading
model_path = 'best_int8.tflite'
print(f"Testing TFLite model: {model_path}")
print(f"File exists: {os.path.exists(model_path)}")

try:
    model = TFLiteYOLODetector(model_path)
    print("[OK] Model loaded successfully")
    
    # Test inference with dummy frame
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    result = model.infer(frame)
    
    print("[OK] Inference successful")
    print(f"  Detections found: {len(result['detections'])}")
    print(f"  Fire confidence: {result['fire_conf']}")
    print(f"  Inference time: {result['inference_time_ms']:.2f}ms")
    print(f"  Output tensor shapes: {result['raw_outputs']}")
    
except Exception as e:
    print(f"[ERROR] Error: {e}")
    import traceback
    traceback.print_exc()
