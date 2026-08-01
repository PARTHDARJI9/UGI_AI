import keyboard
import subprocess
import os
import sys

def launch_ugi():
    # Run launch_ugi.py using pythonw to keep it hidden/independent
    ugi_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "launch_ugi.py")
    
    # Path to pythonw.exe in the same directory as the current python interpreter
    pythonw_path = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    
    # If pythonw is not found, fallback to pythonw from PATH or current executable
    if not os.path.exists(pythonw_path):
        pythonw_path = "pythonw"
        
    try:
        subprocess.Popen([pythonw_path, ugi_script], 
                         cwd=os.path.dirname(os.path.abspath(__file__)),
                         creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    except Exception as e:
        print(f"Failed to launch UGI: {e}")

if __name__ == "__main__":
    keyboard.add_hotkey('f12', launch_ugi)
    
    # Keep the script running forever
    keyboard.wait()
