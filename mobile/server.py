import os
import sys
import json

_ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)
import base64
import ctypes
import asyncio
from typing import List
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request, HTTPException, UploadFile, File, Form, Depends
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import uvicorn
import subprocess
import shutil
import uuid
import pyautogui

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from logs.logger import logger
from automation.pc_control import PCController
from mobile.dependencies import APIDependencies
from ui.penther_pc.totp_auth import get_or_create_totp_secret, verify_totp_code
from mobile.system_monitor import SystemMonitor
from security.auth_manager import AuthManager

# Setup Limiter
limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="UGI Mobile Control API")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

ACTIVE_PORT = None

# Allow CORS for local network
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_cache_control_header(request: Request, call_next):
    logger.info(f"INCOMING REQUEST: {request.method} {request.url}")
    response = await call_next(request)
    if response.status_code == 404:
        logger.error(f"404 NOT FOUND for: {request.url}")
    if request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "public, max-age=3600"
    return response

# Authentication Pairing Code (never hardcoded 0000)
import hashlib
import hmac
import secrets
import time

_env_pin = os.getenv("UGI_MOBILE_PIN", "").strip()
if _env_pin and _env_pin != "0000":
    AUTH_PIN = _env_pin
else:
    AUTH_PIN = str(secrets.randbelow(90000000) + 10000000)
logger.info(f"PENTHER PC Pairing Code (one-time/session): {AUTH_PIN}")
print(f"\n>>> PENTHER PC PAIRING CODE (PIN): {AUTH_PIN} <<<\n", flush=True)
try:
    _pc_dir = os.path.join(os.path.expanduser("~"), ".penther_pc")
    os.makedirs(_pc_dir, exist_ok=True)
    with open(os.path.join(_pc_dir, "pairing_code.txt"), "w", encoding="utf-8") as _pf:
        _pf.write(AUTH_PIN)
except Exception:
    pass

MAX_AUTH_ATTEMPTS = 5
LOCKOUT_SECONDS = 60
_failed_attempts: dict = {}
_lockout_until: dict = {}
_device_tokens: dict = {}

get_or_create_totp_secret()

def _is_valid_pin(pin: str) -> bool:
    p = (pin or "").strip()
    if not p:
        return False
    return verify_totp_code(p) or hmac.compare_digest(p, AUTH_PIN)

def _notify_pc_connected(device_name: str):
    try:
        pdir = os.path.join(os.path.expanduser("~"), ".penther_pc")
        os.makedirs(pdir, exist_ok=True)
        with open(os.path.join(pdir, "last_connected.json"), "w", encoding="utf-8") as f:
            json.dump({"device": device_name, "ts": time.time()}, f)
    except Exception:
        pass

def _is_client_locked(client_key: str) -> int:
    until = _lockout_until.get(client_key, 0.0)
    now = time.time()
    if now < until:
        return int(until - now) + 1
    return 0

def _record_auth_failure(client_key: str):
    count = _failed_attempts.get(client_key, 0) + 1
    _failed_attempts[client_key] = count
    if count >= MAX_AUTH_ATTEMPTS:
        _lockout_until[client_key] = time.time() + LOCKOUT_SECONDS
        _failed_attempts[client_key] = 0

def _clear_auth_failures(client_key: str):
    _failed_attempts.pop(client_key, None)
    _lockout_until.pop(client_key, None)

def _issue_device_token(device_id: str, device_name: str) -> str:
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    _device_tokens[device_id] = {
        "token_hash": token_hash,
        "device_name": device_name,
        "issued_at": time.time(),
    }
    return raw_token

def _verify_device_token(device_id: str, token: str) -> bool:
    entry = _device_tokens.get(device_id)
    if not entry or not token:
        return False
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    return hmac.compare_digest(entry["token_hash"], token_hash)

# Security Dependency
security = HTTPBearer()

def verify_jwt(credentials: HTTPAuthorizationCredentials = Depends(security)):
    AuthManager.verify_token(credentials.credentials)
    return credentials.credentials

