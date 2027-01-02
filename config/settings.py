import os
import secrets
from cryptography.fernet import Fernet
from dotenv import load_dotenv, set_key

# Ensure .env exists
env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
if not os.path.exists(env_path):
    with open(env_path, "w") as f:
        f.write("\n")

# Load environment variables from .env file
load_dotenv(env_path)

class Settings:
    """Application configuration and settings loader."""
    
    # API Keys (from .env only)
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
    ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID")
    PICOVOICE_ACCESS_KEY = os.getenv("PICOVOICE_ACCESS_KEY")
    OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
    NEWS_API_KEY = os.getenv("NEWS_API_KEY")
    
    # Home Assistant
    HA_URL = os.getenv("HA_URL", "http://homeassistant.local:8123")
    HA_TOKEN = os.getenv("HA_TOKEN")
    
    # LiveKit (Real-time Voice)
    LIVEKIT_URL = os.getenv("LIVEKIT_URL")
    LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY")
    LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET")
    
    # TTS Settings
    TTS_DEFAULT_VOICE_GU = os.getenv("TTS_DEFAULT_VOICE_GU", "gu-IN-DhwaniNeural")
    TTS_DEFAULT_VOICE_HI = os.getenv("TTS_DEFAULT_VOICE_HI", "hi-IN-SwaraNeural")
    TTS_DEFAULT_VOICE_EN = os.getenv("TTS_DEFAULT_VOICE_EN", "en-US-AriaNeural")
    TTS_CACHE_ENABLED = os.getenv("TTS_CACHE_ENABLED", "True").lower() in ("true", "1", "yes")
    
    # Security Keys
    UGI_PASSWORD = os.getenv("UGI_PASSWORD", "1234")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    AES_SECRET_KEY = os.getenv("AES_SECRET_KEY")
    
    @classmethod
    def derive_aes_key(cls, password: str) -> bytes:
        import base64
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
        
        # Static salt for derivation
        salt = b'ugi_secure_salt_2026'
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=480000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key
        
    if not JWT_SECRET_KEY:
        JWT_SECRET_KEY = secrets.token_hex(32)
        set_key(env_path, "JWT_SECRET_KEY", JWT_SECRET_KEY)
        
    if not AES_SECRET_KEY:
        AES_SECRET_KEY = Fernet.generate_key().decode()
        set_key(env_path, "AES_SECRET_KEY", AES_SECRET_KEY)
    
    # General Settings
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    # Feature Toggles (Optimized for smooth, lag-free startup and low RAM/CPU usage)
    ENABLE_VISION = os.getenv("ENABLE_VISION", "False").lower() in ("true", "1", "yes")
    ENABLE_VOICE_BIOMETRICS = os.getenv("ENABLE_VOICE_BIOMETRICS", "False").lower() in ("true", "1", "yes")
    ENABLE_FACE_AUTH = os.getenv("ENABLE_FACE_AUTH", "False").lower() in ("true", "1", "yes")
    ENABLE_GHOSTING = os.getenv("ENABLE_GHOSTING", "False").lower() in ("true", "1", "yes")
    ENABLE_ALWAYS_ON = os.getenv("ENABLE_ALWAYS_ON", "True").lower() in ("true", "1", "yes")
    
    # P4 Wake Word & Voice Activation Settings
    WAKE_WORD_ENABLED = os.getenv("WAKE_WORD_ENABLED", "True").lower() in ("true", "1", "yes")
    WAKE_WORDS = [w.strip().lower() for w in os.getenv("WAKE_WORDS", "panther,hey panther,ugi,hey ugi,jarvis").split(",")]
    COMMAND_TIMEOUT = int(os.getenv("COMMAND_TIMEOUT", "5"))
    WAKE_WORD_RESPONSE = os.getenv("WAKE_WORD_RESPONSE", "Yes?")
    WAKE_WORD_ENGINE = os.getenv("WAKE_WORD_ENGINE", "sapi").lower()
    
    # Paths
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DB_PATH = os.path.join(BASE_DIR, "database", "ugi_memory.db")
    ASSETS_DIR = os.path.join(BASE_DIR, "assets")

settings = Settings()
