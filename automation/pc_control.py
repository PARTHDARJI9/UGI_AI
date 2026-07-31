import os
import time
from logs.logger import logger

class PCController:
    @staticmethod
    def open_app(app_name: str):
        import pyautogui
        import webbrowser
        logger.info(f"Opening app: {app_name}")
        from memory.db_manager import db
        db.log_app_usage(app_name)
        
        # Special hardcoded URL apps
        app_name_lower = app_name.lower()
        if "whatsapp web" in app_name_lower:
            webbrowser.open("https://web.whatsapp.com")
            return "Opened WhatsApp Web"
        if "youtube" in app_name_lower:
            webbrowser.open("https://youtube.com")
            return "Opened YouTube"
            
        pyautogui.press('win')
        time.sleep(1.0) # Give Start Menu time to open
        pyautogui.typewrite(app_name, interval=0.05) # Type slightly slower
        time.sleep(1.0) # Give Windows Search time to find the app
        pyautogui.press('enter')
        return f"Opened {app_name}"

    @staticmethod
    def click_on_text(target_text: str):
        import pyautogui
        from core.vision.screen_reader import screen_reader
        
        logger.info(f"Visual Automation: Attempting to click on '{target_text}'")
        coords = screen_reader.find_text_coordinates(target_text)
        
        if coords:
            x, y = coords
            # Move smoothly for the "ghosting" effect
            pyautogui.moveTo(x, y, duration=0.7, tween=pyautogui.easeInOutQuad)
            pyautogui.click()
            return f"Clicked on '{target_text}' at coordinates {x}, {y}"
        else:
            return f"Could not find '{target_text}' on the screen."

    @staticmethod
    def close_current_window():
        import pyautogui
        logger.info("Closing current window")
        pyautogui.hotkey('alt', 'f4')
        return "Closed current window"

    @staticmethod
    def search_web(query: str):
        import webbrowser
        logger.info(f"Searching Google for: {query}")
        webbrowser.open(f"https://www.google.com/search?q={query}")
        return f"Searched for {query}"

    @staticmethod
    def play_on_youtube(query: str):
        logger.info(f"Playing on YouTube: {query}")
        try:
            import pywhatkit
            pywhatkit.playonyt(query)
            return f"Playing {query} on YouTube"
        except Exception as e:
            logger.error(f"Error playing on YouTube: {e}")
            import webbrowser
            # Fallback to normal search if pywhatkit fails
            webbrowser.open(f"https://www.youtube.com/results?search_query={query}")
            return f"Opened YouTube search for {query}"

    @staticmethod
    def system_control(action: str, extra: str = None):
        import pyautogui
        logger.info(f"System control: {action} {extra}")
        if action == "volume_up":
            pyautogui.press("volumeup", presses=5)
        elif action == "volume_down":
            pyautogui.press("volumedown", presses=5)
        elif action == "volume_mute":
            pyautogui.press("volumemute")
        elif action == "minimize_all":
            pyautogui.hotkey('win', 'd')
        elif action == "screenshot":
            pyautogui.press("printscreen")
        elif action == "set_brightness":
            try:
                import screen_brightness_control as sbc
                level = int(extra)
                sbc.set_brightness(level)
                return f"Set brightness to {level}%"
            except Exception as e:
                logger.error(f"Brightness error: {e}")
                return "Failed to set brightness"
        elif action == "brightness_up":
            try:
                import screen_brightness_control as sbc
                current = sbc.get_brightness()[0]
                sbc.set_brightness(min(100, current + 10))
                return "Increased brightness"
            except Exception as e:
                return "Failed to increase brightness"
        elif action == "brightness_down":
            try:
                import screen_brightness_control as sbc
                current = sbc.get_brightness()[0]
                sbc.set_brightness(max(0, current - 10))
                return "Decreased brightness"
            except Exception as e:
                return "Failed to decrease brightness"
        else:
            return f"Unknown action: {action}"
        return f"Executed {action}"

    @staticmethod
    def media_control(action: str):
        import pyautogui
        logger.info(f"Media control: {action}")
        if action == "play_pause":
            pyautogui.press("playpause")
        elif action == "next":
            pyautogui.press("nexttrack")
        elif action == "prev":
            pyautogui.press("prevtrack")
        else:
            return f"Unknown media action: {action}"
        return f"Executed media {action}"

    @staticmethod
    def check_background_apps():
        logger.info("Checking background apps")
        try:
            import pygetwindow as gw
            windows = gw.getAllTitles()
            # Filter out empty or hidden system windows
            active_windows = [w for w in windows if w.strip() and w not in ['Program Manager', 'Settings']]
            if active_windows:
                return "Visible running apps: " + ", ".join(active_windows)
            return "No prominent apps found."
        except Exception as e:
            logger.error(f"Error checking apps: {e}")
            return "Failed to retrieve background apps."

    @staticmethod
    def get_webcam_frame():
        try:
            import cv2
            import base64
            cap = cv2.VideoCapture(0, cv2.CAP_DSHOW) # Fast on Windows
            ret, frame = cap.read()
            cap.release()
            if ret:
                _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
                return base64.b64encode(buffer).decode('utf-8')
            return None
        except Exception as e:
            logger.error(f"Webcam error: {e}")
            return None

    @staticmethod
    def search_file_or_folder(name: str):
        logger.info(f"Searching for file/folder: {name}")
        try:
            import os
            import subprocess
            user_profile = os.environ.get('USERPROFILE', 'C:\\')
            
            search_dirs = [
                os.path.join(user_profile, 'Desktop'),
                os.path.join(user_profile, 'Documents'),
                os.path.join(user_profile, 'Downloads'),
                user_profile
            ]
            
            found_paths = []
            ignore_dirs = {'AppData', '.git', 'node_modules', '.gemini', '.vscode', 'venv', 'env'}
            
            for base_dir in search_dirs:
                if not os.path.exists(base_dir):
                    continue
                    
                for root, dirs, files in os.walk(base_dir):
                    # Filter out ignored directories to speed up search
                    dirs[:] = [d for d in dirs if d not in ignore_dirs and not d.startswith('.')]
                    
                    for d in dirs:
                        if name.lower() in d.lower():
                            found_paths.append(os.path.join(root, d))
                            
                    for f in files:
                        if name.lower() in f.lower():
                            found_paths.append(os.path.join(root, f))
                            
                if found_paths:
                    break
                    
            if found_paths:
                found_paths.sort(key=len)
                best_match = found_paths[0]
                subprocess.Popen(f'explorer /select,"{best_match}"', shell=True)
                return f"Found '{name}' at: {best_match}"
                
            return f"Could not find '{name}' in your common directories."
            
        except Exception as e:
            logger.error(f"Search error: {e}")
            return f"Error while searching for '{name}'."

    @staticmethod
    def execute_system_command(command: str, bypass_sandbox: bool = False) -> str:
        """Executes a PowerShell command and returns the output safely."""
        import subprocess
        logger.info(f"Executing system command: {command} (bypass_sandbox={bypass_sandbox})")
        
        # Enhanced Sandbox Guard (Phase 6)
        blocklist = [
            'rm -rf', 'format', 'del /s', 'Remove-Item -Recurse -Force',
            'del *', 'del *.*', 'rmdir', 'Remove-Item', 'Stop-Process',
            'taskkill', 'shutdown', 'Restart-Computer'
        ]
        
        if not bypass_sandbox and any(b.lower() in command.lower() for b in blocklist):
            logger.warning(f"SANDBOX ALERT: Caught destructive command: {command}")
            return f"__SANDBOX_REQUIRE_CONFIRMATION__:{command}"
            
        try:
            # Run via powershell
            result = subprocess.run(["powershell", "-Command", command], capture_output=True, text=True, timeout=15)
            output = result.stdout.strip()
            error = result.stderr.strip()
            
            if error and not output:
                return f"Command Error: {error}"
                
            # Truncate output if it's too massive
            if len(output) > 2000:
                output = output[:2000] + "\n...[TRUNCATED]"
                
            return f"Command Output:\n{output}" if output else "Command executed successfully (no output)."
        except subprocess.TimeoutExpired:
            return "Execution Error: Command timed out after 15 seconds."
        except Exception as e:
            logger.error(f"Execution Error: {e}")
            return f"Execution Error: {e}"

    @staticmethod
    def analyze_screen_state():
        """Captures the screen and returns a base64 image data URL for AI vision analysis."""
        try:
            import pyautogui
            import io
            import base64
            
            logger.info("Capturing screen for AI Vision Analysis...")
            screenshot = pyautogui.screenshot()
            
            # Resize image to save bandwidth and tokens
            screenshot.thumbnail((1024, 1024))
            
            buffer = io.BytesIO()
            screenshot.save(buffer, format="JPEG", quality=80)
            img_str = base64.b64encode(buffer.getvalue()).decode("utf-8")
            
            return f"data:image/jpeg;base64,{img_str}"
        except Exception as e:
            logger.error(f"Screen Capture Error: {e}")
            return "Error: Could not capture the screen."
