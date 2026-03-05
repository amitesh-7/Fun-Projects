"""
Bio-Lock: Biometric Hand Gesture System Controller
===================================================
Main entry point for the Bio-Lock utility application.

Calibration Controls:
    1 - Select SHUTDOWN calibration
    2 - Select LOCK calibration
    C - Add calibration sample (press 10 times)
    R - Reset selected calibration
    
Gestures (when authorized for that feature):
    FIST (3 seconds) - Trigger shutdown
    Peace Sign ✌️ - Lock screen
    
Q - Quit application
"""

import warnings
import os
# Suppress protobuf deprecation warnings
warnings.filterwarnings("ignore", category=UserWarning, module="google.protobuf")
# Suppress MediaPipe/absl warnings
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
os.environ['GLOG_minloglevel'] = '3'

import cv2
import time
import keyboard
import ctypes
import threading
import config
from src.hand_sensor import HandSensor
from src.auth_engine import MultiAuthEngine
from src.os_actions import OSActions, SystemHub


class BioLock:
    """Main application class for Bio-Lock system."""
    
    def __init__(self):
        """Initialize all components."""
        print("[BIO-LOCK] Initializing...")
        
        # Initialize components
        self.hand_sensor = HandSensor()
        self.multi_auth = MultiAuthEngine()  # Multi-profile auth system
        self.os_actions = OSActions()
        self.system_hub = SystemHub()
        
        # Initialize camera
        self.cap = cv2.VideoCapture(config.CAMERA_INDEX)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
        
        # State variables
        self.fist_start_time = None
        self.shutdown_triggered = False
        self.enabled = True  # Toggle state for Ctrl+5
        
        # Calibration state
        self.selected_profile = None  # Which profile is selected for calibration
        self.calibrating = False
        
        # Lock screen variables
        self.last_lock_time = 0
        self.lock_feedback_time = None
        
        # Auth status for each feature
        self.auth_status = {
            "shutdown": "NEUTRAL",
            "lock": "NEUTRAL"
        }
        
        # Register global hotkeys
        keyboard.add_hotkey('ctrl+5', self._toggle_enabled)
        keyboard.add_hotkey('ctrl+k', self._abort_shutdown)
        
        print("[BIO-LOCK] System ready!")
        print("\nControls:")
        print("  1 - Select SHUTDOWN profile")
        print("  2 - Select LOCK profile")
        print("  C - Add calibration sample")
        print("  R - Reset selected calibration")
        print("  Ctrl+5 - Toggle Bio-Lock ON/OFF")
        print("  Ctrl+K - Abort shutdown")
        print("  Q - Quit\n")
    
    def _get_profile_color(self, profile_name):
        """Get color based on auth status for a profile."""
        status = self.auth_status.get(profile_name, "NEUTRAL")
        if status == "AUTHORIZED":
            return config.COLOR_AUTHORIZED
        elif status == "DENIED":
            return config.COLOR_DENIED
        return config.COLOR_NEUTRAL
    
    def _draw_ui(self, frame, hand_data):
        """Draw the UI overlay on the frame."""
        h, w = frame.shape[:2]
        
        # Draw top status bar
        cv2.rectangle(frame, (0, 0), (w, 60), (40, 40, 40), -1)
        cv2.putText(frame, "BIO-LOCK: Hand Biometric Authentication", (20, 40),
                    config.FONT, 0.8, (255, 255, 255), 2)
        
        # Draw profile status boxes (right side)
        box_width = 180
        box_height = 40
        start_x = w - box_width - 20
        start_y = 80
        
        profiles = ["shutdown", "lock"]
        keys = ["1", "2"]
        
        for i, (profile, key) in enumerate(zip(profiles, keys)):
            y = start_y + i * (box_height + 15)
            
            # Check calibration and auth status
            is_calibrated = self.multi_auth.is_calibrated(profile)
            status = self.auth_status.get(profile, "NEUTRAL")
            
            # Determine color
            if self.selected_profile == profile:
                box_color = (255, 165, 0)  # Orange when selected
            elif status == "AUTHORIZED":
                box_color = config.COLOR_AUTHORIZED
            elif status == "DENIED":
                box_color = config.COLOR_DENIED
            else:
                box_color = (80, 80, 80)  # Gray
            
            # Draw box
            cv2.rectangle(frame, (start_x, y), (start_x + box_width, y + box_height), box_color, -1)
            cv2.rectangle(frame, (start_x, y), (start_x + box_width, y + box_height), (200, 200, 200), 2)
            
            # Text
            text = f"[{key}] {profile.upper()}"
            cv2.putText(frame, text, (start_x + 10, y + 28),
                        config.FONT, 0.6, (0, 0, 0), 2)
            
            # Calibration indicator
            cal_color = (0, 200, 0) if is_calibrated else (0, 0, 200)
            cv2.circle(frame, (start_x + box_width - 20, y + 20), 10, cal_color, -1)
        
        # Draw calibration status (if calibrating)
        if self.calibrating and self.selected_profile:
            samples = self.multi_auth.get_calibration_samples_count()
            cv2.rectangle(frame, (20, 80), (400, 150), (255, 165, 0), -1)
            cv2.putText(frame, f"CALIBRATING: {self.selected_profile.upper()}", (30, 110),
                        config.FONT, 0.7, (0, 0, 0), 2)
            cv2.putText(frame, f"Samples: {samples}/{config.NUM_CALIBRATION_SAMPLES} - Press C", (30, 140),
                        config.FONT, 0.6, (0, 0, 0), 1)
        elif self.selected_profile:
            cv2.rectangle(frame, (20, 80), (350, 120), (100, 100, 100), -1)
            cv2.putText(frame, f"Selected: {self.selected_profile.upper()} - Press C to start", (30, 105),
                        config.FONT, 0.5, (255, 255, 255), 1)
        
        # Draw lock feedback
        if self.lock_feedback_time:
            elapsed = time.time() - self.lock_feedback_time
            if elapsed < 1.5:
                cv2.rectangle(frame, (w//2 - 200, h//2 - 50), (w//2 + 200, h//2 + 50), 
                              (0, 165, 255), -1)
                cv2.putText(frame, "LOCKING SCREEN...", (w//2 - 150, h//2 + 15),
                            config.FONT, 1.2, (255, 255, 255), 3)
            else:
                self.lock_feedback_time = None
        
        # Draw fist countdown
        if self.fist_start_time is not None:
            elapsed = time.time() - self.fist_start_time
            remaining = config.SHUTDOWN_DELAY - elapsed
            if remaining > 0:
                center = (w // 2, h // 2)
                cv2.circle(frame, center, 100, (0, 0, 255), 5)
                cv2.putText(frame, f"{remaining:.1f}s", (center[0] - 40, center[1] + 20),
                            config.FONT, 2, (0, 0, 255), 4)
                cv2.putText(frame, "SHUTDOWN IN", (center[0] - 100, center[1] - 120),
                            config.FONT, 1, (0, 0, 255), 2)
        
        # Draw hand landmarks
        if hand_data:
            landmarks = hand_data["landmarks"]
            wrist = landmarks[0]
            middle_tip = landmarks[12]
            cv2.line(frame, (wrist[0], wrist[1]), (middle_tip[0], middle_tip[1]), (0, 255, 0), 2)
        
        # Draw controls hint
        if hand_data:
            fingers_up = sum(hand_data["fingers"])
            cv2.putText(frame, f"Fingers: {fingers_up}", (20, h - 30),
                        config.FONT, 0.7, (255, 255, 255), 2)
        
        # Draw enabled/disabled status
        status_text = "BIO-LOCK: ENABLED" if self.enabled else "BIO-LOCK: DISABLED"
        status_color = (0, 255, 0) if self.enabled else (0, 0, 255)
        cv2.putText(frame, status_text, (20, h - 60), config.FONT, 0.7, status_color, 2)
        
        cv2.putText(frame, "1/2: Select | C: Calibrate | R: Reset | Ctrl+K: Abort | Q: Quit", (w - 520, h - 15),
                    config.FONT, 0.5, (180, 180, 180), 1)
        
        return frame
    
    def _toggle_enabled(self):
        """Toggle Bio-Lock enabled/disabled state (Ctrl+5 hotkey)."""
        self.enabled = not self.enabled
        if self.enabled:
            # Re-open camera when enabled
            self.cap = cv2.VideoCapture(config.CAMERA_INDEX)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
            print("[BIO-LOCK] ENABLED - Camera ON")
        else:
            # Release camera when disabled (turns off LED/flashlight)
            if self.cap is not None:
                self.cap.release()
            print("[BIO-LOCK] DISABLED - Camera OFF")
    
    def _abort_shutdown(self):
        """Abort shutdown (Ctrl+K hotkey)."""
        self.os_actions.abort_shutdown()
        self.shutdown_triggered = False
        self.fist_start_time = None
        print("[BIO-LOCK] Shutdown ABORTED!")
    
    def _wait_for_unlock(self):
        """Wait for the workstation to be unlocked, then re-enable camera."""
        user32 = ctypes.windll.user32
        
        # Wait a moment for the lock screen to fully engage
        time.sleep(2)
        
        print("[BIO-LOCK] Waiting for screen unlock...")
        
        # Poll for desktop to become available (indicates unlock)
        while True:
            # Check if the desktop is available (not locked)
            # GetForegroundWindow returns 0 when locked
            hwnd = user32.GetForegroundWindow()
            
            # Also check if we can open the input desktop
            desktop = user32.OpenInputDesktop(0, False, 0x0001)  # DESKTOP_READOBJECTS
            if desktop:
                user32.CloseDesktop(desktop)
                # Desktop is available - user has unlocked
                break
            
            time.sleep(1)
        
        # Small delay to ensure system is fully ready
        time.sleep(1)
        
        # Re-enable camera
        print("[BIO-LOCK] Screen unlocked - Re-enabling camera...")
        self.cap = cv2.VideoCapture(config.CAMERA_INDEX)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
        self.enabled = True
        print("[BIO-LOCK] ENABLED - Camera ON")
    
    def _handle_calibration(self, hand_data):
        """Handle the calibration process."""
        if not self.selected_profile:
            print("[BIO-LOCK] Select a profile first (press 1 or 2)")
            return
        
        if not hand_data:
            print("[BIO-LOCK] No hand detected. Show your hand.")
            return
        
        if not self.calibrating:
            self.calibrating = True
            self.multi_auth.start_calibration(self.selected_profile)
            return
        
        # Add sample
        landmarks = hand_data["landmarks"]
        samples = self.multi_auth.add_calibration_sample(landmarks)
        print(f"[BIO-LOCK] {self.selected_profile.upper()} sample {samples}/{config.NUM_CALIBRATION_SAMPLES}")
        
        # Check if complete
        if samples >= config.NUM_CALIBRATION_SAMPLES:
            if self.multi_auth.finalize_calibration():
                print(f"[BIO-LOCK] {self.selected_profile.upper()} calibration complete!")
            else:
                print(f"[BIO-LOCK] {self.selected_profile.upper()} calibration failed.")
            self.calibrating = False
    
    def _update_auth_status(self, hand_data):
        """Update authentication status for all profiles."""
        if not hand_data:
            for key in self.auth_status:
                self.auth_status[key] = "NEUTRAL"
            return
        
        landmarks = hand_data["landmarks"]
        
        for profile_name in self.auth_status.keys():
            is_auth, score, details = self.multi_auth.authenticate(profile_name, landmarks)
            
            if details.get("auth_disabled"):
                self.auth_status[profile_name] = "AUTHORIZED"
            elif details.get("not_calibrated"):
                self.auth_status[profile_name] = "NEUTRAL"
            else:
                self.auth_status[profile_name] = "AUTHORIZED" if is_auth else "DENIED"
    
    def _check_shutdown_gesture(self, hand_data):
        """Check and handle the shutdown fist gesture."""
        if self.auth_status["shutdown"] != "AUTHORIZED":
            self.fist_start_time = None
            return
        
        is_fist = self.hand_sensor.is_fist()
        
        if is_fist:
            if self.fist_start_time is None:
                self.fist_start_time = time.time()
                print("\n[BIO-LOCK] Fist detected - Hold for shutdown...")
            else:
                elapsed = time.time() - self.fist_start_time
                if elapsed >= config.SHUTDOWN_DELAY and not self.shutdown_triggered:
                    self.shutdown_triggered = True
                    print("\n[BIO-LOCK] Shutdown gesture confirmed!")
                    self.os_actions.shutdown()
        else:
            if self.fist_start_time is not None:
                print("\n[BIO-LOCK] Fist released - Cancelled")
            self.fist_start_time = None
    
    def _check_lock_gesture(self, hand_data):
        """Check and handle the lock screen gesture."""
        if not hand_data:
            return
        
        if self.auth_status["lock"] != "AUTHORIZED":
            return
        
        fingers = hand_data["fingers"]
        current_time = time.time()
        
        if fingers == config.LOCK_GESTURE_PATTERN:
            if (current_time - self.last_lock_time) > config.LOCK_COOLDOWN:
                print(f"\n[BIO-LOCK] Lock gesture detected!")
                self.lock_feedback_time = current_time
                self.last_lock_time = current_time
                
                # Turn off camera before locking
                if self.cap is not None:
                    self.cap.release()
                print("[BIO-LOCK] Camera OFF - Screen locking...")
                self.enabled = False
                
                time.sleep(0.5)
                self.system_hub.lock_screen()
                
                # Start monitoring for unlock in background thread
                threading.Thread(target=self._wait_for_unlock, daemon=True).start()
    
    def run(self):
        """Main application loop."""
        if config.HEADLESS_MODE:
            print("[BIO-LOCK] Starting in HEADLESS mode (background)... No window will be shown.")
            print("[BIO-LOCK] Ctrl+5 to toggle ON/OFF (also turns camera off)")
            print("[BIO-LOCK] To abort shutdown: Press Ctrl+K")
            print("[BIO-LOCK] To exit: Close this terminal or kill the process\n")
        else:
            print("[BIO-LOCK] Starting main loop... Press 'Q' to quit.\n")
        
        while True:
            # If disabled, just sleep and wait for re-enable
            if not self.enabled:
                time.sleep(0.1)
                continue
            
            ret, frame = self.cap.read()
            if not ret:
                # Camera might have been released, wait and retry
                time.sleep(0.1)
                continue
            
            frame = cv2.flip(frame, 1)
            hand_data = self.hand_sensor.scan(frame)
            
            # Update auth status for all profiles
            if not self.calibrating:
                self._update_auth_status(hand_data)
            
            # Check gestures (only when not calibrating)
            if not self.calibrating:
                self._check_shutdown_gesture(hand_data)
                self._check_lock_gesture(hand_data)
            
            # Only show UI if not in headless mode
            if not config.HEADLESS_MODE:
                # Draw UI
                frame = self._draw_ui(frame, hand_data)
                cv2.imshow("Bio-Lock", frame)
                
                key = cv2.waitKey(1) & 0xFF
                
                if key == ord('q') or key == ord('Q'):
                    print("[BIO-LOCK] Quit requested")
                    break
                
                # Profile selection
                elif key == ord('1'):
                    self.selected_profile = "shutdown"
                    self.calibrating = False
                    print(f"[BIO-LOCK] Selected: SHUTDOWN")
                elif key == ord('2'):
                    self.selected_profile = "lock"
                    self.calibrating = False
                    print(f"[BIO-LOCK] Selected: LOCK")
                
                # Calibration
                elif key == ord('c') or key == ord('C'):
                    self._handle_calibration(hand_data)
                
                # Reset
                elif key == ord('r') or key == ord('R'):
                    if self.selected_profile:
                        self.multi_auth.clear_calibration(self.selected_profile)
                        print(f"[BIO-LOCK] Reset: {self.selected_profile.upper()}")
                        self.calibrating = False
                    else:
                        print("[BIO-LOCK] Select a profile first (1 or 2)")
                
                # Ctrl+K to abort shutdown (ASCII 11)
                elif key == 11:
                    self.os_actions.abort_shutdown()
                    self.shutdown_triggered = False
            else:
                # In headless mode, just add a small delay to prevent CPU overuse
                time.sleep(0.01)
        
        self.cap.release()
        if not config.HEADLESS_MODE:
            cv2.destroyAllWindows()
        print("[BIO-LOCK] Shutdown complete.")


def main():
    """Entry point for Bio-Lock application."""
    print("=" * 50)
    print("  BIO-LOCK: Hand Biometric Authentication")
    print("=" * 50)
    
    app = BioLock()
    app.run()


if __name__ == "__main__":
    main()
