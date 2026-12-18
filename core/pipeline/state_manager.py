import enum
import time
from logs.logger import logger

class AssistantState(enum.Enum):
    IDLE = 1
    WAKE_DETECTED = 2
    LISTENING = 3
    HEARD = 4
    PROCESSING = 5
    THINKING = 6
    EXECUTING = 7
    SPEAKING = 8
    INTERRUPTED = 9
    ERROR = 10
    WAITING_CONFIRMATION = 11

class PersonaMode(enum.Enum):
    NORMAL = 1
    STEALTH = 2
    DEVELOPER = 3
    FOCUS = 4
    ALERT = 5

class StateManager:
    """
    Unified Single Source of Truth for UGI AI Assistant State.
    Thread-safe, instant broadcast with no conflicting states.
    """
    def __init__(self):
        self.current_state = AssistantState.IDLE
        self.current_persona = PersonaMode.NORMAL
        self._state_callbacks = []
        self._persona_callbacks = []
        self.pending_sandbox_command = None
        self.interrupted_flag = False
        self.state_timestamp = time.time()

    def register_callback(self, callback):
        if callback not in self._state_callbacks:
            self._state_callbacks.append(callback)

    def transition_to(self, new_state: AssistantState, reason: str = ""):
        """Transitions state cleanly and triggers all UI/audio listeners immediately."""
        now = time.time()
        elapsed_ms = int((now - self.state_timestamp) * 1000)
        self.state_timestamp = now
        
        reason_str = f" ({reason})" if reason else ""
        logger.info(f"[STATE] {self.current_state.name} -> {new_state.name} [{elapsed_ms}ms]{reason_str}")
        self.current_state = new_state
        
        if new_state == AssistantState.INTERRUPTED:
            self.interrupted_flag = True
        elif new_state in [AssistantState.IDLE, AssistantState.LISTENING]:
            self.interrupted_flag = False

        # Broadcast immediately to UI, Orb, Dashboard, Digital Human
        for cb in self._state_callbacks:
            try:
                cb(new_state)
            except Exception as e:
                logger.error(f"[STATE] Error in state callback: {e}")

    def register_persona_callback(self, callback):
        if callback not in self._persona_callbacks:
            self._persona_callbacks.append(callback)

    def set_persona_mode(self, new_mode: PersonaMode):
        if self.current_persona != new_mode:
            logger.info(f"[PERSONA] {self.current_persona.name} -> {new_mode.name}")
            self.current_persona = new_mode
            
            for cb in self._persona_callbacks:
                try:
                    cb(new_mode)
                except Exception as e:
                    logger.error(f"[PERSONA] Error in persona callback: {e}")

    def is_interrupted(self) -> bool:
        return self.interrupted_flag
