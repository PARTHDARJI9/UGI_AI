import subprocess
import time
import sys
import os
import io
import logging
import re
from dotenv import load_dotenv

class _SafeNullStream(io.StringIO):
    def isatty(self):
        return False
    def write(self, s):
        return len(s) if isinstance(s, str) else 0
    def flush(self):
        pass

def _ensure_safe_stream(stream):
    if stream is None or not hasattr(stream, 'isatty'):
        return _SafeNullStream()
    try:
        stream.isatty()
        stream.flush()
        return stream
    except Exception:
        return _SafeNullStream()

sys.stdout = _ensure_safe_stream(sys.stdout)
sys.stderr = _ensure_safe_stream(sys.stderr)

# Basic logging for supervisor
logging.basicConfig(level=logging.INFO, format="%(asctime)s - Supervisor - [%(levelname)s] - %(message)s")
logger = logging.getLogger("Supervisor")

class AutoHealer:
    @staticmethod
    def attempt_heal(stderr_text: str):
        logger.info("AutoHealer is analyzing the crash log...")
        load_dotenv('.env')
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key or len(api_key) < 20:
            logger.error("AutoHealer: OPENAI_API_KEY is missing or invalid. Cannot heal.")
            return False
            
        # 1. Find the file causing the error (from traceback)
        match = list(re.finditer(r'File "(.*?\.py)", line \d+', stderr_text))
        if not match:
            logger.error("AutoHealer: Could not find Python file in traceback.")
            return False
            
        # Get the last python file in the traceback (usually the user's script where the error triggered)
        faulty_file = match[-1].group(1)
        if not os.path.exists(faulty_file):
            logger.error(f"AutoHealer: Faulty file {faulty_file} not found locally.")
            return False
            
        try:
            with open(faulty_file, 'r', encoding='utf-8') as f:
                code_content = f.read()
                
            import openai
            client = openai.OpenAI(api_key=api_key)
            
            prompt = f"The following Python file crashed with this error:\n\n{stderr_text[-2000:]}\n\n"
            prompt += f"Here is the code of {faulty_file}:\n```python\n{code_content}\n```\n"
            prompt += "Fix the code. Return ONLY the fully fixed Python code inside ```python ``` blocks. Do not add explanations."
            
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2
            )
            
            fixed_code = resp.choices[0].message.content
            
            # Extract code from markdown block
            code_match = re.search(r'```python\n(.*?)\n```', fixed_code, re.DOTALL)
            if code_match:
                final_code = code_match.group(1).strip()
            else:
                final_code = fixed_code.replace('```python', '').replace('```', '').strip()
                
            with open(faulty_file, 'w', encoding='utf-8') as f:
                f.write(final_code)
                
            logger.info(f"AutoHealer successfully patched {faulty_file}!")
            return True
            
        except Exception as e:
            logger.error(f"AutoHealer failed to generate/apply fix: {e}")
            return False

def check_single_instance():
    import socket
    global _single_instance_socket
    _single_instance_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        # Port 49831 chosen randomly to act as a system-wide mutex for UGI
        _single_instance_socket.bind(("127.0.0.1", 49831))
        return True
    except socket.error:
        return False

def main():
    logger.info("UGI Supervisor / Watchdog Started.")
    
    # 1. Single Instance Lock Check
    if not check_single_instance():
        logger.warning("Another UGI instance is already running. Exiting silently.")
        
        # Log to proper startup file
        import os
        if not os.path.exists("logs"):
            os.makedirs("logs", exist_ok=True)
        with open("logs/ugi-startup.log", "a", encoding="utf-8") as f:
            f.write("Startup detected. Single-instance check: Existing instance detected. Exiting.\n")
            
        sys.exit(0)
        
    import os
    if not os.path.exists("logs"):
        os.makedirs("logs", exist_ok=True)
    with open("logs/ugi-startup.log", "a", encoding="utf-8") as f:
        f.write("Startup detected. Single-instance check passed. Supervisor started successfully.\n")

    
    # --- API KEY CHECK ---
    load_dotenv('.env')
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or len(api_key) < 20:
        logger.warning("\n" + "="*70)
        logger.warning("🚨 CRITICAL WARNING: OPENAI_API_KEY is missing or invalid in .env file! 🚨")
        logger.warning("Please add your OpenAI API Key to the .env file to enable Auto-Healer & AI Brain.")
        logger.warning("="*70 + "\n")
    # ---------------------
    
    crash_timestamps = []
    script_to_run = "launch_ugi.py"
    script_to_run = "launch_ugi.py"
    
    if not os.path.exists(script_to_run):
        logger.error(f"Cannot find {script_to_run}! Ensure supervisor is running in the correct directory.")
        return

    while True:
        logger.info(f"Starting UGI AI Process (Recent crashes: {len(crash_timestamps)})...")
        
        # Ensure we use venv python!
        python_exe = os.path.join(os.path.dirname(os.path.abspath(__file__)), "venv", "Scripts", "python.exe")
        if not os.path.exists(python_exe):
            python_exe = sys.executable
            
        args = [python_exe, script_to_run] + sys.argv[1:]
        
        try:
            # ALWAYS hide console window for production, regardless of --silent
            python_exe = python_exe.replace("python.exe", "pythonw.exe")
            args[0] = python_exe
            creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

            
            # We redirect stderr to a file so we can read the crash log if it fails
            with open("error.log", "w", encoding='utf-8') as err_file:
                process = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=err_file, creationflags=creationflags)
                process.wait()
                exit_code = process.returncode
            
            if exit_code == 0:
                logger.info("UGI AI exited cleanly. Supervisor shutting down gracefully.")
                break
            else:
                current_time = time.time()
                crash_timestamps.append(current_time)
                # Keep only crashes from the last 5 minutes (300 seconds)
                crash_timestamps = [t for t in crash_timestamps if current_time - t <= 300]
                
                logger.error(f"UGI AI crashed with exit code {exit_code}! Recent crashes: {len(crash_timestamps)}")
                
                if len(crash_timestamps) >= 3:
                    logger.critical("🚨 MAX CRASH LIMIT REACHED: 3 crashes within 5 minutes. Supervisor is halting to prevent an infinite crash loop. Please check the logs and fix the issue before restarting.")
                    break
                
                # Auto-Healing Trigger
                with open("error.log", "r", encoding='utf-8') as err_file:
                    err_text = err_file.read()
                    
                logger.error(f"--- CRASH LOG ---\n{err_text[-1000:]}\n-----------------")
                
                if err_text.strip():
                    healed = AutoHealer.attempt_heal(err_text)
                    if healed:
                        logger.info("Healing successful. Restarting immediately...")
                        # Optional: Reset crash count if healed, or let it be.
                        crash_count -= 1 
                
                if crash_count >= max_crashes:
                    logger.error("Too many crashes! Supervisor giving up to prevent infinite restart loop.")
                    break
                    
                logger.info("Restarting in 5 seconds...")
                time.sleep(5)
                
        except KeyboardInterrupt:
            logger.info("Supervisor stopped by user (KeyboardInterrupt).")
            if 'process' in locals() and process.poll() is None:
                process.terminate()
            break
        except Exception as e:
            logger.error(f"Supervisor encountered a critical error: {e}")
            break

if __name__ == "__main__":
    main()
