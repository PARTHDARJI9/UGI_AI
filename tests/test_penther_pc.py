"""Automated tests for PENTHER PC core services, AI Brain, TOTP, and Remote Tunnel."""

import time
from pathlib import Path
from unittest.mock import patch

from core.automation.web_agent import WebAgent
from core.communication.remote_tunnel import RemoteTunnelManager
from core.pipeline.chat_pipeline import CoreChatPipeline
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


def test_core_pipeline_and_whatsapp_tools():
    from unittest.mock import AsyncMock
    from ui.penther_pc import whatsapp as wa

    pipe = CoreChatPipeline()
    pipe.router.generate_async = AsyncMock(return_value=(None, "Hello from core"))
    res = pipe.process("hello")
    assert res["reply"] == "Hello from core"
    assert res["source"].startswith("core/")

    parsed = wa.parse("whatsapp par niket darji ne msg karo ke hu 5 minit ma avu")
    assert parsed == ("niket darji", "hu 5 minit ma avu")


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


def test_web_agent_and_whatsapp_parser():
    from ui.penther_pc import whatsapp as wa

    clean = WebAgent.extract_text_from_html("<html><script>bad()</script><body><h1>Hello</h1><p>World</p></body></html>")
    assert clean == "Hello World"

    assert wa.parse("whatsapp par niket darji ne msg karo ke hu 5 minit ma avu") == ("niket darji", "hu 5 minit ma avu")
    assert wa.parse("niket darji ne msg moklo ke hu avu chhu") == ("niket darji", "hu avu chhu")
    assert wa.lookup("niket") == ("Niket Darji", "")
    assert wa.lookup("નિકેત દરજી") == ("Niket Darji", "")


def test_web_bridge_actions(tmp_path: Path):
    import pytest
    from ui.penther_pc.gesture_engine import GestureEngine
    from ui.penther_pc.services import SpecialistAgentsService, VoiceService
    from ui.penther_pc.web_bridge import PentherBridge

    with patch("ui.penther_pc.services.DATA_DIR", tmp_path), patch(
        "ui.penther_pc.services.STATE_FILE", tmp_path / "state.json"
    ), patch("ui.penther_pc.services.VAULT_FILE", tmp_path / "vault.enc"):
        from unittest.mock import AsyncMock
        store = PersistenceService()
        sec = SecurityVaultService(store)
        voice = VoiceService(store)
        pipe = CoreChatPipeline()
        pipe.router.generate_async = AsyncMock(return_value=(None, "15"))
        agents = SpecialistAgentsService(pipe, sec)
        bridge = PentherBridge(store, pipe, voice, sec, agents, GestureEngine())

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


def test_auto_healer_is_disabled():
    from ugi_supervisor import AutoHealer
    assert AutoHealer.attempt_heal('File "ui/penther_pc_app.py", line 1') is False


def test_voice_loop_states_and_timings():
    from unittest.mock import AsyncMock
    from core.voice.voice_loop import CoreVoiceLoop

    pipe = CoreChatPipeline()
    pipe.router.generate_async = AsyncMock(return_value=(None, "Namaste Parth!"))
    states = []
    spoken = []
    loop = CoreVoiceLoop(
        pipeline=pipe,
        on_state=states.append,
        speak_fn=spoken.append,
    )
    timings = loop.run_once(stt_callable=lambda: "kem cho penther")
    assert states == ["listening", "thinking", "speaking", "idle"]
    assert spoken == ["Namaste Parth!"]
    assert set(["stt_ms", "brain_ms", "tts_ms", "total_ms"]).issubset(timings.keys())


def test_first_run_onboarding_saved_to_memory(tmp_path: Path):
    from unittest.mock import AsyncMock
    from memory.db_manager import db
    from ui.penther_pc.gesture_engine import GestureEngine
    from ui.penther_pc.services import SpecialistAgentsService, VoiceService
    from ui.penther_pc.web_bridge import PentherBridge

    with patch("ui.penther_pc.services.DATA_DIR", tmp_path), patch(
        "ui.penther_pc.services.STATE_FILE", tmp_path / "state.json"
    ):
        store = PersistenceService()
        sec = SecurityVaultService(store)
        pipe = CoreChatPipeline()
        pipe.router.generate_async = AsyncMock(return_value=(None, "OK"))
        bridge = PentherBridge(store, pipe, VoiceService(store), sec, SpecialistAgentsService(pipe, sec), GestureEngine())

        saved = bridge._dispatch(
            "onboarding.save",
            {"name": "Parth", "avatar": "Hologram Girl", "language": "Gujarati-English Mix", "goal": "Automation", "city": "Ahmedabad"},
        )
        assert saved["saved"] is True
        assert db.get_preference("user_name") == "Parth"
        assert db.get_preference("avatar_choice") == "Hologram Girl"
        assert db.get_preference("onboarding_done") == "true"
        assert any("Parth" in f for f in db.get_all_facts())


