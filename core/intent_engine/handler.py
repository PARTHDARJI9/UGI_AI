from automation.pc_control import PCController
from logs.logger import logger
from datetime import datetime
import os

class IntentHandler:
    @staticmethod
    def execute(intent_data: dict, state_manager=None) -> str:
        """
        Executes the parsed intent and returns the response string.
        """
        intent = intent_data.get("intent")
        entities = intent_data.get("entities", {})
        
        logger.info(f"[IntentHandler] Executing intent: {intent} with entities: {entities}")
        
        def log_terminal(command_type, details):
            print("\n" + "="*50)
            print(f"UGI INTENT: {command_type.upper()}")
            print(f"ACTION: {details}")
            print(f"STATUS: SUCCESS")
            print("="*50 + "\n")

        # --- SANDBOX HANDLING ---
        if intent == "sandbox_bypass" and state_manager:
            from core.pipeline.state_manager import AssistantState
            if state_manager.current_state == AssistantState.WAITING_CONFIRMATION:
                cmd_to_run = state_manager.pending_sandbox_command
                state_manager.pending_sandbox_command = None
                state_manager.transition_to(AssistantState.IDLE)
                if cmd_to_run:
                    log_terminal("SANDBOX BYPASS", f"User authorized dangerous command: {cmd_to_run}")
                    PCController.execute_system_command(cmd_to_run, bypass_sandbox=True)
                    return "[Emotion: Serious] તમારી પરવાનગીથી મેં આ કમાન્ડ ચલાવી દીધો છે."
        
        elif intent == "sandbox_abort" and state_manager:
            from core.pipeline.state_manager import AssistantState
            if state_manager.current_state == AssistantState.WAITING_CONFIRMATION:
                state_manager.pending_sandbox_command = None
                state_manager.transition_to(AssistantState.IDLE)
                log_terminal("SANDBOX ABORT", "User denied dangerous command.")
                return "[Emotion: Happy] સારું, મેં એ કમાન્ડ કેન્સલ કરી દીધો છે."
                
        # If waiting for confirmation and input doesn't match sandbox intents, reject
        if state_manager:
            from core.pipeline.state_manager import AssistantState
            if state_manager.current_state == AssistantState.WAITING_CONFIRMATION:
                return "[Emotion: Serious] મને હા અથવા ના માં જવાબ આપો. શું હું આ કમાન્ડ ચલાવું?"

        # --- MODE SWITCHING ---
        if intent == "mode_stealth" and state_manager:
            from core.pipeline.state_manager import PersonaMode
            state_manager.set_persona_mode(PersonaMode.STEALTH)
            log_terminal("MODE SWITCH", "Stealth Mode Activated. Volume 10%.")
            PCController.system_control("volume_down")
            return "Stealth mode active."
            
        elif intent == "mode_developer" and state_manager:
            from core.pipeline.state_manager import PersonaMode
            state_manager.set_persona_mode(PersonaMode.DEVELOPER)
            log_terminal("MODE SWITCH", "Developer Overdrive Mode Activated.")
            return "Developer overdrive mode is now online."
            
        elif intent == "mode_focus" and state_manager:
            from core.pipeline.state_manager import PersonaMode
            state_manager.set_persona_mode(PersonaMode.FOCUS)
            log_terminal("MODE SWITCH", "Focus Mode Activated.")
            return "Focus mode enabled. Distractions minimized."
            
        elif intent == "mode_alert" and state_manager:
            from core.pipeline.state_manager import PersonaMode
            state_manager.set_persona_mode(PersonaMode.ALERT)
            log_terminal("MODE SWITCH", "High Alert Mode Activated.")
            return "Warning. High alert combat mode activated."
            
        elif intent == "mode_normal" and state_manager:
            from core.pipeline.state_manager import PersonaMode
            state_manager.set_persona_mode(PersonaMode.NORMAL)
            log_terminal("MODE SWITCH", "Normal Mode Activated.")
            return "Returning to normal operating parameters."

        # --- LLM SWITCHING ---
        elif intent == "offline_llm_on":
            try:
                from config.settings import env_path
                import dotenv
                dotenv.set_key(env_path, "USE_OLLAMA", "True")
                os.environ["USE_OLLAMA"] = "True"
                log_terminal("OFFLINE LLM", "100% Offline LLM Mode Activated.")
                return "100% ઓફલાઇન મોડલ ચાલુ કરી દીધું છે. હવે તમારો બધો ડેટા સંપૂર્ણ પ્રાઇવેટ રહેશે."
            except Exception as e:
                logger.error(f"Error switching to offline mode: {e}")
                return "ઓફલાઇન મોડ ચાલુ કરવામાં કોઈ ટેક્નિકલ ખામી આવી છે."
                
        elif intent == "online_llm_on":
            try:
                from config.settings import env_path
                import dotenv
                dotenv.set_key(env_path, "USE_OLLAMA", "False")
                os.environ["USE_OLLAMA"] = "False"
                log_terminal("ONLINE LLM", "Online API LLM Mode Activated.")
                return "ઓનલાઇન ક્લાઉડ મોડલ ચાલુ કરી દીધું છે."
            except Exception as e:
                logger.error(f"Error switching to online mode: {e}")
                return "ઓનલાઇન મોડ ચાલુ કરવામાં કોઈ ટેક્નિકલ ખામી આવી છે."

        # --- COMMANDS ---
        elif intent == "open_app":
            app_name = entities.get("app_name")
            if app_name:
                log_terminal("OPEN APP", f"Opening {app_name} on your PC...")
                PCController.open_app(app_name)
                return f"હા બોસ, હું {app_name} ઓપન કરું છું."
            return "હા બોસ, કઈ એપ ખોલવી છે તે જણાવો."
            
        elif intent == "routine_top_app":
            from memory.db_manager import db
            top_apps = db.get_top_apps(limit=1)
            if top_apps:
                app_name = top_apps[0]["app_name"]
                log_terminal("ROUTINE", f"Opening your routine app: {app_name}")
                PCController.open_app(app_name)
                return f"હા બોસ, તમારા રૂટીન મુજબ હું {app_name} ઓપન કરું છું."
            return "માફ કરજો બોસ, તમારી હિસ્ટ્રીમાં હજુ કોઈ ડેટા નથી."

        elif intent == "close_window":
            log_terminal("CLOSE WINDOW", "Closing the currently active window...")
            PCController.close_current_window()
            return "હા બોસ, વિન્ડો બંધ કરી દીધી છે."

        elif intent == "check_background_apps":
            log_terminal("SYSTEM CHECK", "Checking background running applications...")
            apps = PCController.check_background_apps()
            return f"હા બોસ, અત્યારે બેકગ્રાઉન્ડમાં આ એપ્સ ચાલુ છે: {apps}"

        elif intent == "sentry_stop":
            from security.sentry_mode import SentryManager
            from core.vision.face_security import FaceSecurityManager
            log_terminal("SECURITY", "Stopping Sentry Mode & Face Security...")
            SentryManager.stop()
            FaceSecurityManager.get_instance().stop()
            return "હા બોસ, સિક્યોરિટી સેન્ટ્રી મોડ અને કેમેરા બંધ કરી દીધા છે."

        elif intent == "sentry_start":
            from core.vision.face_security import FaceSecurityManager
            log_terminal("SECURITY", "Starting Face Security...")
            FaceSecurityManager.get_instance().start()
            return "હા બોસ, મેં ફેસ સિક્યોરિટી ચાલુ કરી દીધી છે."

        elif intent == "volume_up":
            log_terminal("MEDIA CONTROL", "Increasing Volume")
            PCController.system_control("volume_up")
            return "હા બોસ, અવાજ વધાર્યો છે."

        elif intent == "volume_down":
            log_terminal("MEDIA CONTROL", "Decreasing Volume")
            PCController.system_control("volume_down")
            return "હા બોસ, અવાજ ઓછો કર્યો છે."

        elif intent == "volume_mute":
            log_terminal("MEDIA CONTROL", "Muting Volume")
            PCController.system_control("volume_mute")
            return "હા બોસ, અવાજ મ્યુટ કર્યો છે."

        elif intent == "search_file":
            query = entities.get("query")
            if query:
                log_terminal("FILE SEARCH", f"Searching for '{query}'...")
                return f"હા બોસ, હું '{query}' શોધી રહ્યો છું."
            return "હા બોસ, કઈ ફાઈલ શોધવી છે તે જણાવો."

        elif intent == "play_youtube":
            query = entities.get("query")
            if query:
                log_terminal("YOUTUBE", f"Playing '{query}' on YouTube...")
                PCController.play_on_youtube(query)
                return f"હા બોસ, હું YouTube પર '{query}' ચાલુ કરું છું."
            return "હા બોસ, કયું ગીત વગાડવું છે તે જણાવો."

        elif intent == "greeting":
            return "હા બોસ, હું એકદમ મજામાં છું! બોલો, આજે હું તમારી શું મદદ કરું?"

        elif intent == "time_query":
            now = datetime.now().strftime("%I:%M %p")
            return f"હા બોસ, અત્યારે {now} વાગ્યા છે."

        elif intent == "date_query":
            now = datetime.now().strftime("%d %B %Y")
            return f"હા બોસ, આજે {now} તારીખ છે."

        elif intent == "news_query":
            log_terminal("NEWS", "Fetching latest news headlines...")
            from config.settings import settings
            import requests
            
            if not settings.NEWS_API_KEY or not settings.NEWS_API_KEY.strip():
                return "મારી પાસે ન્યૂઝ જોવા માટે API Key નથી."
                
            try:
                url = f"https://newsapi.org/v2/top-headlines?language=en&apiKey={settings.NEWS_API_KEY.strip()}"
                response = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=5).json()
                
                if response.get("status") == "ok" and response.get("articles"):
                    articles = response.get("articles", [])[:3]
                    english_news = "Here are today's top news: " + " ".join([f"News {i+1}: {art.get('title', '').split('-')[0].strip()}." for i, art in enumerate(articles)])
                    
                    try:
                        from deep_translator import GoogleTranslator
                        translated_text = GoogleTranslator(source='en', target='gu').translate(english_news)
                        return "આજના મુખ્ય સમાચાર આ મુજબ છે... " + translated_text.replace("Here are today's top news:", "").strip()
                    except:
                        return "સમાચાર મળ્યા છે, પરંતુ તેને ગુજરાતીમાં અનુવાદ કરવામાં કોઈ ટેક્નિકલ એરર આવી રહી છે."
                return "અત્યારે કોઈ તાજા સમાચાર મળ્યા નથી."
            except Exception as e:
                logger.error(f"News API Error: {e}")
                return "સમાચાર લાવવામાં કોઈ ટેક્નિકલ ખામી આવી છે."

        elif intent == "count_folders":
            log_terminal("SYSTEM QUERY", "Counting folders offline...")
            output = PCController.execute_system_command("(Get-ChildItem -Path $env:USERPROFILE\\Desktop -Directory).Count")
            count = ''.join(filter(str.isdigit, output))
            if count:
                return f"તમારા ડેસ્કટોપ પર {count} ફોલ્ડર છે."
            return "મને ડેસ્કટોપ પર કોઈ ફોલ્ડર મળ્યા નહિ."

        elif intent == "check_screen":
            log_terminal("SCREEN CHECK", "Checking active windows offline...")
            apps = PCController.check_background_apps()
            return f"હું અત્યારે ઓફલાઇન છું એટલે સ્ક્રીન જોઈ શકતો નથી, પણ તમારા કમ્પ્યુટરમાં આ એપ્સ ચાલુ છે: {apps}"

        return ""
