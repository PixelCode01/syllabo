import shutil
import subprocess
import platform

class NotificationSystem:
    """Cross-platform desktop notification system"""
    
    def __init__(self):
        self.system = platform.system().lower()
        self.notifications_enabled = self._check_notification_support()
    
    def _check_notification_support(self) -> bool:
        """Check if notifications are supported on this system"""
        try:
            if self.system == "windows":
                import warnings
                with warnings.catch_warnings():
                    warnings.filterwarnings("ignore", category=UserWarning, module="win10toast")
                    import win10toast
                return True
            elif self.system == "darwin":  # macOS
                return shutil.which("osascript") is not None
            elif self.system == "linux":
                return shutil.which("notify-send") is not None
            else:
                return False
        except ImportError:
            return False
    
    def send_notification(self, title: str, message: str, duration: int = 5) -> bool:
        """Send a desktop notification"""
        if not self.notifications_enabled:
            return False
        
        try:
            if self.system == "windows":
                return self._send_windows_notification(title, message, duration)
            elif self.system == "darwin":
                return self._send_macos_notification(title, message)
            elif self.system == "linux":
                return self._send_linux_notification(title, message, duration)
            else:
                return False
        except Exception as e:
            print(f"Failed to send notification: {e}")
            return False
    
    def _send_windows_notification(self, title: str, message: str, duration: int) -> bool:
        """Send notification on Windows"""
        try:
            # Suppress the pkg_resources deprecation warning from win10toast
            import warnings
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", category=UserWarning, module="win10toast")
                from win10toast import ToastNotifier
            toaster = ToastNotifier()
            toaster.show_toast(
                title,
                message,
                duration=duration,
                icon_path=None,
                threaded=True
            )
            return True
        except ImportError:
            subprocess.run(["msg", "*", f"{title}: {message}"], check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception:
            return False
    
    def _send_macos_notification(self, title: str, message: str) -> bool:
        """Send notification on macOS"""
        try:
            safe_msg = message.replace("\\", "\\\\").replace('"', '\\"')
            safe_title = title.replace("\\", "\\\\").replace('"', '\\"')
            script = f'display notification "{safe_msg}" with title "{safe_title}"'
            subprocess.run(["osascript", "-e", script], check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception:
            return False
    
    def _send_linux_notification(self, title: str, message: str, duration: int) -> bool:
        """Send notification on Linux"""
        try:
            duration_ms = str(int(duration) * 1000)
            subprocess.run(["notify-send", title, message, "-t", duration_ms], check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception:
            return False
    
    def notify_due_reviews(self, due_count: int) -> bool:
        """Send notification about due reviews"""
        if due_count == 0:
            return False
        
        title = "Syllabo - Review Time"
        if due_count == 1:
            message = "You have 1 topic ready for review"
        else:
            message = f"You have {due_count} topics ready for review"
        
        return self.send_notification(title, message)
    
    def notify_study_reminder(self, topic_name: str) -> bool:
        """Send notification for a specific topic review"""
        title = "Syllabo - Study Reminder"
        message = f"Time to review: {topic_name}"
        
        return self.send_notification(title, message)
    
    def notify_milestone(self, milestone_type: str, details: str) -> bool:
        """Send notification for study milestones"""
        title = f"Syllabo - {milestone_type}"
        
        return self.send_notification(title, details)
