# 🔥 Fire Detection System - START HERE

## Welcome!

This is a **Multimodal Fire Detection System** designed for Raspberry Pi Zero 2W with real-time web dashboard monitoring.

### ⚡ Quick Start (30 seconds)

**Windows:**
```
1. Double-click: run.bat
2. Open browser: http://localhost:5000
3. You're done!
```

**Linux/Raspberry Pi:**
```bash
bash run.sh
# Then open: http://localhost:5000
```

---

## 📚 Documentation Guide

Choose based on your needs:

### 🚀 **I want to run it now**
→ Read: [QUICK_START.md](QUICK_START.md)
- Installation steps
- First-time setup
- How to use dashboard
- Test scenarios

### 📖 **I want to understand the system**
→ Read: [README.md](README.md)
- Complete technical documentation
- API reference
- Architecture overview
- Performance specifications
- Deployment guide

### 🏗️ **I want technical details**
→ Read: [ARCHITECTURE.md](ARCHITECTURE.md)
- System design principles
- Component interaction
- Data flow diagrams
- Algorithm details
- State management

### 📋 **I want a summary**
→ Read: [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)
- Project overview
- Feature list
- Structure breakdown
- Quick reference table

---

## 🎯 Key Features

✅ **Vision-based Detection**
- Fire, smoke, and spark detection using YOLO-DKM
- Real-time bounding box output

✅ **Multi-modal Fusion**
- Combines visual model + hardware sensors
- Three intelligent operational modes (A, B, C)
- Background noise correction

✅ **Real-time Web Dashboard**
- Live alert monitoring
- Sensor readings
- System controls
- Alert history

✅ **Mock Hardware Sensors**
- IR flame sensor
- Gas sensor
- Temperature sensor
- Realistic simulation with noise

✅ **Test Scenarios**
- Fire detection test
- Spark detection test
- Full simulation environment

---

## 🛠️ System Requirements

### Minimum (Development)
- Windows/Linux/Mac
- Python 3.8+
- Modern web browser
- 2GB RAM

### Target (Deployment)
- Raspberry Pi Zero 2W
- 512MB RAM
- 16GB MicroSD
- Stable power supply

---

## 📊 Performance Targets

| Metric | Value |
|--------|-------|
| FPS | 10 |
| Inference Time | 30-50ms |
| Memory | 150-200MB |
| CPU Usage | 40-60% |
| Alert Latency | 150-230ms |

---

## 🔗 API Quick Reference

```
Base URL: http://localhost:5000

GET  /api/status           → Current system status
GET  /api/detections       → Current detections
GET  /api/fusion-data      → Fusion algorithm results
GET  /api/hardware         → Hardware sensor readings
GET  /api/alerts?limit=20  → Alert history

POST /api/control/start    → Start system
POST /api/control/stop     → Stop system
POST /api/control/reset    → Reset state

POST /api/scenario/start   → Start test scenario
POST /api/scenario/stop    → Stop test scenario
```

See [README.md](README.md) for complete API documentation with request/response examples.

---

## 📁 What's in This Project?

```
fire-detection-system/
├── backend/                    # Python Flask backend
│   ├── fusion/                # Gated Fusion algorithm
│   ├── sensors/               # Mock hardware sensors
│   └── models/                # Vision models (YOLO mock)
├── frontend/                   # Web dashboard
│   ├── css/styles.css         # Dark theme UI
│   └── js/                    # Dashboard logic
├── QUICK_START.md             # Quick setup guide →START HERE
├── README.md                  # Full documentation
├── ARCHITECTURE.md            # Technical design
├── PROJECT_SUMMARY.md         # Summary overview
├── run.bat                    # Windows startup
├── run.sh                     # Linux/Pi startup
└── requirements.txt           # Python dependencies
```

---

## 🎮 Dashboard Features

### Alert Panel
- Real-time alert level (CRITICAL/WARNING/CHECK_REQUIRED/NORMAL)
- Fused probability score (0.00-1.00)
- Color-coded status indicator

### Metrics
- FPS (target: 10)
- Inference time (target: <50ms)
- Operational condition (A, B, C)
- Temperature reading

### Detections
- Fire detections with confidence
- Smoke detections
- Spark detections

### Fusion Data
- Visual weight vs Hardware weight
- Confidence breakdown per detector
- Active modules indicator

### Controls
- Start/Stop/Reset system
- Fire test scenario
- Spark test scenario

### Monitoring
- Alert history (last 20 alerts)
- System uptime
- Frame count
- Hardware sensor values

---

## 🧪 Test Scenarios

### Fire Scenario
1. Click "Start System"
2. Click "Fire Test"
3. Watch as:
   - Temperature rises (25°C → 85°C)
   - Gas sensor activates
   - IR sensor detects flame
   - Smoke level increases
   - Alert level changes
4. Click "Stop Test" when done

### Spark Scenario
1. Click "Start System"
2. Click "Spark Test"
3. Watch for:
   - High spark detection score
   - Low overall temperature change
   - Mid-level confidence
4. Click "Stop Test" when done

---

## ⚙️ System Behavior

### Three Operational Conditions

