"""
Hand Sensor Module
==================
Handles all hand detection using CVZone and MediaPipe.
Provides hand landmarks, finger states, and bounding box data.
"""

from cvzone.HandTrackingModule import HandDetector
import config


class HandSensor:
    """Wrapper class for hand detection functionality."""
    
    def __init__(self):
        """Initialize the hand detector with config settings."""
        self.detector = HandDetector(
            detectionCon=config.DETECTION_CONFIDENCE,
            maxHands=config.MAX_HANDS
        )
        self.hand_data = None
    
    def scan(self, frame):
        """
        Scan a frame for hands and extract relevant data.
        
        Args:
            frame: BGR image from webcam
            
        Returns:
            dict or None: Hand data containing landmarks, fingers, bbox, etc.
        """
        hands, img = self.detector.findHands(frame, draw=True)
        
        if hands:
            hand = hands[0]  # Get the first (and only) detected hand
            
            # Extract landmark positions
            landmarks = hand["lmList"]  # List of 21 landmarks with [x, y, z]
            
            # Get finger states (1 = up, 0 = down)
            fingers = self.detector.fingersUp(hand)
            
            # Get bounding box
            bbox = hand["bbox"]  # [x, y, w, h]
            
            # Get specific key landmarks
            wrist = landmarks[0]  # Wrist landmark (index 0)
            middle_finger_tip = landmarks[12]  # Middle finger tip (index 12)
            
            self.hand_data = {
                "landmarks": landmarks,
                "fingers": fingers,
                "bbox": bbox,
                "wrist": wrist,
                "middle_tip": middle_finger_tip,
                "center": hand["center"]
            }
            
            return self.hand_data
        
        self.hand_data = None
        return None
    
    def get_fingers_up(self):
        """
        Get the number of fingers currently extended.
        
        Returns:
            int: Count of extended fingers (0-5), or -1 if no hand detected
        """
        if self.hand_data:
            return sum(self.hand_data["fingers"])
        return -1
    
    def is_fist(self):
        """
        Check if the detected hand is making a fist.
        
        Returns:
            bool: True if fist (all fingers down), False otherwise
        """
        if self.hand_data:
            fingers_up = sum(self.hand_data["fingers"])
            return fingers_up <= config.FIST_THRESHOLD
        return False
    
    def get_wrist_position(self):
        """Get wrist landmark coordinates."""
        if self.hand_data:
            return self.hand_data["wrist"]
        return None
    
    def get_middle_tip_position(self):
        """Get middle finger tip landmark coordinates."""
        if self.hand_data:
            return self.hand_data["middle_tip"]
        return None
