import base64
import os
from core.config import settings
from logs.logger import logger

class ModelRouter:
    """
    Routes AI requests to the appropriate model provider based on task complexity.
    """
    def __init__(self):
        self.openai_key = settings.get("OPENAI_API_KEY")
        self.gemini_key = settings.get("GEMINI_API_KEY")
        if not self.gemini_key:
            try:
                from memory.db_manager import db
                self.gemini_key = db.get_preference("gemini_api_key") or ""
            except Exception:
                pass
        self.anthropic_key = settings.get("ANTHROPIC_API_KEY")

        # Phase 4: offline Ollama mode by default with gemma4:e2b (8GB RAM tier)
        self.ollama_host = settings.get("OLLAMA_HOST", "http://localhost:11434")
        self.ollama_model = settings.get("OLLAMA_MODEL", "gemma4:e2b")
        self.ollama_vision_model = settings.get("OLLAMA_VISION_MODEL", "moondream")
        user_mode = ""
        try:
            from memory.db_manager import db
            user_mode = (db.get_preference("ai_mode") or "").lower().strip()
        except Exception:
            pass
        self.ollama_enabled = (user_mode != "cloud")

        if self.ollama_enabled:
            self.default_provider = "ollama"
        elif self.gemini_key:
            self.default_provider = "gemini"
        elif self.openai_key:
            self.default_provider = "openai"
        elif self.anthropic_key:
            self.default_provider = "anthropic"
        else:
            self.default_provider = "openai"

        self.fast_model = settings.get("FAST_MODEL", "gpt-4o-mini" if self.default_provider == "openai" else "gemini-2.0-flash")
        self.advanced_model = settings.get("ADVANCED_MODEL", "gpt-4o" if self.default_provider == "openai" else "gemini-2.0-flash")
        self.vision_model = settings.get("VISION_MODEL", self.advanced_model)

    def has_cloud_key(self) -> bool:
        return bool(self.openai_key or self.gemini_key or self.anthropic_key)

    def available_cloud_providers(self) -> list[str]:
        out = []
        if self.openai_key:
            out.append("openai")
        if self.gemini_key:
            out.append("gemini")
        if self.anthropic_key:
            out.append("anthropic")
        return out

    async def generate(self, prompt: str, system_prompt: str = "", complexity: str = "advanced", image_b64: str = None, tools: list = None) -> str:
        """
        Convenience wrapper method for single-turn prompt generation with optional system prompt,
        vision base64 images, and tool definitions.
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
            
        if image_b64:
            img_url = image_b64 if image_b64.startswith("data:") else f"data:image/jpeg;base64,{image_b64}"
            messages.append({
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": img_url, "detail": "high"}}
                ]
            })
            if complexity != "vision":
                complexity = "vision"
        else:
            messages.append({"role": "user", "content": prompt})

        _, reply_text = await self.generate_async(messages, complexity=complexity, tools=tools)
        return reply_text or ""

    async def generate_async(self, messages, complexity="fast", tools=None, tool_choice="auto"):
        """
        Asynchronously routes the prompt to the appropriate model based on complexity.
        complexity: 'fast', 'advanced', 'vision'
        """
        provider = self.default_provider
        
        if provider == "ollama" and self.ollama_enabled:
            model_name = self.ollama_vision_model if complexity == "vision" else self.ollama_model
            if complexity == "vision":
                tools = None
        elif complexity == "fast":
            model_name = self.fast_model
        elif complexity == "vision":
            model_name = self.vision_model
        else:
            model_name = self.advanced_model
            
        logger.info(f"[ModelRouter] Routing to {provider} -> {model_name} (Complexity: {complexity})")
        
        try:
            if provider == "ollama" and self.ollama_enabled:
                return await self._call_ollama_async(messages, model_name, tools, tool_choice)
            elif provider == "openai":
                return await self._call_openai_async(messages, model_name, tools, tool_choice)
            elif provider == "gemini":
                return await self._call_gemini_async(messages, model_name, tools, tool_choice)
            elif provider == "anthropic":
                return await self._call_anthropic_async(messages, model_name, tools, tool_choice)
            else:
                # Fallback if ollama is disabled but requested
                if provider == "ollama":
                    logger.warning("[ModelRouter] Ollama is disabled, falling back to openai")
                    return await self._call_openai_async(messages, self.fast_model, tools, tool_choice)
                raise ValueError(f"Unsupported AI Provider: {provider}")
        except Exception as e:
            logger.error(f"[ModelRouter] Failed to generate response: {e}")
            err_s = str(e)
            if "401" in err_s or "invalid_api_key" in err_s:
                return None, "Cloud API key khoti ke expire chhe. Offline Ollama vaparva mate 'offline' lakho."
            return None, f"AI response ma error aavi: {e}"

    async def generate_stream_async(self, messages, complexity="fast"):
        """
        Asynchronously streams the response from the appropriate provider.
        Yields text chunks as they arrive.
        """
        provider = self.default_provider
        
        if provider == "ollama" and self.ollama_enabled:
            model_name = self.ollama_vision_model if complexity == "vision" else self.ollama_model
            if complexity == "vision":
                tools = None
            async for chunk in self._stream_ollama_async(messages, model_name):
                yield chunk
        elif provider == "openai":
            model_name = self.fast_model if complexity == "fast" else self.advanced_model
            async for chunk in self._stream_openai_async(messages, model_name):
                yield chunk
        else:
            # Fallback to non-streaming for unsupported providers
            _, text = await self.generate_async(messages, complexity)
            yield text

    async def _call_ollama_async(self, messages, model_name, tools=None, tool_choice=None):
        import openai
        # Ollama provides an OpenAI compatible API at /v1
        client = openai.AsyncOpenAI(
            base_url=f"{self.ollama_host}/v1",
            api_key="ollama" # required but ignored
        )
        kwargs = {
            "model": model_name,
            "messages": messages,
            "temperature": 0.7,
            "extra_body": {"keep_alive": -1, "think": False},
        }
        if tools:
            kwargs["tools"] = tools
            
        try:
            response = await client.chat.completions.create(**kwargs)
            
            # Check if ollama returned tool calls
            message = response.choices[0].message
            if message.tool_calls:
                # Return the whole message object so the caller can parse tools
                return response, message
                
            return response, message.content
        except Exception as e:
            logger.error(f"Ollama API Error: {e}")
            return None, f"Error: {e}"

    async def _stream_ollama_async(self, messages, model_name):
        import openai
        client = openai.AsyncOpenAI(
            base_url=f"{self.ollama_host}/v1",
            api_key="ollama"
        )
        try:
            stream = await client.chat.completions.create(
                model=model_name,
                messages=messages,
                temperature=0.7,
                extra_body={"keep_alive": -1, "think": False},
                stream=True,
            )
            async for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error(f"Ollama Stream Error: {e}")
            yield f"Error: {e}"

    async def _stream_openai_async(self, messages, model_name):
        import openai
        if not self.openai_key:
            yield "Error: OPENAI_API_KEY is not set."
            return
            
        client = openai.AsyncOpenAI(api_key=self.openai_key)
        try:
            stream = await client.chat.completions.create(
                model=model_name,
                messages=messages,
                temperature=0.7,
                extra_body={"keep_alive": -1, "think": False},
                stream=True,
            )
            async for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error(f"OpenAI Stream Error: {e}")
            yield f"Error: {e}"

    async def _call_openai_async(self, messages, model_name, tools=None, tool_choice=None):
        import openai
        if not self.openai_key:
            return None, "Error: OPENAI_API_KEY is not set."
            
        client = openai.AsyncOpenAI(api_key=self.openai_key)
        kwargs = {
            "model": model_name,
            "messages": messages,
            "temperature": 0.7,
            "extra_body": {"keep_alive": -1, "think": False},
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = tool_choice
            
        response = await client.chat.completions.create(**kwargs)
        return response, response.choices[0].message.content

    async def _call_gemini_async(self, messages, model_name, tools=None, tool_choice=None):
        import google.generativeai as genai
        if not self.gemini_key:
            return None, "Error: GEMINI_API_KEY is not set."
            
        genai.configure(api_key=self.gemini_key)
        
        system_instruction = None
        gemini_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_instruction = msg["content"]
            elif msg["role"] == "user":
                if isinstance(msg["content"], list):
                    text_parts = [c["text"] for c in msg["content"] if c["type"] == "text"]
                    for c in msg["content"]:
                        if c["type"] == "image_url":
                            head, data = c["image_url"]["url"].split(",", 1)
                            text_parts.append({"mime_type": head[5:].split(";")[0], "data": base64.b64decode(data)})
                    gemini_messages.append({"role": "user", "parts": text_parts})
                else:
                    gemini_messages.append({"role": "user", "parts": [msg["content"]]})
            elif msg["role"] == "assistant":
                gemini_messages.append({"role": "model", "parts": [msg.get("content", "")]})
                
        model = genai.GenerativeModel(model_name=model_name, system_instruction=system_instruction)
        try:
            response = await model.generate_content_async(gemini_messages)
            return response, response.text
        except Exception as e:
            logger.error(f"Gemini API Error: {e}")
            return None, f"Error: {e}"

    async def _call_anthropic_async(self, messages, model_name, tools=None, tool_choice=None):
        import anthropic
        if not self.anthropic_key:
            return None, "Error: ANTHROPIC_API_KEY is not set."
            
        client = anthropic.AsyncAnthropic(api_key=self.anthropic_key)
        
        system_prompt = ""
        anthropic_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_prompt = msg["content"]
            else:
                if isinstance(msg["content"], list):
                    text_parts = [c["text"] for c in msg["content"] if c["type"] == "text"]
                    anthropic_messages.append({"role": msg["role"], "content": "\\n".join(text_parts)})
                else:
                    anthropic_messages.append({"role": msg["role"], "content": msg["content"]})
                
        try:
            response = await client.messages.create(
                model=model_name,
                max_tokens=1024,
                system=system_prompt,
                messages=anthropic_messages
            )
            return response, response.content[0].text
        except Exception as e:
            logger.error(f"Anthropic API Error: {e}")
            return None, f"Error: {e}"

model_router = ModelRouter()
