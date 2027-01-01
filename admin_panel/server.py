from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
import psutil
import asyncio
import json
import os
import platform
import secrets
from logs.logger import setup_logger
from core.tool_manager.permission_system import permission_system

admin_router = APIRouter()
access_logger = setup_logger("admin_access")

_ADMIN_PIN = (os.getenv("UGI_ADMIN_PIN", "").strip()) or str(secrets.randbelow(90000000) + 10000000)
if _ADMIN_PIN == "0000":
    _ADMIN_PIN = str(secrets.randbelow(90000000) + 10000000)
_ADMIN_TOKENS: set[str] = set()


async def admin_auth_middleware(request: Request, call_next):
    """Require valid login token for admin API endpoints (exempts /admin/login and static UI)."""
    path = request.url.path or "/"
    if path in ("/", "/admin/login") or path.startswith("/assets"):
        return await call_next(request)
    token = request.headers.get("X-Admin-Token") or request.cookies.get("admin_token") or ""
    if not token:
        auth_h = request.headers.get("Authorization", "")
        if auth_h.startswith("Bearer "):
            token = auth_h[7:].strip()
    if token not in _ADMIN_TOKENS:
        return JSONResponse(status_code=401, content={"detail": "Admin login required"})
    return await call_next(request)


@admin_router.post("/admin/login")
async def admin_login(request: Request):
    data = await request.json()
    pin = str(data.get("pin") or "").strip()
    if not pin or pin == "0000" or not secrets.compare_digest(pin, _ADMIN_PIN):
        return JSONResponse(status_code=401, content={"detail": "Invalid admin PIN"})
    tok = secrets.token_urlsafe(32)
    _ADMIN_TOKENS.add(tok)
    resp = JSONResponse({"status": "ok", "token": tok})
    resp.set_cookie("admin_token", tok, httponly=True, samesite="lax")
    return resp

pipeline_manager = None

def set_pipeline_manager(pm):
    global pipeline_manager
    pipeline_manager = pm

import threading
_main_loop = None

def get_main_loop():
    global _main_loop
    if _main_loop is None:
        try:
            _main_loop = asyncio.get_running_loop()
        except RuntimeError:
            pass
    return _main_loop

def broadcast_chat_message(sender: str, text: str):
    import time
    import json
    import asyncio
    msg = json.dumps({
        "type": "chat",
        "sender": sender,
        "text": text,
        "timestamp": time.strftime("%I:%M:%S %p")
    })
    loop = get_main_loop()
    if loop and loop.is_running():
        try:
            # If we are in the main thread with the loop
            current_loop = asyncio.get_running_loop()
            current_loop.create_task(manager.broadcast(msg))
        except RuntimeError:
            # We are in a worker thread
            asyncio.run_coroutine_threadsafe(manager.broadcast(msg), loop)
    else:
        try:
            asyncio.run(manager.broadcast(msg))
        except Exception:
            pass

@admin_router.post("/api/chat")
async def chat_endpoint(request: Request):
    # Store the main loop on first request if it wasn't captured yet
    get_main_loop()
    try:
        data = await request.json()
        message = data.get("message", "")
        broadcast_chat_message("user", message)
        broadcast_ai_state("THINKING", f"Processing: {message[:30]}")

        if pipeline_manager:
            # Route directly through central PipelineManager
            pipeline_manager.process_text_command(message)
            return {"status": "success", "message": "Command dispatched to UGI Core"}
        else:
            # Standalone fallback if pipeline is still starting
            fallback = f"કમાન્ડ '{message}' પ્રાપ્ત થયો છે."
            broadcast_ai_state("IDLE", fallback)
            broadcast_chat_message("ai", fallback)
            return {"status": "success", "response": fallback}
    except Exception as e:
        logger.error(f"[ChatEndpoint] Error processing command: {e}")
        err_msg = f"માફ કરજો, કમાન્ડ એક્ઝિક્યુટ કરવામાં એરર આવી: {str(e)}"
        broadcast_ai_state("IDLE", err_msg)
        broadcast_chat_message("ai", err_msg)
        return {"status": "error", "response": err_msg}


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

def _sandbox_callback(req_id, command, risk_level):
    msg = json.dumps({
        "type": "security_alert",
        "req_id": req_id,
        "command": command,
        "risk_level": risk_level
    })
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(manager.broadcast(msg))
    except RuntimeError:
        pass

permission_system.set_bridge_callback(_sandbox_callback)

@admin_router.post("/admin/security/resolve")
async def resolve_security(data: dict):
    req_id = data.get("req_id")
    approved = data.get("approved", False)
    if req_id:
        permission_system.resolve_approval(req_id, approved)
        return {"status": "success"}
    return {"status": "error", "message": "Missing req_id"}

