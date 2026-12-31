# Paste this into Antigravity

Replace the whole user interface of my PENTHER desktop app with the web UI in the
`penther_ui` folder. `penther_ui/preview/*.png` shows how it must look.

Step 0. Make a backup (git commit or folder copy). Study the project, then show me:
the UI framework, how each old page works, and your plan. Wait for my OK.

1. Show `penther_ui/index.html` full window (QWebEngineView if PyQt/PySide).
   Do not redraw or restyle it. Remove the old sidebar, the old Neural Core drawing and
   old pages' UI, but keep
   all their Python logic. Allow camera and microphone permission in QWebEngine.
2. Connect Python with QWebChannel. In JavaScript set
   `window.penther.backend = async (action, payload) => result`
   (throw an Error with a clear message when something fails).
3. Map these actions to my existing Python functions:
   chat {text} -> Ollama answer as a string
   voice.toggle {on}
   vision.analyse {image}
   agent.run {agent, task}
   gesture.start / gesture.stop / gesture.list
   hybrid.start / hybrid.stop
   automation.run {command} / automation.list
   remote.start / remote.stop / remote.status
   files.summarise
   telemetry.get
   vault.unlock / vault.lock
   settings.save {model}
   If my app has no code for an action, do not fake a result. Raise
   "Not implemented yet" and list it for me at the end.
4. Safety: automation.run must only run commands from an allow-list, never raw
   shell text. Remote access must need a password. Vault secrets stay in Python.
5. Every 2 seconds call `penther.setStats({cpu, ram, disk})` using psutil.
6. Mood colour: the page picks it from the reply text. If my app already knows the
   mood, call `penther.setMood(name, seconds)` with
   calm, listening, thinking, happy, love, sad or alert.
7. Lip sync: if the voice plays from Python, call
   `holo.lipsync(text, durationSeconds)` when playback starts and `holo.stop()`
   when stopped, and replace `reply()` speech so only one voice plays.
8. Tasks, plan and memory are saved in the page's localStorage. If my app already
   stores them, show me how you will move them over before changing anything.
9. If `penther_ui/assets/girl_hd.png` exists, write it as a base64 data URL into
   `assets/girl.js` (window.GIRL_IMG).
10. Test every page, then rebuild PENTHER_PC.exe including `penther_ui` and Qt
    WebEngine. Tell me what works and what does not.

11. The window must look exactly like `preview/dashboard.png`. Do not rebuild any
    part with native widgets. After building, run the app, take a screenshot,
    compare it with the preview and fix differences.

12. PENTHER World shows the user's location. Allow geolocation in QWebEngine
    (featurePermissionRequested -> Geolocation). If the PC cannot give a position,
    the city list in the panel is the fallback. Do not send the location anywhere.
