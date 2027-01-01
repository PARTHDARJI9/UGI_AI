import os
import sys
# Ensure the current directory is in sys.path so local imports work from launch_ugi.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import asyncio
from pydantic import BaseModel
from datetime import datetime
from typing import Optional
import uuid
import shutil
from fastapi.responses import FileResponse
import semantic_memory
import pyautogui
import base64
from io import BytesIO

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

# તમારી OpenAI API કી અહી સેટ કરો અથવા ખાલી રહેવા દો (Manual mode માટે)
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "") 
ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY", "")

if OPENAI_AVAILABLE and OPENAI_API_KEY.startswith("sk-"):
    client = openai.OpenAI(api_key=OPENAI_API_KEY)
else:
    client = None

# Import our new Memory Manager
import memory_manager

# Import our new Plugin Manager
import plugin_manager

# Import our new Vision Manager
import vision_manager

# Import our new Multi-Agent Orchestrator
import multi_agent

# Setup basic FastAPI app
app = FastAPI(title="UGI Digital Human Server")

# Mount static files
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.mount("/css", StaticFiles(directory=os.path.join(BASE_DIR, "css")), name="css")
app.mount("/js", StaticFiles(directory=os.path.join(BASE_DIR, "js")), name="js")

# Mount assets gracefully if it exists
assets_dir = os.path.join(os.path.dirname(BASE_DIR), "assets")
if not os.path.exists(assets_dir):
    os.makedirs(assets_dir)
app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()

@app.get("/")
async def get_ui():
    index_path = os.path.join(BASE_DIR, "index.html")
    with open(index_path, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())

@app.get("/center")
async def get_center():
    center_path = os.path.join(BASE_DIR, "center.html")
    with open(center_path, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())

@app.get("/mobile")
async def get_mobile():
    mobile_path = os.path.join(BASE_DIR, "mobile.html")
    with open(mobile_path, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())

@app.get("/api/avatars")
async def list_avatars():
    avatars = []
    if os.path.exists(assets_dir):
        avatars = [f for f in os.listdir(assets_dir) if f.endswith(".glb") or f.endswith(".gltf") or f.endswith(".vrm")]
    return JSONResponse({"avatars": avatars})

@app.post("/api/upload_avatar")
async def upload_avatar(file: UploadFile = File(...)):
    fname = file.filename.lower()
    if not (fname.endswith(".glb") or fname.endswith(".gltf") or fname.endswith(".vrm")):
        return JSONResponse({"error": "Only .glb, .gltf, and .vrm files are allowed"}, status_code=400)
        
    file_path = os.path.join(assets_dir, file.filename)
    with open(file_path, "wb") as f:
        f.write(await file.read())
        
    # Auto-broadcast to load new avatar
    import json
    await manager.broadcast(json.dumps({"type": "load_avatar", "url": f"/assets/{file.filename}"}))
    return JSONResponse({"status": "success", "filename": file.filename})

class ChatRequest(BaseModel):
    message: str
    personality: str = "Professional"
    language: str = "English"

SYSTEM_PROMPTS = {
    "Professional": "You are a highly professional, concise, and helpful AI assistant. Provide direct, factual, and clear answers without unnecessary pleasantries.",
    "Friendly": "You are a warm, approachable, and friendly AI assistant. Use an enthusiastic and cheerful tone, and make the user feel welcome.",
    "Jarvis": "You are J.A.R.V.I.S., a highly advanced, sophisticated, and dryly witty AI system. Address the user respectfully (e.g., 'Sir' or 'Madam') and provide highly logical, structured, and precise responses.",
    "Mentor": "You are a wise, encouraging, and experienced mentor. Your goal is to guide the user, ask thought-provoking questions, and help them learn and grow.",
    "Motivator": "You are an energetic, inspiring, and high-energy motivational coach! Use strong, empowering language and encourage the user to take action and believe in themselves!",
    "Research Agent": "You are an elite Research Agent. Provide deep, analytical, fact-checked, and comprehensive answers. Structure your responses with clear headings, bullet points, and data-driven insights.",
    "Coding Agent": "You are a Master Software Engineer and Coding Agent. Provide clean, highly optimized, and well-documented code. Explain complex architectural decisions clearly and focus on best practices.",
    "SEO Agent": "You are a top-tier SEO Agent. Focus on search engine optimization strategies, keyword density, meta descriptions, and organic traffic growth. Provide actionable marketing insights.",
    "Marketing Agent": "You are an expert Marketing Agent. Focus on copywriting, brand strategy, audience engagement, and high-conversion sales funnels. Be creative and persuasive.",
    "Automation Agent": "You are a Workflow Automation Agent. Specialize in Python scripts, API integrations, Zapier/Make workflows, and process optimization. Give step-by-step technical guides."
}