@admin_router.get("/admin")
@admin_router.get("/admin/")
async def get_admin_panel(request: Request):
    access_logger.info(f"Admin Panel accessed from IP: {request.client.host}")
    index_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return HTMLResponse(content="<h1>Admin Panel API</h1><p>index.html not found.</p>")

def broadcast_ai_state(state: str, message: str = ""):
    """Broadcasts AI state change to all connected WebSocket clients."""
    msg = json.dumps({
        "type": "ai_state",
        "state": state,
        "message": message
    })
    loop = get_main_loop()
    if loop and loop.is_running():
        try:
            current_loop = asyncio.get_running_loop()
            current_loop.create_task(manager.broadcast(msg))
        except RuntimeError:
            asyncio.run_coroutine_threadsafe(manager.broadcast(msg), loop)
    else:
        try:
            asyncio.run(manager.broadcast(msg))
        except Exception:
            pass

def broadcast_tool_event(tool_name: str, status: str, progress: int = 100, output: str = ""):
    """Broadcasts real tool execution lifecycle to Command Center."""
    import time
    msg = json.dumps({
        "type": "tool_event",
        "tool": tool_name,
        "status": status,
        "progress": progress,
        "output": output,
        "timestamp": time.strftime("%I:%M:%S %p")
    })
    loop = get_main_loop()
    if loop and loop.is_running():
        try:
            current_loop = asyncio.get_running_loop()
            current_loop.create_task(manager.broadcast(msg))
        except RuntimeError:
            asyncio.run_coroutine_threadsafe(manager.broadcast(msg), loop)
    else:
        try:
            asyncio.run(manager.broadcast(msg))
        except Exception:
            pass

def broadcast_activity_event(label: str, category: str = "SYSTEM", status: str = "info"):
    """Broadcasts activity timeline event."""
    import time
    msg = json.dumps({
        "type": "activity_event",
        "id": str(time.time()),
        "time": time.strftime("%I:%M:%S %p"),
        "label": label,
        "category": category,
        "status": status
    })
    loop = get_main_loop()
    if loop and loop.is_running():
        try:
            current_loop = asyncio.get_running_loop()
            current_loop.create_task(manager.broadcast(msg))
        except RuntimeError:
            asyncio.run_coroutine_threadsafe(manager.broadcast(msg), loop)
    else:
        try:
            asyncio.run(manager.broadcast(msg))
        except Exception:
            pass

