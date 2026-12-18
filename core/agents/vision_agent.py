from core.agents.base_agent import BaseAgent
from logs.logger import logger
from core.model_router.router import model_router

class VisionAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Vision",
            instructions="You are the Vision Agent. You have the ability to see the user's screen or webcam. Describe what you see accurately and concisely in Gujarati.",
            allowed_tools=[]
        )

    async def execute(self, prompt: str, context: str = "") -> str:
        logger.info("[VisionAgent] Executing vision task...")
        
        system_prompt = f"{self.instructions}\n\nContext:\n{context}"
        
        # Check what we need to look at
        img_b64 = None
        if "webcam" in prompt.lower() or "look at me" in prompt.lower() or "વેબકેમ" in prompt:
            from core.vision.webcam_reader import webcam_reader
            img_b64 = webcam_reader.capture_frame()
        else:
            from core.vision.screen_reader import screen_reader
            img_b64 = screen_reader.capture_screen_b64()
            
        if img_b64 and "Error" not in img_b64:
            # We bypass the normal BaseAgent execute because we need to pass the image to ModelRouter
            logger.info("[VisionAgent] Image captured, sending to ModelRouter (vision complexity)")
            response = await model_router.generate(
                prompt=prompt,
                system_prompt=system_prompt,
                complexity="vision",
                image_b64=img_b64
            )
            return response
        else:
            logger.error("[VisionAgent] Failed to capture image.")
            return "માફ કરજો, હું અત્યારે જોઈ શકતો નથી. કેમેરા કે સ્ક્રીનમાં કોઈ ખામી છે."

vision_agent = VisionAgent()
