"""
UGI AI - Unified Plugin Architecture
"""
from core.plugins.plugin_api import UGIPlugin
from core.plugins.plugin_manager import PluginManager, plugin_manager
from core.plugins.plugin_installer import PluginInstaller
from core.plugins.plugin_store import PluginStore

__all__ = [
    "UGIPlugin",
    "PluginManager",
    "plugin_manager",
    "PluginInstaller",
    "PluginStore",
]

