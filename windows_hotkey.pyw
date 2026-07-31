import keyboard
import subprocess

def launch_ugi():
    try:
        subprocess.Popen(['wscript.exe', r"f:\UGI_AI\start_hidden.vbs"], shell=True)
        print("Successfully started UGI")
    except Exception as ex:
        print("Failed to start UGI:", ex)

# Register Ctrl + Shift + U
keyboard.add_hotkey('ctrl+shift+u', launch_ugi)

# Keep the script running
keyboard.wait()
