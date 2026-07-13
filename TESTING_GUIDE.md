# Fire Detection System - Testing & Validation Guide

## Overview

Comprehensive testing strategy for the multimodal fire detection system deployed on Raspberry Pi Zero 2W.

---

## Pre-Deployment Checklist

### Software Setup
- [ ] Python 3.8+ installed
- [ ] Virtual environment created
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] Flask server starts without errors
- [ ] Dashboard loads in browser (http://localhost:5000)

### Hardware Setup (Optional)
- [ ] Raspberry Pi Zero 2W connected
- [ ] Micro SD card (16GB+) prepared
- [ ] Power supply (2.5A) connected
- [ ] Network connectivity verified
- [ ] SSH access working

### Network & Access
- [ ] Firewall allows port 5000
- [ ] Static IP configured (for Raspberry Pi)
- [ ] Dashboard accessible from local network
- [ ] API endpoints respond correctly

---

## Unit Testing

### 1. Backend Components

#### Gated Fusion Engine
```python
# Test file: test_gated_fusion.py
from backend.fusion.gated_fusion import GatedFusion, FusionConfig

# Test 1: Condition A (Clear Visibility)
fusion = GatedFusion()
visual = {"fire_conf": 0.9, "smoke_conf": 0.1, "spark_conf": 0, "inference_time_ms": 45}
hardware = {"ir_sensor_intensity": 0.4, "gas_sensor_intensity": 0.2, "temperature_c": 25}

result = fusion.fuse(visual, hardware)
assert result["condition"] == "A"
assert result["fusion_weights"]["visual"] == 0.8

# Test 2: Condition B (Dense Smoke)
visual = {"fire_conf": 0.6, "smoke_conf": 0.7, "spark_conf": 0, "inference_time_ms": 40}
result = fusion.fuse(visual, hardware)
assert result["condition"] == "B"
assert result["fusion_weights"]["hardware"] >= 0.5

# Test 3: Condition C (Early Warning)
visual = {"fire_conf": 0.5, "smoke_conf": 0.3, "spark_conf": 0.8, "inference_time_ms": 42}
result = fusion.fuse(visual, hardware)
assert result["condition"] == "C"

# Test 4: Alert Level Determination
# CRITICAL (prob > 0.90)
high_fusion = FusionConfig(fused_alert_threshold=0.90)
fusion_high = GatedFusion(high_fusion)
visual = {"fire_conf": 0.95, "smoke_conf": 0, "spark_conf": 0, "inference_time_ms": 40}
hardware = {"ir_sensor_intensity": 0.9, "gas_sensor_intensity": 0.8, "temperature_c": 70}
result = fusion_high.fuse(visual, hardware)
assert result["fused_probability"] > 0.90
assert result["alert_level"] == "CRITICAL"
```

#### Mock Sensors
```python
# Test file: test_mock_sensors.py
from backend.sensors.mock_sensors import MockHardwareSensorArray

# Test 1: Basic Reading
sensor_array = MockHardwareSensorArray()
data = sensor_array.read_all()
assert 0 <= data["ir_sensor_intensity"] <= 1
assert 0 <= data["gas_sensor_intensity"] <= 1
assert -40 <= data["temperature_c"] <= 80

# Test 2: Fire Scenario
sensor_array.start_fire_scenario(duration_sec=10)
for i in range(10):
    sensor_array.update_fire_scenario()
    data = sensor_array.read_all()
    # Should show increasing trend
    print(f"Temp: {data['temperature_c']}, IR: {data['ir_sensor_intensity']}")

# Test 3: Scenario Stop
sensor_array.stop_fire_scenario()
time.sleep(1)
data = sensor_array.read_all()
assert data["ir_sensor_intensity"] < 0.5  # Should cool down
```

#### Mock YOLO Model
```python
# Test file: test_mock_yolo.py
from backend.models.mock_yolo import MockYOLODKM

# Test 1: Detection Output Format
yolo = MockYOLODKM()
result = yolo.infer()
assert "detections" in result
assert "fire_conf" in result
assert "inference_time_ms" in result
assert 30 <= result["inference_time_ms"] <= 50

# Test 2: Fire Detection
yolo.start_fire_detection(0.85)
result = yolo.infer()
assert result["fire_conf"] > 0.7
assert result["smoke_conf"] > 0  # Should have some smoke

# Test 3: Spark Detection
yolo.clear_detections()
yolo.start_spark_detection()
result = yolo.infer()
assert result["spark_conf"] > 0.5
assert "spark" in [d["label"] for d in result["detections"]]

# Test 4: FPS Calculation
fps = yolo.get_fps()
assert fps > 0
assert 10 <= fps <= 15  # Should be around 10 FPS
```

---

## Integration Testing

### API Endpoint Testing

```bash
# Test 1: Health Check
curl http://localhost:5000/api/status

# Test 2: Get Detections
curl http://localhost:5000/api/detections

# Test 3: Get Fusion Data
curl http://localhost:5000/api/fusion-data

# Test 4: Get Hardware Data
curl http://localhost:5000/api/hardware

# Test 5: Get Alert History
curl "http://localhost:5000/api/alerts?limit=10"

# Test 6: Start System
curl -X POST http://localhost:5000/api/control/start

# Test 7: Start Fire Scenario
curl -X POST http://localhost:5000/api/scenario/start \
  -H "Content-Type: application/json" \
  -d '{"scenario": "fire", "duration": 30}'

# Test 8: Stop Scenario
curl -X POST http://localhost:5000/api/scenario/stop

# Test 9: Stop System
curl -X POST http://localhost:5000/api/control/stop

# Test 10: Reset System
curl -X POST http://localhost:5000/api/control/reset
```

### Dashboard Testing

#### General Navigation
- [ ] Dashboard loads without errors
- [ ] All panels display correctly
- [ ] Text is readable (dark theme contrast)
- [ ] Buttons are clickable
- [ ] Responsive on different screen sizes

#### Data Updates
- [ ] Status updates every 500ms
- [ ] FPS counter increments
- [ ] Inference time displays
- [ ] Temperature reading shows
- [ ] Confidence bars update smoothly
- [ ] Alert history populates after detections

#### Interactive Elements
- [ ] "Start System" button works
- [ ] "Stop System" button works
- [ ] "Reset" button clears history
- [ ] "Fire Test" starts scenario
- [ ] "Spark Test" starts scenario
- [ ] "Stop Test" stops scenario

---

## Functional Testing

### Fire Detection Scenario

**Setup:**
1. Start system
2. Start fire test

**Expected Behavior:**
```
Time 0-5s:
  - Temperature: 25°C → 35°C
  - IR Sensor: 0.0 → 0.3
  - Gas Sensor: 0.0 → 0.1
  - Fire Conf: 0.7-0.85
  - Alert: NORMAL

Time 5-15s:
  - Temperature: 35°C → 60°C
  - IR Sensor: 0.3 → 0.8
  - Gas Sensor: 0.1 → 0.4
  - Fire Conf: 0.8-0.95
  - Alert: WARNING

Time 15-30s:
  - Temperature: 60°C → 85°C
  - IR Sensor: 0.8 → 0.9
  - Gas Sensor: 0.4 → 0.8
  - Fire Conf: 0.85-0.95
  - Alert: WARNING or CRITICAL
  - Smoke Conf: 0.4-0.6
  - Active Modules: YOLOv8-DKM, HW-Sensors, GatedFusion, DSConv
```

**Validation:**
- [ ] Sensor values increase smoothly
- [ ] Confidence scores increase
- [ ] Alert level progresses appropriately
- [ ] Fusion weights adapt (show hardware increase)
- [ ] Alert is logged to history
- [ ] Temperature stays reasonable (< 85°C)

### Spark Detection Scenario

**Setup:**
1. Start system
2. Start spark test

**Expected Behavior:**
```
Time 0-30s:
  - Fire Conf: 0.1-0.4 (low)
  - Spark Conf: 0.6-0.8 (high)
  - Smoke Conf: 0.1-0.3 (low)
  - Temperature: Minimal change
  - Alert: CHECK_REQUIRED or WARNING
  - Active Modules: SKAttention, YOLOv8-DKM
```

**Validation:**
- [ ] Spark confidence stays high
- [ ] Fire confidence stays low
- [ ] Early warning triggers
- [ ] No false temperature rise
- [ ] Scenario stops cleanly

### Multi-modal Fusion Testing

**Test Case 1: Clear Visibility (Condition A)**
- Visual: High confidence (0.9)
- Smoke: Low (0.1)
- Hardware: Medium (0.5)
- **Expected**: Condition A, visual weight 0.8, hardware 0.2

**Test Case 2: Dense Smoke (Condition B)**
- Visual: Low confidence (0.4)
- Smoke: High (0.8)
- Hardware: High (0.9)
- **Expected**: Condition B, hardware weight 0.5-0.7, noise correction

**Test Case 3: Early Warning (Condition C)**
- Visual: Spark high (0.75)
- Smoke: Medium (0.4)
- Hardware: Low (0.3)
- **Expected**: Condition C, balanced weights, spark focus

---

## Performance Testing

### Latency Measurement

```python
import time

def measure_inference_latency():
    """Measure end-to-end latency"""
    times = []
    
    for i in range(100):
        start = time.time()
        
        # 1. YOLO Inference
        yolo_result = yolo_model.infer()
        
        # 2. Sensor Read
        hw_data = sensor_array.read_all()
        
        # 3. Gated Fusion
        fusion_result = gated_fusion.fuse(
            {"fire_conf": yolo_result["fire_conf"], ...},
            hw_data
        )
        
        # 4. API Response (simulated)
        response_time = time.time() - start
        times.append(response_time)
    
    avg_latency = sum(times) / len(times)
    max_latency = max(times)
    min_latency = min(times)
    
    print(f"Avg Latency: {avg_latency*1000:.1f}ms")
    print(f"Max Latency: {max_latency*1000:.1f}ms")
    print(f"Min Latency: {min_latency*1000:.1f}ms")
    
    # Should average around 50-100ms
    assert avg_latency < 0.2, "Latency too high"
```

### Memory Usage

```python
import psutil
import os

def measure_memory():
    """Measure memory usage"""
    process = psutil.Process(os.getpid())
    
    initial = process.memory_info().rss / 1024 / 1024  # MB
    
    # Run system for 1 minute
    for i in range(600):
        yolo_model.infer()
        sensor_array.read_all()
        time.sleep(0.1)
    
    final = process.memory_info().rss / 1024 / 1024
    
    print(f"Initial Memory: {initial:.1f}MB")
    print(f"Final Memory: {final:.1f}MB")
    print(f"Increase: {final-initial:.1f}MB")
    
    # Should be < 300MB total
    assert final < 300, "Memory usage too high"
```

### FPS Performance

```python
def measure_fps():
    """Measure actual FPS"""
    fps_values = []
    
    for i in range(30):  # 30 frames
        result = yolo_model.infer()
        fps = yolo_model.get_fps()
        fps_values.append(fps)
    
    avg_fps = sum(fps_values) / len(fps_values)
    print(f"Average FPS: {avg_fps:.1f}")
    
    # Should be close to 10
    assert 8 <= avg_fps <= 12, "FPS out of range"
```

---

## Stress Testing

### Continuous Operation

```python
def stress_test_24h():
    """Run system for 24 hours"""
    start_time = time.time()
    errors = []
    
    while time.time() - start_time < 86400:  # 24 hours
        try:
            # Run full cycle
            yolo_result = yolo_model.infer()
            hw_data = sensor_array.read_all()
            fusion_result = gated_fusion.fuse(visual_data, hw_data)
            
            # Update history
            gated_fusion.detection_history.append(fusion_result)
            
        except Exception as e:
            errors.append({
                "time": time.time() - start_time,
                "error": str(e)
            })
        
        time.sleep(0.1)
    
    print(f"24h Test Completed")
    print(f"Errors: {len(errors)}")
    if errors:
        for err in errors:
            print(f"  {err['time']:.1f}s: {err['error']}")
```

### High Load Testing

```python
def stress_test_high_frequency():
    """Test rapid detection scenario"""
    # Simulate rapid fire/smoke changes
    
    for iteration in range(1000):
        # Rapidly change detector confidence
        visual = {
            "fire_conf": random.uniform(0, 1),
            "smoke_conf": random.uniform(0, 1),
            "spark_conf": random.uniform(0, 1),
            "inference_time_ms": random.uniform(30, 50)
        }
        
        hardware = {
            "ir_sensor_intensity": random.uniform(0, 1),
            "gas_sensor_intensity": random.uniform(0, 1),
            "temperature_c": random.uniform(20, 80)
        }
        
        result = gated_fusion.fuse(visual, hardware)
        
        # Should handle rapid changes
        assert 0 <= result["fused_probability"] <= 1
        assert result["alert_level"] in ["CRITICAL", "WARNING", "CHECK_REQUIRED", "NORMAL"]
```

---

## Edge Cases

### Test Edge Case 1: All Zeros
```python
visual = {"fire_conf": 0, "smoke_conf": 0, "spark_conf": 0, "inference_time_ms": 45}
hardware = {"ir_sensor_intensity": 0, "gas_sensor_intensity": 0, "temperature_c": 20}
result = gated_fusion.fuse(visual, hardware)

assert result["fused_probability"] == 0
assert result["alert_level"] == "NORMAL"
```

### Test Edge Case 2: All Maximum
```python
visual = {"fire_conf": 1, "smoke_conf": 1, "spark_conf": 1, "inference_time_ms": 45}
hardware = {"ir_sensor_intensity": 1, "gas_sensor_intensity": 1, "temperature_c": 80}
result = gated_fusion.fuse(visual, hardware)

assert 0.9 <= result["fused_probability"] <= 1.0
assert result["alert_level"] == "CRITICAL"
```

### Test Edge Case 3: Invalid Inference Time
```python
# Very high inference time
visual = {"fire_conf": 0.7, "smoke_conf": 0.5, "spark_conf": 0, "inference_time_ms": 500}
hardware = {"ir_sensor_intensity": 0.5, "gas_sensor_intensity": 0.5, "temperature_c": 40}
result = gated_fusion.fuse(visual, hardware)

# Should still produce valid output
assert isinstance(result["fused_probability"], float)
assert isinstance(result["alert_level"], str)
```

---

## Regression Testing

After updates, ensure:

1. **Original Tests Still Pass**
   ```bash
   python -m pytest tests/ -v
   ```

2. **Performance Maintained**
   - FPS ≥ 10
   - Inference time ≤ 50ms
   - Memory < 300MB

3. **API Responses Valid**
   - All endpoints return proper JSON
   - No schema changes to critical endpoints

4. **Dashboard Still Works**
   - Page loads
   - Data updates
   - Controls responsive

---

## Sign-Off Checklist

- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] Fire scenario works correctly
- [ ] Spark scenario works correctly
- [ ] Performance targets met
- [ ] Memory usage acceptable
- [ ] No memory leaks (24h test)
- [ ] API endpoints all working
- [ ] Dashboard responsive
- [ ] Documentation accurate
- [ ] Code clean (no debug prints)
- [ ] Ready for deployment

---

## Deployment Validation

After deploying to Raspberry Pi:

1. [ ] SSH into Pi successfully
2. [ ] Process running (`ps aux | grep app.py`)
3. [ ] Dashboard accessible from network
4. [ ] API responds to requests
5. [ ] System runs stable for 1 hour
6. [ ] Fire test scenario works
7. [ ] Alert history logs correctly
8. [ ] System handles graceful restart

---

**Last Updated**: February 21, 2026
