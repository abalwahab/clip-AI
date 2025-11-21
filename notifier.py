# notifier.py — macOS uses UserNotifications (PyObjC); others keep stdlib fallbacks
import os
import platform
import shutil
import subprocess

def notify(title: str, message: str) -> None:
    os_name = platform.system()

    if os_name == "Darwin":
        # Try native UserNotifications first (shows up as “Python” in System Settings → Notifications)
        try:
            from UserNotifications import (
                UNUserNotificationCenter,
                UNMutableNotificationContent,
                UNNotificationRequest,
                UNTimeIntervalNotificationTrigger,
                UNNotificationSound,
            )

            center = UNUserNotificationCenter.currentNotificationCenter()

            # Request permission (non-blocking). macOS will show a one-time prompt.
            # 1<<0 = Alert, 1<<2 = Sound
            center.requestAuthorizationWithOptions_completionHandler_( (1 << 0) | (1 << 2), None)

            content = UNMutableNotificationContent.new()
            content.setTitle_(title)
            content.setBody_(message)
            content.setSound_(UNNotificationSound.defaultSound())

            trigger = UNTimeIntervalNotificationTrigger.triggerWithTimeInterval_repeats_(0.1, False)
            req = UNNotificationRequest.requestWithIdentifier_content_trigger_("clip_ready", content, trigger)
            center.addNotificationRequest_withCompletionHandler_(req, None)
            return
        except Exception:
            # Fallback to AppleScript banner if PyObjC isn't available
            t = title.replace('"', '\\"')
            m = message.replace('"', '\\"')
            subprocess.run(
                ["osascript", "-e", f'display notification "{m}" with title "{t}"'],
                check=False
            )
            return

    if os_name == "Windows":
        # Top-most info box (no extra deps)
        try:
            import ctypes
            MB_OK = 0x0
            MB_ICONINFORMATION = 0x40
            MB_TOPMOST = 0x00040000
            MB_SETFOREGROUND = 0x00010000
            flags = MB_OK | MB_ICONINFORMATION | MB_TOPMOST | MB_SETFOREGROUND
            ctypes.windll.user32.MessageBoxW(0, message, title, flags)
        except Exception:
            pass
        return

    # Linux/*nix: use notify-send if available
    if shutil.which("notify-send"):
        subprocess.run(["notify-send", title, message], check=False)
