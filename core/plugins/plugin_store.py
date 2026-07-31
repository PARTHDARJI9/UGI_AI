import json
from logs.logger import logger

class PluginStore:
    """Mock interface to a remote plugin repository."""
    
    @staticmethod
    def get_available_plugins() -> list:
        """Returns a list of plugins available in the 'store'."""
        # In a real app, this would do a requests.get("https://api.ugi.com/plugins")
        mock_store_data = [
            {
                "id": "weather_pro",
                "name": "Weather Pro",
                "description": "Advanced weather tracking skill.",
                "version": "1.0.0",
                "author": "UGI Team",
                "download_url": "https://example.com/mock_weather_pro.zip"
            },
            {
                "id": "notion_sync",
                "name": "Notion Synchronizer",
                "description": "Syncs your thoughts to Notion.",
                "version": "0.5.1",
                "author": "Community",
                "download_url": "https://example.com/mock_notion.zip"
            }
        ]
        return mock_store_data
