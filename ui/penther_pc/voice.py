"""Female voice for PENTHER.  pip install edge-tts pygame   (needs internet)"""
import asyncio, os, re, tempfile, threading
import edge_tts, pygame

VOICES = {"gu": "gu-IN-DhwaniNeural", "hi": "hi-IN-SwaraNeural", "en": "en-IN-NeerjaNeural"}
_lock = threading.Lock()


def voice_for(text):
    if re.search(r"[\u0A80-\u0AFF]", text):
        return VOICES["gu"]
    if re.search(r"[\u0900-\u097F]", text):
        return VOICES["hi"]
    return VOICES["en"]


def speak(text, on_start=None, on_end=None):
    """Blocking: run in a worker thread. on_start(text, seconds) drives the lips."""
    fd, path = tempfile.mkstemp(suffix=".mp3")
    os.close(fd)
    with _lock:
        try:
            synthesized = False
            try:
                asyncio.run(edge_tts.Communicate(text, voice_for(text)).save(path))
                synthesized = os.path.exists(path) and os.path.getsize(path) > 0
            except Exception:
                synthesized = False
            if not synthesized:
                try:
                    from gtts import gTTS
                    lang = "gu" if re.search(r"[\u0A80-\u0AFF]", text) or any(
                        w in text.lower().split() for w in ("chhu", "chhe", "karu", "kari", "didhu", "kholyu", "lavi", "ha", "haa", "na", "mokalu", "moklu")
                    ) else ("hi" if re.search(r"[\u0900-\u097F]", text) else "en")
                    gTTS(text=text, lang=lang, **({"tld": "co.in"} if lang == "en" else {})).save(path)
                    synthesized = os.path.exists(path) and os.path.getsize(path) > 0
                except Exception:
                    return
            if not synthesized:
                return
            pygame.mixer.init()
            seconds = pygame.mixer.Sound(path).get_length()
            pygame.mixer.music.load(path)
            pygame.mixer.music.play()
            if on_start:
                on_start(text, seconds)
            while pygame.mixer.music.get_busy():
                pygame.time.wait(50)
            pygame.mixer.music.unload()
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
