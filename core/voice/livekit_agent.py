import asyncio
import os
from livekit.agents import AutoSubscribe, JobContext, WorkerOptions, cli, llm
from livekit.agents.pipeline import VoicePipelineAgent
from livekit.plugins import silero, google
from logs.logger import logger
from core.personality.personality_engine import PersonalityEngine

personality_engine = PersonalityEngine()

async def entrypoint(ctx: JobContext):
    logger.info("[LiveKit Agent] F.R.I.D.A.Y. Agent connecting to room...")
    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)

    # Function Context for Tool Calling
    fnc_ctx = llm.FunctionContext()
    
    # Exposing Home Assistant to LiveKit
    try:
        from plugins.home_assistant_plugin import ha_plugin
        if ha_plugin.is_configured():
            @fnc_ctx.ai_callable(description="Turn on or off a smart device in the home")
            async def toggle_device(entity_id: str):
                logger.info(f"[LiveKit Agent] Tool Call: toggle_device({entity_id})")
                return ha_plugin.toggle_device(entity_id)
    except Exception as e:
        logger.warning(f"Could not load Home Assistant plugin for LiveKit: {e}")
        
    # Exposing PC Control to LiveKit
    try:
        from automation.pc_control import PCController
        @fnc_ctx.ai_callable(description="Open an application on the user's computer")
        async def open_app(app_name: str):
            logger.info(f"[LiveKit Agent] Tool Call: open_app({app_name})")
            return PCController.open_app(app_name)
    except Exception as e:
        logger.warning(f"Could not load PC Control plugin for LiveKit: {e}")

    initial_ctx = llm.ChatContext().append(
        role="system",
        text=personality_engine.base_persona + " Keep your spoken responses extremely concise, just 1 or 2 sentences."
    )

    agent = VoicePipelineAgent(
        vad=silero.VAD.load(),
        stt=google.STT(),
        llm=google.LLM(model="gemini-3.5-flash-lite"), # Fast low-latency Flash Lite model
        tts=google.TTS(),
        chat_ctx=initial_ctx,
        fnc_ctx=fnc_ctx
    )

    agent.start(ctx.room)
    await asyncio.sleep(1)
    
    # Greet the user when they connect
    await agent.say("નમસ્તે. ફ્રાઈડે સિસ્ટમ ચાલુ છે.", allow_interruptions=True)

def start_livekit_agent():
    """Starts the LiveKit Worker. Needs to run in a separate thread."""
    from config.settings import settings
    
    if not settings.LIVEKIT_URL or not settings.LIVEKIT_API_KEY:
        logger.warning("[LiveKit Agent] LIVEKIT_URL or LIVEKIT_API_KEY not set in .env. F.R.I.D.A.Y. Real-time voice will not start.")
        return
        
    os.environ["LIVEKIT_URL"] = settings.LIVEKIT_URL
    os.environ["LIVEKIT_API_KEY"] = settings.LIVEKIT_API_KEY
    os.environ["LIVEKIT_API_SECRET"] = settings.LIVEKIT_API_SECRET
    
    # Required for Gemini plugin
    os.environ["GOOGLE_API_KEY"] = settings.GEMINI_API_KEY or ""
    
    logger.info("[LiveKit Agent] Starting LiveKit Worker Process...")
    # cli.run_app sets up the asyncio loop for the worker automatically
    try:
        cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
    except Exception as e:
        logger.error(f"[LiveKit Agent] Error starting agent: {e}")

if __name__ == "__main__":
    start_livekit_agent()