**Condition A: Clear Visibility**
- High visual confidence (>0.85)
- Low smoke (<0.5)
- Prioritizes visual data (80% weight)

**Condition B: Dense Smoke**
- Visual confidence drops OR smoke increases
- Prioritizes hardware sensors (50-70% weight)
- Applies noise reduction filter

**Condition C: Early Warning**
- Focus on spark detection
- Balanced visual + hardware (60/40)
- Triggers pre-combustion warnings

---

## 📈 Alert Levels

| Level | Probability | Meaning |
|-------|------------|---------|
| 🔴 CRITICAL | > 0.90 | Fire detected - immediate action |
| 🟡 WARNING | > 0.75 | High confidence - investigate |
| 🔵 CHECK_REQUIRED | > 0.60 | Uncertain - human review needed |
| 🟢 NORMAL | ≤ 0.60 | All clear - no threat |

---

## 🔧 Configuration

### Environment Setup
1. Copy `.env.example` to `.env`
2. Edit settings as needed
3. Default values work for testing

### Key Settings
```
FUSION_VISUAL_CONFIDENCE_THRESHOLD=0.85
FUSION_ALERT_THRESHOLD=0.90
SENSOR_NOISE_LEVEL=0.05
TARGET_FPS=10
```

See [README.md](README.md) configuration section for details.

---

## 🚨 Safety Protocol

**Default Safe Behavior**:
- When uncertain → "CHECK_REQUIRED" status
- Human-in-the-loop for critical alerts
- Redundant detection (vision + hardware)
- Conservative alert thresholds

---

## 💡 Tips

1. **Network Access**: Access dashboard from any device on same network using `http://<pi-ip>:5000`

2. **Test First**: Always run fire test scenario before deployment to verify system works

3. **Monitor Logs**: Check console output for debug information and errors

4. **Performance**: Some latency on Raspberry Pi Zero 2W is normal (<200ms total)

5. **Development**: Use .env to customize settings during testing

---

## ❓ FAQ

**Q: Can I run this on Windows?**  
A: Yes! Run `run.bat` for automatic setup.

**Q: Can I access the dashboard remotely?**  
A: Yes! From any device on the network: `http://<raspberry-pi-ip>:5000`

**Q: What if sensors aren't available?**  
A: Mock sensors provide full simulation for testing without hardware.

**Q: How do I deploy to Raspberry Pi?**  
A: See "Raspberry Pi Zero 2W Deployment" in [README.md](README.md)

**Q: Can I add real hardware sensors?**  
A: Yes! Replace mock sensors in `backend/sensors/` with real GPIO code.

---

## 📞 Getting Help

1. **Setup Issues** → Check [QUICK_START.md](QUICK_START.md)
2. **API Questions** → Check [README.md](README.md) API section
3. **Technical Details** → Check [ARCHITECTURE.md](ARCHITECTURE.md)
4. **System Overview** → Check [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)

---

## 🎓 Learning Path

1. **First Time?** → Run quick start, play with dashboard
2. **Want Details?** → Read QUICK_START.md + README.md
3. **Understanding Code?** → Read ARCHITECTURE.md
4. **Full Understanding?** → Read all documentation files

---

## 📝 Next Steps

Choose one:

### 👉 Option 1: Run It Now (Fastest)
```bash
# Windows: double-click run.bat
# Linux: bash run.sh
# Open: http://localhost:5000
```
→ Then read [QUICK_START.md](QUICK_START.md)

### 👉 Option 2: Understand First (Recommended)
Read [QUICK_START.md](QUICK_START.md) first (5 min read)
Then follow setup instructions
Then explore dashboard

### 👉 Option 3: Full Deep Dive
Read in order:
1. [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - Overview
2. [QUICK_START.md](QUICK_START.md) - Setup
3. [README.md](README.md) - Technical details
4. [ARCHITECTURE.md](ARCHITECTURE.md) - System design

---

## 🎯 Success Criteria

You'll know everything is working when:
- ✅ Dashboard loads in browser
- ✅ FPS shows > 0
- ✅ Metrics update in real-time
- ✅ Fire test changes alert level
- ✅ Alert history shows new alerts

---

## 💻 System Architecture (Visual)

```
┌─────────────────────────────┐
│   Web Browser Dashboard     │ ← Open this: http://localhost:5000
│ (Real-time visualization)   │
└──────────┬──────────────────┘
           │ HTTP/JSON
           ▼
┌─────────────────────────────┐
│   Flask API Server          │
│ (http://localhost:5000)     │
└──────────┬──────────────────┘
           │
    ┌──────┴──────┐
    ▼             ▼
┌────────┐   ┌────────────┐
│ YOLO   │   │ Gated      │   ← Intelligence
│ Vision │   │ Fusion     │
└────────┘   └──────┬─────┘
                    │
            ┌───────┴────────┐
            ▼                ▼
         ┌──────┐        ┌─────────────┐
         │Mock  │        │Sensor Array │ ← Mock Hardware
         │YOLO  │        │ IR, Gas, Temp
         └──────┘        └─────────────┘
```

---

**Ready to start?** Pick your setup method above and begin! 🚀

**Last Updated**: February 21, 2026  
**Version**: 1.0.0
