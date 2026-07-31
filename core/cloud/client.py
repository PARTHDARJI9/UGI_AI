import os
import time
import json
import threading
import requests
import socket
import platform
import websocket
from logs.logger import logger
from core.config import settings
from automation.pc_control import PCController

class CloudClient:
    def __init__(self):
        self.url = settings.get("UGI_CLOUD_URL", "http://localhost")
        self.token = settings.get("UGI_CLOUD_TOKEN", "")
        self.device_uuid = None
        self.running = False
        self.ws = None
        self.reverb_key = "rcjyji4baedrfdc96tm9" # From ugi-cloud .env
        self.reverb_host = self.url.replace("http://", "").replace("https://", "").split(":")[0]
        self.reverb_port = "8080"
        
    def _get_headers(self):
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }

    def register_device(self):
        if not self.url or not self.token or "your_laravel_sanctum_token_here" in self.token:
            logger.warning("UGI_CLOUD_URL or UGI_CLOUD_TOKEN not valid. Cloud client will not start.")
            return False

        try:
            endpoint = f"{self.url}/api/v1/devices/register"
            payload = {
                "type": "pc",
                "os_version": f"{platform.system()} {platform.release()}",
                "push_token": ""
            }
            logger.info(f"Registering PC to cloud: {self.url}")
            response = requests.post(endpoint, json=payload, headers=self._get_headers(), timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "data" in data and "uuid" in data["data"]:
                    self.device_uuid = data["data"]["uuid"]
                    logger.info(f"Successfully registered with Cloud. Device UUID: {self.device_uuid}")
                    return True
                else:
                    logger.error(f"Failed to parse device UUID from response: {data}")
                    return False
            else:
                logger.error(f"Failed to register device. HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            logger.error(f"Cloud Registration Error: {e}")
            return False

    def authenticate_channel(self, socket_id, channel_name):
        endpoint = f"{self.url}/api/broadcasting/auth"
        payload = {
            "socket_id": socket_id,
            "channel_name": channel_name
        }
        try:
            response = requests.post(endpoint, data=payload, headers=self._get_headers(), timeout=5)
            if response.status_code == 200:
                return response.json().get("auth")
            # Fallback to standard Laravel broadcasting route if API one is missing
            endpoint_fallback = f"{self.url}/broadcasting/auth"
            response = requests.post(endpoint_fallback, data=payload, headers=self._get_headers(), timeout=5)
            if response.status_code == 200:
                return response.json().get("auth")
            logger.error(f"Channel Auth Failed. HTTP {response.status_code}: {response.text}")
        except Exception as e:
            logger.error(f"Channel Auth Error: {e}")
        return None

    def connect_websocket(self):
        ws_url = f"ws://{self.reverb_host}:{self.reverb_port}/app/{self.reverb_key}?protocol=7&client=python&version=1.0.0"
        
        def on_message(ws, message):
            data = json.loads(message)
            event = data.get("event")
            
            if event == "pusher:connection_established":
                socket_id = json.loads(data.get("data")).get("socket_id")
                channel = f"private-Device.{self.device_uuid}"
                logger.info(f"WebSocket connected. Socket ID: {socket_id}. Authenticating channel...")
                
                auth_signature = self.authenticate_channel(socket_id, channel)
                if auth_signature:
                    subscribe_msg = {
                        "event": "pusher:subscribe",
                        "data": {
                            "auth": auth_signature,
                            "channel": channel
                        }
                    }
                    ws.send(json.dumps(subscribe_msg))
                else:
                    logger.error("Failed to authenticate private channel.")
                    
            elif event == "pusher_internal:subscription_succeeded":
                logger.info("Successfully subscribed to device channel! Listening for commands in real-time...")
                
            elif event == "command.created":
                payload = data.get("data", "{}")
                if isinstance(payload, str):
                    payload = json.loads(payload)
                
                command_data = payload.get("commandQueue", {})
                threading.Thread(target=self.process_command, args=(command_data,), daemon=True).start()
                
            elif event == "pusher:ping":
                ws.send(json.dumps({"event": "pusher:pong"}))

        def on_error(ws, error):
            logger.error(f"WebSocket Error: {error}")

        def on_close(ws, close_status_code, close_msg):
            logger.warning("WebSocket Connection Closed.")
            if self.running:
                logger.info("Reconnecting in 5 seconds...")
                time.sleep(5)
                self.connect_websocket()

        def on_open(ws):
            logger.info("Connecting to Reverb WebSocket Server...")

        self.ws = websocket.WebSocketApp(
            ws_url,
            on_open=on_open,
            on_message=on_message,
            on_error=on_error,
            on_close=on_close
        )
        self.ws.run_forever()

    def process_command(self, cmd_data):
        cmd_id = cmd_data.get("id")
        command_type = cmd_data.get("command")
        
        payload_data = cmd_data.get("payload", {})
        if isinstance(payload_data, str):
            try:
                payload_data = json.loads(payload_data)
            except:
                payload_data = {}
                
        action = payload_data.get("action", command_type)
        extra = payload_data.get("parameters", "")
        
        logger.info(f"Executing REAL-TIME cloud command: {command_type} -> {action} ({extra})")
        
        result = "Unknown command"
        status = "completed"
        
        try:
            if command_type == "app":
                if action == "chrome":
                    if extra:
                        os.system(f'start chrome --profile-directory="{extra}"')
                    else:
                        os.system("start chrome")
                    result = f"Opened Chrome ({extra})" if extra else "Opened Chrome"
                elif action == "code":
                    os.system("code")
                    result = "Opened VS Code"
                else:
                    result = PCController.open_app(action)
            elif command_type == "system":
                result = PCController.system_control(action, extra)
            elif command_type == "media":
                result = PCController.media_control(action)
            elif command_type == "terminal":
                result = PCController.execute_system_command(action)
            elif command_type == "search":
                result = PCController.search_web(action)
            else:
                result = f"Command '{command_type}' not supported yet."
                status = "failed"
                
        except Exception as e:
            result = str(e)
            status = "failed"
            logger.error(f"Error executing cloud command: {result}")
            
        self.report_status(cmd_id, status, result)

    def report_status(self, cmd_id, status, result):
        if not cmd_id:
            return
            
        endpoint = f"{self.url}/api/v1/commands/{cmd_id}/status"
        payload = {
            "status": status,
            "result": result
        }
        
        try:
            requests.put(endpoint, json=payload, headers=self._get_headers(), timeout=5)
            logger.info(f"Reported command {cmd_id} status: {status}")
        except Exception as e:
            logger.error(f"Failed to report command status: {e}")

    def run(self):
        if not self.register_device():
            return
            
        self.running = True
        self.connect_websocket()

    def stop(self):
        self.running = False
        if self.ws:
            self.ws.close()

cloud_client = CloudClient()

def start_cloud_client():
    cloud_client.run()
