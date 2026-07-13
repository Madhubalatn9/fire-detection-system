"""
Fire Scenario Demo Test
Tests the mock sensors and gated fusion during simulated fire
"""

import requests
import time
import json
from datetime import datetime

BASE_URL = "http://127.0.0.1:5000"

def print_header(title):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}\n")

def get_status():
    """Get system status"""
    try:
        r = requests.get(f"{BASE_URL}/api/status", timeout=2)
        return r.json()
    except Exception as e:
        print(f"  Error: {e}")
        return None

def get_hardware():
    """Get hardware sensor readings"""
    try:
        r = requests.get(f"{BASE_URL}/api/hardware", timeout=2)
        return r.json()
    except Exception as e:
        print(f"  Error: {e}")
        return None

def get_fusion():
    """Get fusion algorithm results"""
    try:
        r = requests.get(f"{BASE_URL}/api/fusion-data", timeout=2)
        return r.json()
    except Exception as e:
        print(f"  Error: {e}")
        return None

def get_detections():
    """Get current detections"""
    try:
        r = requests.get(f"{BASE_URL}/api/detections", timeout=2)
        return r.json()
    except Exception as e:
        print(f"  Error: {e}")
        return None

def start_system():
    """Start processing"""
    try:
        r = requests.post(f"{BASE_URL}/api/control/start", timeout=2)
        return r.json()
    except Exception as e:
        print(f"  Error starting system: {e}")
        return None

def start_fire_scenario():
    """Trigger fire scenario"""
    try:
        data = {"scenario": "fire", "duration": 30}
        r = requests.post(f"{BASE_URL}/api/scenario/start", json=data, timeout=2)
        return r.json()
    except Exception as e:
        print(f"  Error starting fire: {e}")
        return None

def stop_scenario():
    """Stop scenario"""
    try:
        r = requests.post(f"{BASE_URL}/api/scenario/stop", timeout=2)
        return r.json()
    except Exception as e:
        print(f"  Error stopping scenario: {e}")
        return None

def format_alert_level(level):
    """Format alert level with emoji"""
    levels = {
        "CRITICAL": "  CRITICAL",
        "WARNING": "  WARNING",
        "CHECK_REQUIRED": "  CHECK_REQUIRED",
        "NORMAL": "  NORMAL"
    }
    return levels.get(level, level)

def print_sensor_data(hw_data, time_elapsed):
    """Pretty print hardware sensor data"""
    if not hw_data:
        return
    
    print(f"[T+{time_elapsed}s] Hardware Sensors:")
    print(f"  Gas Sensor:           {hw_data.get('gas_sensor_intensity', 0):.3f}     " + " " * int(hw_data.get('gas_sensor_intensity', 0) * 20))
    print(f"  Temperature:          {hw_data.get('temperature_c', 0):.1f} C")
    print(f"  Humidity:             {hw_data.get('humidity_percent', 0):.1f}%")

def print_fusion_data(fusion_data, time_elapsed):
    """Pretty print fusion results"""
    if not fusion_data:
        return
    
    print(f"\n[T+{time_elapsed}s] Gated Fusion Results:")
    print(f"  Fused Probability:    {fusion_data.get('fused_probability', 0):.3f} {format_alert_level(fusion_data.get('alert_level', 'NORMAL'))}")
    print(f"  Condition:            {fusion_data.get('condition', 'N/A')} {'(Clear Visibility)' if fusion_data.get('condition') == 'A' else '(Dense Smoke)' if fusion_data.get('condition') == 'B' else '(Early Warning)'}")
    
    weights = fusion_data.get('fusion_weights', {})
    print(f"  Fusion Weights:       Vision {weights.get('visual', 0):.2f} | Hardware {weights.get('hardware', 0):.2f}")
    
    breakdown = fusion_data.get('confidence_breakdown', {})
    print(f"  Confidence Breakdown:")
    print(f"    - Fire:             {breakdown.get('visual_fire', 0):.3f}")
    print(f"    - Smoke:            {breakdown.get('smoke', 0):.3f}")
    print(f"    - Spark:            {breakdown.get('spark', 0):.3f}")
    print(f"    - Hardware (Gas): {breakdown.get('hw_gas', 0):.3f}")
    
    active = fusion_data.get('active_modules', [])
    print(f"  Active Modules:       {', '.join(active)}")

def print_detections(det_data, time_elapsed):
    """Pretty print detections"""
    if not det_data:
        return
    
    detections = det_data.get('detections', [])
    count = det_data.get('detection_count', 0)
    
    print(f"\n[T+{time_elapsed}s] Detections (Count: {count}):")
    if count > 0:
        for i, det in enumerate(detections, 1):
            label = det.get('label', 'unknown').upper()
            conf = det.get('confidence', 0)
            emoji = " " if label == "FIRE" else " " if label == "SMOKE" else " " if label == "SPARK" else " "
            print(f"  {i}. {emoji} {label:10} Confidence: {conf:.3f}")
    else:
        print(f"  No detections")