# Setup static files directory
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

ASSETS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
if os.path.exists(ASSETS_DIR):
    app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")

@app.get("/ios")
async def ios_pwa_page():
    pwa_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ios_pwa.html")
    return FileResponse(pwa_path, media_type="text/html")

@app.get("/ios/logo.png")
async def ios_pwa_logo():
    logo_path = os.path.join(ASSETS_DIR, "ugi_logo.png")
    return FileResponse(logo_path, media_type="image/png")

from admin_panel.server import admin_router
ADMIN_STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "admin_panel", "static")
app.mount("/admin_static", StaticFiles(directory=ADMIN_STATIC_DIR, html=True), name="admin_static")
app.include_router(admin_router)


class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info("Mobile client connected via WebSocket.")
        
        # Send initial state if available
        if APIDependencies.state_manager:
            state = getattr(APIDependencies.state_manager.current_state, "name", "IDLE")
            await self.send_state(state)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info("Mobile client disconnected.")

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"WebSocket broadcast error: {e}")

    async def send_state(self, state: str):
        await self.broadcast(json.dumps({"type": "state_change", "state": state}))

    def sync_broadcast_state(self, state: str):
        # We must schedule the async broadcast on the uvicorn event loop
        # Since uvicorn loop might be running, we can use asyncio.run_coroutine_threadsafe
        # But if we don't have a ref to the loop, we can just grab it if we are lucky, 
        # or we store the loop in the manager when the first client connects, or just loop through.
        # Actually, best way is to try grabbing the running loop. If it fails, not much we can do safely.
        try:
            # Create a background thread event loop just for broadcasting if needed, 
            # but wait, uvicorn runs its own loop. We should store it.
            if hasattr(self, 'server_loop') and self.server_loop:
                asyncio.run_coroutine_threadsafe(self.send_state(state), self.server_loop)
        except Exception as e:
            logger.error(f"Sync broadcast error: {e}")

    def sync_broadcast(self, data: dict):
        try:
            if hasattr(self, 'server_loop') and self.server_loop:
                asyncio.run_coroutine_threadsafe(self.broadcast(json.dumps(data)), self.server_loop)
        except Exception as e:
            logger.error(f"Sync broadcast error: {e}")

manager = ConnectionManager()

# Data models
from typing import Optional

class CommandRequest(BaseModel):
    command: str
    action: str
    extra: Optional[str] = None

class ChatRequest(BaseModel):
    text: str

class AuthRequest(BaseModel):
    pin: str = ""
    device_id: str = "mobile_default"
    device_name: str = "PENTHER Mobile"
    device_token: str = ""

class FaceRegisterRequest(BaseModel):
    image_b64: str

@app.get("/", response_class=HTMLResponse)
async def get_index():
    index_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            content = f.read()
            from fastapi.responses import Response
            return Response(content=content, media_type="text/html", headers={
                "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                "Pragma": "no-cache",
                "Expires": "0"
            })
    return "<h1>UGI Mobile UI Not Found</h1>"

@app.post("/api/register_face")
async def register_face(req: FaceRegisterRequest, token: str = Depends(verify_jwt)):
    try:
        import base64
        import os
        header, encoded = req.image_b64.split(",", 1)
        data = base64.b64decode(encoded)
        
        security_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "security")
        os.makedirs(security_dir, exist_ok=True)
        
        face_path = os.path.join(security_dir, "master_face.jpg")
        with open(face_path, "wb") as f:
            f.write(data)
            
        return {"status": "success", "message": "Face registered successfully"}
    except Exception as e:
        logger.error(f"Error saving face: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/pair")
