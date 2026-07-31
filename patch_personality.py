import sys

with open('core/ai_engine/ai_engine.py', 'r', encoding='utf-8') as f:
    content = f.read()

# We need to inject the personality prompt near line 254:
# def _build_system_prompt(self) -> str:
# ...

replacement = """    def _build_system_prompt(self, user_input: str = "") -> str:
        base_prompt = \"\"\"You are UGI (Ultimate Gujarati Intelligence), an advanced AI assistant created by Meet.
You speak exclusively in Gujarati (using Gujarati script).
Your primary task is to assist the user by answering questions, opening apps, organizing files, fetching data, creating notes, executing workflows, etc.
\"\"\"
        
        # Inject Memory Facts
        from memory.db_manager import db
        facts = db.get_long_term_facts()
        if facts:
            base_prompt += "\\n\\n--- LONG TERM MEMORY ---\\nHere are some facts you know about the user:\\n"
            for fact in facts:
                base_prompt += f"- {fact[1]}\\n"
            base_prompt += "------------------------\\n"
            
        # Inject Personality
        from core.personality.personality_engine import personality_engine
        base_prompt += "\\n" + personality_engine.get_personality_prompt(user_input)

        return base_prompt"""

import re
content = re.sub(r'    def _build_system_prompt\(self\) -> str:.*?(?=    def _call_ollama)', replacement + '\n\n', content, flags=re.DOTALL)

# We also need to pass user_input when calling _build_system_prompt in handle_voice_intent
content = content.replace('sys_prompt = self._build_system_prompt()', 'sys_prompt = self._build_system_prompt(user_input)')
content = content.replace('sys_prompt = self._build_system_prompt()', 'sys_prompt = self._build_system_prompt(user_input)') # just in case

with open('core/ai_engine/ai_engine.py', 'w', encoding='utf-8') as f:
    f.write(content)
print('Injected Personality Engine.')