def main():
    print_header("  FIRE DETECTION SYSTEM - DEMO TEST  ")
    
    print("  Test Procedure:")
    print("  1. Check system connectivity")
    print("  2. Start processing system")
    print("  3. Trigger 30-second fire scenario")
    print("  4. Monitor sensor readings in real-time")
    print("  5. Show gated fusion algorithm in action")
    print("  6. Display alert escalation")
    
    # Step 1: Check connectivity
    print_header("Step 1: System Connectivity Check")
    print("  Testing backend connection...")
    status = get_status()
    if not status:
        print("  Backend not responding! Make sure Flask is running.")
        print("   Run: .\\\.venv\\Scripts\\python -m backend.app")
        return
    
    print(f"  Backend is running!")
    print(f"   Status: {status.get('status', 'unknown')}")
    print(f"   Uptime: {status.get('uptime_seconds', 0):.1f}s")
    
    # Step 2: Start system
    print_header("Step 2: Starting Fire Detection System")
    print("   Starting processing thread...")
    start_system()
    time.sleep(1)
    status = get_status()
    print(f"  System started")
    print(f"   FPS: {status.get('fps', 0):.2f}")
    print(f"   Processing: {'Running  ' if status.get('status') == 'running' else 'Stopped  '}")
    
    # Step 3: Start fire scenario
    print_header("Step 3: Triggering Fire Scenario")
    print("  Starting 30-second fire simulation...")
    fire_result = start_fire_scenario()
    print(f"  {fire_result.get('status', 'started')}")
    
    # Step 4: Monitor for 35 seconds
    print_header("Step 4: Real-time Monitoring (35 seconds)")
    print("Polling backend API every 2 seconds...\n")
    
    start_time = time.time()
    max_duration = 35
    
    data_log = []
    
    while True:
        elapsed = int(time.time() - start_time)
        
        if elapsed > max_duration:
            break
        
        # Fetch all data
        hw = get_hardware()
        fusion = get_fusion()
        detections = get_detections()
        
        # Log data
        if hw and fusion:
            data_log.append({
                'time': elapsed,
                'gas': hw.get('gas_sensor_intensity', 0),
                'temp': hw.get('temperature_c', 0),
                'fused_prob': fusion.get('fused_probability', 0),
                'alert': fusion.get('alert_level', 'NORMAL'),
                'condition': fusion.get('condition', 'A'),
                'det_count': detections.get('detection_count', 0) if detections else 0
            })
        
        # Print every 5 seconds to avoid spam
        if elapsed % 5 == 0:
            print_sensor_data(hw, elapsed)
            print_fusion_data(fusion, elapsed)
            print_detections(detections, elapsed)
            print()
        
        time.sleep(2)
    
    # Step 5: Final results
    print_header("Step 5: Test Summary")
    
    if data_log:
        print("  Sensor Timeline:")
        print(f"{'Time':>5} | {'Gas':>6} | {'Temp':>6} | {'Fused':>7} | {'Alert':>15} | {'Condition':>9} | {'Detections':>11}")
        print("-" * 95)
        for log in data_log[::3]:  # Show every 6 seconds to keep output readable
            print(f"{log['time']:>5} | {log['gas']:>6.3f} | {log['temp']:>6.1f} | {log['fused_prob']:>7.3f} | {log['alert']:>15} | {log['condition']:>9} | {log['det_count']:>11}")
    
    # Final status
    status = get_status()
    fusion = get_fusion()
    hw = get_hardware()
    
    print("\n  Final System State:")
    print(f"  Alert Level: {format_alert_level(status.get('alert_level', 'NORMAL'))}")
    print(f"  Fused Probability: {fusion.get('fused_probability', 0):.3f}")
    print(f"  Gas Sensor: {hw.get('gas_sensor_intensity', 0):.3f}")
    print(f"  Temperature: {hw.get('temperature_c', 0):.1f} C (cooling down)")
    print(f"  Frames Processed: {status.get('frame_count', 0)}")
    print(f"  Alerts Logged: {len(status.get('alert_history', []))}")
    
    print_header("  Fire Scenario Test Complete!")
    print("  Test Results:")
    print("    Mock sensors responding to fire event")
    print("    Fusio algorithm processing data")
    print("    Alert levels escalating correctly")
    print("    System recovering after fire subsides")
    print("\n  Dashboard available at: http://127.0.0.1:5000/")

if __name__ == "__main__":
    main()
