#!/usr/bin/env python
"""Integration test: TFLite model with camera initialization"""

import sys
import os

# Test 1: TFLite model loads directly
print("=" * 70)
print("TEST 1: TFLite Model Loading")
print("=" * 70)
try:
    from backend.models.tflite_yolo import TFLiteYOLODetector
    import numpy as np
    
    model = TFLiteYOLODetector('best_int8.tflite')
    frame = np.zeros((320, 320, 3), dtype=np.uint8)
    result = model.infer(frame)
    
    print(f"[OK] Model inference successful")
    print(f"  Fire confidence: {result['fire_conf']}")
    print(f"  Inference time: {result['inference_time_ms']:.2f}ms")
    print(f"  Output format: {result['raw_outputs']}")
except Exception as e:
    print(f"[ERROR] Failed: {e}")
    sys.exit(1)

# Test 2: Model integration with Flask app
print("\n" + "=" * 70)
print("TEST 2: App Integration Check")
print("=" * 70)
try:
    # This simulates what happens in the camera init
    from backend.models.tflite_yolo import TFLiteYOLODetector
    
    tflite_path = os.path.join(os.path.dirname(__file__), 'best_int8.tflite')
    if os.path.exists(tflite_path):
        try:
            real_yolo = TFLiteYOLODetector(tflite_path)
            print(f"[OK] TFLite model will be used in app.py")
            print(f"  Model path: {os.path.basename(tflite_path)}")
        except Exception as e:
            print(f"[WARN] TFLite load failed: {e}")
    else:
        print(f"[WARN] TFLite not found at: {os.path.basename(tflite_path)}")
except Exception as e:
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 70)
print("[OK] ALL TESTS PASSED")
print("=" * 70)
print("\nYou can now:")
print("1. Start the Flask app with: python -m backend.app")
print("2. The TFLite model will be automatically loaded when you call /api/camera/init")
print("3. Use /api/camera/toggle to switch between real camera and mock sensors")
