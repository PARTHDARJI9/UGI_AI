import os
import shutil
from logs.logger import logger

class AutoOrganizer:
    CATEGORIES = {
        "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp"],
        "Documents": [".pdf", ".docx", ".txt", ".xlsx", ".csv", ".md"],
        "Code": [".py", ".js", ".html", ".css", ".json", ".cpp"],
        "Media": [".mp4", ".mp3", ".wav", ".mkv"]
    }

    @staticmethod
    def get_category(ext: str) -> str:
        ext = ext.lower()
        for cat, exts in AutoOrganizer.CATEGORIES.items():
            if ext in exts:
                return cat
        return "Others"

    @staticmethod
    def organize_folder(target_dir: str) -> dict:
        if not os.path.exists(target_dir):
            return {"error": "Directory not found"}
            
        moved_files = 0
        
        for file in os.listdir(target_dir):
            filepath = os.path.join(target_dir, file)
            if os.path.isdir(filepath):
                continue
                
            ext = os.path.splitext(file)[1]
            if not ext: continue
            
            category = AutoOrganizer.get_category(ext)
            cat_dir = os.path.join(target_dir, category)
            os.makedirs(cat_dir, exist_ok=True)
            
            try:
                shutil.move(filepath, os.path.join(cat_dir, file))
                moved_files += 1
            except Exception as e:
                logger.error(f"[AutoOrganizer] Failed to move {file}: {e}")
                
        return {"status": "success", "moved_files": moved_files}