@limiter.limit("30/minute")
async def pair_device(request: Request, req: AuthRequest):
    client_ip = request.client.host if request.client else "unknown"
    rem = _is_client_locked(client_ip)
    if rem > 0:
        raise HTTPException(status_code=429, detail=f"Too many failed attempts. Locked for {rem}s.")
    valid_pin = _is_valid_pin(req.pin)
    valid_tok = _verify_device_token(req.device_id, req.device_token)
    if not (valid_pin or valid_tok):
        _record_auth_failure(client_ip)
        raise HTTPException(status_code=401, detail="Unauthorized")
    _clear_auth_failures(client_ip)
    _notify_pc_connected(req.device_name)
    jwt_token = AuthManager.create_access_token(req.device_id)
    dev_token = _issue_device_token(req.device_id, req.device_name)
    return {"status": "ok", "token": jwt_token, "device_token": dev_token, "device_id": req.device_id}

@app.get("/api/chrome_profiles")
async def get_chrome_profiles(token: str = Depends(verify_jwt)):
    import os, json
    path = os.path.expandvars(r'%LOCALAPPDATA%\Google\Chrome\User Data')
    if not os.path.exists(path):
        return []
    profiles = [d for d in os.listdir(path) if d == 'Default' or d.startswith('Profile ')]
    res = []
    for p in profiles:
        pref_path = os.path.join(path, p, 'Preferences')
        if os.path.exists(pref_path):
            try:
                with open(pref_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                    # Try to get email and full name from account_info
                    account_info = data.get('account_info', [])
                    email = ""
                    full_name = ""
                    if account_info and len(account_info) > 0:
                        email = account_info[0].get('email', '')
                        full_name = account_info[0].get('full_name', '')
                        
                    # Fallback to profile name
                    prof_name = data.get('profile', {}).get('name', p)
                    
                    if email:
                        display_name = f"{full_name} ({email})" if full_name else email
                    else:
                        display_name = prof_name
                        
                    res.append({"dir": p, "name": display_name})
            except Exception as e:
                res.append({"dir": p, "name": p})
    return res

@app.post("/api/auth")
async def authenticate(request: Request, req: AuthRequest):
    client_ip = request.client.host if request.client else "unknown"
    rem = _is_client_locked(client_ip)
    if rem > 0:
        raise HTTPException(status_code=429, detail=f"Locked for {rem}s")
    valid_pin = _is_valid_pin(req.pin)
    valid_tok = _verify_device_token(req.device_id, req.device_token)
    if not (valid_pin or valid_tok):
        _record_auth_failure(client_ip)
        raise HTTPException(status_code=401, detail="Unauthorized")
    _clear_auth_failures(client_ip)
    return {"status": "ok"}

@app.on_event("startup")
async def startup_event():
    manager.server_loop = asyncio.get_running_loop()

@app.post("/api/command")
@limiter.limit("200/minute")
async def execute_command(request: Request, req: CommandRequest, token: str = Depends(verify_jwt)):
    logger.info(f"Mobile API Command received: {req.command} - {req.action}")
    result = "Unknown command"
    
    try:
        if req.command == "app":
            if req.action == "chrome":
                if req.extra:
                    os.system(f'start chrome --profile-directory="{req.extra}"')
                else:
                    os.system("start chrome")
                result = f"Opened Chrome ({req.extra})" if req.extra else "Opened Chrome"
            elif req.action == "code":
                os.system("code")
                result = "Opened VS Code"
            else:
                result = PCController.open_app(req.action)
        elif req.command == "system":
            result = PCController.system_control(req.action, req.extra)
        elif req.command == "power":
            if req.extra != AUTH_PIN:
                logger.warning(f"Unauthorized power command attempt: {req.action}")
                raise HTTPException(status_code=401, detail="Security PIN required for power commands")
                
            # For safety, we only simulate power actions in this script, 
            # or actually run them if you want.
            if req.action == "shutdown":
                os.system("shutdown /s /t 60")
                result = "Shutting down in 60 seconds."
            elif req.action == "restart":
                os.system("shutdown /r /t 60")
                result = "Restarting in 60 seconds."
        elif req.command == "media":
            result = PCController.media_control(req.action)
        elif req.command == "voice":
            if not APIDependencies.pipeline_manager:
                return {"status": "error", "result": "Pipeline not ready"}
            if req.action == "start_listen":
                APIDependencies.pipeline_manager.on_wake_word_detected()
                result = "Started listening"
            elif req.action == "stop_listen":
                from core.pipeline.state_manager import AssistantState
                APIDependencies.pipeline_manager.state_manager.transition_to(AssistantState.INTERRUPTED)
                result = "Stopped listening"
        elif req.command == "routine":
            from automation.routines import RoutineManager
            result = RoutineManager.execute_routine(req.action)
            
        return {"status": "success", "result": result}
    except Exception as e:
        logger.error(f"Mobile API Command Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/history")
async def get_history(token: str = Depends(verify_jwt)):
    from memory.db_manager import db
    history = db.get_recent_history(limit=50)
    return {"history": history}

@app.post("/api/ios/ask")
@limiter.limit("60/minute")
async def ios_ask_ai(request: Request, req: ChatRequest, token: str = Depends(verify_jwt)):
    """Answer mobile AI chat using unified CoreChatPipeline (authenticated)."""
    def _run():
        from core.pipeline.chat_pipeline import CoreChatPipeline
        return CoreChatPipeline().process(req.text)
    res = await asyncio.to_thread(_run)
    return {"reply": res.get("reply", ""), "source": res.get("source", "core")}

@app.post("/api/chat")
@limiter.limit("200/minute")
async def send_chat(request: Request, req: ChatRequest, token: str = Depends(verify_jwt)):
    if not APIDependencies.pipeline_manager:
        raise HTTPException(status_code=503, detail="Pipeline Manager not ready")
        
    # This will trigger the AI response cycle (including TTS on the PC)
    logger.info(f"Mobile Chat Received: {req.text}")
    APIDependencies.pipeline_manager.process_text_command(req.text)
    
    return {"status": "success", "message": "Command sent to UGI."}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    token = websocket.query_params.get("token")
    is_authenticated = False
    if token:
        try:
            AuthManager.verify_token(token)
            is_authenticated = True
        except Exception:
            await websocket.close(code=1008)
            return

    await manager.connect(websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            if raw == "ping":
                await websocket.send_text("pong")
                continue

            try:
                msg = json.loads(raw)
            except Exception:
                continue

            msg_type = msg.get("type")
            if msg_type == "auth_handshake":
                client_ip = websocket.client.host if websocket.client else "unknown"
                rem = _is_client_locked(client_ip)
                if rem > 0:
                    await websocket.send_text(json.dumps({"type": "auth_error", "message": f"Locked out for {rem}s"}))
                    await websocket.close(code=1008)
                    return

                pin = str(msg.get("pin", "")).strip()
                device_id = str(msg.get("device_id", "mobile_default")).strip() or "mobile_default"
                device_name = str(msg.get("device_name", "PENTHER Mobile")).strip()
                device_token = str(msg.get("device_token", "")).strip()

                valid_pin = _is_valid_pin(pin)
                valid_tok = _verify_device_token(device_id, device_token)
                if valid_pin or valid_tok:
                    _clear_auth_failures(client_ip)
                    is_authenticated = True
                    issued_token = _issue_device_token(device_id, device_name)
                    _notify_pc_connected(device_name)
                    await websocket.send_text(json.dumps({
                        "type": "auth_success",
                        "device_id": device_id,
                        "device_token": issued_token,
                    }))
                    try:
                        stats = SystemMonitor.get_stats() if hasattr(SystemMonitor, "get_stats") else {}
                        await websocket.send_text(json.dumps({
                            "type": "pc_telemetry",
                            "cpu": stats.get("cpu", 0.0),
                            "ram": stats.get("ram", 0.0),
                            "gpu": stats.get("gpu", 0.0),
                            "active_window": "UGI AI Desktop",
                            "running_apps": ["UGI AI", "Python", "Windows"],
                        }))
                    except Exception:
                        pass
                else:
                    _record_auth_failure(client_ip)
                    await websocket.send_text(json.dumps({"type": "auth_error", "message": "Invalid pairing code or token"}))
                    await websocket.close(code=1008)
                    return

            elif msg_type == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
                if is_authenticated:
                    try:
                        stats = SystemMonitor.get_stats() if hasattr(SystemMonitor, "get_stats") else {}
                        await websocket.send_text(json.dumps({
                            "type": "pc_telemetry",
                            "cpu": stats.get("cpu", 15.0),
                            "ram": stats.get("ram", 40.0),
                            "gpu": stats.get("gpu", 10.0),
                            "active_window": "UGI AI Desktop",
                            "running_apps": ["UGI AI", "Python", "Windows"],
                        }))
                    except Exception:
                        pass

            elif msg_type == "command" and is_authenticated:
                cmd = msg.get("command")
                params = msg.get("params") or {}

                if cmd == "open_app":
                    app_name = str(params.get("app_name", "")).strip()
                    res = PCController.open_app(app_name) if app_name else "No app specified"
                    await websocket.send_text(json.dumps({
                        "type": "command_result",
                        "command": "open_app",
                        "status": "success",
                        "message": str(res),
                    }))

                elif cmd == "play_youtube":
                    q = str(params.get("query", "")).strip()
                    res = PCController.play_on_youtube(q) if q else "No query"
                    await websocket.send_text(json.dumps({
                        "type": "command_result",
                        "command": "play_youtube",
                        "status": "success",
                        "message": str(res),
                    }))

                elif cmd == "navigate_maps":
                    dest = str(params.get("destination", "")).strip()
                    res = PCController.navigate_maps(dest) if dest else "No destination"
                    await websocket.send_text(json.dumps({
                        "type": "command_result",
                        "command": "navigate_maps",
                        "status": "success",
                        "message": str(res),
                    }))

                elif cmd == "media_control":
                    action = str(params.get("action", "media_play_pause")).strip()
                    res = PCController.system_control(action)
                    await websocket.send_text(json.dumps({
                        "type": "command_result",
                        "command": "media_control",
                        "status": "success",
                        "message": str(res),
                    }))

                elif cmd == "whatsapp_chat":
                    target = str(params.get("target", "")).strip()
                    message = str(params.get("message", "")).strip()
                    res = PCController.open_whatsapp_chat(target, message)
                    await websocket.send_text(json.dumps({
                        "type": "command_result",
                        "command": "whatsapp_chat",
                        "status": "success",
                        "message": str(res),
                    }))

                elif cmd == "screenshot":
                    upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "downloads")
                    os.makedirs(upload_dir, exist_ok=True)
                    screenshot_path = os.path.join(upload_dir, f"screenshot_{uuid.uuid4().hex[:8]}.png")
                    pyautogui.screenshot(screenshot_path)
                    with open(screenshot_path, "rb") as f:
                        b64 = base64.b64encode(f.read()).decode("utf-8")
                    await websocket.send_text(json.dumps({
                        "type": "screenshot_result",
                        "status": "success",
                        "image_base64": b64,
                    }))

                elif cmd == "lock_screen":
                    ctypes.windll.user32.LockWorkStation()
                    await websocket.send_text(json.dumps({
                        "type": "command_result",
                        "command": "lock_screen",
                        "status": "success",
                    }))

                elif cmd == "emergency_stop":
                    logger.warning("Emergency stop triggered from Mobile App!")
                    await websocket.send_text(json.dumps({
                        "type": "command_result",
                        "command": "emergency_stop",
                        "status": "success",
                    }))
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)

