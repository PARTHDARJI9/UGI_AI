import os
import sys
import winreg
from logs.logger import logger

APP_NAME = "UGI_AI_Lite_Pro"

def enable_auto_start():
    """Adds the application to the Windows Registry for auto-start with --silent flag."""
    try:
        # Get the path to python executable and the main.py script
        python_exe = sys.executable.replace("python.exe", "pythonw.exe")
        main_script = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "launch_ugi.py"))
        
        # Command to run silently
        launch_command = f'"{python_exe}" "{main_script}" --silent'
        
        # Open registry key
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE
        )
        
        # Set value
        winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, launch_command)
        winreg.CloseKey(key)
        
        logger.info(f"Successfully registered {APP_NAME} for Windows auto-start.")
        return True
    except Exception as e:
        logger.error(f"Failed to enable auto-start: {e}")
        return False

def disable_auto_start():
    """Removes the application from Windows auto-start."""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE | winreg.KEY_ALL_ACCESS
        )
        winreg.DeleteValue(key, APP_NAME)
        winreg.CloseKey(key)
        logger.info(f"Successfully removed {APP_NAME} from auto-start.")
        return True
    except FileNotFoundError:
        # Key didn't exist, which is fine
        return True
    except Exception as e:
        logger.error(f"Failed to disable auto-start: {e}")
        return False
