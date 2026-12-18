from memory.db_manager import db
from logs.logger import logger
import threading
import time
import math
import asyncio
import json

class MemoryEngine:
    def __init__(self):
        self.MAX_CONTEXT_TOKENS = 4000 # Roughly 16k chars

    def _calculate_relevance(self, query: str, text: str) -> float:
        """
        Simple BM25-like keyword relevance scoring to prune irrelevant memories.
        In an advanced implementation, this would use local embeddings.
        """
        if not query or not text:
            return 0.0
        query_words = set(query.lower().split())
        text_lower = text.lower()
        score = 0.0
        for word in query_words:
            if len(word) > 3 and word in text_lower:
                score += 1.0
        return score

    def fetch_context(self, user_prompt: str) -> str:
        """
        Gathers intelligent context from all memory sources in a 3-Tier system:
        Tier 1: Short-Term (Recent Conversation)
        Tier 2: Project-Specific (Active Work context)
        Tier 3: Long-Term Global (Semantic Knowledge & Facts)
        """
        context_parts = []
        current_length = 0
        
        # Tier 3: Long-Term Global (Preferences & Top Facts)
        prefs = db.get_all_preferences()
        if prefs:
            pref_str = "[TIER 3: PREFERENCES]\n" + "\n".join([f"- {k}: {v}" for k, v in prefs.items()])
            context_parts.append(pref_str)
            current_length += len(pref_str)
            
        facts = db.get_top_facts(limit=5)
        if facts:
            fact_str = "[TIER 3: GLOBAL FACTS]\n" + "\n".join([f"- {f}" for f in facts])
            context_parts.append(fact_str)
            current_length += len(fact_str)
            
        # Tier 3: Lightweight Global Facts (BM25 Keyword Match)
        all_facts = db.get_all_facts()
        if all_facts:
            relevant_facts = []
            for fact in all_facts:
                score = self._calculate_relevance(user_prompt, fact)
                if score > 0:
                    relevant_facts.append((score, fact))
            
            # Sort by score descending
            relevant_facts.sort(key=lambda x: x[0], reverse=True)
            
            if relevant_facts:
                fact_str = "[TIER 3: RELEVANT MEMORIES]\n" + "\n".join([f"- {f[1]}" for f in relevant_facts[:5]])
                context_parts.append(fact_str)
                current_length += len(fact_str)

        # Tier 2: Project-Specific Memory (Filtered by Relevance)
        projects = db.get_recent_projects(limit=5)
        if projects:
            relevant_projects = []
            for name, data in projects.items():
                score = self._calculate_relevance(user_prompt, name)
                # Boost active projects
                if data["status"] == "active": score += 0.5
                relevant_projects.append((score, name, data))
                
            relevant_projects.sort(key=lambda x: x[0], reverse=True)
            
            proj_lines = []
            for score, name, data in relevant_projects[:3]:
                proj_lines.append(f"- {name} (Path: {data['path']}, Status: {data['status']}) [Relevance: {score}]")
                
            if proj_lines:
                proj_str = "[TIER 2: ACTIVE PROJECTS]\n" + "\n".join(proj_lines)
                context_parts.append(proj_str)
                current_length += len(proj_str)

        # Tier 1: Short-Term Memory (Pruned if too long)
        history = db.get_recent_history(limit=10)
        if history:
            hist_lines = []
            for msg in history:
                hist_lines.append(f"{msg['role'].capitalize()}: {msg['content']}")
            
            hist_str = "[TIER 1: RECENT CONVERSATION]\n" + "\n".join(hist_lines)
            
            # Prune if exceeding context window
            if current_length + len(hist_str) > self.MAX_CONTEXT_TOKENS * 4:
                logger.warning("[MemoryEngine] Context limit approaching. Truncating short-term history.")
                hist_str = hist_str[-(self.MAX_CONTEXT_TOKENS * 4 - current_length):]
                
            context_parts.append(hist_str)

        return "\n\n".join(context_parts)

    async def extract_and_store_background(self, user_text: str, ai_reply: str):
        """
        Background task that evaluates the conversation and updates structured memory
        using LLM extraction, then inserts it into ChromaDB.
        """
        # Save to short term memory (SQLite)
        db.add_message("user", user_text)
        db.add_message("assistant", ai_reply)
        
        try:
            from core.model_router.router import model_router
            
            system_prompt = (
                "You are an intelligent memory extractor for an AI assistant. "
                "Analyze the user's message. If the user states a concrete fact about themselves, "
                "their preferences, their job, or a project they are working on, extract it. "
                "Return a JSON list of strings, e.g. [\"User's favorite language is Python\"]. "
                "If there is nothing important to remember long-term, return []."
            )
            
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_text}
            ]
            
            # Use 'fast' model for background extraction to save cost/time
            response_obj, reply_text = await model_router.generate_async(messages, complexity="fast")
            
            if reply_text:
                import re
                # Try to extract a JSON list using regex
                match = re.search(r'\[.*\]', reply_text, re.DOTALL)
                if match:
                    clean_text = match.group(0)
                    try:
                        facts = json.loads(clean_text)
                        if isinstance(facts, list):
                            for fact in facts:
                                if isinstance(fact, str) and len(fact) > 5:
                                    # Add directly to SQLite database
                                    db.save_fact(fact)
                    except Exception as parse_e:
                        logger.error(f"[MemoryEngine] JSON Parse failed: {parse_e}")
                            
        except Exception as e:
            logger.error(f"[MemoryEngine] LLM Extraction failed: {e}")

    def schedule_background_extraction(self, user_text: str, ai_reply: str):
        """Safely dispatches background memory extraction in a standalone daemon thread."""
        def _runner():
            try:
                asyncio.run(self.extract_and_store_background(user_text, ai_reply))
            except Exception as e:
                logger.error(f"[MemoryEngine] Background extraction runner failed: {e}")
        threading.Thread(target=_runner, daemon=True, name="MemoryExtractionWorker").start()

memory_engine = MemoryEngine()
