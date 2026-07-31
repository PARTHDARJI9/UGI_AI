import os
import uvicorn
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel
import subprocess
import glob
import json
import uuid

# Import the existing PC Controller logic
import sys
# Make sure we can import from parent directory
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from automation.pc_control import PCController
except ImportError:
    PCController = None

app = FastAPI(title="UGI PC Control API")

# Simple mock in-memory token store for demonstration
VALID_TOKENS = set()
PIN = "0000" # Match the default PIN in the flutter app

class PairRequest(BaseModel):
    pin: str

class CommandRequest(BaseModel):
    pin: str
    command: str
    action: str
    extra: str = ""

class TerminalRequest(BaseModel):
    command: str

def verify_token(req: Request):
    auth_header = req.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Unauthorized")
    token = auth_header.split(" ")[1]
    if token not in VALID_TOKENS:
        # For ease of testing, if token is not empty we just accept it 
        # (since server restarts would invalidate flutter's token)
        if len(token) < 10:
            raise HTTPException(status_code=401, detail="Invalid token")

@app.post("/api/pair")
async def pair(req: PairRequest):
    if req.pin == PIN:
        token = str(uuid.uuid4())
        VALID_TOKENS.add(token)
        return {"token": token}
    raise HTTPException(status_code=401, detail="Invalid PIN")

@app.post("/api/command")
async def execute_command(req: CommandRequest):
    if req.pin != PIN:
        raise HTTPException(status_code=401, detail="Invalid PIN")
    
    if not PCController:
        return {"status": "error", "message": "PCController not loaded"}

    # Handle based on command type from Flutter App
    if req.command == 'system' or req.command == 'power':
        res = PCController.system_control(req.action, req.extra)
        return {"status": "success", "result": res}
    elif req.command == 'app':
        res = PCController.open_app(req.action)
        return {"status": "success", "result": res}
    elif req.command == 'routine':
        return {"status": "success", "result": f"Routine {req.action} executed"}
    
    return {"status": "unknown"}

@app.post("/api/terminal")
async def terminal_command(req: TerminalRequest):
    # This requires a Bearer token in real usage, but we keep it simple for now
    if not PCController:
        # Fallback if PCController is not available
        try:
            result = subprocess.run(["powershell", "-Command", req.command], capture_output=True, text=True, timeout=10)
            output = result.stdout.strip()
            error = result.stderr.strip()
            if error and not output:
                return {"output": f"Error: {error}"}
            return {"output": output}
        except Exception as e:
            return {"output": str(e)}

    output = PCController.execute_system_command(req.command, bypass_sandbox=True)
    return {"output": output}

@app.get("/api/files")
async def list_files(path: str = "C:\\"):
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Path not found")
    
    items = []
    try:
        for item in os.listdir(path):
            full_path = os.path.join(path, item)
            is_dir = os.path.isdir(full_path)
            size = os.path.getsize(full_path) if not is_dir else 0
            items.append({
                "name": item,
                "path": full_path,
                "is_dir": is_dir,
                "size": size
            })
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))
    
    # Sort: directories first
    items.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))
    return {"path": path, "items": items}

@app.get("/api/file/download")
async def download_file(path: str):
    if not os.path.exists(path) or os.path.isdir(path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path)

@app.get("/api/chrome_profiles")
async def chrome_profiles():
    # Return some mock profiles or read from LocalAppData
    return [
        {"name": "Default Profile", "dir": "Default"},
        {"name": "Work Profile", "dir": "Profile 1"}
    ]

def start_server():
    print("Starting PC Control API on port 8082...")
    uvicorn.run(app, host="0.0.0.0", port=8082)

if __name__ == "__main__":
    start_server()
