import os
import re
import sys
import time
import json
import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor
from config.settings import settings
from logs.logger import logger

from core.pipeline.state_manager import StateManager, AssistantState, PersonaMode
from core.pipeline.audio_queue import AudioQueueSystem
from core.wakeword.wakeword_engine import WakeWordEngine
from core.voice.stt_engine import stt_engine
from voice.tts_engine import StreamingTTS
from core.ai_engine.ai_engine import AIBrain
from core.ai_engine.command_router import CommandRouter

class PipelineManager:
    """
    Central Core Orchestrator for UGI AI.
    Executes the real-time Voice & Text Interaction Pipeline:
    USER SPEAKS -> LISTENING -> HEARD -> PROCESSING -> EXECUTING -> SPEAKING -> IDLE
    """
    def __init__(self, ui_window=None, orb_indicator=None, ui_instance=None):
        self.ui = ui_window or ui_instance
        self.orb = orb_indicator
        self.state_manager = StateManager()
        self.audio_queue = AudioQueueSystem()
        
        # Subsystems
        self.wakeword = WakeWordEngine()
        self.stt = stt_engine
        self.stt.state_manager = self.state_manager
        self.tts = StreamingTTS(self.state_manager, self.audio_queue)
        self.brain = AIBrain(self.state_manager)
        
        self.executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="UGIPipeline")
        self.is_running = False
        
        # Register State Callbacks to update UI / Subtitles / Dashboard / Orb
        self.state_manager.register_callback(self._on_state_changed)

    def _on_state_changed(self, new_state: AssistantState):
        """Dispatches state updates to Desktop Orb, Floating Window, and 3D WebGL Dashboard."""
        # 1. Desktop Orb
        if self.orb:
            try:
                self.orb.set_state(new_state)
            except Exception:
                pass
        elif self.ui and hasattr(self.ui, 'orb') and self.ui.orb:
            try:
                self.ui.orb.set_state(new_state)
            except Exception:
                pass

        # 2. Desktop Dashboard Window
        if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
            try:
                self.ui.dashboard_window.update_core_state(new_state.name)
            except Exception:
                pass

        # 3. Web Dashboard over WebSocket
        try:
            from admin_panel.server import broadcast_ai_state
            broadcast_ai_state(new_state.name, "")
        except Exception:
            pass

    def start(self):
        """Starts background listeners and routines."""
        self.is_running = True
        logger.info("[BOOT] [VOICE] Starting UGI AI Pipeline Manager...")
        
        # Start wake word listening
        self.wakeword.start_listening(self.on_wake_word_detected)
        logger.info("[BOOT] [WAKE] Wake word engine listener started successfully.")
        
        # Dynamic Startup Routine Greeting
        self.executor.submit(self._play_startup_greeting)

    def _play_startup_greeting(self):
        """Predicts and plays personalized startup routine greeting in Gujarati."""
        time.sleep(1.0)
        try:
            from core.ai_engine.routine_predictor import RoutinePredictor
            predictor = RoutinePredictor()
            greeting = predictor.predict_and_greet()
            if greeting:
                logger.info(f"[BOOT] [GREETING] Startup greeting: {greeting}")
                asyncio.run(self.tts.speak(greeting))
        except Exception as e:
            logger.error(f"[BOOT] Startup greeting error: {e}")

    def on_wake_word_detected(self):
        """Triggered immediately when 'Hey UGI' / 'Hey Jarvis' is spoken."""
        req_id = f"UGI-{int(time.time() * 1000) % 100000:05d}"
        logger.info(f"[WAKE][{req_id}] Wake word trigger received!")
        
        # Handle Barge-in interruption if already speaking
        if self.state_manager.current_state == AssistantState.SPEAKING:
            logger.info(f"[VOICE][{req_id}] Barge-in interruption! Stopping speech immediately...")
            self.tts.stop_current_speech()
            self.state_manager.transition_to(AssistantState.INTERRUPTED, "Barge-in")
            time.sleep(0.05)

        # Pause wakeword so STT has exclusive microphone access
        self.wakeword.pause()

        # Transition immediately to LISTENING (< 10ms)
        self.state_manager.transition_to(AssistantState.LISTENING, "Wake Word Detected")
        
        # Launch interaction cycle asynchronously without blocking
        if settings.WAKE_WORD_ENABLED:
            logger.info(f"[VOICE][{req_id}] Acknowledging wake word...")
            try:
                try:
                    loop = asyncio.get_running_loop()
                except RuntimeError:
                    loop = None
                    
                if loop and loop.is_running():
                    loop.create_task(self.tts.speak(settings.WAKE_WORD_RESPONSE))
                else:
                    asyncio.run(self.tts.speak(settings.WAKE_WORD_RESPONSE))
            except Exception as e:
                logger.error(f"[VOICE] Acknowledgment error: {e}")

        self.executor.submit(self._run_interaction_cycle, req_id)

    def _run_interaction_cycle(self, req_id: str = "UGI-00000"):
        """Full interaction cycle with precision latency logging."""
        t_cycle_start = time.time()
        try:
            # 1. Listen & Transcribe Speech
            t_stt_start = time.time()
            user_text = self.stt.listen_and_transcribe(timeout=settings.COMMAND_TIMEOUT)
            t_stt_end = time.time()
            stt_latency_ms = int((t_stt_end - t_stt_start) * 1000)
            logger.info(f"[STT][{req_id}] Latency: {stt_latency_ms}ms")

            if not user_text or not str(user_text).strip() or self.state_manager.is_interrupted():
                logger.info(f"[VOICE][{req_id}] No speech captured or cycle interrupted -> Returning to IDLE.")
                self.state_manager.transition_to(AssistantState.IDLE, "No Speech Detected")
                return

            user_query = str(user_text).strip()
            self.state_manager.transition_to(AssistantState.HEARD, f"Transcribed: '{user_query}'")
            logger.info(f"[STT][{req_id}] Transcript: '{user_query}'")

            # Update UI subtitles & Dashboard Chat immediately
            if self.ui and hasattr(self.ui, 'subtitle_signal'):
                self.ui.subtitle_signal.emit(f"👤 {user_query}")
            if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                self.ui.dashboard_window.send_chat_message("user", user_query)

            # 2. Local Deterministic Command Router (< 50ms)
            t_router_start = time.time()
            self.state_manager.transition_to(AssistantState.PROCESSING, "Evaluating Command")
            cmd_reply = CommandRouter.process_offline_command(user_query, self.state_manager)
            t_router_end = time.time()
            router_latency_ms = int((t_router_end - t_router_start) * 1000)
            logger.info(f"[INTENT][{req_id}] Router Latency: {router_latency_ms}ms")

            if cmd_reply:
                # Fast Deterministic Path
                logger.info(f"[ACTION][{req_id}] Handled locally.")
                
                def emit_ui_msg(msg: str):
                    if self.ui and hasattr(self.ui, 'subtitle_signal'):
                        self.ui.subtitle_signal.emit(msg)
                    if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                        self.ui.dashboard_window.send_chat_message("ai", msg)
                    try:
                        from admin_panel.server import broadcast_chat_message
                        broadcast_chat_message("ai", msg)
                    except Exception:
                        pass
                        
                if isinstance(cmd_reply, list) and len(cmd_reply) == 2:
                    # [initial_speech, tool_dict]
                    init_msg = cmd_reply[0]
                    tool_data = cmd_reply[1]
                    
                    emit_ui_msg(init_msg)
                    logger.info(f"[TTS][{req_id}] Speaking init response: '{init_msg}'")
                    asyncio.run(self.tts.speak(init_msg))
                    
                    # Execute tool
                    from core.tool_manager.manager import tool_manager
                    res = tool_manager.execute_tool(tool_data["tool"], **tool_data.get("kwargs", {}))
                    
                    final_msg = tool_data["success_msg"] if res.get("success") else tool_data["error_msg"]
                    emit_ui_msg(final_msg)
                    logger.info(f"[TTS][{req_id}] Speaking final response: '{final_msg}'")
                    asyncio.run(self.tts.speak(final_msg))
                    
                else:
                    msg = str(cmd_reply)
                    emit_ui_msg(msg)
                    logger.info(f"[TTS][{req_id}] Speaking response: '{msg}'")
                    asyncio.run(self.tts.speak(msg))
            else:
                # 3. Conversational AI Reasoning Path
                self.state_manager.transition_to(AssistantState.THINKING, "AI Generating Response")
                t_ai_start = time.time()
                ai_reply = asyncio.run(self.brain.generate_response(user_query))
                t_ai_end = time.time()
                ai_latency_ms = int((t_ai_end - t_ai_start) * 1000)
                logger.info(f"[AI][{req_id}] AI Brain Latency: {ai_latency_ms}ms")

                if self.state_manager.is_interrupted():
                    self.state_manager.transition_to(AssistantState.IDLE, "Interrupted during AI generation")
                    return

                # Clean any emotion metadata tags
                clean_reply = re.sub(r"\[Emotion:\s*[A-Za-z]+\]", "", ai_reply).strip()

                if self.ui and hasattr(self.ui, 'subtitle_signal'):
                    self.ui.subtitle_signal.emit(clean_reply)
                if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                    self.ui.dashboard_window.send_chat_message("ai", clean_reply)
                try:
                    from admin_panel.server import broadcast_chat_message
                    broadcast_chat_message("ai", clean_reply)
                except Exception:
                    pass

                # Speak AI response smoothly
                logger.info(f"[TTS][{req_id}] Speaking AI reply...")
                asyncio.run(self.tts.speak(clean_reply))

        except Exception as e:
            logger.error(f"[ERROR][{req_id}] Exception in interaction cycle: {e}")
            self.state_manager.transition_to(AssistantState.ERROR, str(e))
            try:
                asyncio.run(self.tts.speak("માફ કરજો બોસ, સિસ્ટમમાં કોઈ સમસ્યા આવી છે."))
            except Exception:
                pass
        finally:
            total_elapsed_ms = int((time.time() - t_cycle_start) * 1000)
            logger.info(f"[METRIC][{req_id}] Total Cycle Duration: {total_elapsed_ms}ms")
            self.wakeword.resume()
            if not self.state_manager.is_interrupted():
                self.state_manager.transition_to(AssistantState.IDLE, "Cycle Completed")
            # Free unused memory back to OS
            import gc
            gc.collect()

    def process_text_command(self, text: str):
        """Processes text input from Dashboard Chat / Quick Dialog with identical fast routing."""
        if not text or not str(text).strip():
            return
        req_id = f"UGI-{int(time.time() * 1000) % 100000:05d}"
        logger.info(f"[TEXT_INPUT][{req_id}] Command received: '{text}'")
        self.executor.submit(self._run_text_command, str(text).strip(), req_id)

    def _run_text_command(self, user_text: str, req_id: str = "UGI-00000"):
        """Executes text commands with matching state transitions."""
        t_start = time.time()
        try:
            self.state_manager.transition_to(AssistantState.PROCESSING, "Processing Text Command")
            
            # 1. Local Deterministic Command Router
            cmd_reply = CommandRouter.process_offline_command(user_text, self.state_manager)
            if cmd_reply:
                def emit_ui_msg(msg: str):
                    if self.ui and hasattr(self.ui, 'subtitle_signal'):
                        self.ui.subtitle_signal.emit(msg)
                    if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                        self.ui.dashboard_window.send_chat_message("ai", msg)
                    try:
                        from admin_panel.server import broadcast_chat_message
                        broadcast_chat_message("ai", msg)
                    except Exception:
                        pass
                        
                if isinstance(cmd_reply, list) and len(cmd_reply) == 2:
                    init_msg = cmd_reply[0]
                    tool_data = cmd_reply[1]
                    emit_ui_msg(init_msg)
                    asyncio.run(self.tts.speak(init_msg))
                    
                    try:
                        from admin_panel.server import broadcast_tool_event
                        broadcast_tool_event(tool_data["tool"], "executing", progress=50, output="Initializing...")
                    except Exception:
                        pass

                    from core.tool_manager.manager import tool_manager
                    res = tool_manager.execute_tool(tool_data["tool"], **tool_data.get("kwargs", {}))
                    
                    try:
                        from admin_panel.server import broadcast_tool_event
                        if res.get("success"):
                            broadcast_tool_event(tool_data["tool"], "completed", progress=100, output="Command executed successfully.")
                        else:
                            broadcast_tool_event(tool_data["tool"], "failed", progress=100, output="Execution failed.")
                    except Exception:
                        pass

                    final_msg = tool_data["success_msg"] if res.get("success") else tool_data["error_msg"]
                    emit_ui_msg(final_msg)
                    asyncio.run(self.tts.speak(final_msg))
                else:
                    msg = str(cmd_reply)
                    emit_ui_msg(msg)
                    logger.info(f"[TTS][{req_id}] Speaking command output...")
                    asyncio.run(self.tts.speak(msg))
            else:
                self.state_manager.transition_to(AssistantState.THINKING, "AI Processing Text")
                ai_reply = asyncio.run(self.brain.generate_response(user_text))
                clean_reply = re.sub(r"\[Emotion:\s*[A-Za-z]+\]", "", ai_reply).strip()
                if self.ui and hasattr(self.ui, 'subtitle_signal'):
                    self.ui.subtitle_signal.emit(clean_reply)
                if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                    self.ui.dashboard_window.send_chat_message("ai", clean_reply)
                try:
                    from admin_panel.server import broadcast_chat_message
                    broadcast_chat_message("ai", clean_reply)
                except Exception:
                    pass
                logger.info(f"[TTS][{req_id}] Speaking AI text response...")
                asyncio.run(self.tts.speak(clean_reply))

        except Exception as e:
            logger.error(f"[ERROR][{req_id}] Text command error: {e}")
            self.state_manager.transition_to(AssistantState.ERROR, str(e))
        finally:
            elapsed_ms = int((time.time() - t_start) * 1000)
            logger.info(f"[METRIC][{req_id}] Text Command Total Duration: {elapsed_ms}ms")
            self.state_manager.transition_to(AssistantState.IDLE, "Text Command Done")
            import gc
            gc.collect()

    def stop(self):
        """Clean shutdown of all pipelines and threads."""
        logger.info("[PIPELINE] Stopping UGI Pipeline Manager...")
        self.is_running = False
        self.wakeword.stop()
        self.tts.stop()
        self.executor.shutdown(wait=False)

    # API Aliases for P4 Requirements
    def start_assistant(self):
        self.start()

    def stop_assistant(self):
        self.stop()

    def pause_assistant(self):
        self.wakeword.pause()

    def resume_assistant(self):
        self.wakeword.resume()
