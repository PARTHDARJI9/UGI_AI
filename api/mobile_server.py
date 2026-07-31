import threading
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from logs.logger import logger
import socket
from fastapi import WebSocket, WebSocketDisconnect
from typing import List

app = FastAPI(title="UGI Remote API")

# Global reference to pipeline manager
pipeline = None

# Global orchestrator reference
orchestrator = None

# Connected websocket clients
connected_clients: List[WebSocket] = []

class CommandRequest(BaseModel):
    command: str
    password: str = ""

@app.get("/", response_class=HTMLResponse)
async def remote_ui():
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>UGI Remote</title>
        <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=0">
        <style>
            body { background: #0a0a0f; color: #00d2ff; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100vh; margin: 0; }
            h1 { font-weight: 300; letter-spacing: 2px; }
            input { width: 80%; padding: 15px; margin: 20px 0; border: 1px solid #00d2ff; border-radius: 25px; background: rgba(0, 210, 255, 0.1); color: #fff; font-size: 18px; text-align: center; outline: none; }
            button { width: 80%; padding: 15px; border: none; border-radius: 25px; background: #00d2ff; color: #000; font-size: 18px; font-weight: bold; cursor: pointer; transition: 0.3s; }
            button:active { background: #0088aa; transform: scale(0.98); }
            #status { margin-top: 20px; font-size: 14px; opacity: 0.7; }
        </style>
    </head>
    <body>
        <h1>UGI REMOTE</h1>
        <input type="password" id="cmdPwd" placeholder="PIN/Password" autocomplete="off" style="width: 30%; margin-bottom: 5px;">
        <input type="text" id="cmdInput" placeholder="Type or dictate command..." autocomplete="off">
        <button onclick="sendCommand()">SEND COMMAND</button>
        <div id="status">Ready</div>

        <script>
            async function sendCommand() {
                const input = document.getElementById('cmdInput');
                const pwd = document.getElementById('cmdPwd');
                const status = document.getElementById('status');
                const cmd = input.value.trim();
                const pass = pwd.value.trim();
                
                if (!cmd) return;
                
                status.innerText = "Sending...";
                try {
                    const response = await fetch('/command', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ command: cmd, password: pass })
                    });
                    if (response.ok) {
                        input.value = '';
                        status.innerText = "Command Sent!";
                        setTimeout(() => status.innerText = "Ready", 2000);
                    } else {
                        status.innerText = "Error sending command.";
                    }
                } catch(e) {
                    status.innerText = "Connection failed.";
                }
            }
            
            // Allow pressing Enter key to send
            document.getElementById('cmdInput').addEventListener('keypress', function (e) {
                if (e.key === 'Enter') sendCommand();
            });
        </script>
    </body>
    </html>
    """
    return html_content

@app.post("/command")
async def execute_command(req: CommandRequest):
    from config.settings import settings
    if req.password != settings.UGI_PASSWORD:
        logger.warning(f"Unauthorized mobile access attempt for command: {req.command}")
        return {"status": "error", "message": "Unauthorized: Incorrect Password"}
        
    logger.info(f"Received authorized mobile command: {req.command}")
    if pipeline:
        # Send text to UGI pipeline directly!
        pipeline.process_text_command(req.command)
        return {"status": "success", "message": "Command queued"}
    elif orchestrator:
        orchestrator.process_input(req.command, source="mobile")
        return {"status": "success", "message": "Command routed to orchestrator"}
    return {"status": "error", "message": "Pipeline not attached"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    connected_clients.append(websocket)
    logger.info("Mobile client connected via WebSocket.")
    try:
        while True:
            data = await websocket.receive_json()
            command = data.get("command")
            if command:
                logger.info(f"[WebSocket] Command received: {command}")
                if orchestrator:
                    response = orchestrator.process_input(command, source="mobile_ws")
                    await websocket.send_json({"status": "success", "response": response})
                elif pipeline:
                    pipeline.process_text_command(command)
                    await websocket.send_json({"status": "success", "message": "Command queued via pipeline"})
                else:
                    await websocket.send_json({"status": "error", "message": "Brain offline"})
    except WebSocketDisconnect:
        connected_clients.remove(websocket)
        logger.info("Mobile client disconnected from WebSocket.")

async def broadcast_to_mobile(message: dict):
    """Sends a real-time update to all connected mobile apps."""
    for client in connected_clients:
        try:
            await client.send_json(message)
        except Exception as e:
            logger.error(f"Failed to send WS message: {e}")

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # connect() for UDP doesn't actually send a packet, just resolves the local interface IP
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

def start_mobile_server(pipeline_manager):
    global pipeline
    pipeline = pipeline_manager
    
    ip = get_local_ip()
    port = 8000
    
    logger.info("="*60)
    logger.info(f"📱 MOBILE REMOTE READY!")
    logger.info(f"👉 To control PC offline, open browser on phone:")
    logger.info(f"👉 http://{ip}:{port}")
    logger.info("="*60)
    
    def run():
        # Using uvicorn to serve the FastAPI app
        uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")
        
    server_thread = threading.Thread(target=run, daemon=True, name="MobileServerThread")
    server_thread.start()
