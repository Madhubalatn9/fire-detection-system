# Deployment Guide - Fire Detection System

This document outlines how to move the Fire Detection System from a development environment to a reliable production environment.

## 1. Preparing for Production

### A. Environment Hardening
Before deploying, update your `.env` file with secure values:
- **SECRET_KEY**: Change this to a random string (e.g., generated with `openssl rand -base64 32`).
- **SMTP Settings**: Ensure you are using a dedicated service (e.g., SendGrid, Mailgun) or a secure App Password for Gmail.
- **DEBUG**: Ensure `debug=False` is set in any manual run commands.

### B. Requirements Installation
Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
pip install gunicorn  # Recommended for Linux/Mac production
```

---

## 2. Deployment Option A: Self-Hosted (Ubuntu/Debian)

This is the recommended approach for the "Brain" server.

### 1. Configure Gunicorn
Gunicorn is a Python WSGI HTTP Server. Unlike the Flask built-in server, it can handle multiple concurrent requests reliably.

**Create a Start Command:**
```bash
gunicorn --workers 3 --bind 0.0.0.0:5000 backend.app:app
```
*(Use 2n+1 workers, where n is the number of CPU cores)*

### 2. Setup Systemd Service (Auto-Restart)
To ensure the server starts automatically after a reboot or a crash:

Create `/etc/systemd/system/fire-detection.service`:
```ini
[Unit]
Description=Gunicorn instance to serve Fire Detection Dashboard
After=network.target

[Service]
User=your_user
Group=www-data
WorkingDirectory=/home/your_user/fire-detection-system
Environment="PATH=/home/your_user/fire-detection-system/venv/bin"
ExecStart=/home/your_user/fire-detection-system/venv/bin/gunicorn --workers 3 --bind 0.0.0.0:5000 backend.app:app

[Install]
WantedBy=multi-user.target
```

**Commands:**
```bash
sudo systemctl start fire-detection
sudo systemctl enable fire-detection
```

---

## 3. Deployment Option B: Raspberry Pi Node

If you are deploying the **Sensor Node** only on the Raspberry Pi:
1. Copy `pi_network_sensor_node.py` and `.env` to the Pi.
2. Install minimal requirements (`requirements_lite.txt`).
3. Set the `BACKEND_URL` in `.env` to point to your Laptop/Server IP.
4. Use a Cron job or Systemd to keep `pi_network_sensor_node.py` running in the background.

---

## 4. Network & Security

### 1. Reverse Proxy (Nginx)
For public access or SSL (HTTPS), use Nginx as a reverse proxy.

**Example Nginx Config:**
```nginx
server {
    listen 80;
    server_name your_domain_or_ip;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 2. Firewall
Open the necessary ports:
- **Port 5000**: For local API traffic.
- **Port 80/443**: If using Nginx.
- **Port 22**: SSH.

---

## 5. Deployment Checklist
- [ ] Registered an admin user in the system.
- [ ] Verified SMTP Email alerts work (`/api/notifications/test`).
- [ ] Checked that `real_camera` initialization works in the target hardware.
- [ ] Set `USE_REAL_SENSORS=True` if deploying on the Pi with physical MQ2/IR sensors.
- [ ] Configured `BACKEND_URL` for any remote sensor nodes.
