"""
Compatibility wrapper for plugins.home_assistant_plugin.
Consolidated into the standard plugin folder: plugins/home_assistant/
"""
from plugins.home_assistant.main import HomeAssistantPlugin, ha_plugin

__all__ = ["HomeAssistantPlugin", "ha_plugin"]
