"""Female voice for PENTHER: edge-tts -> gTTS -> offline female Windows SAPI."""
import asyncio, base64, json, os, re, sys, tempfile, threading, urllib.request, wave
import edge_tts, pygame

VOICES = {"gu": "gu-IN-DhwaniNeural", "hi": "hi-IN-SwaraNeural", "en": "en-IN-NeerjaNeural"}
DEFAULT_EDGE_RATE = "+0%"
DEFAULT_EDGE_PITCH = "+0Hz"
DEFAULT_SAPI_RATE = 1
_lock = threading.Lock()
_stop_flag = threading.Event()

_FIXED_GUJ_SPEECH = {
    "awaj vadhaari didho chhu.": "અવાજ વધારી દીધો છું.",
    "awaj ochho kari didho chhu.": "અવાજ ઓછો કરી દીધો છું.",
    "audio mute/unmute kari didhu chhu.": "ઓડિયો મ્યૂટ અથવા અનમ્યૂટ કરી દીધો છું.",
    "whatsapp kholi didhu chhe.": "WhatsApp ખોલી દીધું છે.",
    "pc lock karu? (ha/na)": "PC લૉક કરું? હા કે ના?",
    "pc lock kari didhu chhu.": "PC લૉક કરી દીધું છું.",
    "tamara koi pending task nathi.": "તમારા કોઈ પેન્ડિંગ ટાસ્ક નથી.",
    "boljo, hu sambhlu chhu.": "બોલજો, હું સાંભળું છું.",
}

_GUJ_WORD_MAP = {
    "hu": "હું", "chhu": "છું", "chu": "છું", "chhe": "છે", "che": "છે",
    "tame": "તમે", "tamne": "તમને", "tamara": "તમારા", "tamari": "તમારી", "tamaru": "તમારું",
    "maro": "મારો", "mari": "મારી", "maru": "મારું", "mane": "મને",
    "karu": "કરું", "karo": "કરો", "kari": "કરી", "didhu": "દીધું", "didhi": "દીધી", "didho": "દીધો",
    "kholi": "ખોલી", "kholyu": "ખોલ્યું", "kholu": "ખોલું", "khol": "ખોલ",
    "bandh": "બંધ", "mokalu": "મોકલું", "mokalyo": "મોકલ્યો", "mokli": "મોકલી",
    "lakhyo": "લખ્યો", "nathi": "નથી", "thai": "થઈ", "thayu": "થયું", "gayu": "ગયું",
    "aaje": "આજે", "hal": "હાલ", "haju": "હજુ", "ma": "માં", "ne": "ને", "ni": "ની",
    "nu": "નું", "na": "ના", "par": "પર", "thi": "થી", "ane": "અને", "ke": "કે",
    "pan": "પણ", "to": "તો", "jo": "જો", "hoy": "હોય", "shu": "શું", "su": "શું",
    "kaya": "કયા", "kayo": "કયો", "kayi": "કઈ", "mali": "મળી", "malyo": "મળ્યો",
    "yaad": "યાદ", "rakhi": "રાખી", "lidhu": "લીધું", "lidho": "લીધો",
    "awaj": "અવાજ", "vadhaari": "વધારી", "ochho": "ઓછો", "ochhi": "ઓછી",
    "shanti": "શાંતિ", "chinta": "ચિંતા", "sathe": "સાથે", "prem": "પ્રેમ",
    "dost": "દોસ્ત", "saaru": "સારું", "saru": "સારું", "majama": "મજામાં",
    "thik": "ઠીક", "kaam": "કામ", "khotu": "ખોટું", "sachu": "સાચું",
    "samachar": "સમાચાર", "havaman": "હવામાન", "bija": "બીજા",
}

_ENGLISH_PRESERVE = {
    "chrome", "whatsapp", "youtube", "gmail", "google", "notepad", "calculator",
    "penther", "panther", "windows", "ai", "pc", "cpu", "ram", "gpu", "wifi",
    "bluetooth", "git", "python", "vs", "code", "screenshot", "brightness",
    "reminder", "task", "weather", "news", "mic", "internet", "email", "file",
}


def to_gujarati_speech_text(text: str) -> str:
    """Convert Romanized Gujlish to Gujarati script for natural TTS while keeping English names intact."""
    t = (text or "").strip()
    if not t:
        return ""
    fixed = _FIXED_GUJ_SPEECH.get(t.lower())
    if fixed:
        return fixed
    # If already mostly Gujarati script, leave it as-is
    if re.search(r"[\u0A80-\u0AFF]", t) and not re.search(r"\b(chhu|chhe|didhu|kholi|karu|nathi)\b", t, re.I):
        return t

    def _repl_word(m):
        w = m.group(0)
        lw = w.lower()
        if lw in _ENGLISH_PRESERVE:
            return w
        return _GUJ_WORD_MAP.get(lw, w)

    return re.sub(r"[A-Za-z]+", _repl_word, t)


