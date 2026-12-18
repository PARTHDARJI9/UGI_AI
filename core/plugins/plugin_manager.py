import os
import json
import importlib.util
from typing import Dict, List, Optional, Any
from logs.logger import logger
from core.plugins.plugin_api import UGIPlugin

class PluginManager:
    """
    Manages loading, unloading, validation, and lifecycle of UGI Plugins.
    Provides centralized Plugin Registry and Permission Validation.
    """
    
    def __init__(self, plugins_dir: Optional[str] = None):
        if plugins_dir:
            self.plugins_dir = plugins_dir
        else:
            self.plugins_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                "plugins"
            )
        self.loaded_plugins: Dict[str, UGIPlugin] = {} # id -> UGIPlugin instance
        self.plugin_manifests: Dict[str, Dict[str, Any]] = {} # id -> manifest dict
        
    def load_all_plugins(self) -> List[dict]:
        """Discovers and loads all plugins from the plugins directory."""
        if not os.path.exists(self.plugins_dir):
            os.makedirs(self.plugins_dir, exist_ok=True)
            return []
            
        plugins_info = []
        for item in os.listdir(self.plugins_dir):
            plugin_path = os.path.join(self.plugins_dir, item)
            
            # Support folder-based plugins
            if os.path.isdir(plugin_path) and not item.startswith("__"):
                info = self._load_plugin_folder(item, plugin_path)
                plugins_info.append(info)
                
        return plugins_info
        
    def _load_plugin_folder(self, plugin_id: str, plugin_path: str) -> dict:
        manifest_path = os.path.join(plugin_path, "manifest.json")
        main_py_path = os.path.join(plugin_path, "main.py")
        
        info = {
            "id": plugin_id,
            "name": plugin_id,
            "version": "Unknown",
            "description": "Failed to load",
            "status": "Error",
            "permissions": []
        }
        
        if not os.path.exists(manifest_path):
            info["description"] = "Missing manifest.json"
            return info
            
        if not os.path.exists(main_py_path):
            info["description"] = "Missing main.py"
            return info
            
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                manifest = json.load(f)
                
            info["name"] = manifest.get("name", plugin_id)
            info["version"] = manifest.get("version", "1.0.0")
            info["description"] = manifest.get("description", "")
            info["permissions"] = manifest.get("permissions", [])
            
            # Dynamically import main.py
            spec = importlib.util.spec_from_file_location(f"plugin_{plugin_id}", main_py_path)
            if not spec or not spec.loader:
                raise ImportError(f"Cannot load module spec from {main_py_path}")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Look for the plugin class (subclass of UGIPlugin)
            plugin_instance = None
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if isinstance(attr, type) and issubclass(attr, UGIPlugin) and attr is not UGIPlugin:
                    plugin_instance = attr(plugin_id, manifest)
                    break
                    
            if not plugin_instance:
                raise Exception("Could not find a valid UGIPlugin subclass in main.py")
                
            # Lifecycle: Initialize
            plugin_instance.on_load()
            
            self.loaded_plugins[plugin_id] = plugin_instance
            self.plugin_manifests[plugin_id] = manifest
            info["status"] = "Active"
            logger.info(f"[PluginManager] Successfully loaded {plugin_id}")
            
        except Exception as e:
            logger.error(f"[PluginManager] Failed to load plugin {plugin_id}: {e}")
            info["description"] = f"Error: {e}"
            
        return info

    def unload_plugin(self, plugin_id: str) -> bool:
        """Unloads a loaded plugin and triggers its on_unload lifecycle hook."""
        if plugin_id in self.loaded_plugins:
            try:
                self.loaded_plugins[plugin_id].on_unload()
                del self.loaded_plugins[plugin_id]
                self.plugin_manifests.pop(plugin_id, None)
                logger.info(f"[PluginManager] Unloaded plugin: {plugin_id}")
                return True
            except Exception as e:
                logger.error(f"[PluginManager] Error unloading {plugin_id}: {e}")
                return False
        return False

    def get_plugin(self, plugin_id: str) -> Optional[UGIPlugin]:
        """Returns the loaded plugin instance by ID."""
        return self.loaded_plugins.get(plugin_id)

    def list_plugins(self) -> List[dict]:
        """Returns status list of all loaded plugins."""
        result = []
        for pid, p in self.loaded_plugins.items():
            manifest = self.plugin_manifests.get(pid, {})
            result.append({
                "id": pid,
                "name": manifest.get("name", pid),
                "version": manifest.get("version", "1.0.0"),
                "description": manifest.get("description", ""),
                "permissions": manifest.get("permissions", []),
                "status": "Active"
            })
        return result

    def validate_permissions(self, plugin_id: str, required_permission: str) -> bool:
        """Validates if a plugin has declared and is granted the given permission."""
        plugin = self.get_plugin(plugin_id)
        if plugin:
            return plugin.has_permission(required_permission)
        return False

    def get_all_ai_tools(self) -> list:
        """Collect AI tools from all active plugins."""
        all_tools = []
        for p in self.loaded_plugins.values():
            try:
                tools = p.get_ai_tools()
                if tools:
                    all_tools.extend(tools)
            except Exception as e:
                logger.error(f"[PluginManager] Error fetching tools from {p.plugin_id}: {e}")
        return all_tools

plugin_manager = PluginManager()
