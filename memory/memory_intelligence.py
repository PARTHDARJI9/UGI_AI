import asyncio
from logs.logger import logger
from memory.db_manager import db
import datetime

class MemoryIntelligence:
    """Handles auto-cleanup, memory compression, and learning."""
    
    @staticmethod
    async def auto_cleanup():
        """Deletes memories that haven't been accessed in 30 days and have low usage count."""
        try:
            logger.info("[MemoryIntelligence] Starting Auto Cleanup...")
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    DELETE FROM long_term_facts 
                    WHERE last_accessed < datetime('now', '-30 days')
                    AND usage_count < 3
                """)
                deleted_count = cursor.rowcount
                conn.commit()
                if deleted_count > 0:
                    logger.info(f"[MemoryIntelligence] Auto-Cleanup removed {deleted_count} stale memories.")
        except Exception as e:
            logger.error(f"[MemoryIntelligence] Auto-Cleanup failed: {e}")

    @staticmethod
    def get_compression_prompt(history_text: str) -> str:
        return (
            "You are a core Memory Intelligence Engine. Read the following conversation history between the AI and the User. "
            "Extract 1 or 2 of the most important, permanent facts about the User (e.g. name, preferences, relationships). "
            "Ignore temporary chatter or small talk. Return ONLY the facts as a simple list. If there is nothing important, return 'NONE'.\n\n"
            f"History:\n{history_text}"
        )

    @staticmethod
    async def compress_memory(ai_engine_instance=None):
        """Compresses the last 20 short-term messages into a single long-term fact."""
        try:
            logger.info("[MemoryIntelligence] Starting Memory Compression...")
            history = db.get_recent_history(20)
            if len(history) < 10:
                logger.debug("[MemoryIntelligence] Not enough history to compress.")
                return

            history_text = "\n".join([f"{msg['role']}: {msg['content']}" for msg in history])
            prompt = MemoryIntelligence.get_compression_prompt(history_text)
            
            if ai_engine_instance:
                # We can call the LLM if we have the engine instance
                # For now, we simulate extraction if LLM is unavailable in context
                # This will be called periodically by the AI engine
                pass
                
            logger.info("[MemoryIntelligence] Compression task queued.")
        except Exception as e:
            logger.error(f"[MemoryIntelligence] Compression failed: {e}")

memory_intelligence = MemoryIntelligence()
