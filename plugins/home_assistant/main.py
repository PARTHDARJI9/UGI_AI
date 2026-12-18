import requests
from logs.logger import logger
from config.settings import settings
from core.tool_manager.manager import tool_manager
from core.tool_manager.permission_system import RiskLevel
from core.plugins.plugin_api import UGIPlugin

class HomeAssistantPlugin(UGIPlugin):
    def __init__(self, plugin_id="home_assistant", manifest=None):
        if manifest is None:
            manifest = {
                "id": "home_assistant",
                "name": "Home Assistant Integration",
                "version": "1.0.0",
                "permissions": ["network"]
            }
        super().__init__(plugin_id, manifest)
        self.url = getattr(settings, "HA_URL", "")
        self.token = getattr(settings, "HA_TOKEN", "")
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    def on_load(self):
        logger.info(f"[{self.manifest.get('name', 'HomeAssistant')}] Plugin loaded successfully.")
        # Register tool into tool_manager
        tool_manager.register_tool(
            name="toggle_device",
            func=self.toggle_device,
            description="Toggles a smart device (light, switch, fan, etc.) in Home Assistant. Requires entity_id (e.g. light.living_room).",
            category="SMART_HOME",
            risk_level=RiskLevel.LOW
        )

    def on_unload(self):
        logger.info(f"[{self.manifest.get('name', 'HomeAssistant')}] Plugin unloaded.")

    def is_configured(self):
        return bool(self.token)

    def toggle_device(self, entity_id: str) -> str:
        """Toggles a smart device (light, switch, fan, etc.) in Home Assistant."""
        if not self.has_permission("network"):
            return "Error: Permission denied. 'network' permission required."

        if not self.is_configured():
            return "Error: Home Assistant token is not configured in .env"
            
        logger.info(f"[HomeAssistant] Toggling device: {entity_id}")
        
        domain = entity_id.split('.')[0]
        service = "toggle"
        
        api_url = f"{self.url}/api/services/{domain}/{service}"
        payload = {"entity_id": entity_id}
        
        try:
            response = requests.post(api_url, headers=self.headers, json=payload, timeout=5)
            if response.status_code == 200:
                logger.info(f"[HomeAssistant] Successfully toggled {entity_id}")
                return f"Successfully toggled {entity_id}."
            else:
                logger.error(f"[HomeAssistant] Failed to toggle {entity_id}. Status: {response.status_code}")
                return f"Failed to toggle device. Status: {response.status_code}, Response: {response.text}"
        except Exception as e:
            logger.error(f"[HomeAssistant] Request error: {e}")
            return f"Error connecting to Home Assistant: {e}"

    def get_ai_tools(self) -> list:
        return [{
            "type": "function",
            "function": {
                "name": "toggle_device",
                "description": "Toggles a smart device in Home Assistant.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "entity_id": {"type": "string", "description": "Entity ID such as light.living_room"}
                    },
                    "required": ["entity_id"]
                }
            }
        }]

ha_plugin = HomeAssistantPlugin()
# Auto-register on import for immediate compatibility
ha_plugin.on_load()

