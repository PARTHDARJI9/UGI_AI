from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse, FileResponse
import psutil
import asyncio
import json
import os
import platform
from logs.logger import setup_logger

admin_router = APIRouter()
access_logger = setup_logger("admin_access")

class AdminWebSocketManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                pass

manager = AdminWebSocketManager()

@admin_router.get("/admin")
@admin_router.get("/admin/")
async def get_admin_panel(request: Request):
    access_logger.info(f"Admin Panel accessed from IP: {request.client.host}")
    index_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return HTMLResponse(content="<h1>Admin Panel API</h1><p>index.html not found.</p>")

@admin_router.websocket("/admin/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        last_log_time = 0
        while True:
            import time
            from memory.db_manager import db
            # High frequency stats broadcast for Jarvis Dashboard
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            disk = psutil.disk_usage('/').percent
            net_io = psutil.net_io_counters()
            
            threads = 0
            # Try to get process count/thread count smoothly
            try:
                threads = sum(p.num_threads() for p in psutil.process_iter(['num_threads']) if p.info['num_threads'])
            except:
                pass
                
            # Get Top 5 Memory Heavy Processes
            top_processes = []
            try:
                procs = [p for p in psutil.process_iter(['name', 'memory_percent', 'pid'])]
                procs = sorted(procs, key=lambda p: p.info['memory_percent'] or 0, reverse=True)[:5]
                top_processes = [{"name": p.info['name'], "mem": round(p.info['memory_percent'] or 0, 1), "pid": p.info['pid']} for p in procs]
            except:
                pass
            
            # Log to DB every 60 seconds
            current_time = time.time()
            if current_time - last_log_time >= 60:
                db.log_performance(cpu, ram, disk, net_io.bytes_sent, net_io.bytes_recv)
                last_log_time = current_time
            
            stats = {
                "type": "stats",
                "cpu": cpu,
                "ram": ram,
                "disk": disk,
                "network_sent": net_io.bytes_sent,
                "network_recv": net_io.bytes_recv,
                "threads": threads,
                "active_tasks": len(asyncio.all_tasks()) if asyncio.get_running_loop() else 0,
                "top_processes": top_processes
            }
            await manager.send_personal_message(json.dumps(stats), websocket)
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        manager.disconnect(websocket)

@admin_router.post("/admin/control/{action}")
async def admin_control(action: str, request: Request):
    access_logger.info(f"Admin Control Action Triggered: {action} by IP: {request.client.host}")
    # Simulated Actions for Command Center
    if action == "restart_ai":
        return {"status": "success", "message": "AI Core Restarted"}
    elif action == "restart_voice":
        return {"status": "success", "message": "Voice Engine Restarted"}
    elif action == "restart_wakeword":
        return {"status": "success", "message": "Wake Word Engine Restarted"}
    elif action == "clear_context":
        return {"status": "success", "message": "Context Cleared"}
    elif action == "reload_models":
        return {"status": "success", "message": "Models Reloaded"}
    elif action == "toggle_mic":
        return {"status": "success", "message": "Microphone Toggled"}
    elif action == "clear_tts_cache":
        import shutil
        from config.settings import settings as app_settings
        cache_dir = os.path.join(app_settings.BASE_DIR, "data", "tts_cache")
        try:
            if os.path.exists(cache_dir):
                shutil.rmtree(cache_dir)
                os.makedirs(cache_dir, exist_ok=True)
                return {"status": "success", "message": "TTS Cache Cleared"}
            return {"status": "success", "message": "TTS Cache already empty"}
        except Exception as e:
            return {"status": "error", "message": str(e)}
    return {"status": "error", "message": f"Unknown action: {action}"}

@admin_router.get("/admin/settings/voice")
async def get_voice_settings():
    from config.settings import settings as app_settings
    return {
        "status": "success",
        "data": {
            "TTS_DEFAULT_VOICE_GU": app_settings.TTS_DEFAULT_VOICE_GU,
            "TTS_DEFAULT_VOICE_HI": app_settings.TTS_DEFAULT_VOICE_HI,
            "TTS_DEFAULT_VOICE_EN": app_settings.TTS_DEFAULT_VOICE_EN,
            "TTS_CACHE_ENABLED": app_settings.TTS_CACHE_ENABLED
        }
    }

@admin_router.post("/admin/settings/voice")
async def update_voice_settings(request: Request):
    from config.settings import env_path, settings as app_settings
    from dotenv import set_key
    try:
        data = await request.json()
        if "TTS_DEFAULT_VOICE_GU" in data:
            val = data["TTS_DEFAULT_VOICE_GU"]
            set_key(env_path, "TTS_DEFAULT_VOICE_GU", val)
            app_settings.TTS_DEFAULT_VOICE_GU = val
            
        if "TTS_DEFAULT_VOICE_HI" in data:
            val = data["TTS_DEFAULT_VOICE_HI"]
            set_key(env_path, "TTS_DEFAULT_VOICE_HI", val)
            app_settings.TTS_DEFAULT_VOICE_HI = val
            
        if "TTS_DEFAULT_VOICE_EN" in data:
            val = data["TTS_DEFAULT_VOICE_EN"]
            set_key(env_path, "TTS_DEFAULT_VOICE_EN", val)
            app_settings.TTS_DEFAULT_VOICE_EN = val
            
        if "TTS_CACHE_ENABLED" in data:
            val = str(data["TTS_CACHE_ENABLED"])
            set_key(env_path, "TTS_CACHE_ENABLED", val)
            app_settings.TTS_CACHE_ENABLED = val.lower() in ("true", "1", "yes")

        return {"status": "success", "message": "Voice settings updated successfully. Restart Voice Engine to apply."}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.get("/admin/memory/stats")
async def get_memory_stats():
    from memory.db_manager import db
    try:
        stats = {
            "total_notes": len(db.get_notes(1000)),
            "total_reminders": len(db.get_pending_reminders()),
            "total_projects": len(db.get_recent_projects(1000)),
            "total_preferences": len(db.get_all_preferences()),
            "total_history": len(db.get_recent_history(1000)),
            "top_apps": db.get_top_apps(5)
        }
        return {"status": "success", "data": stats}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.get("/admin/memory/export")
async def export_memory_db():
    from memory.db_manager import db
    from fastapi.responses import PlainTextResponse
    try:
        data = db.export_memory()
        return PlainTextResponse(content=data, media_type="application/json")
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.get("/admin/vision/ocr")
async def trigger_ocr_scan():
    try:
        from core.vision.screen_reader import screen_reader
        text = screen_reader.analyze_screen()
        return {"status": "success", "text": text}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.get("/admin/vision/sentry")
async def get_sentry_data():
    try:
        import os
        from memory.db_manager import db
        import base64
        
        # Get latest intruder photo
        intruder_dir = "intruders"
        latest_photo = None
        photo_b64 = None
        
        if os.path.exists(intruder_dir):
            files = [f for f in os.listdir(intruder_dir) if f.endswith(".jpg")]
            if files:
                latest_photo = max(files, key=lambda x: os.path.getctime(os.path.join(intruder_dir, x)))
                photo_path = os.path.join(intruder_dir, latest_photo)
                with open(photo_path, "rb") as image_file:
                    photo_b64 = "data:image/jpeg;base64," + base64.b64encode(image_file.read()).decode('utf-8')
        
        # Get latest intruder note from DB
        notes = db.get_notes(limit=20)
        latest_note = next((n for n in notes if "Intruder Alert" in n.get('title', '')), None)
        
        return {
            "status": "success", 
            "data": {
                "photo": photo_b64,
                "description": latest_note['content'] if latest_note else "No intruder descriptions found."
            }
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.get("/admin/automation/workflows")
async def get_all_workflows():
    try:
        from memory.db_manager import db
        wfs = db.get_workflows()
        return {"status": "success", "data": wfs}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.post("/api/workflows")
async def save_workflow_json(request: Request):
    try:
        data = await request.json()
        name = data.get("name", "Untitled")
        import os
        from config.settings import settings
        workflows_dir = os.path.join(settings.BASE_DIR, "data", "workflows")
        os.makedirs(workflows_dir, exist_ok=True)
        filepath = os.path.join(workflows_dir, f"{name.replace(' ', '_')}.json")
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        return {"status": "success", "message": "Saved"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.get("/api/workflows")
async def get_workflow_json():
    try:
        import os
        from config.settings import settings
        workflows_dir = os.path.join(settings.BASE_DIR, "data", "workflows")
        if not os.path.exists(workflows_dir):
            return {"status": "success", "data": []}
        wfs = []
        for f in os.listdir(workflows_dir):
            if f.endswith('.json'):
                with open(os.path.join(workflows_dir, f), 'r') as file:
                    wfs.append(json.load(file))
        return {"status": "success", "data": wfs}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.post("/admin/automation/workflows")
async def execute_or_save_workflow(request: Request):
    try:
        data = await request.json()
        action = data.get("action")
        name = data.get("name")
        
        from memory.db_manager import db
        from automation.workflow_manager import workflow_manager
        
        if action == "execute":
            res = workflow_manager.execute_workflow(name)
            return {"status": "success", "message": res}
        elif action == "delete":
            db.delete_workflow(name)
            return {"status": "success", "message": f"Deleted workflow {name}"}
            
        return {"status": "error", "message": "Unknown action"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.get("/admin/plugins")
async def get_plugins():
    try:
        from core.plugins.plugin_manager import plugin_manager
        plugins = plugin_manager.load_all_plugins()
        return {"status": "success", "data": plugins}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.get("/admin/logs")
async def get_system_logs():
    import os
    from config.settings import settings
    logs_data = {}
    log_files = ["ai.log", "voice.log", "error.log", "system.log"]
    
    for lf in log_files:
        path = os.path.join(settings.BASE_DIR, "logs", lf)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                # Get last 50 lines to prevent massive payload
                lines = f.readlines()[-50:]
                logs_data[lf] = "".join(lines)
        else:
            logs_data[lf] = "[No log file found]"
            
    return {"status": "success", "data": logs_data}

@admin_router.get("/admin/system/history")
async def get_system_history():
    try:
        from memory.db_manager import db
        history = db.get_performance_history(60) # last 60 minutes
        return {"status": "success", "data": history}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.post("/admin/recovery/action")
async def system_recovery_action(request: Request):
    try:
        data = await request.json()
        action = data.get("action")
        import os
        from config.settings import settings
        import shutil
        
        if action == "backup_db":
            db_path = settings.DB_PATH.replace(".db", "_encrypted.db")
            backup_path = db_path.replace(".db", "_backup.db")
            if os.path.exists(db_path):
                shutil.copy2(db_path, backup_path)
                return {"status": "success", "message": f"Database backed up successfully to {os.path.basename(backup_path)}"}
            return {"status": "error", "message": "Database file not found."}
            
        elif action == "clear_logs":
            log_dir = os.path.join(settings.BASE_DIR, "logs")
            cleared = 0
            if os.path.exists(log_dir):
                for f in os.listdir(log_dir):
                    if f.endswith(".log"):
                        open(os.path.join(log_dir, f), 'w').close()
                        cleared += 1
                return {"status": "success", "message": f"Successfully cleared {cleared} log files."}
            return {"status": "error", "message": "Log directory not found."}
            
        return {"status": "error", "message": "Unknown action"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.get("/admin/mobile/details")
async def get_mobile_details():
    try:
        import socket
        import os
        import mobile.server
        
        # Get Local IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(('8.8.8.8', 1))
            local_ip = s.getsockname()[0]
        except Exception:
            local_ip = '127.0.0.1'
        finally:
            s.close()
            
        active_port = mobile.server.ACTIVE_PORT
        pin = os.getenv("UGI_MOBILE_PIN", "0000")
        
        if not active_port:
            return {"status": "error", "message": "Mobile Server is not running or port is unknown."}
            
        url = f"http://{local_ip}:{active_port}/"
        
        return {
            "status": "success",
            "data": {
                "ip": local_ip,
                "port": active_port,
                "url": url,
                "pin": pin
            }
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.get("/admin/security/vault/status")
async def get_vault_status():
    try:
        from security.vault import vault_manager
        return {"status": "success", "data": vault_manager.get_vault_status()}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.post("/admin/security/vault/action")
async def vault_action(request: Request):
    try:
        data = await request.json()
        action = data.get("action")
        from security.vault import vault_manager
        
        if action == "encrypt":
            res = vault_manager.encrypt_vault()
            return {"status": "success", "message": res}
        elif action == "decrypt":
            res = vault_manager.decrypt_vault()
            return {"status": "success", "message": res}
            
        return {"status": "error", "message": "Unknown vault action"}
    except Exception as e:
        return {"status": "error", "message": str(e)}
