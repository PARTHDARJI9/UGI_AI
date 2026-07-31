import enum
import asyncio
from logs.logger import logger

class AssistantState(enum.Enum):
    IDLE = 1
    WAKE_DETECTED = 2
    LISTENING = 3
    THINKING = 4
    SPEAKING = 5
    INTERRUPTED = 6
    WAITING_CONFIRMATION = 7

class PersonaMode(enum.Enum):
    NORMAL = 1
    STEALTH = 2
    DEVELOPER = 3
    FOCUS = 4
    ALERT = 5

class StateManager:
    def __init__(self):
        self.current_state = AssistantState.IDLE
        self.current_persona = PersonaMode.NORMAL
        self._state_callbacks = []
        self._persona_callbacks = []
        self.pending_sandbox_command = None
        
        # For cross-thread interruption signaling
        self.interrupted_flag = False

    def register_callback(self, callback):
        self._state_callbacks.append(callback)

    def transition_to(self, new_state: AssistantState):
        logger.info(f"State transition: {self.current_state.name} -> {new_state.name}")
        self.current_state = new_state
        
        if new_state == AssistantState.INTERRUPTED:
            self.interrupted_flag = True
        elif new_state == AssistantState.IDLE:
            self.interrupted_flag = False

        # Notify callbacks (UI updates etc)
        for cb in self._state_callbacks:
            try:
                cb(new_state)
            except Exception as e:
                logger.error(f"Error in state callback: {e}")

    def register_persona_callback(self, callback):
        self._persona_callbacks.append(callback)
        
    def set_persona_mode(self, new_mode: PersonaMode):
        if self.current_persona != new_mode:
            logger.info(f"Persona transition: {self.current_persona.name} -> {new_mode.name}")
            self.current_persona = new_mode
            
            for cb in self._persona_callbacks:
                try:
                    cb(new_mode)
                except Exception as e:
                    logger.error(f"Error in persona callback: {e}")

    def is_interrupted(self) -> bool:
        return self.interrupted_flag
