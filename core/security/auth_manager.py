import time
import jwt
from typing import Dict, Any, Optional
from fastapi import HTTPException
from config.settings import settings
from logs.logger import logger

class AuthManager:
    ALGORITHM = "HS256"
    
    @classmethod
    def create_access_token(cls, device_name: str) -> str:
        """Generates a long-lived JWT token for a paired device."""
        payload = {
            "device": device_name,
            "exp": time.time() + (365 * 24 * 60 * 60), # 1 year expiry
            "iat": time.time()
        }
        token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=cls.ALGORITHM)
        return token
        
    @classmethod
    def verify_token(cls, token: str) -> Optional[Dict[str, Any]]:
        """Verifies a JWT token and returns the payload if valid."""
        try:
            payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[cls.ALGORITHM])
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("Expired JWT token.")
            raise HTTPException(status_code=401, detail="Token expired")
        except jwt.InvalidTokenError:
            logger.warning("Invalid JWT token.")
            raise HTTPException(status_code=401, detail="Invalid token")
