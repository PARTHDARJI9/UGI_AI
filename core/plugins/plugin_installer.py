import os
import zipfile
import urllib.request
import shutil
from logs.logger import logger

class PluginInstaller:
    """Handles downloading and extracting plugin zip files."""
    
    def __init__(self):
        self.plugins_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "plugins")
        
    def install_from_url(self, url: str, plugin_id: str) -> bool:
        """Downloads a zip file from URL and extracts it to the plugins folder."""
        zip_path = os.path.join(self.plugins_dir, f"{plugin_id}_temp.zip")
        target_dir = os.path.join(self.plugins_dir, plugin_id)
        
        try:
            logger.info(f"[PluginInstaller] Downloading plugin from {url}")
            urllib.request.urlretrieve(url, zip_path)
            
            # Remove existing plugin if updating
            if os.path.exists(target_dir):
                shutil.rmtree(target_dir)
                
            os.makedirs(target_dir, exist_ok=True)
            
            logger.info(f"[PluginInstaller] Extracting to {target_dir}")
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(target_dir)
                
            # If the zip extracted a single folder (e.g. github zip), move contents up
            extracted_items = os.listdir(target_dir)
            if len(extracted_items) == 1 and os.path.isdir(os.path.join(target_dir, extracted_items[0])):
                inner_dir = os.path.join(target_dir, extracted_items[0])
                for item in os.listdir(inner_dir):
                    shutil.move(os.path.join(inner_dir, item), target_dir)
                os.rmdir(inner_dir)
                
            logger.info(f"[PluginInstaller] Installation of {plugin_id} complete.")
            return True
            
        except Exception as e:
            logger.error(f"[PluginInstaller] Failed to install {plugin_id}: {e}")
            if os.path.exists(target_dir):
                shutil.rmtree(target_dir, ignore_errors=True)
            return False
        finally:
            if os.path.exists(zip_path):
                os.remove(zip_path)
