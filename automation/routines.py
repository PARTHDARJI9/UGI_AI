import time
import webbrowser
from automation.pc_control import PCController
from logs.logger import logger

class RoutineManager:
    @staticmethod
    def execute_routine(routine_name: str):
        logger.info(f"Executing Smart Routine: {routine_name}")
        
        if routine_name == "coding_mode":
            PCController.system_control("set_brightness", "60")
            PCController.open_app("Visual Studio Code")
            time.sleep(1)
            webbrowser.open("https://github.com")
            webbrowser.open("https://open.spotify.com/playlist/37i9dQZF1DWZeKCadgRdKQ") # Lo-Fi playlist
            return "Coding mode initiated. Brightness set to 60%, VS Code opened, Lo-Fi music ready."
            
        elif routine_name == "relax_mode":
            PCController.system_control("set_brightness", "30")
            webbrowser.open("https://www.youtube.com")
            webbrowser.open("https://open.spotify.com")
            return "Relax mode initiated. Brightness dimmed, YouTube and Spotify opened."
            
        elif routine_name == "lockdown":
            PCController.system_control("volume_mute", None)
            PCController.system_control("minimize_all", None)
            return "Lockdown initiated. Muted audio and minimized all windows."
            
        elif routine_name == "stop_security":
            from security.sentry_mode import SentryManager
            from core.vision.face_security import FaceSecurityManager
            SentryManager.stop()
            FaceSecurityManager.get_instance().stop()
            return "Security mode stopped and camera turned off."
            
        else:
            logger.warning(f"Unknown routine: {routine_name}")
            return f"Routine {routine_name} not found."