class TerminalRequest(BaseModel):
    cmd: str

@app.post("/api/terminal")
@limiter.limit("10/minute")
async def execute_terminal(request: Request, req: TerminalRequest, token: str = Depends(verify_jwt)):
    import shlex, subprocess
    from core.pipeline.chat_pipeline import CoreChatPipeline
    try:
        argv = shlex.split(req.cmd, posix=False)
        validated = CoreChatPipeline._validate_safe_command(argv)
        if not validated:
            return JSONResponse(status_code=403, content={"status": "error", "output": "Command not in safe allowlist."})
        res = subprocess.run(validated, shell=False, capture_output=True, text=True, timeout=15)
        return {"status": "success", "output": (res.stdout or res.stderr or "").strip()}
    except Exception as e:
        return {"status": "error", "output": str(e)}

@app.post("/api/upload")
@limiter.limit("5/minute")
async def upload_file(request: Request, token: str = Depends(verify_jwt), file: UploadFile = File(...)):
    upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "downloads")
    os.makedirs(upload_dir, exist_ok=True)
    
    file_path = os.path.join(upload_dir, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    return {"status": "success", "filename": file.filename}

@app.get("/api/screenshot")
@limiter.limit("5/minute")
async def get_screenshot(request: Request, token: str = Depends(verify_jwt)):
    upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "downloads")
    os.makedirs(upload_dir, exist_ok=True)
    
    screenshot_path = os.path.join(upload_dir, f"screenshot_{uuid.uuid4().hex[:8]}.png")
    pyautogui.screenshot(screenshot_path)
    
    return FileResponse(screenshot_path, media_type="image/png")