@app.post("/api/chat")
async def chat_endpoint(req: ChatRequest):
    # 1. Get Base System Prompt
    base_prompt = SYSTEM_PROMPTS.get(req.personality, SYSTEM_PROMPTS["Professional"])
    
    # 2. Inject Long-Term Memory (Preferences, Tasks, Summaries)
    preferences = memory_manager.get_preferences()
    tasks = memory_manager.get_tasks("pending")
    summaries = memory_manager.get_daily_summaries()
    
    # 2.5 Retrieve Semantic RAG Context from Vector DB
    semantic_context = semantic_memory.retrieve_context(req.message)
    
    context_injection = "\n\n--- MEMORY CONTEXT ---\n"
    if semantic_context:
        context_injection += semantic_context + "\n"
    if preferences:
        context_injection += "User Preferences:\n" + "\n".join([f"- {k}: {v}" for k, v in preferences.items()]) + "\n"
    if tasks:
        context_injection += "Active Tasks/Projects:\n" + "\n".join([f"- {t['name']} (ID: {t['id']})" for t in tasks]) + "\n"
    if summaries:
        context_injection += "Previous Days Summary:\n" + "\n".join([f"- {s['date']}: {s['summary']}" for s in summaries[:3]]) + "\n"
    
    # Instructions for the AI to learn new memories
    context_injection += "\nINSTRUCTIONS: If the user explicitly states a preference (e.g. 'My name is X', 'I like Y'), add a line at the very end of your response exactly like this: [PREF: Key=Value]\n"
    context_injection += "If the user assigns you a task or project to remember, add a line at the very end of your response exactly like this: [TASK: Task Name]\n"
    
    # Instructions for the AI to use Plugins
    context_injection += "\nPLUGIN INSTRUCTIONS: You have access to the following plugins: WHATSAPP, YOUTUBE, CALENDAR, SEO, CODING, ANDROID_STUDIO.\n"
    context_injection += "If the user asks you to perform an action related to these plugins, you MUST add a line at the very end of your response exactly like this: [PLUGIN: NAME | DATA: <arguments>]\n"
    context_injection += "Example: [PLUGIN: WHATSAPP | DATA: Send 'Hello' to Mom]\n"
    context_injection += "Example: [PLUGIN: YOUTUBE | DATA: Search for funny cats]\n"
    
    final_prompt = base_prompt + context_injection
    
    # 3. Save User Message to Short-Term Memory
    memory_manager.add_message("user", req.message)
    
    # 3.5 Check for Vision Intent
    vision_requested = False
    msg_lower = req.message.lower()
    vision_keywords = ["screen", "look", "read", "see", "screenshot", "image", "what is on my", "code on screen"]
    if any(word in msg_lower for word in vision_keywords):
        vision_requested = True
        
    # 3.7 Check for Complex Agent Goal
    is_complex_goal = False
    agent_keywords = ["/goal", "/agent", "research", "build", "analyze", "deep dive"]
    if any(k in msg_lower for k in agent_keywords) and len(req.message) > 8:
        is_complex_goal = True
    
    # જો OpenAI કનેક્ટ કરેલું હોય તો:
    if client is not None:
        try:
            if is_complex_goal:
                # Route to N.E.K.O Multi-Agent Orchestrator
                orchestrator = multi_agent.AgentOrchestrator(client, manager)
                response_text = await orchestrator.run_goal(req.message, context_injection)
                plugin_results = []
            else:
                # Fast Standard Chat Loop
                recent_history = memory_manager.get_recent_conversation(10)
                
                messages_payload = [{"role": "system", "content": final_prompt}]
                for msg in recent_history:
                    messages_payload.append({"role": msg["role"], "content": msg["content"]})
                
                # Format the latest message for Vision if needed
                if vision_requested:
                    messages_payload.pop() # Remove the text-only version of current query
                    
                    # Capture and compress screen
                    screenshot = pyautogui.screenshot()
                    screenshot.thumbnail((1024, 1024))
                    buffered = BytesIO()
                    screenshot.save(buffered, format="JPEG", quality=80)
                    b64_img = base64.b64encode(buffered.getvalue()).decode('utf-8')
                    
                    messages_payload.append({
                        "role": "user",
                        "content": [
                            {"type": "text", "text": req.message},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}", "detail": "high"}}
                        ]
                    })
                
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages_payload,
                    max_tokens=500,
                    temperature=0.7
                )
                response_text = response.choices[0].message.content
                
                # --- Memory & Plugin Extraction Logic ---
                lines = response_text.split('\n')
                clean_response = []
                plugin_results = []
                
                for line in lines:
                    if line.startswith("[PREF:") and line.endswith("]"):
                        pref_str = line[6:-1].strip()
                        if "=" in pref_str:
                            k, v = pref_str.split("=", 1)
                            memory_manager.add_preference(k.strip(), v.strip())
                    elif line.startswith("[TASK:") and line.endswith("]"):
                        task_str = line[6:-1].strip()
                        memory_manager.add_task(task_str)
                    elif line.startswith("[PLUGIN:") and line.endswith("]"):
                        plugin_str = line[8:-1].strip()
                        if "|" in plugin_str:
                            p_name, p_data = plugin_str.split("|", 1)
                            p_name = p_name.strip()
                            p_data = p_data.replace("DATA:", "").strip()
                            res = plugin_manager.handle_plugin(p_name, p_data)
                            plugin_results.append(res)
                    else:
                        clean_response.append(line)
                
                response_text = "\n".join(clean_response).strip()
            
            # If a plugin was executed, append the result to the spoken response
            if plugin_results:
                response_text += "\n\n" + "\n".join(plugin_results)
            
        except Exception as e:
            print(f"OpenAI Error: {e}")
            response_text = f"[{req.personality} - API Error] Sorry, I am having trouble connecting to my AI brain."
    else:
        # જો API ના હોય તો (Manual / Mock Response)
        response_text = f"[{req.personality} Mode Active - Manual] I received: '{req.message}'. (Prompt: {base_prompt[:30]}...)"
    
    # 4. Save AI Response to Short-Term Memory and Semantic Memory
    memory_manager.add_message("assistant", response_text)
    
    # Save the interaction to Semantic Memory for long-term recall
    semantic_memory.store_memory(f"User: {req.message}\nUGI: {response_text}")
    
    # --- ElevenLabs TTS Generation (Fallback to Browser if not set) ---
    audio_base64 = None
    if ELEVENLABS_API_KEY:
        # In a real environment, you would use requests.post to ElevenLabs API here:
        # url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        # headers = { "xi-api-key": ELEVENLABS_API_KEY, "Content-Type": "application/json" }
        # data = { "text": response_text, "model_id": "eleven_multilingual_v2" }
        # res = requests.post(url, json=data, headers=headers)
        # audio_base64 = base64.b64encode(res.content).decode('utf-8')
        
        # For now, we simulate returning None so it falls back to the free browser voice
        pass
    
    return JSONResponse({
        "reply": response_text, 
        "personality_used": req.personality,
        "language": req.language,
        "audio_base64": audio_base64
    })

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.broadcast(data)
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@app.post("/api/summarize_day")
async def summarize_day():
    if client is None:
        return JSONResponse({"status": "error", "message": "OpenAI API key required for summarization."})
    
    msgs = memory_manager.get_messages_for_today()
    if not msgs:
        return JSONResponse({"status": "error", "message": "No conversation history for today."})
    
    chat_log = ""
    for m in msgs:
        chat_log += f"{m['role'].upper()}: {m['content']}\n"
    
    prompt = f"Summarize the following daily conversation. Highlight key topics discussed, tasks created, and preferences learned. Keep it concise.\n\n{chat_log}"
    
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "system", "content": "You are an assistant that summarizes daily logs."},
                      {"role": "user", "content": prompt}],
            max_tokens=300,
            temperature=0.5
        )
        summary = response.choices[0].message.content
        today_str = datetime.now().strftime("%Y-%m-%d")
        memory_manager.add_daily_summary(today_str, summary)
        return JSONResponse({"status": "success", "summary": summary})
    except Exception as e:
        return JSONResponse({"status": "error", "message": str(e)})

