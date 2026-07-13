"""
Notification module for Fire Detection System
Handles Email and SMS alerts when fire is detected
"""

from .notifier import FireNotifier, NotificationConfig

__all__ = ["FireNotifier", "NotificationConfig"]
