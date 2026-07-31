import subprocess
import time
import sys
import os

def start_watchdog():
    print("=========================================")
    print("🛡️ UGI Watchdog Started")
    print("=========================================")
    
    script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "launch_ugi.py")
    
    while True:
        try:
            print("🚀 Launching UGI Core Process...")
            # Run the actual app
            process = subprocess.Popen([sys.executable, script_path] + sys.argv[1:])
            
            # Wait for it to finish
            process.wait()
            
            # If it exited cleanly (exit code 0), we don't restart
            if process.returncode == 0:
                print("🛑 UGI exited cleanly. Stopping Watchdog.")
                break
            else:
                print(f"⚠️ UGI crashed with exit code {process.returncode}. Restarting in 2 seconds...")
                time.sleep(2)
                
        except KeyboardInterrupt:
            print("🛑 Watchdog interrupted by user.")
            if 'process' in locals():
                process.terminate()
            break
        except Exception as e:
            print(f"❌ Watchdog error: {e}")
            time.sleep(5)

if __name__ == "__main__":
    start_watchdog()
