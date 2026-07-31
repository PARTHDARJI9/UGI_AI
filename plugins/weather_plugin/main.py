from core.plugins.plugin_api import UGIPlugin

class WeatherPlugin(UGIPlugin):
    
    def on_load(self):
        print(f"[{self.manifest['name']}] Initialized successfully.")
        
    def get_weather(self, location="Surat"):
        # Simulated Network Call
        if not self.has_permission("network"):
            return "Error: Missing 'network' permission to fetch weather."
        return f"The weather in {location} is currently 32°C and sunny."
        
    def get_ai_tools(self) -> list:
        return [{
            "type": "function",
            "function": {
                "name": "get_weather",
                "description": "Gets the current weather for a location.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "location": {"type": "string", "description": "The city name"}
                    },
                    "required": ["location"]
                }
            }
        }]