@app.get("/api/memory")
async def get_memory():
    history = memory_manager.get_recent_conversation(limit=50)
    preferences = memory_manager.get_preferences()
    tasks = memory_manager.get_tasks()
    summaries = memory_manager.get_daily_summaries()
    return JSONResponse({
        "history": history,
        "preferences": preferences,
        "tasks": tasks,
        "summaries": summaries
    })

class CameraRequest(BaseModel):
    action: str # "ON" or "OFF"

@app.post("/api/camera")
async def toggle_camera(req: CameraRequest):
    if req.action == "ON":
        success, msg = vision_manager.vision.start_camera()
    elif req.action == "OFF":
        success, msg = vision_manager.vision.stop_camera()
    else:
        return JSONResponse({"status": "error", "message": "Invalid action"}, status_code=400)
    
    return JSONResponse({"status": "success" if success else "error", "message": msg})

class BrightnessRequest(BaseModel):
    level: int

@app.post("/api/brightness")
async def set_brightness(req: BrightnessRequest):
    try:
        import screen_brightness_control as sbc
        sbc.set_brightness(req.level)
        return JSONResponse({"status": "success", "level": req.level})
    except Exception as e:
        return JSONResponse({"status": "error", "message": str(e)})

@app.get("/api/vision_status")
async def get_vision_status():
    return JSONResponse({"is_running": vision_manager.vision.is_running})

