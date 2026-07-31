import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    def get(self, key: str, default=""):
        return os.environ.get(key, default)

settings = Settings()
