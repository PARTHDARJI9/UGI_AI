import os
import sys
import wave
import time
import threading

# Add UGI_AI to path so we can import core
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.voice.voice_biometrics import VoiceAuthenticator

def record_audio(filename, duration=10, rate=16000, chunk=1024):
    try:
        import sounddevice as sd
        import numpy as np
    except ImportError:
        print("Please install sounddevice and numpy first.")
        return False
        
    print(f"\n🎙️ Recording will start in 3 seconds. Please speak continuously for {duration} seconds.")
    print("Suggest reading this out loud: 'Hello UGI, I am your owner. Please recognize my voice. I am testing the voice biometrics system right now.'")
    time.sleep(3)
    
    print("\n🔴 RECORDING NOW! SPEAK...\n")
    
    try:
        # Record audio
        myrecording = sd.rec(int(duration * rate), samplerate=rate, channels=1, dtype='int16')
        
        # Display progress bar
        for i in range(duration):
            sys.stdout.write(f"\rProgress: [{'#' * (i+1)}{'-' * (duration-i-1)}] {i+1}s")
            sys.stdout.flush()
            time.sleep(1)
            
        sd.wait() # Wait until recording is finished
        print("\n\n✅ Recording finished! Saving profile...")
        
        # Save to wav
        with wave.open(filename, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(rate)
            wf.writeframes(myrecording.tobytes())
            
        return True
    except Exception as e:
        print(f"Error recording audio: {e}")
        return False

if __name__ == "__main__":
    print("========================================")
    print("   UGI Voice Biometrics Registration    ")
    print("========================================")
    
    auth = VoiceAuthenticator.get_instance()
    
    print("Loading SpeechBrain model... (This may take a minute if downloading for the first time)")
    auth.load_model()
    
    tmp_wav = "database/tmp_register.wav"
    os.makedirs("database", exist_ok=True)
    
    if record_audio(tmp_wav, duration=10):
        print("Processing voiceprint...")
        success = auth.register_voice(tmp_wav)
        
        # Cleanup
        if os.path.exists(tmp_wav):
            os.remove(tmp_wav)
            
        if success:
            print("========================================")
            print("🎉 SUCCESS! Your voice profile has been saved.")
            print("You can now enable ENABLE_VOICE_BIOMETRICS=True in .env")
            print("========================================")
        else:
            print("❌ Failed to process voiceprint.")
