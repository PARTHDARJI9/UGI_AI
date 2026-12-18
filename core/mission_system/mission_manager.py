import logging
from typing import List, Dict, Optional
from memory.db_manager import db

logger = logging.getLogger("ugi_core.mission_system")

class MissionManager:
    """
    Manages complex, multi-step goals (Missions).
    """
    
    def __init__(self, state_manager=None):
        self.state_manager = state_manager
        
    def create_mission(self, name: str, description: str, priority: str = "NORMAL") -> int:
        """Creates a new mission and returns its ID."""
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO missions (name, description, priority)
                    VALUES (?, ?, ?)
                """, (name, description, priority))
                conn.commit()
                mission_id = cursor.lastrowid
                logger.info(f"[MissionManager] Created Mission #{mission_id}: {name}")
                return mission_id
        except Exception as e:
            logger.error(f"[MissionManager] Failed to create mission: {e}")
            return -1

    def update_mission_status(self, mission_id: int, status: str):
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE missions SET status = ?, updated_time = CURRENT_TIMESTAMP WHERE id = ?
                """, (status, mission_id))
                conn.commit()
                logger.info(f"[MissionManager] Mission #{mission_id} status updated to {status}")
        except Exception as e:
            logger.error(f"[MissionManager] Failed to update mission status: {e}")

    def add_task_to_mission(self, mission_id: int, name: str, description: str, assigned_agent: str = None) -> int:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO mission_tasks (mission_id, name, description, assigned_agent)
                    VALUES (?, ?, ?, ?)
                """, (mission_id, name, description, assigned_agent))
                conn.commit()
                task_id = cursor.lastrowid
                return task_id
        except Exception as e:
            logger.error(f"[MissionManager] Failed to add task to mission: {e}")
            return -1

    def update_task_status(self, task_id: int, status: str, result: str = None, error_msg: str = None):
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE mission_tasks 
                    SET status = ?, result = ?, error_msg = ?, updated_time = CURRENT_TIMESTAMP 
                    WHERE id = ?
                """, (status, result, error_msg, task_id))
                conn.commit()
        except Exception as e:
            logger.error(f"[MissionManager] Failed to update task status: {e}")

mission_manager = MissionManager()
