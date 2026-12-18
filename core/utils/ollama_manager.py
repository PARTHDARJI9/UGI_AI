import aiohttp
import asyncio
from logs.logger import logger
from core.config import settings

class OllamaManager:
    """Manages Ollama API interactions for health checks and model management."""
    def __init__(self):
        self.host = settings.get("OLLAMA_HOST", "http://localhost:11434")
        
    async def is_running(self) -> bool:
        """Checks if the Ollama service is reachable."""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(self.host, timeout=3) as resp:
                    return resp.status == 200
        except Exception:
            return False

    async def get_version(self) -> str:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.host}/api/version", timeout=3) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get("version", "unknown")
        except Exception:
            pass
        return "unknown"

    async def list_models(self) -> list:
        """Returns a list of installed models."""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.host}/api/tags", timeout=5) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return [m["name"] for m in data.get("models", [])]
        except Exception as e:
            logger.error(f"[OllamaManager] Failed to list models: {e}")
        return []

    async def pull_model(self, model_name: str, stream_callback=None) -> bool:
        """Pulls a model from the registry."""
        logger.info(f"[OllamaManager] Pulling model {model_name}...")
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.host}/api/pull", 
                    json={"name": model_name, "stream": True},
                    timeout=aiohttp.ClientTimeout(total=None)
                ) as resp:
                    if resp.status != 200:
                        return False
                    
                    async for line in resp.content:
                        if line and stream_callback:
                            import json
                            try:
                                data = json.loads(line)
                                stream_callback(data)
                            except:
                                pass
            return True
        except Exception as e:
            logger.error(f"[OllamaManager] Failed to pull model {model_name}: {e}")
            return False

ollama_manager = OllamaManager()