def test_whatsapp_phrases_confirmation_and_mocked_sending():
    from ui.penther_pc import voice as penther_voice
    from ui.penther_pc import whatsapp as wa

    # Female voice selection per language
    assert penther_voice.voice_for("નમસ્તે") == "gu-IN-DhwaniNeural"
    assert penther_voice.voice_for("नमस्ते") == "hi-IN-SwaraNeural"
    assert penther_voice.voice_for("Hello") == "en-IN-NeerjaNeural"

    pipe = CoreChatPipeline()

    # 1. No phone number -> prepare() runs, stops before send(), asks "Mokalu?"
    with patch.object(wa, "prepare", return_value="Niket Darji") as mock_prep, \
         patch.object(wa, "lookup", return_value=("Niket Darji", "")), \
         patch.object(wa, "send") as mock_send:
        res = pipe.process("whatsapp par niket darji ne msg karo ke hu 5 minit ma avu")
        mock_prep.assert_called_once_with("niket darji", "hu 5 minit ma avu")
        mock_send.assert_not_called()
        assert res["reply"] == "Niket Darji ne message lakhyo chhe. Mokalu?"

        # User answers "haa" -> send() is called
        res_yes = pipe.process("haa")
        mock_send.assert_called_once()
        assert "mokli didho" in res_yes["reply"].lower()

    # 2. Phone number present -> prepare() + send() right away
    with patch.object(wa, "prepare", return_value="Niket Darji") as mock_prep, \
         patch.object(wa, "lookup", return_value=("Niket Darji", "+919999999999")), \
         patch.object(wa, "send") as mock_send:
        res = pipe.process("whatsapp par niket darji ne msg karo ke hu 5 minit ma avu")
        mock_prep.assert_called_once_with("niket darji", "hu 5 minit ma avu")
        mock_send.assert_called_once()
        assert "mokli didho" in res["reply"].lower()

    # 3. RuntimeError surfaced in chat
    with patch.object(wa, "prepare", side_effect=RuntimeError("WhatsApp window khuli nahi")):
        res_err = pipe.process("whatsapp par niket darji ne msg karo ke hu 5 minit ma avu")
        assert res_err["reply"] == "WhatsApp window khuli nahi"


def test_fast_local_commands_voice_and_confirmations(tmp_path: Path):
    from unittest.mock import AsyncMock
    from ui.penther_pc.services import VoiceService

    with patch("ui.penther_pc.services.DATA_DIR", tmp_path), patch(
        "ui.penther_pc.services.STATE_FILE", tmp_path / "state.json"
    ):
        pipe = CoreChatPipeline()
        pipe.router.generate_async = AsyncMock(side_effect=AssertionError("LLM should not be called for local commands"))

        with patch("ui.penther_pc.services.WindowsControlService.send_media_key") as mock_key:
            r_vol = pipe.process("volume up")
            assert r_vol["source"] == "core/local"
            assert "chhu" in r_vol["reply"].lower()
            mock_key.assert_called_once_with(0xAF)

        r_rem = pipe.process("remind me to call niket")
        assert r_rem["source"] == "core/local"
        assert "kari didhu chhu" in r_rem["reply"].lower()

        # Sensitive actions ask ha/na first
        r_shut = pipe.process("shutdown pc")
        assert "ha/na" in r_shut["reply"].lower()
        r_cancel = pipe.process("na")
        assert "cancel" in r_cancel["reply"].lower()

        r_del = pipe.process("delete file temp.txt")
        assert "ha/na" in r_del["reply"].lower()
        pipe.process("na")

        r_term = pipe.process("run terminal echo hi")
        assert "ha/na" in r_term["reply"].lower()
        pipe.process("na")

        # VoiceService uses gu-IN-DhwaniNeural and supports barge-in stop()
        vs = VoiceService(PersistenceService())
        assert vs.EDGE_VOICE == "gu-IN-DhwaniNeural"
        vs.stop()
        assert vs._stop_flag.is_set()
