import os
import hashlib
import shutil
from logs.logger import logger

class DuplicateFinder:
    @staticmethod
    def get_file_hash(filepath: str, blocksize: int = 65536) -> str:
        hasher = hashlib.sha256()
        try:
            with open(filepath, 'rb') as f:
                buf = f.read(blocksize)
                while len(buf) > 0:
                    hasher.update(buf)
                    buf = f.read(blocksize)
            return hasher.hexdigest()
        except Exception as e:
            return None

    @staticmethod
    def find_and_move_duplicates(target_dir: str) -> dict:
        if not os.path.exists(target_dir):
            return {"error": "Directory not found"}
            
        hashes = {}
        duplicates = []
        
        # Create Duplicates folder
        dup_dir = os.path.join(target_dir, "Duplicates")
        
        for root, dirs, files in os.walk(target_dir):
            if "Duplicates" in root: continue # Skip the dup folder itself
            
            for file in files:
                filepath = os.path.join(root, file)
                file_hash = DuplicateFinder.get_file_hash(filepath)
                if not file_hash: continue
                
                if file_hash in hashes:
                    duplicates.append(filepath)
                else:
                    hashes[file_hash] = filepath
                    
        moved = 0
        if duplicates:
            os.makedirs(dup_dir, exist_ok=True)
            for dup in duplicates:
                try:
                    basename = os.path.basename(dup)
                    shutil.move(dup, os.path.join(dup_dir, basename))
                    moved += 1
                except Exception as e:
                    logger.error(f"[DuplicateFinder] Failed to move {dup}: {e}")
                    
        return {"status": "success", "duplicates_found": len(duplicates), "moved": moved, "folder": dup_dir}
