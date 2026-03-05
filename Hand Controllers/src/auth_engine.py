"""
Authentication Engine Module
============================
Handles biometric authentication based on hand geometry RATIOS.
Uses scale-invariant ratios that work at ANY distance from camera.
Supports multiple calibration profiles for different features.
"""

import json
import os
import math
import config


class AuthEngine:
    """Handles hand geometry authentication using scale-invariant ratios."""
    
    # Landmark indices for reference
    WRIST = 0
    THUMB_TIP = 4
    INDEX_TIP = 8
    MIDDLE_TIP = 12
    RING_TIP = 16
    PINKY_TIP = 20
    INDEX_MCP = 5  # Index finger knuckle
    PINKY_MCP = 17  # Pinky knuckle
    
    def __init__(self, profile="shutdown"):
        """
        Initialize the authentication engine.
        
        Args:
            profile: Which calibration profile to use ("shutdown", "screenshot", "volume", "lock")
        """
        self.profile = profile
        self.calibration_file = config.CALIBRATION_FILES.get(profile, f"calibration_{profile}.json")
        self.calibrated_ratios = None
        self.is_calibrated = False
        self.calibration_samples = []
        self._load_calibration()
    
    def _load_calibration(self):
        """Load existing calibration data from file if it exists."""
        if os.path.exists(self.calibration_file):
            try:
                with open(self.calibration_file, 'r') as f:
                    data = json.load(f)
                    self.calibrated_ratios = data.get("hand_ratios")
                    self.is_calibrated = self.calibrated_ratios is not None
                    if self.is_calibrated:
                        print(f"[AUTH-{self.profile.upper()}] Loaded calibration")
            except (json.JSONDecodeError, IOError) as e:
                print(f"[AUTH-{self.profile.upper()}] Failed to load calibration: {e}")
                self.is_calibrated = False
    
    def _save_calibration(self):
        """Save calibration data to file."""
        try:
            with open(self.calibration_file, 'w') as f:
                json.dump({
                    "hand_ratios": self.calibrated_ratios,
                    "profile": self.profile
                }, f, indent=2)
            print(f"[AUTH-{self.profile.upper()}] Calibration saved")
        except IOError as e:
            print(f"[AUTH-{self.profile.upper()}] Failed to save calibration: {e}")
    
    @staticmethod
    def _distance(point1, point2):
        """Calculate Euclidean distance between two points."""
        x1, y1 = point1[0], point1[1]
        x2, y2 = point2[0], point2[1]
        return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
    
    def _calculate_ratios(self, landmarks):
        """Calculate scale-invariant ratios from hand landmarks."""
        palm_width = self._distance(landmarks[self.INDEX_MCP], landmarks[self.PINKY_MCP])
        
        if palm_width < 1:
            return None
        
        wrist_to_middle = self._distance(landmarks[self.WRIST], landmarks[self.MIDDLE_TIP])
        wrist_to_index = self._distance(landmarks[self.WRIST], landmarks[self.INDEX_TIP])
        wrist_to_ring = self._distance(landmarks[self.WRIST], landmarks[self.RING_TIP])
        wrist_to_pinky = self._distance(landmarks[self.WRIST], landmarks[self.PINKY_TIP])
        wrist_to_thumb = self._distance(landmarks[self.WRIST], landmarks[self.THUMB_TIP])
        index_to_pinky = self._distance(landmarks[self.INDEX_TIP], landmarks[self.PINKY_TIP])
        thumb_to_pinky = self._distance(landmarks[self.THUMB_TIP], landmarks[self.PINKY_TIP])
        
        ratios = {
            "middle_to_palm": wrist_to_middle / palm_width,
            "index_to_palm": wrist_to_index / palm_width,
            "ring_to_palm": wrist_to_ring / palm_width,
            "pinky_to_palm": wrist_to_pinky / palm_width,
            "thumb_to_palm": wrist_to_thumb / palm_width,
            "index_pinky_span": index_to_pinky / palm_width,
            "thumb_pinky_span": thumb_to_pinky / palm_width,
            "index_to_middle": wrist_to_index / wrist_to_middle if wrist_to_middle > 0 else 0,
            "ring_to_middle": wrist_to_ring / wrist_to_middle if wrist_to_middle > 0 else 0,
            "pinky_to_middle": wrist_to_pinky / wrist_to_middle if wrist_to_middle > 0 else 0,
        }
        
        return ratios
    
    def add_calibration_sample(self, landmarks):
        """Add a calibration sample."""
        ratios = self._calculate_ratios(landmarks)
        if ratios:
            self.calibration_samples.append(ratios)
        return len(self.calibration_samples)
    
    def finalize_calibration(self):
        """Average all calibration samples and save."""
        if len(self.calibration_samples) < 1:
            print(f"[AUTH-{self.profile.upper()}] No calibration samples collected!")
            return False
        
        averaged_ratios = {}
        ratio_keys = self.calibration_samples[0].keys()
        
        for key in ratio_keys:
            values = [sample[key] for sample in self.calibration_samples]
            averaged_ratios[key] = sum(values) / len(values)
        
        self.calibrated_ratios = averaged_ratios
        self.is_calibrated = True
        self.calibration_samples = []
        self._save_calibration()
        
        return True
    
    def authenticate(self, landmarks):
        """Check if the current hand matches the calibrated hand geometry."""
        if not self.is_calibrated:
            return (False, 0, {})
        
        current_ratios = self._calculate_ratios(landmarks)
        if current_ratios is None:
            return (False, 0, {})
        
        total_deviation = 0
        
        for key in self.calibrated_ratios:
            calibrated = self.calibrated_ratios[key]
            current = current_ratios[key]
            
            if calibrated > 0:
                deviation = abs(current - calibrated) / calibrated
            else:
                deviation = 0
            
            total_deviation += deviation
        
        avg_deviation = total_deviation / len(self.calibrated_ratios)
        match_score = max(0, (1 - avg_deviation)) * 100
        is_authorized = avg_deviation <= config.TOLERANCE
        
        return (is_authorized, match_score, {"avg_deviation": avg_deviation})
    
    def clear_calibration(self):
        """Clear calibration data."""
        self.calibrated_ratios = None
        self.is_calibrated = False
        self.calibration_samples = []
        if os.path.exists(self.calibration_file):
            os.remove(self.calibration_file)
            print(f"[AUTH-{self.profile.upper()}] Calibration cleared")


