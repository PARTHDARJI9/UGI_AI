import threading
import time
import asyncio
import ctypes
import ctypes.wintypes
from logs.logger import logger
from core.vision.screen_reader import screen_reader

try:
    import win32gui
    import win32con
    import pythoncom
    import wmi
    import win32api
except ImportError:
    logger.error("Missing pywin32 or WMI. Please install requirements.")

WINEVENT_OUTOFCONTEXT = 0x0000
EVENT_SYSTEM_FOREGROUND = 0x0003
EVENT_OBJECT_CREATE = 0x8000

WinEventProcType = ctypes.WINFUNCTYPE(
    None,
    ctypes.wintypes.HANDLE,
    ctypes.wintypes.DWORD,
    ctypes.wintypes.HWND,
    ctypes.wintypes.LONG,
    ctypes.wintypes.LONG,
    ctypes.wintypes.DWORD,
    ctypes.wintypes.DWORD
)

class ProactiveObserver:
    def __init__(self, pipeline_manager, interval=60):
        # interval is kept for signature compatibility
        self.pipeline = pipeline_manager
        self.running = False
        self._hook_thread = None
        self._wmi_thread = None
        self.last_triggered = 0
        self.debounce_seconds = 5 # Prevent spamming OCR
        self.trigger_keywords = [
            "error", "exception", "traceback", "fatal error", "crash",
            "404 not found", "cannot find module", "internal server error",
            "unhandled promise", "syntaxerror", "typeerror", "valueerror",
            "werfault"
        ]
        
        # Keep a reference to the callback to prevent garbage collection
        self.hook_proc = WinEventProcType(self._winevent_callback)

    def start(self):
        if self.running: return
        self.running = True
        
        self._hook_thread = threading.Thread(target=self._run_hook_loop, daemon=True, name="ProactiveObserverHook")
        self._hook_thread.start()

        self._wmi_thread = threading.Thread(target=self._run_wmi_loop, daemon=True, name="ProactiveObserverWMI")
        self._wmi_thread.start()
        
        logger.info("Event-Driven Proactive Screen Observer started (Hooks & WMI).")

    def stop(self):
        self.running = False

    def _trigger_analysis(self, reason="Focus Change"):
        now = time.time()
        if now - self.last_triggered < self.debounce_seconds:
            return
        
        self.last_triggered = now
        logger.debug(f"Proactive Observer Triggered by: {reason}. Analyzing in background...")
        
        threading.Thread(target=self._analyze_screen_task, daemon=True).start()

    def _analyze_screen_task(self):
        try:
            # Wait 1.5 seconds for UI to fully draw/render before capturing screen
            time.sleep(1.5)
            
            if not self.running: return
            
            screen_text = screen_reader.analyze_screen()
            if not screen_text or screen_text == "Nothing readable on screen." or "Error:" in screen_text[:20]:
                return
                
            text_lower = screen_text.lower()
            if any(kw in text_lower for kw in self.trigger_keywords):
                logger.info("Proactive Observer noticed an error on screen. Consulting AI Brain...")
                
                from core.pipeline.state_manager import AssistantState
                if self.pipeline.state_manager.current_state == AssistantState.IDLE:
                    prompt = f"System Proactive Trigger: The user has the following error on their screen right now:\n\n{screen_text[:1500]}\n\nAct as a proactive AI assistant. Briefly state what you see and politely ask if you should search for a solution or help them fix it. Speak in Gujarati (Latin script). Keep it short."
                    
                    if hasattr(self.pipeline, 'brain'):
                        reply = asyncio.run(self.pipeline.brain.generate_response(prompt))
                        if reply:
                            logger.info(f"Proactive Action Triggered! AI says: {reply}")
                            self.pipeline.state_manager.transition_to(AssistantState.SPEAKING)
                            if self.pipeline.ui and hasattr(self.pipeline.ui, 'subtitle_label'):
                                self.pipeline.ui.subtitle_label.setText(f"[Proactive]\n{reply}")
                            
                            asyncio.run(self.pipeline.tts.speak(reply))
                            self.pipeline.state_manager.transition_to(AssistantState.IDLE)
                            
                            # Sleep extra long after a successful proactive trigger
                            self.last_triggered = time.time() + 300 
                            
        except Exception as e:
            logger.error(f"Proactive Analysis Task Error: {e}")

    def _winevent_callback(self, hWinEventHook, event, hwnd, idObject, idChild, dwEventThread, dwmsEventTime):
        if not self.running: return
        if not hwnd: return
        
        try:
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            title = ""
            if length > 0:
                buff = ctypes.create_unicode_buffer(length + 1)
                ctypes.windll.user32.GetWindowTextW(hwnd, buff, length + 1)
                title = buff.value.lower()
            
            reason = "Focus/Window Change"
            if title:
                reason = f"Window Change: {title}"
            
            self._trigger_analysis(reason=reason)
            
        except Exception:
            pass

    def _run_hook_loop(self):
        user32 = ctypes.windll.user32
        ole32 = ctypes.windll.ole32
        
        ole32.CoInitialize(0)
        
        hook_focus = user32.SetWinEventHook(
            EVENT_SYSTEM_FOREGROUND, EVENT_SYSTEM_FOREGROUND,
            0, self.hook_proc, 0, 0, WINEVENT_OUTOFCONTEXT
        )
        
        hook_create = user32.SetWinEventHook(
            EVENT_OBJECT_CREATE, EVENT_OBJECT_CREATE,
            0, self.hook_proc, 0, 0, WINEVENT_OUTOFCONTEXT
        )

        msg = ctypes.wintypes.MSG()
        while self.running:
            # Non-blocking peek
            bRet = user32.PeekMessageW(ctypes.byref(msg), 0, 0, 0, 1) # PM_REMOVE=1
            if bRet:
                if msg.message == 0x0012: # WM_QUIT
                    break
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
            else:
                time.sleep(0.01)

        user32.UnhookWinEvent(hook_focus)
        user32.UnhookWinEvent(hook_create)
        ole32.CoUninitialize()

    def _run_wmi_loop(self):
        try:
            pythoncom.CoInitialize()
            c = wmi.WMI()
            process_watcher = c.Win32_Process.watch_for("creation")
            while self.running:
                try:
                    new_process = process_watcher(timeout_ms=2000)
                    if new_process:
                        p_name = new_process.Name.lower()
                        if "werfault" in p_name or "crash" in p_name or "error" in p_name:
                            logger.info(f"Proactive Observer: Detected error process {p_name}")
                            self._trigger_analysis(reason=f"Process Crash: {p_name}")
                except wmi.x_wmi_timed_out:
                    pass
        except Exception as e:
            logger.error(f"WMI Monitor Error: {e}")
        finally:
            pythoncom.CoUninitialize()
