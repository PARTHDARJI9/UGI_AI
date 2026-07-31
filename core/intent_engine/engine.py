import json
import os
import re
from typing import Dict, Any, Optional, Tuple

class IntentEngine:
    def __init__(self, config_path: str = None):
        if not config_path:
            # Default to intents.json in the same directory
            config_path = os.path.join(os.path.dirname(__file__), "intents.json")
            
        self.intents = {}
        self._load_intents(config_path)

    def _load_intents(self, config_path: str):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.intents = data.get("intents", {})
        except Exception as e:
            print(f"[IntentEngine] Error loading intents: {e}")

    def parse(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Parses text and returns the best matching intent and extracted entities.
        Returns None if no intent is matched confidently.
        """
        text_lower = text.lower().strip()
        
        # Strip wake words
        wake_words = ["hey ugi", "hi ugi", "ugi", "hey jarvis", "hi jarvis", "jarvis", "hey parth", "parth"]
        for w in wake_words:
            if text_lower.startswith(w):
                text_lower = text_lower.replace(w, "").strip()
                while text_lower and text_lower[0] in [",", ".", "!", "-", " "]:
                    text_lower = text_lower[1:].strip()
                break

        best_intent = None
        extracted_entities = {}

        # 1. Direct regex match check (Highest priority for parameterized commands)
        for intent_name, intent_data in self.intents.items():
            if "regex_extractors" in intent_data:
                for entity_name, patterns in intent_data["regex_extractors"].items():
                    for pattern in patterns:
                        match = re.search(pattern, text_lower)
                        if match:
                            best_intent = intent_name
                            extracted_entities[entity_name] = match.group(1).strip()
                            # Clean the entity for common cases
                            extracted_entities[entity_name] = self._clean_entity(extracted_entities[entity_name])
                            return {"intent": best_intent, "entities": extracted_entities}

        # 2. Substring/phrase match check with word boundaries
        for intent_name, intent_data in self.intents.items():
            phrases = intent_data.get("phrases", [])
            for p in phrases:
                # Use word boundaries for alphabetic strings to avoid false matches
                # For unicode/Gujarati, \b might not work perfectly, so we do space checks or \b
                pattern = r'(?:\b|\s|^)' + re.escape(p) + r'(?:\b|\s|$)'
                if re.search(pattern, text_lower):
                    best_intent = intent_name
                    return {"intent": best_intent, "entities": {}}

        return None

    def _clean_entity(self, text: str) -> str:
        """Cleans up extracted entity strings based on known stop words."""
        clean_words = ["mari", "maru", "maro", "folder", "file", "મારી", "મારું", "મારો", "ફાઈલ", "ફોલ્ડર", "?"]
        for w in clean_words:
            text = text.replace(w + " ", " ").replace(" " + w, " ")
            if text == w:
                text = ""
        
        # Specific cleanup for youtube
        yt_stop_words = ["play", "on youtube", "youtube", "par", "vagad", "vagaad", "લગાવ", "વગાડ", "યુટ્યુબ", "પર"]
        for w in yt_stop_words:
            text = text.replace(w + " ", " ").replace(" " + w, " ")
            
        return text.strip()

# Singleton instance
intent_engine = IntentEngine()