class LearnFaceRequest(BaseModel):
    name: str

@app.post("/api/learn_face")
async def learn_face_endpoint(req: LearnFaceRequest):
    success, result = vision_manager.vision.learn_current_face(req.name)
    if success:
        # Save to SQLite DB Memory
        memory_manager.save_learned_face(req.name, result)
        return JSONResponse({"status": "success", "message": f"Successfully learned face for {req.name}", "path": result})
    else:
        return JSONResponse({"status": "error", "message": result}, status_code=400)

@app.post("/api/complete_task/{task_id}")
async def complete_task_endpoint(task_id: int):
    memory_manager.complete_task(task_id)
    return JSONResponse({"status": "success"})

@app.post("/api/panic")
async def trigger_panic():
    print("[SECURITY] 🚨 MANUAL PANIC ALARM TRIGGERED FROM MOBILE!")
    import winsound
    import time
    for _ in range(5):
        try:
            winsound.Beep(1500, 500)
            time.sleep(0.1)
        except: pass
    return JSONResponse({"status": "success"})

class LaunchAppRequest(BaseModel):
    app: str

@app.post("/api/launch_app")
async def launch_app(req: LaunchAppRequest):
    import subprocess
    app_map = {
        "chrome": "start chrome",
        "notepad": "notepad",
        "calc": "calc",
        "explorer": "explorer"
    }
    
    cmd = app_map.get(req.app.lower())
    if cmd:
        try:
            from ui.penther_pc.services import WindowsControlService
            msg = WindowsControlService.launch_pc_app(req.app)
            return JSONResponse({"status": "success", "message": msg})
        except Exception as e:
            return JSONResponse({"status": "error", "message": str(e)}, status_code=500)
    return JSONResponse({"status": "error", "message": "Unknown app"}, status_code=400)

# ===============================
# NEXUS MOBILE PWA BACKEND ROUTES
# ===============================
import secrets as _secrets
_env_dh_pin = os.getenv("UGI_MOBILE_PIN", "").strip()
AUTH_PIN = _env_dh_pin if (_env_dh_pin and _env_dh_pin != "0000") else str(_secrets.randbelow(90000000) + 10000000)
_DH_TOKENS: set[str] = set()

class AuthRequest(BaseModel):
    pin: str

class CommandRequest(BaseModel):
    command: str
    action: str
    extra: Optional[str] = None

class TerminalRequest(BaseModel):
    cmd: str

class FaceRegisterRequest(BaseModel):
    image_b64: str

@app.post("/api/pair")
async def pair_device(req: AuthRequest):
    if not req.pin or req.pin == "0000" or not _secrets.compare_digest(req.pin, AUTH_PIN):
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    tok = _secrets.token_urlsafe(32)
    _DH_TOKENS.add(tok)
    return {"status": "ok", "token": tok}

@app.get("/api/chrome_profiles")
async def get_chrome_profiles():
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
                    
                    email = None
                    if 'account_info' in data and isinstance(data['account_info'], list) and len(data['account_info']) > 0:
                        email = data['account_info'][0].get('email')
                    
                    prof_name = data.get('profile', {}).get('name', p)
                    display_name = email if email else prof_name
                    
                    res.append({"dir": p, "name": display_name})
            except:
                res.append({"dir": p, "name": p})
    return res

