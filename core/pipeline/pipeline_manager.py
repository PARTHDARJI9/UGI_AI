import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor

from core.pipeline.state_manager import StateManager, AssistantState
from core.pipeline.audio_queue import AudioQueueSystem
from logs.logger import logger
import re
import json
import re
import json

class PipelineManager:
    def __init__(self, ui_window=None, orb_indicator=None):
        self.ui = ui_window
        self.orb = orb_indicator
        self.state_manager = StateManager()
        self.audio_queue = AudioQueueSystem()
        self.executor = ThreadPoolExecutor(max_workers=3)
        
        # Register UI callbacks
        if self.ui:
            self.state_manager.register_callback(self.ui.on_state_changed)
            if hasattr(self.ui, 'on_persona_changed'):
                self.state_manager.register_persona_callback(self.ui.on_persona_changed)
            
        logger.info("Initializing Pipeline Modules...")
        
        # Lazy imports to dramatically speed up startup time
        from voice.stt_engine import StreamingSTT
        from voice.tts_engine import StreamingTTS
        from core.ai_engine.ai_engine import AIBrain
        from core.wakeword.wakeword_engine import WakeWordEngine
        from core.vision.proactive_observer import ProactiveObserver
        from core.vision.posture_monitor import PostureMonitor
        from core.vision.face_security import FaceSecurityManager
        
        self.stt = StreamingSTT(self.state_manager, self.audio_queue)
        self.tts = StreamingTTS(self.state_manager, self.audio_queue)
        
        # Link Reminder System to TTS
        from core.scheduler.reminder_system import reminder_system
        reminder_system.register_tts_callback(self.tts.speak)
        
        from config.settings import settings
        
        self.brain = AIBrain(self.state_manager)
        self.wakeword = WakeWordEngine()
        
        if settings.ENABLE_GHOSTING:
            self.proactive_observer = ProactiveObserver(self, interval=60)
        else:
            self.proactive_observer = None
            
        if settings.ENABLE_VISION:
            self.posture_monitor = PostureMonitor(self, interval=900)
        else:
            self.posture_monitor = None
            
        if getattr(settings, 'ENABLE_FACE_AUTH', False):
            self.face_security = FaceSecurityManager.get_instance()
        else:
            self.face_security = None

    def start(self):
        """Starts the pipeline listening loop."""
        logger.info("Pipeline starting...")
        
        # Speak dynamic predictive routine greeting when system boots up
        from core.ai_engine.routine_predictor import RoutinePredictor
        
        def speak_greeting():
            try:
                greeting = RoutinePredictor.get_greeting()
                # Transition will happen right before audio plays in TTS engine
                asyncio.run(self.tts.speak(greeting))
            except Exception as e:
                logger.error(f"Error in startup greeting: {e}")
                
        threading.Thread(target=speak_greeting, daemon=True).start()
        
        # Start Offline Mobile Remote Server
        try:
            from api.mobile_server import start_mobile_server
            start_mobile_server(self)
        except Exception as e:
            logger.error(f"Failed to start Mobile Server: {e}")
        
        from config.settings import settings
        if settings.ENABLE_ALWAYS_ON:
            self.wakeword.start_listening(self.on_wake_word_detected)
        else:
            logger.info("Always-on listening is DISABLED in settings.")
            
        if self.proactive_observer:
            self.proactive_observer.start()
        if self.posture_monitor:
            self.posture_monitor.start()
        if hasattr(self, 'face_security'):
            self.face_security.start()

    def on_wake_word_detected(self):
        """Triggered by Porcupine in background thread. Safely transitions state."""
        
        if self.state_manager.current_state in [AssistantState.LISTENING, AssistantState.THINKING]:
            return # Ignore if already processing
            
        # If currently speaking, this acts as an interrupt!
        if self.state_manager.current_state == AssistantState.SPEAKING:
            logger.info("Interrupt detected! Halting TTS...")
            self.state_manager.transition_to(AssistantState.INTERRUPTED)
            # Sleep briefly to let audio stream close
            import time; time.sleep(0.5)

        # Transition to Listening state (This will automatically trigger orb.show_orb via callback)
        self.state_manager.transition_to(AssistantState.LISTENING)
        
        # Play ding sound to acknowledge wake word
        import os
        if os.path.exists("ding.wav"):
            import pygame
            try:
                if not pygame.mixer.get_init():
                    pygame.mixer.init()
                sound = pygame.mixer.Sound("ding.wav")
                sound.play()
            except Exception as e:
                logger.error(f"Failed to play ding sound: {e}")
        
        # Fire off the async pipeline in a new event loop for this interaction
        # (This runs in the WakeWordThread, so we block it intentionally until the interaction is over, 
        # but since we want to allow re-triggering for interrupts, we spin it off to our pool)
        self.executor.submit(self._run_interaction_cycle)

    def _run_interaction_cycle(self):
        """Executes the STT -> AI -> TTS cycle asynchronously."""
        try:
            # Transition to Listening state for actual command
            self.state_manager.transition_to(AssistantState.LISTENING)

            # 3. Speech to Text
            # Stop wakeword engine temporarily to free the microphone for STT
            self.wakeword.stop()
            user_text = self.stt.listen_and_transcribe()
            self.wakeword.start_listening(self.on_wake_word_detected)
            
            if not user_text or not str(user_text).strip() or self.state_manager.is_interrupted():
                self.state_manager.transition_to(AssistantState.IDLE)
                return

            if user_text == "[VOICE_REJECTED]":
                logger.warning("Pipeline caught VOICE_REJECTED signal.")
                self.state_manager.transition_to(AssistantState.SPEAKING)
                if self.ui and hasattr(self.ui, 'subtitle_label'):
                    self.ui.subtitle_label.setText("[Voice Unrecognized]")
                asyncio.run(self.tts.speak("માફ કરજો, મેં તમારો અવાજ ઓળખ્યો નથી. હું માત્ર મારા માલિકના કમાન્ડ સાંભળું છું."))
                self.state_manager.transition_to(AssistantState.IDLE)
                return

            # --- Forward User's transcribed text to Dashboard ---
            if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                self.ui.dashboard_window.send_chat_message("user", str(user_text).strip())

            # --- AGENT INTERCEPT ---
            agent_triggers = ["research", "analyze website", "generate report", "search and summarize"]
            if any(t in user_text.lower() for t in agent_triggers):
                self.state_manager.transition_to(AssistantState.THINKING)
                if self.ui and hasattr(self.ui, 'subtitle_label'):
                    self.ui.subtitle_label.setText("Agent starting research...")
                if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                    self.ui.dashboard_window.send_chat_message("ai", "Starting autonomous research...")
                
                from core.agent.agent_manager import AgentManager
                class LLMAdapter:
                    def generate(self, messages):
                        import openai
                        from config.settings import settings
                        client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
                        resp = client.chat.completions.create(
                            model="gpt-4o-mini",
                            messages=messages,
                            temperature=0.4
                        )
                        return resp.choices[0].message.content
                
                try:
                    agent = AgentManager(LLMAdapter())
                    agent_reply = agent.execute_task(user_text)
                except Exception as e:
                    agent_reply = f"Agent encountered an error: {e}"
                
                if self.ui and hasattr(self.ui, 'subtitle_signal'):
                    self.ui.subtitle_signal.emit(str(agent_reply))
                if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                    self.ui.dashboard_window.send_chat_message("ai", str(agent_reply))
                    
                # Transition happens inside tts.speak
                asyncio.run(self.tts.speak("I have finished the research task."))
                self.state_manager.transition_to(AssistantState.IDLE)
                return

            # --- OFFLINE COMMAND ROUTER (Pre-AI Execution) ---
            from core.ai_engine.command_router import CommandRouter
            offline_reply = CommandRouter.process_offline_command(user_text, self.state_manager)
            
            if offline_reply:
                from memory.memory_engine import memory_engine
                memory_engine.extract_and_store_background(user_text, offline_reply)
                
                self.state_manager.transition_to(AssistantState.SPEAKING)
                if self.ui and hasattr(self.ui, 'subtitle_signal'):
                    self.ui.subtitle_signal.emit(user_text + "\n" + offline_reply)
                if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                    self.ui.dashboard_window.send_chat_message("ai", offline_reply)
                    
                # Transition happens inside tts.speak
                asyncio.run(self.tts.speak(offline_reply))
            else:
                # 2. AI Brain Processing
                self.state_manager.transition_to(AssistantState.THINKING)
                
                if self.ui and hasattr(self.ui, 'subtitle_signal'):
                    self.ui.subtitle_signal.emit(user_text)

                ai_reply = asyncio.run(self.brain.generate_response(user_text))
                
                if self.state_manager.is_interrupted():
                    self.state_manager.transition_to(AssistantState.IDLE)
                    return
                    
                # Extract Emotion Tag
                emotion_state = "neutral"
                emotion_match = re.search(r"\[Emotion:\s*([A-Za-z]+)\]", ai_reply, re.IGNORECASE)
                if emotion_match:
                    emotion_state = emotion_match.group(1).lower()
                    ai_reply = re.sub(r"\[Emotion:\s*[A-Za-z]+\]", "", ai_reply).strip()
                    
                    # Sync specific emotion state to digital human
                    if self.ui and hasattr(self.ui, 'udp_sock'):
                        try:
                            packet = json.dumps({"type": "emotion", "state": emotion_state}).encode()
                            self.ui.udp_sock.sendto(packet, self.ui.dh_address)
                        except: pass
                    
                # Note: Tool calls (OS control) are now executed internally within brain.generate_response
                if self.ui and hasattr(self.ui, 'subtitle_signal'):
                    self.ui.subtitle_signal.emit(ai_reply)
                if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                    self.ui.dashboard_window.send_chat_message("ai", ai_reply)

                # 3. TTS Playback
                # Transition to SPEAKING happens inside tts.speak just before audio plays to sync lips
                asyncio.run(self.tts.speak(ai_reply))
            
        except Exception as e:
            logger.error(f"Error in interaction cycle: {e}")
            try:
                self.state_manager.transition_to(AssistantState.SPEAKING)
                asyncio.run(self.tts.speak("માફ કરજો, સિસ્ટમમાં પ્રોબ્લેમ આવ્યો છે."))
            except: pass
        finally:
            if self.state_manager.current_state != AssistantState.INTERRUPTED:
                self.state_manager.transition_to(AssistantState.IDLE)
            from core.utils.memory_manager import MemoryManager
            MemoryManager.aggressive_cleanup()

    def process_text_command(self, text: str):
        """Processes a text command bypassing STT."""
        if not text.strip():
            return
            
        logger.info(f"Processing Text Command: {text}")
        self.executor.submit(self._run_text_interaction_cycle, text)
        
    def _run_text_interaction_cycle(self, user_text: str):
        """Executes the AI -> TTS cycle for text commands."""
        try:
            # --- AGENT INTERCEPT ---
            agent_triggers = ["research", "analyze website", "generate report", "search and summarize"]
            if any(t in user_text.lower() for t in agent_triggers):
                self.state_manager.transition_to(AssistantState.THINKING)
                if self.ui and hasattr(self.ui, 'subtitle_label'):
                    self.ui.subtitle_label.setText("Agent starting research...")
                if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                    self.ui.dashboard_window.send_chat_message("ai", "Starting autonomous research...")
                
                from core.agent.agent_manager import AgentManager
                class LLMAdapter:
                    def generate(self, messages):
                        import openai
                        from config.settings import settings
                        client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
                        resp = client.chat.completions.create(
                            model="gpt-4o-mini",
                            messages=messages,
                            temperature=0.4
                        )
                        return resp.choices[0].message.content
                
                try:
                    agent = AgentManager(LLMAdapter())
                    agent_reply = agent.execute_task(user_text)
                except Exception as e:
                    agent_reply = f"Agent encountered an error: {e}"
                
                if self.ui and hasattr(self.ui, 'subtitle_signal'):
                    self.ui.subtitle_signal.emit(str(agent_reply))
                if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                    self.ui.dashboard_window.send_chat_message("ai", str(agent_reply))
                    
                # Transition happens inside tts.speak
                asyncio.run(self.tts.speak("I have finished the research task."))
                self.state_manager.transition_to(AssistantState.IDLE)
                return

            from core.ai_engine.command_router import CommandRouter
            offline_reply = CommandRouter.process_offline_command(user_text, self.state_manager)
            
            if offline_reply:
                from memory.memory_engine import memory_engine
                memory_engine.extract_and_store_background(user_text, offline_reply)
                
                if self.ui and hasattr(self.ui, 'subtitle_signal'):
                    self.ui.subtitle_signal.emit(user_text + "\n" + offline_reply)
                if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                    self.ui.dashboard_window.send_chat_message("ai", offline_reply)
                    
                # Transition happens inside tts.speak
                asyncio.run(self.tts.speak(offline_reply))
            else:
                self.state_manager.transition_to(AssistantState.THINKING)
                
                if self.ui and hasattr(self.ui, 'subtitle_signal'):
                    self.ui.subtitle_signal.emit(user_text)

                ai_reply = asyncio.run(self.brain.generate_response(user_text))
                
                if self.state_manager.is_interrupted():
                    self.state_manager.transition_to(AssistantState.IDLE)
                    return
                    
                # Extract Emotion Tag
                emotion_state = "neutral"
                emotion_match = re.search(r"\[Emotion:\s*([A-Za-z]+)\]", ai_reply, re.IGNORECASE)
                if emotion_match:
                    emotion_state = emotion_match.group(1).lower()
                    ai_reply = re.sub(r"\[Emotion:\s*[A-Za-z]+\]", "", ai_reply).strip()
                    
                    if self.ui and hasattr(self.ui, 'udp_sock'):
                        try:
                            packet = json.dumps({"type": "emotion", "state": emotion_state}).encode()
                            self.ui.udp_sock.sendto(packet, self.ui.dh_address)
                        except: pass
                    
                if self.ui and hasattr(self.ui, 'subtitle_signal'):
                    self.ui.subtitle_signal.emit(ai_reply)
                if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                    self.ui.dashboard_window.send_chat_message("ai", ai_reply)

                # Transition happens inside tts.speak to perfectly sync lips
                asyncio.run(self.tts.speak(ai_reply))
            
        except Exception as e:
            logger.error(f"Error in text interaction cycle: {e}")
            try:
                self.state_manager.transition_to(AssistantState.SPEAKING)
                asyncio.run(self.tts.speak("માફ કરજો, સિસ્ટમમાં પ્રોબ્લેમ આવ્યો છે."))
            except: pass
        finally:
            if self.state_manager.current_state != AssistantState.INTERRUPTED:
                self.state_manager.transition_to(AssistantState.IDLE)
            from core.utils.memory_manager import MemoryManager
            MemoryManager.aggressive_cleanup()

    def spawn_background_agent(self, task: str):
        """Spawns an autonomous background agent to complete a task."""
        logger.info(f"Spawning background agent for task: {task}")
        self.executor.submit(self._run_background_agent, task)
        
    def _run_background_agent(self, task: str):
        """Runs the background agent and streams logs back to the UI."""
        from core.agent.agent_manager import AgentManager
        import logging
        
        agent_logger = logging.getLogger("ugi_core.agent.manager")
        
        class UILogHandler(logging.Handler):
            def __init__(self, ui):
                super().__init__()
                self.ui = ui
            def emit(self, record):
                msg = self.format(record)
                if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                    self.ui.dashboard_window.bridge.terminal_log_received.emit(f"[AGENT] {msg}")

        ui_handler = UILogHandler(self.ui)
        ui_handler.setFormatter(logging.Formatter('%(message)s'))
        agent_logger.addHandler(ui_handler)
        
        try:
            class LLMAdapter:
                def generate(self, messages):
                    import openai
                    from config.settings import settings
                    client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
                    resp = client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=messages,
                        temperature=0.4
                    )
                    return resp.choices[0].message.content
            
            if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                self.ui.dashboard_window.bridge.terminal_log_received.emit(f"[AGENT] Initializing task: {task}")
                
            agent = AgentManager(LLMAdapter())
            agent_reply = agent.execute_task(task)
            
            if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                self.ui.dashboard_window.bridge.terminal_log_received.emit(f"[AGENT] Task Complete. Result: {agent_reply}")
                self.ui.dashboard_window.send_chat_message("ai", f"<b>Background Agent Finished:</b><br>{task}<br><br>{agent_reply}")
                
        except Exception as e:
            logger.error(f"Background Agent Error: {e}")
            if self.ui and hasattr(self.ui, 'dashboard_window') and self.ui.dashboard_window:
                self.ui.dashboard_window.bridge.terminal_log_received.emit(f"[AGENT ERROR] {e}")
        finally:
            agent_logger.removeHandler(ui_handler)

    def stop(self):
        """Cleanly stops all pipeline components."""
        logger.info("Stopping PipelineManager...")
        if hasattr(self, 'wakeword'):
            self.wakeword.stop()
        if hasattr(self, 'stt'):
            self.stt.stop()
        if hasattr(self, 'proactive_observer') and self.proactive_observer:
            self.proactive_observer.stop()
        if hasattr(self, 'posture_monitor') and self.posture_monitor:
            self.posture_monitor.stop()
        if hasattr(self, 'face_security') and self.face_security:
            self.face_security.stop()
        logger.info("PipelineManager stopped.")