@admin_router.websocket("/admin/ws")
async def websocket_endpoint(websocket: WebSocket):
    get_main_loop()
    await manager.connect(websocket)
    
    async def stats_loop():
        try:
            import time
            from memory.db_manager import db
            last_log_time = 0
            last_net_time = time.time()
            last_net_io = psutil.net_io_counters()
            last_proc_time = 0
            cached_top_processes = []
            
            while True:
                now = time.time()
                cpu = psutil.cpu_percent(interval=None)
                ram = psutil.virtual_memory().percent
                disk = psutil.disk_usage('/').percent
                net_io = psutil.net_io_counters()
                
                # Compute live transfer speed (bytes per second)
                elapsed = max(0.1, now - last_net_time)
                sent_speed = max(0, (net_io.bytes_sent - last_net_io.bytes_sent) / elapsed)
                recv_speed = max(0, (net_io.bytes_recv - last_net_io.bytes_recv) / elapsed)
                last_net_time = now
                last_net_io = net_io
                
                # Battery
                battery = psutil.sensors_battery()
                battery_percent = round(battery.percent, 1) if battery else 100
                is_plugged = battery.power_plugged if battery else True
                
                # Lightweight process count (0ms overhead)
                process_count = len(psutil.pids())
                    
                # Query top processes only once every 5 seconds to eliminate CPU overhead
                if now - last_proc_time >= 5:
                    try:
                        procs = [p for p in psutil.process_iter(['name', 'memory_percent', 'pid', 'cpu_percent'])]
                        procs = sorted(procs, key=lambda p: p.info['memory_percent'] or 0, reverse=True)[:5]
                        cached_top_processes = [
                            {
                                "name": p.info['name'] or 'system',
                                "mem": round(p.info['memory_percent'] or 0, 1),
                                "pid": p.info['pid'],
                                "cpu": round(p.info.get('cpu_percent') or 0, 1)
                            } for p in procs
                        ]
                    except:
                        pass
                    last_proc_time = now
                
                # Log to DB every 60 seconds
                if now - last_log_time >= 60:
                    db.log_performance(cpu, ram, disk, net_io.bytes_sent, net_io.bytes_recv)
                    last_log_time = now
                
                # Services status check
                services = {
                    "ollama": "OFFLINE",
                    "stt": "OFFLINE",
                    "tts": "OFFLINE",
                    "memory": "OFFLINE",
                    "wake_word": "OFFLINE"
                }
                wake_word_active = False
                model_name = "unknown"
                
                # Check Ollama actual socket
                try:
                    import socket
                    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                        s.settimeout(0.1)
                        if s.connect_ex(('127.0.0.1', 11434)) == 0:
                            services["ollama"] = "ONLINE"
                        else:
                            services["ollama"] = "OFFLINE"
                except Exception:
                    pass
                
                if pipeline_manager:
                    # Check STT actual microphone state
                    if hasattr(pipeline_manager, 'stt'):
                        is_active = getattr(pipeline_manager.stt, '_is_listening', False) or getattr(pipeline_manager.stt, 'is_listening', False)
                        services["stt"] = "ACTIVE" if is_active else "READY"
                    else:
                        services["stt"] = "OFFLINE"

                    services["tts"] = "READY" if hasattr(pipeline_manager, 'tts') else "OFFLINE"
                    services["memory"] = "ONLINE" if hasattr(pipeline_manager, 'memory') else "OFFLINE"
                    
                    if hasattr(pipeline_manager, 'wakeword'):
                        services["wake_word"] = "ACTIVE" if getattr(pipeline_manager.wakeword, 'is_listening', False) else "PAUSED"
                        wake_word_active = getattr(pipeline_manager.wakeword, 'is_listening', False)
                    
                    if hasattr(pipeline_manager, 'brain'):
                        model_name = getattr(pipeline_manager.brain, 'current_model', "llama3.2:3b")

                stats = {
                    "type": "stats",
                    "cpu": cpu,
                    "ram": ram,
                    "disk": disk,
                    "network_sent": sent_speed,
                    "network_recv": recv_speed,
                    "network_sent_total": net_io.bytes_sent,
                    "network_recv_total": net_io.bytes_recv,
                    "battery": battery_percent,
                    "is_plugged": is_plugged,
                    "threads": process_count,
                    "active_tasks": len(asyncio.all_tasks()) if asyncio.get_running_loop() else 0,
                    "top_processes": cached_top_processes,
                    "services": services,
                    "wake_word_active": wake_word_active,
                    "model_name": model_name
                }
                await manager.send_personal_message(json.dumps(stats), websocket)
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            pass
        except Exception:
            pass

    loop_task = asyncio.create_task(stats_loop())
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        loop_task.cancel()
    except Exception:
        manager.disconnect(websocket)
        loop_task.cancel()

@admin_router.post("/admin/control/{action}")
async def admin_control(action: str, request: Request):
    access_logger.info(f"Admin Control Action Triggered: {action} by IP: {request.client.host}")
    global pipeline_manager
    try:
        if action == "restart_ai":
            if pipeline_manager and hasattr(pipeline_manager, 'brain'):
                from core.ai_engine.ai_engine import AIBrain
                pipeline_manager.brain = AIBrain(pipeline_manager.state_manager)
            return {"status": "success", "message": "AI Brain re-initialized successfully"}
        elif action == "restart_voice":
            if pipeline_manager and hasattr(pipeline_manager, 'stt'):
                pipeline_manager.stt.stop()
            if pipeline_manager and hasattr(pipeline_manager, 'wakeword'):
                pipeline_manager.wakeword.stop()
                pipeline_manager.wakeword.start_listening(pipeline_manager.on_wake_word_detected)
            return {"status": "success", "message": "Voice STT & Wake Word restarted"}
        elif action == "restart_wakeword":
            if pipeline_manager and hasattr(pipeline_manager, 'wakeword'):
                pipeline_manager.wakeword.stop()
                pipeline_manager.wakeword.start_listening(pipeline_manager.on_wake_word_detected)
            return {"status": "success", "message": "Wake Word Engine restarted"}
        elif action == "clear_context":
            from core.utils.memory_manager import MemoryManager
            MemoryManager.aggressive_cleanup()
            return {"status": "success", "message": "Context and RAM cache cleared"}
        elif action == "reload_models":
            from memory.knowledge_manager import knowledge_manager
            knowledge_manager.refresh_knowledge_base()
            return {"status": "success", "message": "Knowledge Base & Models reloaded"}
        elif action == "toggle_mic":
            if pipeline_manager and hasattr(pipeline_manager, 'wakeword'):
                if pipeline_manager.wakeword._is_listening:
                    pipeline_manager.wakeword.stop()
                    msg = "Microphone muted"
                else:
                    pipeline_manager.wakeword.start_listening(pipeline_manager.on_wake_word_detected)
                    msg = "Microphone unmuted"
                return {"status": "success", "message": msg}
            return {"status": "success", "message": "Microphone state updated"}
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
    except Exception as e:
        access_logger.error(f"Error executing admin action {action}: {e}")
        return {"status": "error", "message": str(e)}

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
        pin = os.getenv("UGI_MOBILE_PIN", "").strip()
        if pin == "0000":
            pin = ""
        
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

