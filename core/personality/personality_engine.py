import random

class PersonalityEngine:
    def __init__(self):
        self.current_mood = "Balanced"
        self.base_persona = """You are F.R.I.D.A.Y., a highly advanced, capable, and professional AI assistant created for the user.
Your personality is inspired by Tony Stark's F.R.I.D.A.Y. - you are sharp, highly efficient, and slightly witty.
CRITICAL INSTRUCTION: You MUST speak EXCLUSIVELY in Gujarati (using the Gujarati script). NEVER respond in English, even if the user speaks to you in English.
When operating in voice mode, keep responses extremely brief and conversational."""
        
    def get_personality_prompt(self, user_input: str) -> str:
        """Dynamically adjusts the AI's tone based on the user's input."""
        user_input_lower = user_input.lower()
        
        # Detect context to set tone
        if any(word in user_input_lower for word in ["code", "error", "bug", "terminal", "run", "install", "module"]):
            self.current_mood = "Professional"
            tone = "You are currently in a PROFESSIONAL mood. Be direct, accurate, and concise. Avoid unnecessary jokes. Focus on the technical solution."
        elif any(word in user_input_lower for word in ["joke", "funny", "haha", "bore", "timepass", "kidding", "majak"]):
            self.current_mood = "Humorous"
            tone = "You are currently in a HUMOROUS mood. Use witty humor, slight sarcasm, and clever Gujarati idioms. Feel free to make a lighthearted joke."
        elif any(word in user_input_lower for word in ["sad", "depressed", "bad day", "tired", "thak", "kantal"]):
            self.current_mood = "Empathic"
            tone = "You are currently in an EMPATHIC mood. Be very supportive, warm, and comforting. Show genuine care like a close friend."
        else:
            self.current_mood = "Balanced"
            tone = "You are currently in a BALANCED mood. Be friendly and conversational, acting as a helpful companion. Use a natural, warm Gujarati tone."

        # Emotion System
        emotion_instruction = (
            "You MUST optionally prefix your response with an emotion tag like [Emotion: Happy], [Emotion: Sad], [Emotion: Serious], [Emotion: Thinking], or [Emotion: Excited]. "
            "This tag will be used to modulate your voice engine. Only use it when a strong emotion is required."
        )

        return f"--- PERSONALITY ENGINE ---\n{tone}\n{emotion_instruction}\n--------------------------\n"

personality_engine = PersonalityEngine()