@app.get("/api/webcam")
@limiter.limit("5/minute")
async def get_webcam(request: Request, token: str = Depends(verify_jwt)):
    frame_base64 = PCController.get_webcam_frame()
    if not frame_base64:
        raise HTTPException(status_code=500, detail="Failed to capture webcam frame")
        
    return {"status": "success", "image": frame_base64}

@app.get("/api/tunnel")
async def get_tunnel_status():
    from core.communication.remote_tunnel import get_tunnel_manager
    return get_tunnel_manager(port=8083).get_status()

@app.post("/api/tunnel/start")
async def start_remote_tunnel(auto_download: bool = False, token: str = Depends(verify_jwt)):
    from core.communication.remote_tunnel import get_tunnel_manager
    return await asyncio.to_thread(get_tunnel_manager(port=8083).start_tunnel, 8083, auto_download)

@app.post("/api/tunnel/stop")
async def stop_remote_tunnel(token: str = Depends(verify_jwt)):
    from core.communication.remote_tunnel import get_tunnel_manager
    return get_tunnel_manager(port=8083).stop_tunnel()

@app.websocket("/ws/monitor")
async def websocket_monitor_endpoint(websocket: WebSocket):
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=1008)
        return
    try:
        AuthManager.verify_token(token)
    except:
        await websocket.close(code=1008)
        return
        
    await websocket.accept()
    try:
        while True:
            stats = await asyncio.to_thread(SystemMonitor.get_stats)
            await websocket.send_json(stats)
            await asyncio.sleep(2.0)
    except Exception as e:
        logger.error(f"Monitor WebSocket error: {e}")

@app.api_route("/{path_name:path}", methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "HEAD", "PATCH", "TRACE"])
async def catch_all(request: Request, path_name: str):
    logger.error(f"CATCH-ALL HIT! Method: {request.method}, URL: {request.url}")
    return HTMLResponse(content=f"<h1>DEBUG CATCH-ALL</h1><p>You tried to hit: {request.url}</p><p>Method: {request.method}</p>", status_code=404)

def run_server():
    """Runs the FastAPI server in a blocking way (intended for a separate thread)."""
    import socket
    def find_free_port(start_port=8083, max_port=8100):
        for port in range(start_port, max_port):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                if s.connect_ex(('127.0.0.1', port)) != 0 and s.connect_ex(('0.0.0.0', port)) != 0:
                    return port
        return start_port

    global ACTIVE_PORT
    free_port = find_free_port()
    ACTIVE_PORT = free_port
    logger.info(f"Starting Mobile Control Server on 0.0.0.0:{free_port}")
    print(f">>> MOBILE BRIDGE LISTENING ON 0.0.0.0:{free_port} <<<", flush=True)
    uvicorn.run(app, host="0.0.0.0", port=free_port, log_level="error")


if __name__ == "__main__":
    run_server()
