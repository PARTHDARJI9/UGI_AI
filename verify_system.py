import sys
import traceback

def verify():
    print("Starting UGI System Verification...")
    errors = []

    try:
        from core.config import settings
        print("[OK] Config loaded.")
    except Exception as e:
        errors.append(f"Config Error: {e}")

    try:
        from memory.db_manager import db
        db._ensure_initialized()
        print("[OK] Database initialized.")
    except Exception as e:
        errors.append(f"Database Error: {e}")

    try:
        from core.security.security_manager import security_manager
        print("[OK] Security Manager loaded.")
    except Exception as e:
        errors.append(f"Security Error: {e}")

    try:
        from core.personality.personality_engine import personality_engine
        print("[OK] Personality Engine loaded.")
    except Exception as e:
        errors.append(f"Personality Error: {e}")

    try:
        from core.ai_engine.ai_engine import AIBrain
        engine = AIBrain()
        print("[OK] AI Engine initialized.")
    except Exception as e:
        errors.append(f"AI Engine Error: {traceback.format_exc()}")

    try:
        from core.voice.stt_engine import stt_engine
        print("[OK] STT Engine (Vosk) loaded.")
    except Exception as e:
        errors.append(f"STT Error: {e}")

    try:
        from mobile.server import app
        print("[OK] Server API loaded.")
    except Exception as e:
        errors.append(f"Dashboard Error: {e}")

    if errors:
        print("\nVerification FAILED with errors:")
        for err in errors:
            print(f"- {err}")
    else:
        print("\nVerification PASSED! All modules loaded successfully.")

if __name__ == "__main__":
    verify()