def _clean_for_speech(text: str) -> str:
    """Remove URLs, file paths, emojis, and markdown symbols so TTS speaks cleanly."""
    t = text or ""
    t = re.sub(r"https?://\S+|www\.\S+", " ", t, flags=re.I)
    t = re.sub(r"[A-Za-z]:\\[^\s,)]+", " ", t)
    t = re.sub(r"(?<!\w)/(?:[A-Za-z0-9._-]+/)+[A-Za-z0-9._-]*", " ", t)
    t = re.sub(r"[\U00010000-\U0010ffff\u2600-\u27BF]+", " ", t)
    t = re.sub(r"[`*_~#<>|]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return to_gujarati_speech_text(t)


def _split_sentences(text: str) -> list[str]:
    parts = [p.strip() for p in re.split(r"(?<=[.!?।])\s+", (text or "").strip()) if p.strip()]
    return parts or ([text.strip()] if (text or "").strip() else [])


def generate_voice_samples(out_dir: str, text: str = "નમસ્તે Parth, હું Panther છું. આજે તમારું કામ કરવા તૈયાર છું.") -> list[dict]:
    """Generate 3 gu-IN-DhwaniNeural rate/pitch sample MP3s for user selection."""
    os.makedirs(out_dir, exist_ok=True)
    presets = [
        {"name": "sample_1_natural", "rate": "+0%", "pitch": "+0Hz", "label": "Natural (rate +0%, pitch +0Hz)"},
        {"name": "sample_2_soft_warm", "rate": "-4%", "pitch": "+2Hz", "label": "Soft & Warm (rate -4%, pitch +2Hz)"},
        {"name": "sample_3_crisp", "rate": "+4%", "pitch": "+0Hz", "label": "Clear & Crisp (rate +4%, pitch +0Hz)"},
    ]
    clean = _clean_for_speech(text)
    results = []
    for p in presets:
        fp = os.path.join(out_dir, f"{p['name']}.mp3")
        asyncio.run(edge_tts.Communicate(clean, VOICES["gu"], rate=p["rate"], pitch=p["pitch"]).save(fp))
        results.append({**p, "path": fp})
    return results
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


def _synthesize_gemini_tts(text: str, out_wav_path: str, voice_name: str = "Kore") -> bool:
    """Synthesize natural human-like female Gujarati/English speech via Gemini TTS (24kHz PCM -> WAV)."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        try:
            from config.settings import settings
            api_key = (settings.GEMINI_API_KEY or "").strip()
        except Exception:
            api_key = ""
    if not api_key or not text.strip():
        return False
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-tts:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": f"Speak naturally and warmly as a friendly female assistant: {text}"}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}}},
            },
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        b64 = data["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
        pcm = base64.b64decode(b64)
        with wave.open(out_wav_path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(24000)
            wf.writeframes(pcm)
        return os.path.exists(out_wav_path) and os.path.getsize(out_wav_path) > 44
    except Exception as exc:
        print(f"[voice] Gemini TTS failed: {exc}", flush=True)
        return False


def speak(text, on_start=None, on_end=None):
    """Blocking: run in a worker thread. Speaks sentence-by-sentence and tracks first_audio_ms."""
    import time as _t
    t0 = _t.perf_counter()
    _stop_flag.clear()
    clean_text = _clean_for_speech(text)
    if not clean_text:
        if on_end:
            on_end()
        return
    sentences = _split_sentences(clean_text)
    with _lock:
        try:
            first_audio_recorded = False
            total_play_ms = 0.0
            for idx, sent in enumerate(sentences):
                if _stop_flag.is_set():
                    break
                fd, path = tempfile.mkstemp(suffix=".mp3")
                os.close(fd)
                try:
                    synthesized = False
                    try:
                        asyncio.run(
                            edge_tts.Communicate(
                                sent,
                                voice_for(sent),
                                rate=DEFAULT_EDGE_RATE,
                                pitch=DEFAULT_EDGE_PITCH,
                            ).save(path)
                        )
                        synthesized = os.path.exists(path) and os.path.getsize(path) > 0
                    except Exception as exc:
                        print(f"[voice] edge-tts failed: {exc}", flush=True)
                        synthesized = False
                    if not synthesized:
                        wav_path = path[:-4] + ".wav"
                        if _synthesize_gemini_tts(sent, wav_path):
                            path = wav_path
                            synthesized = True
                    if not synthesized:
                        try:
                            from gtts import gTTS
                            if re.search(r"[\u0A80-\u0AFF]", sent):
                                lang = "gu"
                            elif re.search(r"[\u0900-\u097F]", sent):
                                lang = "hi"
                            else:
                                lang = "en"
                            gTTS(text=sent, lang=lang, **({"tld": "co.in"} if lang == "en" else {})).save(path)
                            synthesized = os.path.exists(path) and os.path.getsize(path) > 0
                        except Exception:
                            synthesized = False
                    if not synthesized:
                        if not first_audio_recorded:
                            last_tts_metrics["first_audio_ms"] = round((_t.perf_counter() - t0) * 1000.0, 1)
                            first_audio_recorded = True
                        t_play0 = _t.perf_counter()
                        _speak_sapi_offline(sent, on_start=(on_start if idx == 0 else None))
                        total_play_ms += (_t.perf_counter() - t_play0) * 1000.0
                        continue
                    if not pygame.mixer.get_init():
                        pygame.mixer.init()
                    seconds = pygame.mixer.Sound(path).get_length()
                    pygame.mixer.music.load(path)
                    if not first_audio_recorded:
                        last_tts_metrics["first_audio_ms"] = round((_t.perf_counter() - t0) * 1000.0, 1)
                        first_audio_recorded = True
                    t_play0 = _t.perf_counter()
                    pygame.mixer.music.play()
                    if on_start and idx == 0:
                        on_start(text, seconds)
                    while pygame.mixer.music.get_busy() and not _stop_flag.is_set():
                        pygame.time.wait(40)
                    pygame.mixer.music.unload()
                    total_play_ms += (_t.perf_counter() - t_play0) * 1000.0
                finally:
                    try:
                        os.remove(path)
                    except OSError:
                        pass
            last_tts_metrics["playback_ms"] = round(total_play_ms, 1)
        finally:
            if on_end:
                on_end()


def stop():
    _stop_flag.set()
    if pygame.mixer.get_init():
        pygame.mixer.music.stop()
    if _sapi_voice is not None:
        try:
            _sapi_voice.Speak("", 2)
        except Exception:
            pass
