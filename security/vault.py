import os
from cryptography.fernet import Fernet
from config.settings import settings, env_path
from dotenv import set_key
from logs.logger import logger

class VaultManager:
    VAULT_DIR = os.path.join(settings.BASE_DIR, "data", "vault")
    
    @classmethod
    def _get_or_create_key(cls) -> bytes:
        key = os.getenv("VAULT_KEY")
        if not key:
            logger.info("Generating new Vault Encryption Key...")
            key = Fernet.generate_key().decode()
            set_key(env_path, "VAULT_KEY", key)
            os.environ["VAULT_KEY"] = key
        return key.encode()
        
    @classmethod
    def get_vault_status(cls) -> dict:
        if not os.path.exists(cls.VAULT_DIR):
            os.makedirs(cls.VAULT_DIR, exist_ok=True)
            
        files = os.listdir(cls.VAULT_DIR)
        is_encrypted = any(f.endswith(".encrypted") for f in files)
        
        return {
            "file_count": len(files),
            "status": "Encrypted" if is_encrypted else "Unlocked" if len(files) > 0 else "Empty"
        }

    @classmethod
    def encrypt_vault(cls):
        if not os.path.exists(cls.VAULT_DIR):
            os.makedirs(cls.VAULT_DIR, exist_ok=True)
            
        fernet = Fernet(cls._get_or_create_key())
        files = os.listdir(cls.VAULT_DIR)
        count = 0
        
        for file in files:
            if not file.endswith(".encrypted"):
                file_path = os.path.join(cls.VAULT_DIR, file)
                if os.path.isfile(file_path):
                    try:
                        with open(file_path, "rb") as f:
                            data = f.read()
                        encrypted_data = fernet.encrypt(data)
                        
                        enc_file_path = file_path + ".encrypted"
                        with open(enc_file_path, "wb") as f:
                            f.write(encrypted_data)
                            
                        os.remove(file_path)
                        count += 1
                    except Exception as e:
                        logger.error(f"Failed to encrypt {file}: {e}")
                        
        return f"Successfully encrypted {count} files."

    @classmethod
    def decrypt_vault(cls):
        if not os.path.exists(cls.VAULT_DIR):
            return "Vault is empty."
            
        fernet = Fernet(cls._get_or_create_key())
        files = os.listdir(cls.VAULT_DIR)
        count = 0
        
        for file in files:
            if file.endswith(".encrypted"):
                file_path = os.path.join(cls.VAULT_DIR, file)
                try:
                    with open(file_path, "rb") as f:
                        encrypted_data = f.read()
                    decrypted_data = fernet.decrypt(encrypted_data)
                    
                    dec_file_path = file_path[:-10] # remove .encrypted
                    with open(dec_file_path, "wb") as f:
                        f.write(decrypted_data)
                        
                    os.remove(file_path)
                    count += 1
                except Exception as e:
                    logger.error(f"Failed to decrypt {file}: {e}")
                    
        return f"Successfully decrypted {count} files."

vault_manager = VaultManager()
