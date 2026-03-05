"""
OS Actions Module
=================
Handles system-level operations triggered by authenticated gestures.
Includes: Shutdown, Screen Lock
"""

import sys
import os
import subprocess
import config


class OSActions:
    """Handles OS-level actions like shutdown."""
    
    def __init__(self):
        """Initialize OS actions handler."""
        self.platform = sys.platform
        print(f"[OS] Initialized for platform: {self.platform}")
    
    def shutdown(self):
        """
        Trigger a system shutdown.
        On Windows, initiates shutdown with 30-second delay for safety.
        """
        print("\n" + "=" * 50)
        print("  SHUTDOWN INITIATED BY BIO-LOCK")
        print("=" * 50)
        
        if config.DEBUG_MODE:
            print("[OS] DEBUG MODE - Shutdown simulated (not executed)")
            return True
        
        if self.platform == "win32":
            # Windows: shutdown with 5-second delay
            # User can cancel with: shutdown /a
            print("[OS] Windows shutdown in 5 seconds...")
            print("[OS] To cancel, press Ctrl+K in the app")
            subprocess.run(["shutdown", "/s", "/t", "5"], shell=True)
        elif self.platform == "darwin":
            # macOS
            print("[OS] macOS shutdown...")
            subprocess.run(["sudo", "shutdown", "-h", "+1"])
        else:
            # Linux
            print("[OS] Linux shutdown...")
            subprocess.run(["shutdown", "-h", "+1"])
        
        return True
    
    def abort_shutdown(self):
        """
        Abort/cancel a pending system shutdown.
        """
        print("\n" + "=" * 50)
        print("  SHUTDOWN ABORTED BY USER")
        print("=" * 50)
        
        if self.platform == "win32":
            subprocess.run(["shutdown", "/a"], shell=True)
            print("[OS] Shutdown cancelled!")
        elif self.platform == "darwin":
            subprocess.run(["sudo", "killall", "shutdown"])
            print("[OS] Shutdown cancelled!")
        else:
            subprocess.run(["shutdown", "-c"])
            print("[OS] Shutdown cancelled!")
        
        return True


class SystemHub:
    """Central hub for system-level operations."""
    
    def __init__(self):
        """Initialize system hub."""
        self.platform = sys.platform
        print(f"[SYSTEM] SystemHub initialized for {self.platform}")
    
    def lock_screen(self):
        """
        Lock the workstation screen.
        
        Returns:
            bool: True if lock was triggered, False otherwise
        """
        print("\n" + "=" * 50)
        print("  SCREEN LOCK INITIATED BY BIO-LOCK")
        print("=" * 50)
        
        if config.DEBUG_MODE:
            print("[SYSTEM] DEBUG MODE - Lock simulated (not executed)")
            return True
        
        if self.platform == "win32":
            # Windows: Lock workstation
            try:
                subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"], check=True)
                print("[SYSTEM] Screen locked!")
                return True
            except Exception as e:
                print(f"[SYSTEM] Lock failed: {e}")
                return False
        elif self.platform == "darwin":
            # macOS
            try:
                subprocess.run([
                    "osascript", "-e",
                    'tell application "System Events" to keystroke "q" using {control down, command down}'
                ])
                return True
            except Exception as e:
                print(f"[SYSTEM] Lock failed: {e}")
                return False
        else:
            # Linux (assumes GNOME/systemd)
            try:
                subprocess.run(["loginctl", "lock-session"])
                return True
            except Exception as e:
                print(f"[SYSTEM] Lock failed: {e}")
                return False
