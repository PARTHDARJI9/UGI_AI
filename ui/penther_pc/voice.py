"""Female voice for PENTHER: edge-tts -> gTTS -> offline female Windows SAPI."""
import asyncio, os, re, sys, tempfile, threading
import edge_tts, pygame

VOICES = {"gu": "gu-IN-DhwaniNeural", "hi": "hi-IN-SwaraNeural", "en": "en-IN-NeerjaNeural"}
DEFAULT_EDGE_RATE = "+10%"
DEFAULT_SAPI_RATE = 1
_lock = threading.Lock()


def _clean_for_speech(text: str) -> str:
    """Remove markdown/symbols so TTS speaks cleanly and naturally."""
    t = re.sub(r"[`*_~#<>|]+", " ", text or "")
    t = re.sub(r"\s+", " ", t).strip()
    return t
_sapi_voice = None
last_tts_metrics: dict[str, float] = {"first_audio_ms": 0.0, "playback_ms": 0.0}


def _guj_to_roman(text: str) -> str:
    repl = {
        "હું": "hu", "છું": "chhu", "છે": "chhe", "કરું": "karu", "કરી": "kari",
        "દીધું": "didhu", "દીધી": "didhi", "ખોલ્યું": "kholyu", "ખોલી": "kholi",
        "લાવી": "lavi", "બોલો": "bolo", "હા": "ha", "ના": "na", "માં": "ma",
        "ને": "ne", "ની": "ni", "અને": "ane", "કે": "ke", "નથી": "nathi",
        "વોટ્સએપ": "WhatsApp", "મેસેજ": "message", "મોકલ્યો": "mokalyo",
    }
    out = text
    for g, r in repl.items():
        out = out.replace(g, r)
    out = re.sub(r"[\u0A80-\u0AFF\u0900-\u097F]+", " ", out)
    return re.sub(r"\s+", " ", out).strip()


def _speak_sapi_offline(text: str, on_start=None) -> bool:
    global _sapi_voice
    if sys.platform != "win32":
        return False
    try:
        import pythoncom
        import win32com.client
        pythoncom.CoInitialize()
        sp = win32com.client.Dispatch("SAPI.SpVoice")
        _sapi_voice = sp
        voices = sp.GetVoices()
        for i in range(voices.Count):
            v = voices.Item(i)
            desc = (v.GetDescription() or "").lower()
            if any(k in desc for k in ("female", "zira", "heera", "kalpana", "dhwani", "hazel", "susan")):
                sp.Voice = v
                break
        spoken = _guj_to_roman(text) if re.search(r"[\u0A80-\u0AFF\u0900-\u097F]", text) else text
        if not spoken:
            return False
        sp.Rate = DEFAULT_SAPI_RATE
        if on_start:
            on_start(text, max(1.0, len(spoken) / 17.0))
        sp.Speak(spoken)
        return True
    except Exception as exc:
        print(f"[voice] SAPI offline failed: {exc}", flush=True)
        return False


def voice_for(text):
    if re.search(r"[\u0A80-\u0AFF]", text):
        return VOICES["gu"]
    if re.search(r"[\u0900-\u097F]", text):
        return VOICES["hi"]
    # Gujarati typed in English letters also needs the Gujarati voice
    if re.search(r"\b(chhu|chhe|karu|kari|didhu|didho|nathi|tamara|mokalu|lakhyo|thik|boljo|kholi)\b", text, re.I):
        return VOICES["gu"]
    return VOICES["en"]


def speak(text, on_start=None, on_end=None):
    """Blocking: run in a worker thread. Tracks first_audio_ms separately from playback_ms."""
    import time as _t
    t0 = _t.perf_counter()
    clean_text = _clean_for_speech(text)
    if not clean_text:
        if on_end:
            on_end()
        return
    fd, path = tempfile.mkstemp(suffix=".mp3")
    os.close(fd)
    with _lock:
        try:
            synthesized = False
            try:
                asyncio.run(edge_tts.Communicate(clean_text, voice_for(clean_text), rate=DEFAULT_EDGE_RATE).save(path))
                synthesized = os.path.exists(path) and os.path.getsize(path) > 0
            except Exception as exc:
                print(f"[voice] edge-tts failed: {exc}", flush=True)
                synthesized = False
            if not synthesized:
                try:
                    from gtts import gTTS
                    if re.search(r"[\u0A80-\u0AFF]", clean_text):
                        lang = "gu"
                    elif re.search(r"[\u0900-\u097F]", clean_text):
                        lang = "hi"
                    else:
                        lang = "en"
                    gTTS(text=clean_text, lang=lang, **({"tld": "co.in"} if lang == "en" else {})).save(path)
                    synthesized = os.path.exists(path) and os.path.getsize(path) > 0
                except Exception:
                    synthesized = False
            if not synthesized:
                first_ms = (_t.perf_counter() - t0) * 1000.0
                t_play0 = _t.perf_counter()
                _speak_sapi_offline(clean_text, on_start=on_start)
                play_ms = (_t.perf_counter() - t_play0) * 1000.0
                last_tts_metrics["first_audio_ms"] = round(first_ms, 1)
                last_tts_metrics["playback_ms"] = round(play_ms, 1)
                return
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            seconds = pygame.mixer.Sound(path).get_length()
            pygame.mixer.music.load(path)
            first_ms = (_t.perf_counter() - t0) * 1000.0
            t_play0 = _t.perf_counter()
            pygame.mixer.music.play()
            if on_start:
                on_start(text, seconds)
            while pygame.mixer.music.get_busy():
                pygame.time.wait(50)
            pygame.mixer.music.unload()
            play_ms = (_t.perf_counter() - t_play0) * 1000.0
            last_tts_metrics["first_audio_ms"] = round(first_ms, 1)
            last_tts_metrics["playback_ms"] = round(play_ms, 1)
        finally:
            if on_end:
                on_end()
            try:
                os.remove(path)
            except OSError:
                pass


def stop():
    if pygame.mixer.get_init():
        pygame.mixer.music.stop()
    if _sapi_voice is not None:
        try:
            _sapi_voice.Speak("", 2)
        except Exception:
            pass
