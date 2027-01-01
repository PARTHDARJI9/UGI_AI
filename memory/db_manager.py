import sqlite3
import os
import json
import functools
from cryptography.fernet import Fernet
from config.settings import settings
from logs.logger import setup_logger
import threading

logger = setup_logger("user_db")

class MemoryDB:
    def __init__(self):
        self.db_path = settings.DB_PATH.replace(".db", "_encrypted.db")
        self.cipher = None
        self._initialized = False
        
        # Caches
        self._history_cache = []
        self._facts_cache = []
        self._prefs_cache = {}
        self._projects_cache = {}
        
        self._cache_loaded = False
        self._lock = threading.Lock()

    def _ensure_initialized(self):
        if self._initialized:
            return
            
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        try:
            from config.settings import Settings
            aes_key = Settings.derive_aes_key(settings.UGI_PASSWORD)
            self.cipher = Fernet(aes_key)
        except Exception as e:
            logger.error(f"Failed to initialize AES Cipher from password: {e}")
            self.cipher = None
            
        self.init_db()
        self._load_cache_from_db()
        self._initialized = True
        
    def _load_cache_from_db(self):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Load History
                cursor.execute("SELECT role, content FROM conversation_history ORDER BY id DESC LIMIT 50")
                for row in reversed(cursor.fetchall()):
                    self._history_cache.append({"role": row[0], "content": self._decrypt(row[1])})
                    
                # Load Facts (Merge legacy user_facts and new long_term_facts)
                cursor.execute("SELECT fact FROM user_facts")
                for row in cursor.fetchall():
                    self._facts_cache.append(self._decrypt(row[0]))
                
                cursor.execute("SELECT fact FROM long_term_facts")
                for row in cursor.fetchall():
                    self._facts_cache.append(self._decrypt(row[0]))
                    
                # Load Preferences
                cursor.execute("SELECT key, value FROM user_preferences")
                for row in cursor.fetchall():
                    self._prefs_cache[row[0]] = self._decrypt(row[1])
                    
                # Load Projects
                cursor.execute("SELECT project_name, path, status FROM project_memory ORDER BY last_active DESC LIMIT 20")
                for row in cursor.fetchall():
                    self._projects_cache[self._decrypt(row[0])] = {
                        "path": self._decrypt(row[1]),
                        "status": self._decrypt(row[2])
                    }
                    
            self._cache_loaded = True
        except Exception as e:
            logger.error(f"Error loading cache: {e}")

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def init_db(self):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                # Phase 0 Tables
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS conversation_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        role TEXT NOT NULL,
                        content TEXT NOT NULL,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS user_facts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        fact TEXT NOT NULL,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                # Phase 1 Tables
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS user_preferences (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS project_memory (
                        project_name TEXT PRIMARY KEY,
                        path TEXT,
                        status TEXT,
                        last_active DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS task_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        task_name TEXT NOT NULL,
                        status TEXT NOT NULL,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS long_term_facts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        category TEXT,
                        fact TEXT NOT NULL,
                        confidence REAL DEFAULT 1.0,
                        usage_count INTEGER DEFAULT 1,
                        last_accessed DATETIME DEFAULT CURRENT_TIMESTAMP,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                # Handle Schema Upgrades
                try:
                    cursor.execute("ALTER TABLE long_term_facts ADD COLUMN usage_count INTEGER DEFAULT 1")
                except: pass
                try:
                    cursor.execute("ALTER TABLE long_term_facts ADD COLUMN last_accessed DATETIME DEFAULT CURRENT_TIMESTAMP")
                except: pass
                # Phase 1b Tables
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS notes (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT,
                        content TEXT NOT NULL,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS reminders (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        task TEXT NOT NULL,
                        run_date DATETIME NOT NULL,
                        status TEXT DEFAULT 'pending'
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS workflows (
                        name TEXT PRIMARY KEY,
                        actions TEXT NOT NULL
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS app_usage (
                        app_name TEXT PRIMARY KEY,
                        open_count INTEGER DEFAULT 1,
                        last_opened DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS performance_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        cpu REAL,
                        ram REAL,
                        disk REAL,
                        net_sent REAL,
                        net_recv REAL,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                # Phase 2 Tables: AI Monitoring
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS event_timeline (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        event_type TEXT,
                        description TEXT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS command_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        command TEXT,
                        source TEXT,
                        status TEXT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                # Phase 4 Tables: Mission System
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS missions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        description TEXT,
                        status TEXT DEFAULT 'PENDING',
                        priority TEXT DEFAULT 'NORMAL',
                        created_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                        updated_time DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS mission_tasks (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        mission_id INTEGER,
                        name TEXT NOT NULL,
                        description TEXT,
                        status TEXT DEFAULT 'PENDING',
                        assigned_agent TEXT,
                        result TEXT,
                        error_msg TEXT,
                        retry_count INTEGER DEFAULT 0,
                        created_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                        updated_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY(mission_id) REFERENCES missions(id)
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS tool_executions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        task_id INTEGER,
                        tool_name TEXT NOT NULL,
                        payload TEXT,
                        status TEXT DEFAULT 'PENDING',
                        result TEXT,
                        created_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY(task_id) REFERENCES mission_tasks(id)
                    )
                """)
                conn.commit()
                logger.info("Encrypted Database Phase 1b Schema initialized successfully.")
        except Exception as e:
            logger.error(f"Error initializing encrypted database: {e}")

    def _encrypt(self, data: str) -> str:
        if not data: return data
        if not self.cipher: return data
        return self.cipher.encrypt(data.encode('utf-8')).decode('utf-8')
        
    def _decrypt(self, data: str) -> str:
        if not data: return data
        if not self.cipher: return data
        try:
            return self.cipher.decrypt(data.encode('utf-8')).decode('utf-8')
        except:
            return "[Encrypted Data]"

    # ==========================================
    # Conversation History (Short Term)
    # ==========================================
    def add_message(self, role: str, content: str):
        self._ensure_initialized()
        with self._lock:
            self._history_cache.append({"role": role, "content": content})
            if len(self._history_cache) > 50:
                self._history_cache.pop(0)
            
        def _write_db():
            try:
                encrypted_content = self._encrypt(content)
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("INSERT INTO conversation_history (role, content) VALUES (?, ?)", (role, encrypted_content))
                    conn.commit()
            except Exception as e:
                logger.error(f"Error adding message to memory: {e}")
                
        threading.Thread(target=_write_db, daemon=True).start()

    def get_recent_history(self, limit: int = 10):
        self._ensure_initialized()
        with self._lock:
            return list(self._history_cache[-limit:]) if limit > 0 else list(self._history_cache)

    def clear_history(self):
        """Clears the short-term conversation history from DB and RAM."""
        self._ensure_initialized()
        with self._lock:
            self._history_cache.clear()
            
        def _write_db():
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM conversation_history")
                    conn.commit()
                logger.info("Short-term conversation history has been cleared.")
            except Exception as e:
                logger.error(f"Error clearing conversation history: {e}")
        threading.Thread(target=_write_db, daemon=True).start()

    # ==========================================
    # User Facts (Legacy, merged into Long Term)
    # ==========================================
    def save_fact(self, fact: str):
        self._ensure_initialized()
        with self._lock:
            self._facts_cache.append(fact)
        threading.Thread(target=self._save_fact_db, args=(fact,), daemon=True).start()

    def _save_fact_db(self, fact: str):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO long_term_facts (fact, category) 
                    VALUES (?, 'general')
                """, (self._encrypt(fact),))
                conn.commit()
        except Exception as e:
            logger.error(f"Error saving fact: {e}")

    def get_all_facts(self) -> list:
        self._ensure_initialized()
        with self._lock:
            # We return from cache but realistically we should fetch top ranked from DB
            return list(self._facts_cache)
            
    def get_top_facts(self, limit: int = 10) -> list:
        """Gets top facts ranked by usage and confidence."""
        self._ensure_initialized()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, fact, confidence, usage_count 
                    FROM long_term_facts 
                    ORDER BY (confidence * usage_count) DESC, last_accessed DESC
                    LIMIT ?
                """, (limit,))
                results = []
                for row in cursor.fetchall():
                    results.append(self._decrypt(row[1]))
                    # Auto increment usage count since it was accessed
                    cursor.execute("UPDATE long_term_facts SET usage_count = usage_count + 1, last_accessed = CURRENT_TIMESTAMP WHERE id = ?", (row[0],))
                conn.commit()
                return results
        except Exception as e:
            logger.error(f"Error getting top facts: {e}")
            return []

    # ==========================================
    # User Preferences
    # ==========================================
    def save_preference(self, key: str, value: str):
        self._ensure_initialized()
        with self._lock:
            self._prefs_cache[key] = value
            
        def _write_db():
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO user_preferences (key, value, timestamp) 
                        VALUES (?, ?, CURRENT_TIMESTAMP)
                        ON CONFLICT(key) DO UPDATE SET value=excluded.value, timestamp=CURRENT_TIMESTAMP
                    """, (key, self._encrypt(value)))
                    conn.commit()
            except Exception as e:
                logger.error(f"Error saving preference: {e}")
        threading.Thread(target=_write_db, daemon=True).start()

    def get_preference(self, key: str, default=None):
        self._ensure_initialized()
        return self._prefs_cache.get(key, default)
        
    def get_all_preferences(self) -> dict:
        self._ensure_initialized()
        with self._lock:
            return dict(self._prefs_cache)

    # ==========================================
    # Project Memory
    # ==========================================
    def save_project(self, project_name: str, path: str, status: str = "active"):
        self._ensure_initialized()
        with self._lock:
            self._projects_cache[project_name] = {"path": path, "status": status}
            
        def _write_db():
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO project_memory (project_name, path, status, last_active) 
                        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                        ON CONFLICT(project_name) DO UPDATE SET path=excluded.path, status=excluded.status, last_active=CURRENT_TIMESTAMP
                    """, (self._encrypt(project_name), self._encrypt(path), self._encrypt(status)))
                    conn.commit()
            except Exception as e:
                logger.error(f"Error saving project memory: {e}")
        threading.Thread(target=_write_db, daemon=True).start()

    def get_recent_projects(self, limit: int = 5) -> dict:
        self._ensure_initialized()
        with self._lock:
            # For simplicity in cache, we just return the most recently updated ones if we had a timestamp in cache.
            # Realistically we should hit DB to sort by last_active.
            pass
            
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT project_name, path, status FROM project_memory ORDER BY last_active DESC LIMIT ?", (limit,))
                results = {}
                for row in cursor.fetchall():
                    results[self._decrypt(row[0])] = {
                        "path": self._decrypt(row[1]),
                        "status": self._decrypt(row[2])
                    }
                return results
        except Exception as e:
            logger.error(f"Error fetching projects: {e}")
            return {}

    # ==========================================
    # Task History
    # ==========================================
    def log_task(self, task_name: str, status: str):
        self._ensure_initialized()
        self.get_task_history.cache_clear()
        def _write_db():
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("INSERT INTO task_history (task_name, status) VALUES (?, ?)", (self._encrypt(task_name), self._encrypt(status)))
                    conn.commit()
            except Exception as e:
                logger.error(f"Error logging task: {e}")
        threading.Thread(target=_write_db, daemon=True).start()

    @functools.lru_cache(maxsize=2)
    def get_task_history(self, limit: int = 10):
        self._ensure_initialized()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT task_name, status, timestamp FROM task_history ORDER BY id DESC LIMIT ?", (limit,))
                return [{"task_name": self._decrypt(row[0]), "status": self._decrypt(row[1]), "timestamp": row[2]} for row in cursor.fetchall()]
        except Exception:
            return []

    # ==========================================
    # Notes System
    # ==========================================
    def save_note(self, title: str, content: str):
        self._ensure_initialized()
        self.get_notes.cache_clear()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO notes (title, content) VALUES (?, ?)", (self._encrypt(title), self._encrypt(content)))
                conn.commit()
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Error saving note: {e}")
            return None

    @functools.lru_cache(maxsize=2)
    def get_notes(self, limit: int = 20):
        self._ensure_initialized()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, title, content, timestamp FROM notes ORDER BY id DESC LIMIT ?", (limit,))
                return [{"id": row[0], "title": self._decrypt(row[1]), "content": self._decrypt(row[2]), "timestamp": row[3]} for row in cursor.fetchall()]
        except Exception:
            return []

    def delete_note(self, note_id: int):
        self._ensure_initialized()
        self.get_notes.cache_clear()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM notes WHERE id=?", (note_id,))
                conn.commit()
        except Exception as e:
            logger.error(f"Error deleting note: {e}")

    def delete_fact(self, fact_text: str) -> bool:
        """Delete a matching fact from cache and encrypted long_term_facts table."""
        self._ensure_initialized()
        target = (fact_text or "").strip()
        if not target:
            return False
        removed = False
        with self._lock:
            before = len(self._facts_cache)
            self._facts_cache = [f for f in self._facts_cache if f.strip() != target]
            removed = len(self._facts_cache) < before
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, fact_text FROM long_term_facts")
                for row_id, enc in cursor.fetchall():
                    if self._decrypt(enc).strip() == target:
                        cursor.execute("DELETE FROM long_term_facts WHERE id=?", (row_id,))
                        removed = True
                conn.commit()
        except Exception as e:
            logger.error(f"Error deleting fact: {e}")
        return removed

    # ==========================================
    # Reminders System
    # ==========================================
    def save_reminder(self, task: str, run_date: str) -> int:
        self._ensure_initialized()
        self.get_pending_reminders.cache_clear()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO reminders (task, run_date, status) VALUES (?, ?, 'pending')", (self._encrypt(task), run_date))
                conn.commit()
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Error saving reminder: {e}")
            return -1

    @functools.lru_cache(maxsize=2)
    def get_pending_reminders(self):
        self._ensure_initialized()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, task, run_date FROM reminders WHERE status='pending'")
                return [{"id": row[0], "task": self._decrypt(row[1]), "run_date": row[2]} for row in cursor.fetchall()]
        except Exception:
            return []

    def mark_reminder_completed(self, reminder_id: int):
        self._ensure_initialized()
        self.get_pending_reminders.cache_clear()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE reminders SET status='completed' WHERE id=?", (reminder_id,))
                conn.commit()
        except Exception as e:
            logger.error(f"Error marking reminder complete: {e}")

    # ==========================================
    # Workflows System
    # ==========================================
    def save_workflow(self, name: str, actions: list):
        self._ensure_initialized()
        self.get_workflows.cache_clear()
        def _write_db():
            try:
                actions_json = json.dumps(actions)
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO workflows (name, actions) 
                        VALUES (?, ?)
                        ON CONFLICT(name) DO UPDATE SET actions=excluded.actions
                    """, (self._encrypt(name), self._encrypt(actions_json)))
                    conn.commit()
            except Exception as e:
                logger.error(f"Error saving workflow: {e}")
        threading.Thread(target=_write_db, daemon=True).start()

    @functools.lru_cache(maxsize=2)
    def get_workflows(self):
        self._ensure_initialized()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT name, actions FROM workflows")
                workflows = []
                for row in cursor.fetchall():
                    try:
                        name = self._decrypt(row[0])
                        actions_json = self._decrypt(row[1])
                        workflows.append({"name": name, "actions": json.loads(actions_json)})
                    except:
                        pass
                
                # Seed default if empty
                if not workflows:
                    default_actions = [
                        {"tool": "open_app", "args": {"app_name": "chrome"}},
                        {"tool": "system_control", "args": {"action": "volume_up"}}
                    ]
                    self.save_workflow("Morning Routine", default_actions)
                    workflows.append({"name": "Morning Routine", "actions": default_actions})
                
                return workflows
        except Exception:
            return []

    def delete_workflow(self, name: str):
        self._ensure_initialized()
        self.get_workflows.cache_clear()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM workflows WHERE name=?", (self._encrypt(name),))
                conn.commit()
        except Exception as e:
            logger.error(f"Error deleting workflow: {e}")

    # ==========================================
    # App Usage (Auto Memory)
    # ==========================================
    def log_app_usage(self, app_name: str):
        self._ensure_initialized()
        self.get_top_apps.cache_clear()
        def _write_db():
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO app_usage (app_name, open_count, last_opened) 
                        VALUES (?, 1, CURRENT_TIMESTAMP)
                        ON CONFLICT(app_name) DO UPDATE SET open_count = open_count + 1, last_opened = CURRENT_TIMESTAMP
                    """, (self._encrypt(app_name),))
                    conn.commit()
            except Exception as e:
                logger.error(f"Error logging app usage: {e}")
        threading.Thread(target=_write_db, daemon=True).start()

    @functools.lru_cache(maxsize=2)
    def get_top_apps(self, limit: int = 3):
        self._ensure_initialized()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT app_name, open_count FROM app_usage ORDER BY open_count DESC LIMIT ?", (limit,))
                return [{"app_name": self._decrypt(row[0]), "count": row[1]} for row in cursor.fetchall()]
        except Exception:
            return []

    # ==========================================
    # Export / Import
    # ==========================================
    def export_memory(self) -> str:
        """Exports the entire decrypted database to a JSON string."""
        self._ensure_initialized()
        export_data = {
            "preferences": self.get_all_preferences(),
            "projects": self.get_recent_projects(100),
            "facts": self.get_all_facts(),
            "history": self.get_recent_history(100),
            "tasks": self.get_task_history(100),
            "notes": self.get_notes(100),
            "reminders": self.get_pending_reminders(),
            "app_usage": self.get_top_apps(50)
        }
        return json.dumps(export_data, indent=2)

    # ==========================================
    # Performance Monitoring
    # ==========================================
    def log_performance(self, cpu: float, ram: float, disk: float, net_sent: float, net_recv: float):
        self._ensure_initialized()
        def _write_db():
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO performance_logs (cpu, ram, disk, net_sent, net_recv) 
                        VALUES (?, ?, ?, ?, ?)
                    """, (cpu, ram, disk, net_sent, net_recv))
                    
                    # Keep only last 1440 entries (24 hours at 1/min)
                    cursor.execute("""
                        DELETE FROM performance_logs WHERE id NOT IN (
                            SELECT id FROM performance_logs ORDER BY id DESC LIMIT 1440
                        )
                    """)
                    conn.commit()
            except Exception as e:
                logger.error(f"Error logging performance: {e}")
        threading.Thread(target=_write_db, daemon=True).start()

    def get_performance_history(self, limit: int = 60):
        self._ensure_initialized()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT cpu, ram, disk, net_sent, net_recv, timestamp 
                    FROM performance_logs 
                    ORDER BY id DESC LIMIT ?
                """, (limit,))
                results = []
                for row in reversed(cursor.fetchall()):
                    results.append({
                        "cpu": row[0],
                        "ram": row[1],
                        "disk": row[2],
                        "net_sent": row[3],
                        "net_recv": row[4],
                        "timestamp": row[5]
                    })
                return results
        except Exception:
            return []

    # ==========================================
    # AI Monitoring Logs
    # ==========================================
    def log_event(self, event_type: str, description: str):
        self._ensure_initialized()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO event_timeline (event_type, description) VALUES (?, ?)", (event_type, description))
                conn.commit()
        except Exception as e:
            logger.error(f"Error logging event: {e}")
            
    def log_command(self, command: str, source: str, status: str = "success"):
        self._ensure_initialized()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO command_history (command, source, status) VALUES (?, ?, ?)", (command, source, status))
                conn.commit()
        except Exception as e:
            logger.error(f"Error logging command: {e}")

    def close(self):
        logger.info("Database closed.")
            
db = MemoryDB()
