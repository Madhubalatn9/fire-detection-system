"""
Fire Alert Notification Engine
Sends Email (Gmail SMTP) and SMS (Twilio or email-to-SMS gateway)
when a CRITICAL fire alert is triggered.

Features:
- Cooldown timer to prevent notification flooding
- Async sending (never blocks the detection loop)
- Optional camera snapshot attached to email
- Configurable via .env
"""

import smtplib
import threading
import time
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from email.header import Header
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import base64
import logging

logger = logging.getLogger(__name__)


@dataclass
class NotificationConfig:
    """Configuration for fire alert notifications"""
    # Email settings
    email_enabled: bool = False
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    to_email: str = ""  # used as temporary per-user override

    # SMS disabled
    sms_enabled: bool = False

    # Alert behaviour
    cooldown_minutes: float = 5.0
    alert_on_levels: list = field(default_factory=lambda: ["CRITICAL"])
    include_snapshot: bool = True


class FireNotifier:
    """
    Fire alert notification manager.

    Usage:
        notifier = FireNotifier(config)
        notifier.maybe_send_alert("CRITICAL", 0.92, sensor_data, snapshot_b64)
    """

    def __init__(self, config: NotificationConfig = None):
        self.config = config or NotificationConfig()
        self._last_sent_time: float = 0.0
        self._sending = False
        self._lock = threading.Lock()
        self._log: list = []          # keeps last 20 notification records
        self._test_mode = False

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def maybe_send_alert(
        self,
        alert_level: str,
        fused_probability: float,
        sensor_data: dict,
        snapshot_b64: Optional[str] = None,
    ) -> bool:
        """
        Attempt to send a fire alert. Respects cooldown and enabled flags.

        Returns True if a notification was dispatched, False if skipped.
        """
        if alert_level not in self.config.alert_on_levels:
            return False

        if not self.config.email_enabled and not self.config.sms_enabled:
            return False

        with self._lock:
            elapsed = time.time() - self._last_sent_time
            cooldown_secs = self.config.cooldown_minutes * 60
            if elapsed < cooldown_secs and not self._test_mode:
                remaining = int(cooldown_secs - elapsed)
                logger.info(f"Notification cooldown: {remaining}s remaining")
                return False

            # Mark sent immediately to block concurrent triggers
            self._last_sent_time = time.time()

        # Capture current recipient to avoid race conditions in background thread
        target_email = self.config.to_email

        # Send synchronously if in test mode requested via flag, otherwise background
        if self._test_mode:
             self._dispatch(alert_level, fused_probability, sensor_data, target_email, snapshot_b64)
             return True

        # Send in background thread so detection loop is never blocked
        t = threading.Thread(
            target=self._dispatch,
            args=(alert_level, fused_probability, sensor_data, target_email, snapshot_b64),
            daemon=True,
        )
        t.start()
        return True

    def send_test(self, to_email: str = "") -> dict:
        """
        Send an immediate test notification (Synchronous & ignores cooldown).
        Returns {"email": bool, "sms": bool, "errors": [...]}
        """
        if to_email:
            self.config.to_email = to_email

        self._test_mode = True
        try:
            self.maybe_send_alert(
                alert_level=self.config.alert_on_levels[0] if self.config.alert_on_levels else "CRITICAL",
                fused_probability=0.999,
                sensor_data={
                    "temperature_c": 75.0,
                    "gas_sensor_intensity": 0.88,
                },
                snapshot_b64=None,
            )
        finally:
            self._test_mode = False

        # Return the most recent log entry
        if self._log:
            return self._log[-1]
        
        # If still empty, something is wrong with config
        return {
            "email": False, 
            "sms": False, 
            "errors": [f"Notification failed. Email enabled: {self.config.email_enabled}, Recipient: {self.config.to_email}"]
        }

    def get_status(self) -> dict:
        """Return current notifier status for the API"""
        cooldown_secs = self.config.cooldown_minutes * 60
        elapsed = time.time() - self._last_sent_time
        remaining = max(0, cooldown_secs - elapsed)

        last_sent_dt = None
        if self._last_sent_time > 0:
            last_sent_dt = datetime.fromtimestamp(self._last_sent_time).strftime(
                "%Y-%m-%d %H:%M:%S"
            )

        smtp_ok = bool(self.config.smtp_user and self.config.smtp_password and
                       '@' in self.config.smtp_user)

        return {
            "email_enabled": self.config.email_enabled,
            "sms_enabled": self.config.sms_enabled,
            "smtp_configured": smtp_ok,
            "smtp_sender": self.config.smtp_user if smtp_ok else "",
            "to_email": self.config.to_email,
            "cooldown_minutes": self.config.cooldown_minutes,
            "cooldown_remaining_seconds": round(remaining),
            "last_sent": last_sent_dt,
            "alert_on_levels": self.config.alert_on_levels,
            "recent_log": self._log[-5:],
        }

    def update_settings(self, settings: dict):
        """Update notification config at runtime (from dashboard)"""
        if "email_enabled" in settings:
            self.config.email_enabled = bool(settings["email_enabled"])
        if "sms_enabled" in settings:
            self.config.sms_enabled = bool(settings["sms_enabled"])
        if "to_email" in settings:
            self.config.to_email = settings["to_email"].strip()
        if "cooldown_minutes" in settings:
            self.config.cooldown_minutes = float(settings["cooldown_minutes"])
        if "smtp_user" in settings:
            self.config.smtp_user = settings["smtp_user"].strip()
        if "smtp_password" in settings:
            self.config.smtp_password = settings["smtp_password"].strip()
        if "twilio_sid" in settings:
            self.config.twilio_sid = settings["twilio_sid"].strip()
        if "twilio_token" in settings:
            self.config.twilio_token = settings["twilio_token"].strip()
        if "twilio_from" in settings:
            self.config.twilio_from = settings["twilio_from"].strip()
        if "carrier_gateway" in settings:
            self.config.carrier_gateway = settings["carrier_gateway"].strip()
        if "sms_provider" in settings:
            self.config.sms_provider = settings["sms_provider"].strip()

    # ------------------------------------------------------------------ #
    #  Internal dispatch                                                   #
    # ------------------------------------------------------------------ #

    def _dispatch(self, alert_level, fused_probability, sensor_data, target_email, snapshot_b64):
        record = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "alert_level": alert_level,
            "fused_probability": fused_probability,
            "email_sent": False,
            "sms_sent": False,
            "errors": [],
        }

        # Send email
        if self.config.email_enabled and target_email:
            try:
                self._send_email(alert_level, fused_probability, sensor_data, target_email, snapshot_b64)
                record["email_sent"] = True
                logger.info(f"  Fire alert email sent to {target_email}")
            except Exception as e:
                err = f"Email error: {e}"
                record["errors"].append(err)
                logger.error(err)

        # Send SMS
        if self.config.sms_enabled:
            pass

        # Keep log (max 20 entries)
        self._log.append(record)
        if len(self._log) > 20:
            self._log.pop(0)

    # ------------------------------------------------------------------ #
    #  Email                                                               #
    # ------------------------------------------------------------------ #

    def _send_email(self, alert_level, fused_prob, sensor_data, target_email, snapshot_b64):
        """Send HTML fire alert email via Gmail SMTP"""
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        temp = sensor_data.get("temperature_c", "--")
        gas = sensor_data.get("gas_sensor_intensity", 0)

        color_map = {
            "CRITICAL": "#cc0000",
            "WARNING": "#ffaa00",
            "CHECK_REQUIRED": "#4488ff",
        }
        accent = color_map.get(alert_level, "#ff4444")

        html = f"""
        <!DOCTYPE html>
        <html>
        <head><meta charset="UTF-8"></head>
        <body style="margin:0;padding:0;background:#1a1a1a;font-family:Arial,sans-serif;color:#ffffff;">
          <div style="max-width:600px;margin:0 auto;padding:20px;">

            <!-- Header -->
            <div style="background:linear-gradient(135deg,#2a1a1a,#3a2020);border:2px solid {accent};
                        border-radius:12px;padding:24px;text-align:center;margin-bottom:20px;">
              <div style="font-size:48px;margin-bottom:8px;"> </div>
              <h1 style="margin:0;font-size:28px;color:{accent};text-shadow:0 2px 4px rgba(255,68,68,0.4);">
                FIRE ALERT
              </h1>
              <div style="display:inline-block;margin-top:12px;padding:6px 20px;background:rgba(204,0,0,0.3);
                          border:1px solid {accent};border-radius:20px;font-weight:bold;color:{accent};font-size:18px;">
                {alert_level}
              </div>
            </div>

            <!-- Detection Info -->
            <div style="background:#2a2a2a;border:1px solid #444;border-radius:8px;padding:20px;margin-bottom:16px;">
              <h2 style="margin:0 0 16px;font-size:16px;color:#aaa;text-transform:uppercase;letter-spacing:1px;">
                Detection Details
              </h2>
              <table style="width:100%;border-collapse:collapse;">
                <tr>
                  <td style="padding:8px;color:#aaa;width:50%;">  Time</td>
                  <td style="padding:8px;font-weight:bold;color:#fff;">{now}</td>
                </tr>
                <tr style="background:rgba(255,255,255,0.03);">
                  <td style="padding:8px;color:#aaa;">  Confidence</td>
                  <td style="padding:8px;font-weight:bold;color:{accent};">{fused_prob:.1%}</td>
                </tr>
                <tr>
                  <td style="padding:8px;color:#aaa;">   Temperature</td>
                  <td style="padding:8px;font-weight:bold;color:#fff;">{temp}  C</td>
                </tr>
                <tr style="background:rgba(255,255,255,0.03);">
                  <td style="padding:8px;color:#aaa;">  Gas Level (MQ2)</td>
                  <td style="padding:8px;font-weight:bold;color:#fff;">{gas:.1%}</td>
                </tr>
              </table>
            </div>

            <!-- Snapshot placeholder/note -->
            {"<div style='background:#1a2a1a;border:1px solid #333;border-radius:8px;padding:16px;margin-bottom:16px;text-align:center;color:#aaa;'>  Camera snapshot attached above</div>" if snapshot_b64 else ""}

            <!-- Actions -->
            <div style="background:#2a2a2a;border:1px solid #555;border-radius:8px;padding:20px;margin-bottom:16px;">
              <h3 style="margin:0 0 12px;color:#ffaa00;">   Immediate Actions</h3>
              <ul style="margin:0;padding-left:20px;line-height:2;">
                <li>Check the fire detection dashboard immediately</li>
                <li>Evacuate the area if smoke or flames are visible</li>
                <li>Call emergency services (191) if necessary</li>
                <li>Activate sprinkler system if available</li>
              </ul>
            </div>

            <!-- Footer -->
            <div style="text-align:center;color:#555;font-size:12px;padding:12px;">
                Fire Detection System   Raspberry Pi Zero 2W<br>
              This is an automated alert. Do not reply to this email.
            </div>
          </div>
        </body>
        </html>
        """

        if not target_email:
            raise ValueError("No recipient email address provided.")

        msg = MIMEMultipart("related")
        subject_text = f"[FIRE ALERT] {alert_level} - Confidence: {fused_prob:.1%} - {now}"
        msg["Subject"] = Header(subject_text, "utf-8")
        msg["From"] = self.config.smtp_user
        msg["To"] = target_email

        msg.attach(MIMEText(html, "html"))

        # Attach snapshot if available
        if snapshot_b64 and self.config.include_snapshot:
            try:
                # snapshot_b64 may have data:image/jpeg;base64, prefix
                raw = snapshot_b64.split(",", 1)[-1]
                img_bytes = base64.b64decode(raw)
                img_part = MIMEImage(img_bytes, name="fire_snapshot.jpg")
                img_part.add_header("Content-ID", "<snapshot>")
                img_part.add_header("Content-Disposition", "attachment", filename="fire_snapshot.jpg")
                msg.attach(img_part)
            except Exception as e:
                logger.warning(f"Could not attach snapshot: {e}")

        # Send via Gmail SMTP with TLS
        with smtplib.SMTP(self.config.smtp_host, self.config.smtp_port, timeout=15) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(self.config.smtp_user, self.config.smtp_password)
            server.sendmail(self.config.smtp_user, target_email, msg.as_string())

    # ------------------------------------------------------------------ #
    #  SMS                                                                 #
    # ------------------------------------------------------------------ #

    def _send_sms(self, alert_level, fused_prob, sensor_data):
        """Send SMS via Twilio or email-to-SMS gateway"""
        now = datetime.now().strftime("%H:%M:%S")
        temp = sensor_data.get("temperature_c", "--")
        gas = sensor_data.get("gas_sensor_intensity", 0)

        message = (
            f"  FIRE ALERT [{alert_level}]\n"
            f"Confidence: {fused_prob:.1%}\n"
            f"Temp: {temp} C | Gas: {gas:.1%}\n"
            f"Time: {now}\n"
            f"Check dashboard immediately!"
        )

        if self.config.sms_provider == "twilio":
            self._send_sms_twilio(message)
        elif self.config.sms_provider == "email_gateway":
            self._send_sms_email_gateway(message)
        else:
            raise ValueError(f"Unknown SMS provider: {self.config.sms_provider}")

    def _send_sms_twilio(self, message: str):
        """Send SMS via Twilio API"""
        try:
            from twilio.rest import Client
        except ImportError:
            raise ImportError(
                "twilio package not installed. Run: pip install twilio"
            )

        if not self.config.twilio_sid or not self.config.twilio_token:
            raise ValueError("Twilio credentials not configured")

        client = Client(self.config.twilio_sid, self.config.twilio_token)
        client.messages.create(
            body=message,
            from_=self.config.twilio_from,
            to=self.config.to_phone,
        )

    def _send_sms_email_gateway(self, message: str):
        """
        Send SMS via carrier email-to-SMS gateway (free, no account needed).
        Common Thai carrier gateways:
          TrueMove H : <number>@sms.true.th
          AIS        : <number>@mms.ais.th  (limited)
          DTAC       : <number>@sms.dtac.co.th (limited)
        """
        if not self.config.carrier_gateway:
            # Auto-build from phone if gateway not set
            raise ValueError(
                "carrier_gateway not set. Example: '0812345678@sms.true.th'"
            )

        gateway_email = self.config.carrier_gateway

        msg = MIMEMultipart()
        msg["Subject"] = "FIRE ALERT"
        msg["From"] = self.config.smtp_user
        msg["To"] = gateway_email
        msg.attach(MIMEText(message, "plain"))

        with smtplib.SMTP(self.config.smtp_host, self.config.smtp_port, timeout=15) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(self.config.smtp_user, self.config.smtp_password)
            server.sendmail(self.config.smtp_user, gateway_email, msg.as_string())


# ------------------------------------------------------------------ #
#  Factory: build from environment variables                          #
# ------------------------------------------------------------------ #

def notifier_from_env() -> FireNotifier:
    """Create a FireNotifier (email only) using .env / environment variables"""
    config = NotificationConfig(
        email_enabled=os.environ.get("NOTIFY_EMAIL_ENABLED", "False").lower() == "true",
        smtp_host=os.environ.get("NOTIFY_SMTP_HOST", "smtp.gmail.com"),
        smtp_port=int(os.environ.get("NOTIFY_SMTP_PORT", "587")),
        smtp_user=os.environ.get("NOTIFY_SMTP_USER", ""),
        smtp_password=os.environ.get("NOTIFY_SMTP_PASSWORD", ""),
        sms_enabled=False,
        cooldown_minutes=float(os.environ.get("NOTIFY_COOLDOWN_MINUTES", "5")),
        alert_on_levels=os.environ.get("NOTIFY_ON_ALERT_LEVEL", "CRITICAL").split(","),
        include_snapshot=os.environ.get("NOTIFY_INCLUDE_SNAPSHOT", "True").lower() == "true",
    )
    return FireNotifier(config)
