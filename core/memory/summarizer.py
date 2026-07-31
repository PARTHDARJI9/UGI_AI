import os
import asyncio
from datetime import datetime
from logs.logger import logger
from memory.db_manager import db

async def summarize_daily_memory_async():
    """Asynchronous function to summarize memory and save to long-term notes."""
    try:
        # 1. Fetch short-term history
        history = db.get_recent_history(limit=100)
        if not history or len(history) < 3:
            logger.info("Not enough conversation history to summarize today.")
            return

        # 2. Format the chat logs
        chat_log = ""
        for msg in history:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            chat_log += f"{role.upper()}: {content}\n"

        logger.info("Starting Smart Memory Summarization...")

        # 3. Create prompt for LLM
        system_prompt = (
            "You are a memory summarizer for an AI assistant named UGI. "
            "Read the following chat logs and extract ONLY the most important facts, user preferences, "
            "and pending tasks. Ignore small talk. Format the output as a concise bulleted list in Gujarati or English."
        )

        # 4. Initialize LLM Client
        use_ollama = os.getenv("USE_OLLAMA", "False").lower() in ("true", "1", "yes")
        summary_result = ""

        if not use_ollama and os.getenv("OPENAI_API_KEY"):
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            response = await client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": chat_log}
                ],
                max_tokens=300,
                temperature=0.3
            )
            summary_result = response.choices[0].message.content.strip()
        else:
            # Offline Ollama fallback
            import aiohttp
            import json
            ollama_url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
            ollama_model = os.getenv("OLLAMA_MODEL", "llama3")
            
            prompt = f"{system_prompt}\n\nChat Logs:\n{chat_log}\n\nSummary:"
            
            async with aiohttp.ClientSession() as session:
                async with session.post(ollama_url, json={
                    "model": ollama_model,
                    "prompt": prompt,
                    "stream": False
                }) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        summary_result = data.get("response", "").strip()

        if summary_result:
            # 5. Save the summary to notes/long-term memory
            date_str = datetime.now().strftime("%Y-%m-%d")
            db.save_note(f"Chat Summary: {date_str}", summary_result)
            logger.info(f"Memory Summarization Complete. Saved Note: Chat Summary: {date_str}")

            # 6. Clear the short-term history to free up RAM/Disk
            db.clear_history()
        else:
            logger.warning("Memory Summarization failed to generate a result.")

    except Exception as e:
        logger.error(f"Error during smart memory summarization: {e}")

def run_memory_summarization():
    """Wrapper to run the async summarization function synchronously for APScheduler."""
    asyncio.run(summarize_daily_memory_async())

if __name__ == "__main__":
    # For manual testing
    run_memory_summarization()
