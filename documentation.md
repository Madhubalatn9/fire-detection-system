# Multimodal Fire Detection System - Technical Documentation

## 1. Project Overview
The Multimodal Fire Detection System is a state-of-the-art safety solution designed for high-reliability fire, smoke, and spark detection. It integrates real-time hardware sensor data with AI-driven computer vision to minimize false alarms and ensure rapid response via automated notifications.

## 2. System Architecture
The system follows a Client-Server architecture:
- **Backend**: Flask-based API handling sensor logic, AI inference, and database management.
- **Frontend**: A premium, responsive dashboard built with Modern CSS (Glassmorphism) and Vanilla JS for real-time monitoring and historical analysis.
- **Sensor Node (Optional)**: Can be deployed on a Raspberry Pi Zero 2W to send remote hardware data to the main server.

---

## 3. Core Features

### A. Gated Fusion Detection Logic
Instead of relying on single sensors, the system uses a **Gated Fusion** model. This logic "gates" or weights detection confidence based on multiple variables:
- **Visual Confidence**: AI (YOLO) detection of fire/smoke.
- **Thermal Input**: IR sensor intensity.
- **Atmospheric Data**: Gas (MQ2) levels and temperature spikes.

This ensures that a bright light (visual error) or a kitchen mishap (gas error) doesn't trigger a "CRITICAL" alert unless multiple modules confirm the hazard.

### B. AI Computer Vision (YOLO)
The system utilizes a custom-trained YOLO (You Only Look Once) model for visual inference:
- **Real-time Detection**: Identifies fire, smoke, and sparks in live camera streams.
- **Video Analysis**: Supports uploading video files for forensic analysis, generating a frame-by-frame timeline of hazardous events with bounding box overlays.

### C. Multi-User Notification System
- **Secure Authentication**: Users must register and log in to access the dashboard.
- **Personalized Alerts**: Upon login, the system dynamically updates its notification target to the active user's email.
- **Secure Logout**: Ensures that when a user logs out, the system resets to default notification targets, preventing "ghost" alerts from reaching inactive users.

### D. Security Playback & Event Gallery
- **Synchronized Playback**: A professional video player allows users to play back analysis footage with real-time AI bounding boxes rendered on a canvas overlay.
- **Snapshot Gallery**: Automatically captures verified, high-quality images during detection events for historical logging.

---

## 4. Technical Stack
| Component | Technology |
| :--- | :--- |
| **Backend** | Python 3.11+, Flask |
| **Computer Vision** | OpenCV, NumPy, TFLite (YOLOv8) |
| **Frontend** | HTML5, Modern CSS (Variable-based Design), JavaScript (ES6) |
| **Database** | Lightweight Local SQLite |
| **Notifications** | SMTP (Email), SMS Gateway Integration |

---

## 5. Directory Structure
```text
fire-detection-system/
├── backend/
│   ├── fusion/           # Gated Fusion logic
│   ├── models/           # YOLO TFLite models and inference scripts
│   ├── notifications/    # Email/SMS alerting service
│   ├── sensors/         # Mock and Real hardware sensor drivers
│   ├── app.py           # Main Flask API
│   └── database.py      # User authentication and logging
├── frontend/
│   ├── css/             # Glassmorphic UI styling
│   ├── js/              # Real-time dashboard logic
│   ├── templates/       # HTML layouts
│   └── assets/          # Project images and icons
└── .env                 # System configuration
```

---

## 6. How to Run
1. **Initialize Environment**:
   ```bash
   python -m pip install -r requirements.txt
   ```
2. **Start the Application**:
   ```bash
   python -m backend.app
   ```
3. **Access Dashboard**:
   Open `http://localhost:5000` in your browser.

---

## 7. Emergency Response Protocols
- **NORMAL**: No fire signatures detected.
- **CHECK REQUIRED**: Minor sensor anomaly or low-confidence visual detection.
- **WARNING**: Multiple sensors confirm suspicious levels.
- **CRITICAL**: High-confidence detection across vision and hardware sensors. Automated email alerts dispatched immediately.
