from typing import List, Dict, Any
from memory.db_manager import db

class UGIPlugin:
    """Base class that all UGI Plugins must inherit from."""
    
    def __init__(self, plugin_id: str, manifest: Dict[str, Any]):
        self.plugin_id = plugin_id
        self.manifest = manifest
        self.permissions = manifest.get("permissions", [])
        
    def on_load(self):
        """Called when the plugin is loaded into memory."""
        pass
        
    def on_unload(self):
        """Called when the plugin is disabled or the system shuts down."""
        pass
        
    def get_ai_tools(self) -> List[Dict[str, Any]]:
        """Return a list of AI function schemas that this plugin provides."""
        return []
        
    def get_setting(self, key: str, default: Any = None) -> Any:
        """Fetch a plugin setting from the SQLite DB."""
        # Simple mock or implementation depending on DB schema
        # For now, we will store a JSON string in db or simply mock it
        return default
        
    def set_setting(self, key: str, value: Any):
        """Save a plugin setting to the SQLite DB."""
        pass
        
    def has_permission(self, perm: str) -> bool:
        """Check if plugin requested and was granted a permission."""
        return perm in self.permissions
