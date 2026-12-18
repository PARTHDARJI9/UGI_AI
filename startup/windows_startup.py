import os
import sys
import winreg
from logs.logger import logger

APP_NAME = "UGI_AI_Lite_Pro"

def enable_auto_start():
    """Adds the application to the Windows Registry for auto-start with --silent flag."""
    try:
        python_exe = sys.executable.replace("python.exe", "pythonw.exe")
        supervisor_script = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "ugi_supervisor.py"))
        
        # Command to launch UGI silently in background
        launch_command = f'"{python_exe}" "{supervisor_script}" --silent'
        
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


def is_auto_start_enabled() -> bool:
    """Checks if UGI_AI_Lite_Pro is currently registered in Windows auto-start."""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_READ
        )
        winreg.QueryValueEx(key, APP_NAME)
        winreg.CloseKey(key)
        return True
    except FileNotFoundError:
        return False
    except Exception:
        return False
