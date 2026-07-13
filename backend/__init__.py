"""
Fire Detection System - Backend Package
Multimodal early-stage combustion detection with Gated Fusion
"""

from . import fusion
from . import sensors
from . import models

__version__ = '1.0.0'
__author__ = 'Fire Detection Team'
__all__ = ['fusion', 'sensors', 'models']
