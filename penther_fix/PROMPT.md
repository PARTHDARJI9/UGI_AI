# Paste into Antigravity

This is the DESKTOP app (PENTHER_PC.exe), not the mobile app. Both problems are
still there: male voice, and the whole sentence is typed into WhatsApp search.

Fix two things in PENTHER using the files in `penther_fix`. Back up first, read
the current code, show me your plan, and wait for my OK.

1. Female voice. Find EVERY place that speaks (pyttsx3, SAPI, gTTS, browser
   speechSynthesis, etc.) and replace it with `voice.speak()` from voice.py, in a
   worker thread. Remove the old male voice. Pass on_start to call
   `holo.lipsync(text, seconds)` and on_end to call `holo.stop()`.
2. WhatsApp. Before a command goes to Ollama or the old automation, call
   `whatsapp.parse(command)`. If it returns (name, message):
   a. call `whatsapp.prepare(name, message)`
   b. if `whatsapp.lookup(name)` returns a phone number (that opens the exact
      chat), call `whatsapp.send()` right away and tell me it was sent
   c. if there is no number (search by name), ask: "<name> ne message lakhyo chhe.
      Mokalu?" and send only if I answer haa / yes
   Remove the old WhatsApp code so the whole sentence is never typed in search.
   Show any RuntimeError to me in the chat.
3. Add pyautogui, pyperclip, pygetwindow, edge-tts and pygame to requirements,
   keep contacts.json next to whatsapp.py, and rebuild PENTHER_PC.exe.
4. Test with: "whatsapp par niket darji ne msg karo ke hu 5 minit ma avu".
   Test by stopping before send().
