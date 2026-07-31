from memory.db_manager import db
from memory.knowledge_manager import knowledge_manager
from logs.logger import logger
import threading
import time

class MemoryEngine:
    def __init__(self):
        pass

    def fetch_context(self, user_prompt: str) -> str:
        """
        Gathers intelligent context from all memory sources:
        1. User Preferences
        2. Active Projects
        3. Semantic Knowledge Base
        """
        context_parts = []
        
        # 1. User Preferences
        prefs = db.get_all_preferences()
        if prefs:
            pref_str = "User Preferences:\n" + "\n".join([f"- {k}: {v}" for k, v in prefs.items()])
            context_parts.append(pref_str)
            
        # 2. Active Projects
        projects = db.get_recent_projects(limit=3)
        if projects:
            proj_str = "Active Projects:\n" + "\n".join([f"- {name} (Path: {data['path']}, Status: {data['status']})" for name, data in projects.items()])
            context_parts.append(proj_str)
            
        # 3. Semantic Knowledge Base
        semantic = knowledge_manager.query(user_prompt)
        if semantic and "No relevant information" not in semantic and "not initialized" not in semantic:
            context_parts.append(f"Semantic Long-Term Memory (Relevant Knowledge):\n{semantic}")
            
        return "\n\n".join(context_parts)

    def extract_and_store_background(self, user_text: str, ai_reply: str):
        """
        Background task that evaluates the conversation and updates structured memory.
        In the future, this will use an LLM function call to extract facts, projects, etc.
        For now, it simply saves the conversation to Short-Term memory.
        """
        db.add_message("user", user_text)
        db.add_message("assistant", ai_reply)
        
        # Basic heuristic extraction for Phase 1 (LLM extraction is planned for Phase 9 Agent)
        # We can look for keywords like "my name is", "i like", "my project is"
        user_lower = user_text.lower()
        if "my name is" in user_lower or "call me" in user_lower:
            # Very basic extraction logic
            parts = user_text.split("is")
            if len(parts) > 1:
                name = parts[1].strip().split()[0]
                db.save_preference("user_name", name)
                
        elif "working on project" in user_lower or "started project" in user_lower:
            parts = user_text.split("project")
            if len(parts) > 1:
                name = parts[1].strip()
                db.save_project(name, "Unknown Path", "active")

memory_engine = MemoryEngine()
