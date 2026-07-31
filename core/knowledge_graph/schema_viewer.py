import sqlite3
import os
from typing import Dict, List, Any

class SchemaViewer:
    """Extracts database schema information from SQLite databases."""
    
    @staticmethod
    def extract_schema(db_path: str) -> Dict[str, Any]:
        """Returns tables, columns, and foreign keys."""
        if not os.path.exists(db_path):
            return {"error": f"Database not found at {db_path}"}
            
        schema = {}
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Get all tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = [row[0] for row in cursor.fetchall() if row[0] != "sqlite_sequence"]
            
            for table in tables:
                # Get columns
                cursor.execute(f"PRAGMA table_info({table});")
                columns_info = cursor.fetchall()
                columns = [{"cid": col[0], "name": col[1], "type": col[2], "notnull": col[3], "dflt_value": col[4], "pk": col[5]} for col in columns_info]
                
                # Get foreign keys
                cursor.execute(f"PRAGMA foreign_key_list({table});")
                fk_info = cursor.fetchall()
                foreign_keys = [{"id": fk[0], "seq": fk[1], "table": fk[2], "from": fk[3], "to": fk[4]} for fk in fk_info]
                
                schema[table] = {
                    "columns": columns,
                    "foreign_keys": foreign_keys
                }
                
            conn.close()
        except Exception as e:
            return {"error": str(e)}
            
        return schema
