import sqlite3
import time
import requests
import threading
from datetime import datetime
from logs.logger import logger
from core.config import settings
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "memory", "ugi_memory.db")

class CloudSynchronizer:
    def __init__(self):
        self.url = settings.get("UGI_CLOUD_URL", "http://localhost")
        self.token = settings.get("UGI_CLOUD_TOKEN", "")
        self.running = False
        self.sync_interval = 60  # Sync every 60 seconds

    def _get_headers(self):
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }

    def _init_db(self):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS cloud_sync_state (
                id INTEGER PRIMARY KEY,
                last_synced_id INTEGER DEFAULT 0,
                current_chat_id INTEGER DEFAULT NULL,
                current_chat_date TEXT DEFAULT NULL
            )
        ''')
        c.execute('SELECT COUNT(*) FROM cloud_sync_state')
        if c.fetchone()[0] == 0:
            c.execute('INSERT INTO cloud_sync_state (id, last_synced_id) VALUES (1, 0)')
        conn.commit()
        conn.close()

    def get_cloud_chat_id(self):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('SELECT current_chat_id, current_chat_date FROM cloud_sync_state WHERE id = 1')
        row = c.fetchone()
        
        today_date = datetime.now().strftime('%Y-%m-%d')
        
        chat_id = row[0]
        chat_date = row[1]
        
        # If no chat ID exists or it's a new day, create a new chat in the cloud
        if chat_id is None or chat_date != today_date:
            try:
                # Use the correct chats prefix from routes
                response = requests.post(
                    f"{self.url}/api/v1/chats", 
                    json={"title": f"PC Conversation - {today_date}"},
                    headers=self._get_headers(),
                    timeout=10
                )
                if response.status_code == 201:
                    chat_data = response.json().get("data", {})
                    new_chat_id = chat_data.get("id")
                    if new_chat_id:
                        c.execute('UPDATE cloud_sync_state SET current_chat_id = ?, current_chat_date = ? WHERE id = 1', (new_chat_id, today_date))
                        conn.commit()
                        chat_id = new_chat_id
                        logger.info(f"Created new cloud chat session: {new_chat_id}")
            except Exception as e:
                logger.error(f"Failed to create cloud chat: {e}")
        
        conn.close()
        return chat_id

    def sync_messages(self):
        if not self.url or not self.token or "your_laravel_sanctum_token_here" in self.token:
            return

        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        # Check if conversation_history table exists first
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='conversation_history'")
        if not c.fetchone():
            conn.close()
            return
            
        c.execute('SELECT last_synced_id FROM cloud_sync_state WHERE id = 1')
        last_id = c.fetchone()[0]
        
        c.execute('SELECT id, role, content FROM conversation_history WHERE id > ? ORDER BY id ASC LIMIT 50', (last_id,))
        rows = c.fetchall()
        
        if not rows:
            conn.close()
            return
            
        chat_id = self.get_cloud_chat_id()
        if not chat_id:
            conn.close()
            return

        highest_synced_id = last_id
        
        logger.info(f"Syncing {len(rows)} messages to cloud...")
        for row in rows:
            msg_id = row[0]
            role = row[1]
            content = row[2]
            
            # Map role to sender_type
            sender_type = "user" if role.lower() == "user" else "ai"
            
            try:
                payload = {
                    "chat_id": chat_id,
                    "sender_type": sender_type,
                    "content": content
                }
                response = requests.post(
                    f"{self.url}/api/v1/chats/send",
                    json=payload,
                    headers=self._get_headers(),
                    timeout=5
                )
                if response.status_code == 201:
                    highest_synced_id = msg_id
                else:
                    logger.error(f"Failed to sync message {msg_id}: HTTP {response.status_code}")
                    break
            except Exception as e:
                logger.error(f"Error syncing message {msg_id}: {e}")
                break
                
        if highest_synced_id > last_id:
            c.execute('UPDATE cloud_sync_state SET last_synced_id = ? WHERE id = 1', (highest_synced_id,))
            conn.commit()
            
        conn.close()

    def run(self):
        self._init_db()
        self.running = True
        logger.info("Cloud Memory Sync started.")
        while self.running:
            try:
                self.sync_messages()
            except Exception as e:
                logger.error(f"Sync loop error: {e}")
            time.sleep(self.sync_interval)

    def stop(self):
        self.running = False

cloud_sync = CloudSynchronizer()

def start_cloud_sync():
    threading.Thread(target=cloud_sync.run, daemon=True).start()