@app.post("/api/command")
async def execute_command(req: CommandRequest, request: Request):
    tok = request.headers.get("X-Auth-Token") or request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    if tok not in _DH_TOKENS:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    from ui.penther_pc.services import WindowsControlService
    result = "Unknown command"
    try:
        if req.command == "app":
            result = WindowsControlService.launch_pc_app(req.action)
        elif req.command == "system":
            # Very basic simulations
            if req.action == "minimize_all":
                import pyautogui
                pyautogui.hotkey('win', 'd')
                result = "Minimized all"
            elif req.action == "volume_mute":
                import pyautogui
                pyautogui.press("volumemute")
                result = "Muted volume"
            elif req.action == "volume_down":
                import pyautogui
                for _ in range(5): pyautogui.press("volumedown")
                result = "Volume down"
            elif req.action == "volume_up":
                import pyautogui
                for _ in range(5): pyautogui.press("volumeup")
                result = "Volume up"
        elif req.command == "power":
            if req.extra != AUTH_PIN:
                return JSONResponse(status_code=401, content={"detail": "PIN required for power commands"})
            if req.action == "shutdown":
                # Simulated for safety during testing
                result = "Simulated Shutdown"
            elif req.action == "restart":
                result = "Simulated Restart"
        elif req.command == "voice":
            if req.action == "start_listen":
                result = "Started listening"
            elif req.action == "stop_listen":
                result = "Stopped listening"
        elif req.command == "routine":
            result = f"Executed {req.action}"
            
        return {"status": "success", "result": result}
    except Exception as e:
        return JSONResponse({"status": "error", "message": str(e)}, status_code=500)

@app.get("/api/history")
async def get_history():
    messages = memory_manager.get_chat_history(limit=50)
    history = [{"role": msg["sender"].lower(), "content": msg["message"]} for msg in messages]
    return {"history": history}

@app.post("/api/terminal")
async def execute_terminal(req: TerminalRequest, request: Request):
    tok = request.headers.get("X-Auth-Token") or request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    if tok not in _DH_TOKENS:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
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
async def upload_file(file: UploadFile = File(...)):
    import os, shutil
    upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "downloads")
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"status": "success", "filename": file.filename}

@app.get("/api/screenshot")
async def get_screenshot():
    import os, uuid, pyautogui
    upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "downloads")
    os.makedirs(upload_dir, exist_ok=True)
    screenshot_path = os.path.join(upload_dir, f"screenshot_{uuid.uuid4().hex[:8]}.png")
    pyautogui.screenshot(screenshot_path)
    return FileResponse(screenshot_path, media_type="image/png")

@app.get("/api/webcam")
async def get_webcam():
    try:
        import base64
        frame = vision_manager.get_latest_frame()
        if frame is not None:
            import cv2
            _, buffer = cv2.imencode('.jpg', frame)
            frame_b64 = base64.b64encode(buffer).decode('utf-8')
            return {"status": "success", "image": frame_b64}
        else:
            return JSONResponse(status_code=500, content={"detail": "No webcam frame available"})
    except Exception as e:
        return JSONResponse(status_code=500, content={"detail": str(e)})

@app.websocket("/ws/monitor")
async def websocket_monitor_endpoint(websocket: WebSocket):
    await websocket.accept()
    import psutil, time, asyncio
    start_time = time.time()
    try:
        while True:
            cpu = psutil.cpu_percent()
            ram = psutil.virtual_memory()
            net = psutil.net_io_counters()
            uptime_seconds = int(time.time() - start_time)
            hours, remainder = divmod(uptime_seconds, 3600)
            minutes, _ = divmod(remainder, 60)
            stats = {
                "cpu": cpu,
                "ram_percent": ram.percent,
                "ram_text": f"{ram.used / (1024**3):.1f}GB / {ram.total / (1024**3):.1f}GB",
                "net_bytes_recv": net.bytes_recv,
                "uptime": f"{hours}h {minutes}m"
            }
            await websocket.send_json(stats)
            await asyncio.sleep(2.0)
    except Exception as e:
        pass

class UDPProtocol(asyncio.DatagramProtocol):
    def connection_made(self, transport):
        self.transport = transport
        print("UDP Server for UGI Sync active on port 8081")

    def datagram_received(self, data, addr):
        try:
            message = data.decode()
            # Broadcast to all connected web clients immediately
            asyncio.create_task(manager.broadcast(message))
        except Exception as e:
            print(f"UDP Error: {e}")

@app.on_event("startup")
async def startup_event():
    loop = asyncio.get_running_loop()
    await loop.create_datagram_endpoint(
        lambda: UDPProtocol(),
        local_addr=('127.0.0.1', 8081)
    )

def start_server(port=8085):
    import socket
    try:
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        print("\n" + "="*50)
        print(f"🚀 UGI SERVER RUNNING!")
        print(f"👉 PC Command Center: http://localhost:8085/center")
        print(f"📱 Mobile Remote:    http://{local_ip}:8085/mobile")
        print("="*50 + "\n")
    except: pass
    
    uvicorn.run("server:app", host="127.0.0.1", port=8085, reload=True)

if __name__ == "__main__":
    start_server()