class MultiAuthEngine:
    """Manages multiple authentication profiles for different features."""
    
    def __init__(self):
        """Initialize all authentication profiles."""
        self.profiles = {}
        self.current_calibrating = None
        
        # Create auth engine for each feature
        for profile_name in config.CALIBRATION_FILES.keys():
            self.profiles[profile_name] = AuthEngine(profile_name)
        
        print("[MULTI-AUTH] All authentication profiles initialized")
        self._print_status()
    
    def _print_status(self):
        """Print calibration status for all profiles."""
        print("\n" + "=" * 50)
        print("  CALIBRATION STATUS")
        print("=" * 50)
        for name, profile in self.profiles.items():
            auth_req = "Required" if config.AUTH_REQUIRED.get(name, True) else "Not Required"
            status = "✓ Calibrated" if profile.is_calibrated else "✗ Not Calibrated"
            print(f"  {name.upper():12} | {status:16} | Auth: {auth_req}")
        print("=" * 50 + "\n")
    
    def get_profile(self, name):
        """Get a specific auth profile."""
        return self.profiles.get(name)
    
    def is_calibrated(self, profile_name):
        """Check if a specific profile is calibrated."""
        profile = self.profiles.get(profile_name)
        return profile.is_calibrated if profile else False
    
    def authenticate(self, profile_name, landmarks):
        """Authenticate against a specific profile."""
        profile = self.profiles.get(profile_name)
        if not profile:
            return (False, 0, {})
        
        # Check if auth is required for this feature
        if not config.AUTH_REQUIRED.get(profile_name, True):
            return (True, 100, {"auth_disabled": True})
        
        if not profile.is_calibrated:
            return (False, 0, {"not_calibrated": True})
        
        return profile.authenticate(landmarks)
    
    def start_calibration(self, profile_name):
        """Start calibration for a specific profile."""
        profile = self.profiles.get(profile_name)
        if profile:
            profile.calibration_samples = []
            self.current_calibrating = profile_name
            print(f"\n[CALIBRATION] Starting calibration for: {profile_name.upper()}")
            return True
        return False
    
    def add_calibration_sample(self, landmarks):
        """Add sample to current calibrating profile."""
        if not self.current_calibrating:
            return 0
        profile = self.profiles.get(self.current_calibrating)
        if profile:
            return profile.add_calibration_sample(landmarks)
        return 0
    
    def finalize_calibration(self):
        """Finalize current calibration."""
        if not self.current_calibrating:
            return False
        profile = self.profiles.get(self.current_calibrating)
        if profile:
            result = profile.finalize_calibration()
            self.current_calibrating = None
            return result
        return False
    
    def clear_calibration(self, profile_name):
        """Clear calibration for a specific profile."""
        profile = self.profiles.get(profile_name)
        if profile:
            profile.clear_calibration()
    
    def clear_all_calibrations(self):
        """Clear all calibration profiles."""
        for profile in self.profiles.values():
            profile.clear_calibration()
        print("[MULTI-AUTH] All calibrations cleared")
    
    def get_calibration_samples_count(self):
        """Get current calibration sample count."""
        if not self.current_calibrating:
            return 0
        profile = self.profiles.get(self.current_calibrating)
        return len(profile.calibration_samples) if profile else 0
