"""Automated API and WebSocket tests for mobile/server.py."""

import importlib
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def mobile_srv(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    if "ui.penther_pc.totp_auth" in sys.modules:
        importlib.reload(sys.modules["ui.penther_pc.totp_auth"])
    if "mobile.server" in sys.modules:
        srv = importlib.reload(sys.modules["mobile.server"])
    else:
        srv = importlib.import_module("mobile.server")
    return srv


def test_ios_mobile_app_endpoint(mobile_srv):
    client = TestClient(mobile_srv.app)
    resp = client.get("/ios")
    assert resp.status_code == 200
    assert "PENTHER" in resp.text
    assert "whatsapp://" in resp.text
    assert "PC Link" in resp.text

    logo = client.get("/ios/logo.png")
    assert logo.status_code == 200


def test_tunnel_status_endpoint(mobile_srv):
    client = TestClient(mobile_srv.app)
    resp = client.get("/api/tunnel")
    assert resp.status_code == 200
    data = resp.json()
    assert data["port"] == 8083
    assert "cloudflared_available" in data


def test_auth_and_websocket_pairing(mobile_srv):
    client = TestClient(mobile_srv.app)

    bad = client.post("/api/auth", json={"pin": "0000"})
    assert bad.status_code == 401

    good = client.post("/api/auth", json={"pin": mobile_srv.AUTH_PIN})
    assert good.status_code == 200
    assert good.json().get("status") == "ok"

    with client.websocket_connect("/ws") as ws:
        ws.send_json(
            {
                "type": "auth_handshake",
                "device_id": "pytest_iphone",
                "device_name": "Pytest iPhone",
                "pin": mobile_srv.AUTH_PIN,
            }
        )
        msg = ws.receive_json()
        assert msg["type"] == "auth_success"
        assert msg["device_token"]


def test_pc_control_endpoints_require_auth(mobile_srv):
    from pathlib import Path
    assert not Path("api/pc_control_api.py").exists()

    client = TestClient(mobile_srv.app)
    for method, path, body in [
        ("POST", "/api/command", {"pin": "0000", "command": "system", "action": "lock"}),
        ("POST", "/api/terminal", {"command": "echo hi"}),
        ("POST", "/api/ios/ask", {"text": "hello"}),
        ("POST", "/api/register_face", {"image": ""}),
        ("GET", "/api/screenshot", None),
        ("POST", "/api/tunnel/start", None),
    ]:
        r = client.post(path, json=body) if method == "POST" else client.get(path)
        assert r.status_code in (401, 403), f"{method} {path} returned {r.status_code}"
