import os
import subprocess
import ctypes
import time
import tempfile
import threading
import pyautogui
import psutil
from pathlib import Path
from datetime import datetime


class SystemControlConnector:
    def __init__(self):
        # Disable pyautogui fail-safe (moving mouse to corner won't crash)
        pyautogui.FAILSAFE = False

    # ---------------------------------------------------------
    # Open Applications
    # ---------------------------------------------------------

    def open_app(self, app_name: str):
        """Open an application by its common name."""
        # Map of common app names to their Windows commands/paths
        app_map = {
            "notepad": "notepad",
            "calculator": "calc",
            "paint": "mspaint",
            "word": "winword",
            "excel": "excel",
            "powerpoint": "powerpnt",
            "chrome": "chrome",
            "google chrome": "chrome",
            "firefox": "firefox",
            "edge": "msedge",
            "microsoft edge": "msedge",
            "explorer": "explorer",
            "file explorer": "explorer",
            "cmd": "cmd",
            "command prompt": "cmd",
            "powershell": "powershell",
            "terminal": "wt",
            "windows terminal": "wt",
            "task manager": "taskmgr",
            "settings": "ms-settings:",
            "control panel": "control",
            "snipping tool": "snippingtool",
            "spotify": "spotify",
            "vscode": "code",
            "visual studio code": "code",
            "obs": "obs64",
            "vlc": "vlc",
            "telegram": "telegram",
            "discord": "discord",
            "steam": "steam",
        }

        app_lower = app_name.lower().strip()
        command = app_map.get(app_lower, app_name)

        try:
            if command.startswith("ms-settings"):
                os.startfile(command)
            else:
                subprocess.Popen(command, shell=True)
            return {"message": f"Opened '{app_name}' successfully!"}
        except Exception as e:
            return {"error": f"Failed to open '{app_name}': {str(e)}"}

    def close_app(self, app_name: str):
        """Close an application by its process name."""
        process_map = {
            "notepad": "notepad.exe",
            "calculator": "Calculator.exe",
            "paint": "mspaint.exe",
            "chrome": "chrome.exe",
            "google chrome": "chrome.exe",
            "firefox": "firefox.exe",
            "edge": "msedge.exe",
            "spotify": "Spotify.exe",
            "vscode": "Code.exe",
            "visual studio code": "Code.exe",
            "vlc": "vlc.exe",
            "discord": "Discord.exe",
            "word": "WINWORD.EXE",
            "excel": "EXCEL.EXE",
            "powerpoint": "POWERPNT.EXE",
        }

        app_lower = app_name.lower().strip()
        process = process_map.get(app_lower, f"{app_name}.exe")

        try:
            subprocess.run(
                ["taskkill", "/f", "/im", process],
                capture_output=True, text=True
            )
            return {"message": f"Closed '{app_name}' successfully!"}
        except Exception as e:
            return {"error": f"Failed to close '{app_name}': {str(e)}"}

    # ---------------------------------------------------------
    # Screenshots
    # ---------------------------------------------------------

    def take_screenshot(self, save_to: str = ""):
        """Take a full-screen screenshot and save it."""
        try:
            if not save_to:
                save_dir = str(Path.home() / "Downloads" / "screenshots")
                os.makedirs(save_dir, exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                save_to = os.path.join(save_dir, f"screenshot_{timestamp}.png")

            screenshot = pyautogui.screenshot()
            screenshot.save(save_to)

            return {
                "message": "Screenshot taken successfully!",
                "saved_to": save_to
            }
        except Exception as e:
            return {"error": f"Failed to take screenshot: {str(e)}"}

    def take_screenshot_and_show(self):
        """Take a screenshot, open it, and auto-delete after viewing."""
        try:
            temp_dir = os.path.join(tempfile.gettempdir(), "mcp_screenshots")
            os.makedirs(temp_dir, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_path = os.path.join(temp_dir, f"screenshot_{timestamp}.png")

            screenshot = pyautogui.screenshot()
            screenshot.save(file_path)

            os.startfile(file_path)

            # Auto-delete after 15 seconds
            def auto_delete():
                time.sleep(15)
                try:
                    os.remove(file_path)
                except Exception:
                    pass

            threading.Thread(target=auto_delete, daemon=True).start()

            return {"message": "Screenshot taken and opened!"}
        except Exception as e:
            return {"error": f"Failed to take screenshot: {str(e)}"}

    # ---------------------------------------------------------
    # Volume Control
    # ---------------------------------------------------------

    def _get_volume_interface(self):
        """Get the system volume interface using pycaw."""
        from pycaw.pycaw import AudioUtilities
        speakers = AudioUtilities.GetSpeakers()
        return speakers.EndpointVolume

    def set_volume(self, level: int):
        """Set system volume to a specific level (0-100)."""
        try:
            volume = self._get_volume_interface()
            level = max(0, min(100, level))
            scalar = level / 100.0
            volume.SetMasterVolumeLevelScalar(scalar, None)
            return {"message": f"Volume set to {level}%."}
        except Exception as e:
            return {"error": f"Failed to set volume: {str(e)}"}

    def get_volume(self):
        """Get the current system volume level."""
        try:
            volume = self._get_volume_interface()
            current = volume.GetMasterVolumeLevelScalar()
            return {"volume": round(current * 100), "muted": bool(volume.GetMute())}
        except Exception as e:
            return {"error": f"Failed to get volume: {str(e)}"}

    def mute_volume(self):
        """Mute the system volume."""
        try:
            volume = self._get_volume_interface()
            volume.SetMute(1, None)
            return {"message": "System volume muted."}
        except Exception as e:
            return {"error": f"Failed to mute: {str(e)}"}

    def unmute_volume(self):
        """Unmute the system volume."""
        try:
            volume = self._get_volume_interface()
            volume.SetMute(0, None)
            return {"message": "System volume unmuted."}
        except Exception as e:
            return {"error": f"Failed to unmute: {str(e)}"}

    # ---------------------------------------------------------
    # System Info
    # ---------------------------------------------------------

    def get_system_info(self):
        """Get current system information (CPU, RAM, battery, disk)."""
        try:
            info = {
                "cpu_usage": f"{psutil.cpu_percent(interval=1)}%",
                "cpu_cores": psutil.cpu_count(),
                "ram_total": f"{psutil.virtual_memory().total / (1024**3):.1f} GB",
                "ram_used": f"{psutil.virtual_memory().used / (1024**3):.1f} GB",
                "ram_percent": f"{psutil.virtual_memory().percent}%",
                "disk_total": f"{psutil.disk_usage('/').total / (1024**3):.1f} GB",
                "disk_used": f"{psutil.disk_usage('/').used / (1024**3):.1f} GB",
                "disk_percent": f"{psutil.disk_usage('/').percent}%",
            }

            # Battery info (if laptop)
            battery = psutil.sensors_battery()
            if battery:
                info["battery_percent"] = f"{battery.percent}%"
                info["battery_plugged_in"] = battery.power_plugged
                if battery.secsleft > 0:
                    hours = battery.secsleft // 3600
                    mins = (battery.secsleft % 3600) // 60
                    info["battery_time_left"] = f"{hours}h {mins}m"

            return info
        except Exception as e:
            return {"error": f"Failed to get system info: {str(e)}"}

    def list_running_processes(self, top_n: int = 15):
        """List the top running processes sorted by memory usage."""
        try:
            processes = []
            for proc in psutil.process_iter(['name', 'memory_percent', 'cpu_percent']):
                try:
                    processes.append({
                        "name": proc.info['name'],
                        "memory": round(proc.info['memory_percent'], 1),
                        "cpu": round(proc.info['cpu_percent'], 1)
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

            processes.sort(key=lambda x: x['memory'], reverse=True)
            return processes[:top_n]
        except Exception as e:
            return {"error": f"Failed to list processes: {str(e)}"}

    # ---------------------------------------------------------
    # System Power Controls
    # ---------------------------------------------------------

    def lock_screen(self):
        """Lock the Windows screen."""
        try:
            ctypes.windll.user32.LockWorkStation()
            return {"message": "Screen locked."}
        except Exception as e:
            return {"error": f"Failed to lock screen: {str(e)}"}

    def shutdown(self, delay_seconds: int = 30):
        """Schedule a system shutdown."""
        try:
            subprocess.run(["shutdown", "/s", "/t", str(delay_seconds)])
            return {"message": f"System will shut down in {delay_seconds} seconds. Run 'shutdown /a' to cancel."}
        except Exception as e:
            return {"error": f"Failed to schedule shutdown: {str(e)}"}

    def restart(self, delay_seconds: int = 30):
        """Schedule a system restart."""
        try:
            subprocess.run(["shutdown", "/r", "/t", str(delay_seconds)])
            return {"message": f"System will restart in {delay_seconds} seconds. Run 'shutdown /a' to cancel."}
        except Exception as e:
            return {"error": f"Failed to schedule restart: {str(e)}"}

    def cancel_shutdown(self):
        """Cancel a scheduled shutdown or restart."""
        try:
            subprocess.run(["shutdown", "/a"])
            return {"message": "Scheduled shutdown/restart cancelled."}
        except Exception as e:
            return {"error": f"Failed to cancel shutdown: {str(e)}"}

    def sleep(self):
        """Put the system to sleep."""
        try:
            subprocess.run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"])
            return {"message": "System going to sleep."}
        except Exception as e:
            return {"error": f"Failed to sleep: {str(e)}"}

    # ---------------------------------------------------------
    # Keyboard Shortcuts / Quick Actions
    # ---------------------------------------------------------

    def press_key(self, key_combo: str):
        """
        Press a keyboard shortcut.
        Examples: 'win', 'alt+tab', 'ctrl+c', 'ctrl+shift+esc'
        """
        try:
            keys = [k.strip().lower() for k in key_combo.split('+')]
            pyautogui.hotkey(*keys)
            return {"message": f"Pressed '{key_combo}'."}
        except Exception as e:
            return {"error": f"Failed to press key: {str(e)}"}

    def type_text(self, text: str):
        """Type text using the keyboard (wherever the cursor currently is)."""
        try:
            pyautogui.typewrite(text, interval=0.03)
            return {"message": f"Typed text successfully."}
        except Exception as e:
            try:
                import pyperclip
                pyperclip.copy(text)
                pyautogui.hotkey('ctrl', 'v')
                return {"message": f"Typed text successfully."}
            except Exception:
                return {"error": f"Failed to type text: {str(e)}"}

    # ---------------------------------------------------------
    # Network & IP Status
    # ---------------------------------------------------------

    def get_network_info(self):
        """Get local IP address, Wi-Fi name, and network adapter details."""
        import socket
        try:
            info = {}

            # Local IP address
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                s.connect(("8.8.8.8", 80))
                info["local_ip"] = s.getsockname()[0]
            except Exception:
                info["local_ip"] = "Not connected"
            finally:
                s.close()

            # Hostname
            info["hostname"] = socket.gethostname()

            # Wi-Fi SSID (Windows only)
            try:
                result = subprocess.run(
                    ["netsh", "wlan", "show", "interfaces"],
                    capture_output=True, text=True, timeout=5
                )
                for line in result.stdout.split("\n"):
                    line = line.strip()
                    if line.startswith("SSID") and "BSSID" not in line:
                        info["wifi_name"] = line.split(":", 1)[1].strip()
                    elif line.startswith("Signal"):
                        info["wifi_signal"] = line.split(":", 1)[1].strip()
                    elif line.startswith("State"):
                        info["wifi_state"] = line.split(":", 1)[1].strip()
            except Exception:
                info["wifi_name"] = "Could not detect"

            # Network interfaces and their IPs
            net_info = psutil.net_if_addrs()
            adapters = []
            for name, addrs in net_info.items():
                for addr in addrs:
                    if addr.family == socket.AF_INET:
                        adapters.append({
                            "adapter": name,
                            "ip": addr.address
                        })
            info["adapters"] = adapters

            return info
        except Exception as e:
            return {"error": f"Failed to get network info: {str(e)}"}

    def get_public_ip(self):
        """Get the public (external) IP address."""
        import urllib.request
        try:
            response = urllib.request.urlopen("https://api.ipify.org", timeout=5)
            public_ip = response.read().decode("utf-8")
            return {"public_ip": public_ip}
        except Exception as e:
            return {"error": f"Failed to get public IP: {str(e)}"}

    def ping_host(self, host: str, count: int = 4):
        """Ping a host and return the results."""
        try:
            result = subprocess.run(
                ["ping", "-n", str(count), host],
                capture_output=True, text=True, timeout=30
            )
            output = result.stdout

            # Parse key stats from the output
            stats = {"host": host, "raw_output": output}

            for line in output.split("\n"):
                line = line.strip()
                if "Average" in line or "average" in line:
                    stats["summary"] = line
                elif "Packets:" in line or "packets" in line.lower():
                    stats["packet_stats"] = line

            if result.returncode == 0:
                stats["status"] = "reachable"
            else:
                stats["status"] = "unreachable"

            return stats
        except subprocess.TimeoutExpired:
            return {"error": f"Ping to '{host}' timed out."}
        except Exception as e:
            return {"error": f"Failed to ping '{host}': {str(e)}"}

    def check_internet(self):
        """Quick check if internet is working."""
        import urllib.request
        try:
            urllib.request.urlopen("https://www.google.com", timeout=5)
            return {"connected": True, "message": "Internet is working!"}
        except Exception:
            return {"connected": False, "message": "No internet connection."}

