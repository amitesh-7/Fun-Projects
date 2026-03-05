"""
Bio-Lock Configuration File
============================
Contains all constants and configurable parameters for the Bio-Lock system.
"""

# ====================
# DISPLAY SETTINGS
# ====================
HEADLESS_MODE = True  # Set to True to run without showing the camera window (background mode)

# ====================
# CAMERA SETTINGS
# ====================
CAMERA_INDEX = 0  # Default webcam
CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720

# ====================
# HAND DETECTION SETTINGS
# ====================
DETECTION_CONFIDENCE = 0.8  # Minimum confidence for hand detection
MAX_HANDS = 1  # Only detect one hand at a time

# ====================
# AUTHENTICATION SETTINGS
# ====================
# Each feature has its own calibration - different users can be authorized for different actions!
TOLERANCE = 0.15  # Ratio tolerance (15% deviation allowed - scale invariant)
NUM_CALIBRATION_SAMPLES = 10  # Number of samples to average during calibration

# Separate calibration files for each feature
CALIBRATION_FILES = {
    "shutdown": "calibration_shutdown.json",
    "lock": "calibration_lock.json",
}

# Enable/disable authentication requirement for each feature
AUTH_REQUIRED = {
    "shutdown": True,      # Shutdown requires auth (dangerous action)
    "lock": True,          # Lock screen requires auth
}

# ====================
# GESTURE CONTROL SETTINGS
# ====================
# All gesture patterns: [Thumb, Index, Middle, Ring, Pinky]
# 0 = finger DOWN, 1 = finger UP
# Customize these to your preferred hand gestures!

# SHUTDOWN: Fist gesture (instant trigger)
SHUTDOWN_DELAY = 0  # Seconds to hold fist before shutdown triggers (0 = instant)
FIST_THRESHOLD = 2  # Max fingers allowed to still count as "fist" (thumb often misdetects)

# LOCK SCREEN: Customize your lock gesture
# Default: Open hand (all fingers up)
LOCK_GESTURE_PATTERN = [1, 1, 1, 1, 1]
LOCK_COOLDOWN = 3.0  # Seconds cooldown to prevent accidental locks

# ====================
# GESTURE EXAMPLES (copy any of these):
# ====================
# [0, 0, 0, 0, 0] = Fist (all down)
# [1, 1, 1, 1, 1] = Open hand (all up)
# [0, 1, 0, 0, 0] = Index finger only (pointing)
# [0, 1, 1, 0, 0] = Peace sign ✌️
# [0, 1, 1, 1, 0] = Three fingers (scout salute)
# [1, 0, 0, 0, 1] = Shaka 🤙 (thumb + pinky)
# [0, 1, 0, 0, 1] = Rock 🤘 (index + pinky)
# [1, 1, 0, 0, 1] = I Love You 🤟 (thumb + index + pinky)
# [0, 0, 1, 0, 0] = Middle finger only
# [1, 0, 0, 0, 0] = Thumbs up 👍
# [0, 0, 0, 0, 1] = Pinky only

# ====================
# UI SETTINGS
# ====================
# Colors in BGR format (OpenCV standard)
COLOR_AUTHORIZED = (0, 255, 0)  # Green
COLOR_DENIED = (0, 0, 255)  # Red
COLOR_NEUTRAL = (255, 255, 0)  # Cyan (no calibration yet)

FONT = 2  # cv2.FONT_HERSHEY_SIMPLEX
FONT_SCALE = 1
FONT_THICKNESS = 2

# ====================
# SYSTEM SETTINGS
# ====================
DEBUG_MODE = False  # Set to True to disable real shutdown (safe mode)
FPS_TARGET = 30  # Target frames per second