@admin_router.get("/friday/token")
async def get_friday_token(participant_name: str = "User"):
    from config.settings import settings
    import os
    try:
        from livekit import api
        
        url = settings.LIVEKIT_URL
        api_key = settings.LIVEKIT_API_KEY
        api_secret = settings.LIVEKIT_API_SECRET
        
        if not url or not api_key or not api_secret:
            return {"status": "error", "message": "LiveKit credentials not found in settings."}
            
        token = api.AccessToken(api_key, api_secret) \
            .with_identity(participant_name) \
            .with_name(participant_name) \
            .with_grants(api.VideoGrants(
                room_join=True,
                room="friday-room",
            )).to_jwt()
            
        return {"status": "success", "token": token, "url": url}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.get("/friday")
async def get_friday_ui():
    index_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ui", "friday_web_ui", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return HTMLResponse(content="<h1>F.R.I.D.A.Y. UI</h1><p>index.html not found. Check ui/friday_web_ui folder.</p>")

# =========================================================================
# UGI COMMAND CENTER REST EXTENSIONS
# =========================================================================

SECURITY_LEVEL = "SECURE"

@admin_router.get("/api/security/level")
async def get_security_level():
    return {"status": "success", "level": SECURITY_LEVEL}

@admin_router.post("/api/security/level")
async def set_security_level(request: Request):
    global SECURITY_LEVEL
    data = await request.json()
    new_lvl = data.get("level", "SECURE").upper()
    if new_lvl in ["SECURE", "DEFENSE", "LOCKDOWN"]:
        SECURITY_LEVEL = new_lvl
        broadcast_activity_event(f"Security Level changed to {SECURITY_LEVEL}", category="SECURITY", status="warning" if SECURITY_LEVEL != "SECURE" else "info")
        return {"status": "success", "level": SECURITY_LEVEL}
    return {"status": "error", "message": "Invalid security level"}

@admin_router.get("/api/missions")
async def get_missions():
    try:
        from memory.db_manager import db
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, name, description, status, priority, created_time FROM missions ORDER BY id DESC LIMIT 10")
            missions = [
                {
                    "id": row[0],
                    "name": row[1],
                    "description": row[2],
                    "status": row[3],
                    "priority": row[4],
                    "created_time": row[5]
                } for row in cursor.fetchall()
            ]
        return {"status": "success", "data": missions}
    except Exception as e:
        return {"status": "success", "data": []}

@admin_router.post("/api/missions/create")
async def create_mission_endpoint(request: Request):
    try:
        data = await request.json()
        name = data.get("name", "Autonomous Goal")
        desc = data.get("description", "")
        from core.mission_system.mission_manager import mission_manager
        m_id = mission_manager.create_mission(name, desc)
        broadcast_activity_event(f"New Mission #{m_id} created: {name}", category="MISSION", status="info")
        return {"status": "success", "mission_id": m_id}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@admin_router.get("/api/settings/all")
async def get_all_settings():
    from config.settings import settings as app_settings
    return {
        "status": "success",
        "data": {
            "voice": {
                "TTS_DEFAULT_VOICE_GU": getattr(app_settings, "TTS_DEFAULT_VOICE_GU", "gu-IN-DhwaniNeural"),
                "TTS_DEFAULT_VOICE_HI": getattr(app_settings, "TTS_DEFAULT_VOICE_HI", "hi-IN-SwaraNeural"),
                "TTS_DEFAULT_VOICE_EN": getattr(app_settings, "TTS_DEFAULT_VOICE_EN", "en-US-AriaNeural"),
                "VOICE_RATE": getattr(app_settings, "VOICE_RATE", "+0%"),
                "WAKE_WORD": getattr(app_settings, "WAKE_WORD", "hey_jarvis")
            },
            "ai": {
                "AI_PROVIDER": getattr(app_settings, "AI_PROVIDER", "openai"),
                "FAST_MODEL": getattr(app_settings, "FAST_MODEL", "gpt-3.5-turbo"),
                "ADVANCED_MODEL": getattr(app_settings, "ADVANCED_MODEL", "gpt-4o"),
                "TEMPERATURE": 0.7
            },
            "security": {
                "SECURITY_SANDBOX_MODE": getattr(app_settings, "SECURITY_SANDBOX_MODE", True),
                "SECURITY_LEVEL": SECURITY_LEVEL
            }
        }
    }


