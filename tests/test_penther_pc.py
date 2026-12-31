"""Automated tests for PENTHER PC core services, AI Brain, TOTP, and Remote Tunnel."""

import time
from pathlib import Path
from unittest.mock import patch

from core.automation.web_agent import WebAgent
from core.communication.remote_tunnel import RemoteTunnelManager
from ui.penther_pc.ai_brain import AiBrain
from ui.penther_pc.services import PersistenceService, SecurityVaultService
from ui.penther_pc.totp_auth import (
    _totp_at,
    get_or_create_totp_secret,
    verify_totp_code,
)


def test_persistence_and_security_vault(tmp_path: Path):
    with patch("ui.penther_pc.services.DATA_DIR", tmp_path), patch(
        "ui.penther_pc.services.STATE_FILE", tmp_path / "state.json"
    ), patch("ui.penther_pc.services.VAULT_FILE", tmp_path / "vault.enc"):
        store = PersistenceService()
        store.add_activity("Test", "Secret details")
        store.save()
        assert (tmp_path / "state.json").is_file()
        assert len(store.state["recent_activities"]) == 1

        vault = SecurityVaultService(store)
        ok, _ = vault.set_master_pin("2468")
        assert ok is True
        assert vault.verify_pin("2468")[0] is True
        assert vault.verify_pin("9999")[0] is False


def test_ai_brain_offline_math_and_confirmation(tmp_path: Path):
    with patch("ui.penther_pc.services.DATA_DIR", tmp_path), patch(
        "ui.penther_pc.services.STATE_FILE", tmp_path / "state.json"
    ):
        store = PersistenceService()
        brain = AiBrain(store)
        brain.set_model("Offline Local Brain")

        res_math = brain.process("25 * 4 + 10")
        assert "110" in res_math["reply"]
        assert res_math["source"] == "Local Brain"

        res_lock = brain.process("lock my pc", confirm_callback=lambda *_: False)
        assert res_lock["action"] is None
        assert "રદ" in res_lock["reply"]


def test_totp_generation_and_verification(tmp_path: Path):
    secret_file = tmp_path / "totp_secret.key"
    with patch("ui.penther_pc.totp_auth.DATA_DIR", str(tmp_path)), patch(
        "ui.penther_pc.totp_auth.TOTP_SECRET_FILE", str(secret_file)
    ):
        secret = get_or_create_totp_secret()
        assert len(secret) >= 16
        code = _totp_at(secret, int(time.time() // 30))
        assert len(code) == 6 and code.isdigit()
        assert verify_totp_code(code, secret=secret) is True


def test_remote_tunnel_status_and_stop(tmp_path: Path):
    mgr = RemoteTunnelManager(port=8083)
    mgr.state_dir = tmp_path
    mgr.state_file = tmp_path / "tunnel_state.json"
    status = mgr.get_status()
    assert status["port"] == 8083
    assert "cloudflared_available" in status
    assert "tailscale_available" in status

    stopped = mgr.stop_tunnel()
    assert stopped["process_running"] is False


def test_personalities_memory_tools_and_web_agent(tmp_path: Path):
    with patch("ui.penther_pc.services.DATA_DIR", tmp_path), patch(
        "ui.penther_pc.services.STATE_FILE", tmp_path / "state.json"
    ):
        store = PersistenceService()
        brain = AiBrain(store)
        brain.set_personality("Witty (Smart)")
        assert brain.personality == "Witty (Smart)"

        brain._extract_and_save_memory("Remember that my favorite color is cyan")
        assert any("cyan" in f.lower() for f in store.state.get("learned_facts", []))

        assert brain._needs_live_web("today weather in surat") is True
        reply, act = brain._execute_tool_tag("[TOOL:volume_up|] Volume increased!")
        assert act == "volume_up"
        assert "Volume" in reply

        clean = WebAgent.extract_text_from_html("<html><script>bad()</script><body><h1>Hello</h1><p>World</p></body></html>")
        assert clean == "Hello World"

        assert brain._extract_whatsapp_contact("WHATSAPP MA NIKET DARJI NI CHAT KHOLO").lower() == "niket darji"
        with patch("ui.penther_pc.ai_brain.WindowsControlService.open_whatsapp_chat", return_value="OK") as mock_wa:
            wa_res = brain.process("WHATSAPP MA NIKET DARJI NI CHAT KHOLO")
            assert wa_res["action"] == "whatsapp_chat"
            mock_wa.assert_called_once()

        with patch("ui.penther_pc.services.WindowsControlService.open_whatsapp_chat", return_value="OK_DIRECT") as mock_wa2:
            from ui.penther_pc.services import WindowsControlService
            assert WindowsControlService.launch_pc_app("WHATSAPP MA NIKET DARJI NI CHAT") == "OK_DIRECT"
            mock_wa2.assert_called_once_with("NIKET DARJI", "")
            assert WindowsControlService.extract_whatsapp_contact("WHATSAPP MA NIKET DARJI NI CHAT KHOLO") == "NIKET DARJI"
            assert WindowsControlService.extract_whatsapp_contact("open whatsapp ni niket darji chat") == "niket darji"
            c, m = WindowsControlService.parse_whatsapp_command("whatsapp ma niket darji ni chat khol and ene em mes kar ke hu aavu chu 5 minit ma")
            assert c == "niket darji"
            assert m == "hu aavu chu 5 minit ma"


def test_web_bridge_actions(tmp_path: Path):
    import pytest
    from ui.penther_pc.gesture_engine import GestureEngine
    from ui.penther_pc.services import SpecialistAgentsService, VoiceService
    from ui.penther_pc.web_bridge import PentherBridge

    with patch("ui.penther_pc.services.DATA_DIR", tmp_path), patch(
        "ui.penther_pc.services.STATE_FILE", tmp_path / "state.json"
    ), patch("ui.penther_pc.services.VAULT_FILE", tmp_path / "vault.enc"):
        store = PersistenceService()
        sec = SecurityVaultService(store)
        voice = VoiceService(store)
        brain = AiBrain(store)
        brain.set_model("Offline Local Brain")
        agents = SpecialistAgentsService(brain, sec)
        bridge = PentherBridge(store, brain, voice, sec, agents, GestureEngine())

        assert "15" in bridge._dispatch("chat", {"text": "10 + 5"})
        assert bridge._dispatch("voice.toggle", {"on": True})["voice_on"] is True
        assert len(bridge._dispatch("gesture.list", {})) >= 4
        assert len(bridge._dispatch("automation.list", {})) >= 1
        assert bridge._dispatch("remote.status", {})["port"] == 8083
        assert "cpu" in bridge._dispatch("telemetry.get", {})
        assert bridge._dispatch("vault.unlock", {"pin": "2468"})["unlocked"] is True
        assert bridge._dispatch("vault.lock", {})["unlocked"] is False
        assert bridge._dispatch("settings.save", {"model": "Ollama (Local Free AI)"})["model"] == "Ollama (Local Free AI)"
        with pytest.raises(PermissionError):
            bridge._dispatch("automation.run", {"command": "rm -rf /"})
        with pytest.raises(NotImplementedError):
            bridge._dispatch("unknown.action", {})
