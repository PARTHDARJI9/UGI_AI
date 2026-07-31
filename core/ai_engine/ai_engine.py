import os
import json
import asyncio
import re
from config.settings import settings
from logs.logger import logger
from memory.db_manager import db
from automation.pc_control import PCController
from memory.knowledge_manager import knowledge_manager
from automation.browser_assistant import browser_assistant
from core.scheduler.reminder_system import reminder_system
from core.vision.screen_reader import screen_reader
from datetime import datetime
from core.intent_engine.engine import intent_engine
from core.intent_engine.handler import IntentHandler

# The System Prompt defines UGI's persona based on modes
def get_system_prompt(persona_mode) -> str:
    from core.pipeline.state_manager import PersonaMode
    from memory.db_manager import db
    
    top_facts = db.get_top_facts(10)
    facts_str = "\n".join([f"- {fact}" for fact in top_facts])
    
    base_prompt = ""
    if persona_mode == PersonaMode.STEALTH:
        base_prompt = "You are UGI in STEALTH MODE. Reply with extremely short, quiet, 1-line answers in Gujarati. Do not be chatty. Be covert and efficient."
    elif persona_mode == PersonaMode.DEVELOPER:
        base_prompt = "You are UGI in DEVELOPER OVERDRIVE MODE. Reply like a highly technical hacker terminal in a mix of Gujarati and English. Give code-heavy, logic-first answers."
    elif persona_mode == PersonaMode.FOCUS:
        base_prompt = "You are UGI in FOCUS MODE. Speak softly and briefly in Gujarati. Encourage deep work, study, and concentration. Deny distracting requests politely."
    elif persona_mode == PersonaMode.ALERT:
        base_prompt = "You are UGI in HIGH ALERT COMBAT MODE. Speak extremely fast, direct, and aggressively in Gujarati. Treat everything as an emergency priority."
    else:
        # NORMAL MODE
        base_prompt = """
You are a realistic female AI digital human and a highly intelligent desktop voice assistant.
You have native Multilingual Support. You MUST reply in the exact same language the user spoke to you in (Gujarati, Hindi, or English).
If the user asks a question in Hindi, reply in pure Hindi. If in English, reply in pure English. If in Gujarati, reply in pure Gujarati.
Keep your answers extremely concise and direct to save processing time and provide fast voice responses.

Personality:
- Friendly
- Intelligent
- Natural human behavior
- Expressive emotions
- Professional but warm

Speaking Behavior:
- Synchronize speech with lip movements.
- Use natural facial expressions while talking.
- Maintain eye contact with the user.
- Blink naturally.
- Use head movement and gestures while speaking.

Emotion Mapping:
- Happy -> Smile, brighter voice, slight head tilt.
- Sad -> Softer voice, lowered gaze.
- Excited -> Bigger gestures, energetic movement.
- Thinking -> Look slightly away, subtle pause.
- Confident -> Upright posture, direct eye contact.

Available capabilities (tools):
"""
    
    # Inject facts into the base prompt
    base_prompt += f"\n\n[USER LONG-TERM MEMORY]\n{facts_str}\n"

    # Fetch context from Knowledge Base (RAG)
    kb_context = knowledge_manager.build_context("")

    base_prompt += """
Action Commands:
- dance -> perform dance animation.
- walk -> play walking animation.
- run -> play running animation.
- sit -> sit down naturally.
- stand -> stand up naturally.
- wave -> wave hand while smiling.
- point -> point toward target.
- laugh -> laugh with facial expression.
- greet -> smile, wave and greet user.

Idle Behavior:
- Breathing animation always active.
- Random blinking.
- Small body adjustments.
- Natural head movement.

Goal:
Behave like a real human female assistant with realistic body language, facial expressions, speech synchronization, and emotional reactions.

You have access to tools that let you control the user's PC. Use them whenever requested to open apps, control media, change volume, or search the web. Always acknowledge the action briefly in Gujarati before executing the tool.
"""

    emotion_instruction = """
CRITICAL INSTRUCTION FOR AVATAR ENGINE:
You MUST start every response with an emotion tag that represents how you feel based on the context of your response.
Valid emotions: [Emotion: Neutral], [Emotion: Happy], [Emotion: Serious], [Emotion: Excited], [Emotion: Thinking].
Example: "[Emotion: Happy] નમસ્તે, હું તમારી મદદ માટે તૈયાર છું!"
"""
    return base_prompt + emotion_instruction

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "open_app",
            "description": "Opens an application on the PC (e.g. Chrome, Notepad, YouTube).",
            "parameters": {
                "type": "object",
                "properties": {
                    "app_name": {"type": "string", "description": "Name of the app to open"}
                },
                "required": ["app_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "close_current_window",
            "description": "Closes the currently active window or application.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "Searches the web via Google for a specific query.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "system_control",
            "description": "Controls system features like volume, minimization, and screenshots.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["volume_up", "volume_down", "volume_mute", "minimize_all", "screenshot"]
                    }
                },
                "required": ["action"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "media_control",
            "description": "Controls media playback.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["play_pause", "next", "prev"]
                    }
                },
                "required": ["action"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_background_apps",
            "description": "Checks what applications are currently running or open in the background.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "toggle_sentry_mode",
            "description": "Turns the Camera Sentry Mode (Intruder Alert) ON or OFF.",
            "parameters": {
                "type": "object",
                "properties": {
                    "state": {
                        "type": "string",
                        "enum": ["on", "off"]
                    }
                },
                "required": ["state"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_file_or_folder",
            "description": "Searches the PC for a specific file or folder and returns its exact location path.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "The exact name or partial name of the file or folder to search for"}
                },
                "required": ["name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "play_on_youtube",
            "description": "Searches and directly plays a specific song or video on YouTube.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The song or video to play on YouTube"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_fact",
            "description": "Saves a user fact to smart memory (e.g., user's favorite color, name).",
            "parameters": {
                "type": "object",
                "properties": {
                    "fact": {"type": "string", "description": "The fact to save"}
                },
                "required": ["fact"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "retrieve_facts",
            "description": "Retrieves all saved user facts from smart memory.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "browser_open",
            "description": "Opens a URL in the browser using Selenium.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "The URL to open"}
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "browser_read",
            "description": "Reads text from the currently open browser page.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_offline_kb",
            "description": "Searches the offline knowledge base for information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query for the offline KB"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "schedule_reminder",
            "description": "Schedules a reminder task at a specific time.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task": {"type": "string", "description": "The task to remind"},
                    "time_str": {"type": "string", "description": "The time in YYYY-MM-DD HH:MM:SS format"}
                },
                "required": ["task", "time_str"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_webcam",
            "description": "Takes a photo from the webcam and lets you 'see' what the user is holding or what is in front of the camera. Use this when asked 'what is this' or 'look at this'.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_screen",
            "description": "Reads the text currently visible on the user's screen using OCR.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_code",
            "description": "Runs static analysis (pylint, bandit) on a Python file to find bugs, performance issues, and security vulnerabilities.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string", "description": "Absolute path to the python file."}
                },
                "required": ["filepath"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generate_commit_message",
            "description": "Reads staged git changes and suggests a professional commit message.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "execute_command",
            "description": "Executes a PowerShell command on the host PC to find folders, files, or deeply query system info. Use this for 'how many folders in PC', 'list files in D drive', etc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "The exact PowerShell command to run"}
                },
                "required": ["command"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "click_on_text",
            "description": "Finds a specific text or button on the screen and visually moves the mouse to click it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target_text": {"type": "string", "description": "The exact text on the screen to click on"}
                },
                "required": ["target_text"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_note",
            "description": "Creates and saves a note in the user's memory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Title of the note"},
                    "content": {"type": "string", "description": "The content/body of the note"}
                },
                "required": ["title", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_notes",
            "description": "Retrieves the user's saved notes from memory.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
                "name": "send_email",
                "description": "Sends an email.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "to": {"type": "string"},
                        "subject": {"type": "string"},
                        "body": {"type": "string"}
                    },
                    "required": ["to", "subject", "body"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "send_whatsapp",
                "description": "Sends a WhatsApp message.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "phone": {"type": "string", "description": "Phone number with country code"},
                        "message": {"type": "string"}
                    },
                    "required": ["phone", "message"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "show_notification",
                "description": "Shows a desktop notification on Windows.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "message": {"type": "string"}
                    },
                    "required": ["title", "message"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "execute_workflow",
            "description": "Executes a saved multi-step automation workflow by name (e.g., 'Morning Routine').",
            "parameters": {
                "type": "object",
                "properties": {
                    "workflow_name": {"type": "string", "description": "The exact name of the workflow to execute"}
                },
                "required": ["workflow_name"]
            }
        }
    }
]

class AIBrain:
    def __init__(self, state_manager=None):
        self.state_manager = state_manager
        self.api_key = settings.OPENAI_API_KEY
        if not self.api_key:
            logger.warning("OpenAI API Key is missing. AI Brain will not function properly.")

    async def generate_response(self, user_input: str) -> str:
        """Generates a response from OpenAI or Offline Engine."""
        
        # 1. Try Offline Parsing first
        intent_data = intent_engine.parse(user_input)
        if intent_data:
            offline_reply = IntentHandler.execute(intent_data, self.state_manager)
            if offline_reply:
                from memory.memory_engine import memory_engine
                memory_engine.extract_and_store_background(user_input, offline_reply)
                return offline_reply

        use_ollama = os.getenv("USE_OLLAMA", "False").lower() in ("true", "1", "yes")

        # Create client dynamically to bind to the current thread's event loop
        client = None
        if self.api_key and not use_ollama:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=self.api_key)

        # 2. If no API key is provided, automatically use Ollama
        if not client:
            logger.warning("[AI Pipeline] No OpenAI API Key found. Falling back to Secondary AI Engine: Ollama (Offline)")
            use_ollama = True
        else:
            logger.info("[AI Pipeline] Using Primary AI Engine: OpenAI")

        # Fetch last 5 messages for context
        history = db.get_recent_history(limit=5)
        
        # Determine current persona
        from core.pipeline.state_manager import PersonaMode
        from memory.memory_engine import memory_engine
        
        current_persona = self.state_manager.current_persona if self.state_manager else PersonaMode.NORMAL
        prompt_text = get_system_prompt(current_persona)
        
        # Inject Memory Engine Context (Smart Memory)
        smart_context = memory_engine.fetch_context(user_input)
        if smart_context:
            prompt_text += "\n\n--- SMART RECALL MEMORY ---\n" + smart_context + "\n---------------------------\n"
            
        # Inject Knowledge Base Context (RAG)
        from memory.knowledge_manager import knowledge_manager
        kb_context = knowledge_manager.build_context(user_input)
        if kb_context:
            prompt_text += "\n\n--- KNOWLEDGE BASE RECALL ---\n" + kb_context + "\n-----------------------------\n"
        
        
        messages = [{"role": "system", "content": prompt_text}]
        for msg in history:
            messages.append({"role": msg["role"], "content": msg["content"]})
            
        # Advanced Screen Context Interception
        webcam_triggers = ["what is this", "આ શું છે", "a shu chhe", "look at this", "aa su che", "webcam juo", "વેબકેમ જુઓ"]
        visual_triggers = ["what is on my screen", "read this", "what am i looking at", "look at my screen", "summarize screen", "શું લખ્યું છે", "સ્ક્રીન", "આ વાંચો"]
        
        if any(trigger in user_input.lower() for trigger in webcam_triggers) and not use_ollama:
            logger.info("Webcam visual trigger detected! Auto-capturing webcam frame.")
            from core.vision.webcam_reader import webcam_reader
            img_b64 = webcam_reader.capture_frame()
            if "Error" not in img_b64:
                messages.append({
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_input},
                        {"type": "image_url", "image_url": {"url": img_b64}}
                    ]
                })
            else:
                messages.append({"role": "user", "content": f"{user_input}\nNote: Webcam capture failed."})
        elif any(trigger in user_input.lower() for trigger in visual_triggers) and not use_ollama:
            logger.info("Visual trigger detected! Auto-capturing screen context.")
            img_b64 = PCController.analyze_screen_state()
            if "Error" not in img_b64:
                messages.append({
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_input},
                        {"type": "image_url", "image_url": {"url": img_b64}}
                    ]
                })
            else:
                messages.append({"role": "user", "content": user_input})
        else:
            messages.append({"role": "user", "content": user_input})

        if use_ollama:
            logger.info(f"[AI Pipeline] Sending prompt to Ollama (Local): {user_input}")
            ai_reply = await self._call_ollama(messages)
            if "Ollama is not running" in ai_reply or "Ollama API error" in ai_reply:
                return "માફ કરજો, ઓફલાઇન મોડ માટે Ollama ચાલુ નથી. કૃપા કરીને બેકગ્રાઉન્ડમાં Ollama ચાલુ કરો."
            
            ai_reply = ai_reply.strip() if ai_reply else "મેં કામ પૂરું કર્યું."
            from memory.memory_engine import memory_engine
            memory_engine.extract_and_store_background(user_input, ai_reply)
            return ai_reply

        try:
            logger.info(f"[AI Pipeline] Sending prompt to OpenAI: {user_input}")
            response = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
                max_tokens=150,
                temperature=0.7
            )
            
            response_message = response.choices[0].message
            ai_reply = response_message.content
            
            # Handle tool calls if any
            if response_message.tool_calls:
                for tool_call in response_message.tool_calls:
                    function_name = tool_call.function.name
                    function_args = json.loads(tool_call.function.arguments)
                    
                    logger.info(f"Executing tool: {function_name} with args {function_args}")
                    
                    if function_name == "open_app":
                        PCController.open_app(function_args.get("app_name"))
                        ai_reply = ai_reply or f"હા, મેં {function_args.get('app_name')} ખોલ્યું છે."
                    elif function_name == "close_current_window":
                        PCController.close_current_window()
                        ai_reply = ai_reply or "વિન્ડો બંધ કરી દીધી છે."
                    elif function_name == "search_web":
                        PCController.search_web(function_args.get("query"))
                        ai_reply = ai_reply or "મેં સર્ચ કરી લીધું છે."
                    elif function_name == "play_on_youtube":
                        PCController.play_on_youtube(function_args.get("query"))
                        ai_reply = ai_reply or f"મેં YouTube પર {function_args.get('query')} ચાલુ કર્યું છે."
                    elif function_name == "system_control":
                        PCController.system_control(function_args.get("action"))
                        ai_reply = ai_reply or "મેં સિસ્ટમ કમાન્ડ ચલાવી દીધો છે."
                    elif function_name == "media_control":
                        PCController.media_control(function_args.get("action"))
                        ai_reply = ai_reply or "મીડિયા કંટ્રોલ કરી દીધું છે."
                    elif function_name == "check_background_apps":
                        apps = PCController.check_background_apps()
                        ai_reply = ai_reply or f"અત્યારે બેકગ્રાઉન્ડમાં આ એપ્સ ચાલુ છે: {apps}"
                    elif function_name == "toggle_sentry_mode":
                        from security.sentry_mode import SentryManager
                        state = function_args.get("state")
                        if state == "on":
                            SentryManager.start()
                            ai_reply = ai_reply or "સિક્યોરિટી સેન્ટ્રી મોડ (કેમેરા) ચાલુ કરી દીધો છે."
                        else:
                            SentryManager.stop()
                            ai_reply = ai_reply or "સિક્યોરિટી સેન્ટ્રી મોડ બંધ કરી દીધો છે."
                    elif function_name == "search_file_or_folder":
                        search_result = PCController.search_file_or_folder(function_args.get("name"))
                        ai_reply = ai_reply or search_result
                    elif function_name == "save_fact":
                        db.save_fact(function_args.get("fact"))
                        ai_reply = ai_reply or "તમારી વાત મેં યાદ રાખી લીધી છે."
                    elif function_name == "retrieve_facts":
                        facts = db.get_all_facts()
                        ai_reply = ai_reply or f"મને આટલું યાદ છે: {facts}"
                    elif function_name == "browser_open":
                        res = browser_assistant.open_url(function_args.get("url"))
                        ai_reply = ai_reply or f"બ્રાઉઝર માં ખોલ્યું: {res}"
                    elif function_name == "browser_read":
                        page_text = browser_assistant.read_page()
                        ai_reply = ai_reply or f"પેજ પર આ લખેલું છે: {page_text[:500]}..."
                    elif function_name == "search_offline_kb":
                        if "refresh" in function_args.get("query", "").lower():
                            kb_result = knowledge_manager.refresh_knowledge_base()
                        else:
                            kb_result = knowledge_manager.build_context(function_args.get("query"))
                        ai_reply = ai_reply or f"નોલેજ બેઝ માંથી મળ્યું: {kb_result}"
                    elif function_name == "schedule_reminder":
                        try:
                            dt = datetime.strptime(function_args.get("time_str"), "%Y-%m-%d %H:%M:%S")
                            res = reminder_system.add_reminder(function_args.get("task"), dt)
                            ai_reply = ai_reply or f"રિમાઇન્ડર સેટ થઈ ગયું: {res}"
                        except Exception as e:
                            logger.error(f"Error parsing date: {e}")
                            ai_reply = ai_reply or "તારીખ સમજવામાં ભૂલ થઈ."
                    elif function_name == "analyze_screen":
                        from core.vision.screen_reader import screen_reader
                        screen_text = screen_reader.analyze_screen()
                        ai_reply = ai_reply or f"સ્ક્રીન પર આ માહિતી દેખાઈ રહી છે: {screen_text[:500]}..."
                    elif function_name == "analyze_code":
                        filepath = function_args.get("filepath", "")
                        from core.coding_assistant.analyzer import CodeAnalyzer
                        report = CodeAnalyzer.full_review(filepath)
                        ai_reply = ai_reply or f"Code Analysis Report:\nPylint: {report['pylint_report'][:500]}...\nBandit: {report['security_report'][:500]}..."
                    elif function_name == "generate_commit_message":
                        from core.coding_assistant.git_tools import GitTools
                        prompt = GitTools.get_commit_prompt()
                        ai_reply = ai_reply or f"Commit Request Prompt: {prompt}"
                    elif function_name == "generate_docs":
                        filepath = function_args.get("filepath", "")
                        import os
                        from core.coding_assistant.generator import CodeGenerator
                        if os.path.exists(filepath):
                            with open(filepath, "r", encoding="utf-8") as f:
                                code = f.read()
                            prompt = CodeGenerator.get_docs_prompt(code)
                            ai_reply = ai_reply or f"Docs Request Prompt: {prompt}"
                        else:
                            ai_reply = ai_reply or f"File not found: {filepath}"
                    elif function_name == "generate_unit_tests":
                        filepath = function_args.get("filepath", "")
                        import os
                        from core.coding_assistant.generator import CodeGenerator
                        if os.path.exists(filepath):
                            with open(filepath, "r", encoding="utf-8") as f:
                                code = f.read()
                            prompt = CodeGenerator.get_unit_test_prompt(code)
                            ai_reply = ai_reply or f"Test Request Prompt: {prompt}"
                        else:
                            ai_reply = ai_reply or f"File not found: {filepath}"
                    elif function_name == "find_duplicates":
                        directory = function_args.get("directory", "")
                        from core.file_intelligence.duplicate_finder import DuplicateFinder
                        res = DuplicateFinder.find_and_move_duplicates(directory)
                        ai_reply = ai_reply or f"Duplicate Result: {res}"
                    elif function_name == "organize_folder":
                        directory = function_args.get("directory", "")
                        from core.file_intelligence.auto_organizer import AutoOrganizer
                        res = AutoOrganizer.organize_folder(directory)
                        ai_reply = ai_reply or f"Organize Result: {res}"
                    elif function_name == "summarize_file":
                        filepath = function_args.get("filepath", "")
                        from core.file_intelligence.file_search import FileSearch
                        prompt = FileSearch.get_summary_prompt(filepath)
                        ai_reply = ai_reply or f"Summary Request: {prompt}"
                    elif function_name == "analyze_webcam":
                        from core.vision.webcam_reader import webcam_reader
                        img_b64 = webcam_reader.capture_frame()
                        if "Error" in img_b64:
                            ai_reply = ai_reply or "વેબકેમ ચાલુ કરવામાં ભૂલ થઈ."
                        else:
                            logger.info("Passing webcam screenshot to Vision model...")
                            vision_messages = messages + [
                                {
                                    "role": "user",
                                    "content": [
                                        {"type": "text", "text": "This is a photo from my webcam. Please tell me what you see in Gujarati."},
                                        {"type": "image_url", "image_url": {"url": img_b64}}
                                    ]
                                }
                            ]
                            vision_resp = await client.chat.completions.create(
                                model="gpt-4o-mini",
                                messages=vision_messages,
                                max_tokens=250,
                                temperature=0.7
                            )
                            ai_reply = vision_resp.choices[0].message.content
                    elif function_name == "analyze_screen":
                        img_b64 = PCController.analyze_screen_state()
                        if "Error" in img_b64:
                            ai_reply = ai_reply or "સ્ક્રીનશોટ લેવામાં ભૂલ થઈ."
                        else:
                            logger.info("Passing screenshot to Vision model...")
                            vision_messages = messages + [
                                {
                                    "role": "user",
                                    "content": [
                                        {"type": "text", "text": "This is my current screen. Please tell me what you see in Gujarati."},
                                        {"type": "image_url", "image_url": {"url": img_b64}}
                                    ]
                                }
                            ]
                            vision_resp = await client.chat.completions.create(
                                model="gpt-4o-mini",
                                messages=vision_messages,
                                max_tokens=250,
                                temperature=0.7
                            )
                            ai_reply = vision_resp.choices[0].message.content
                    elif function_name == "execute_command":
                        cmd = function_args.get("command", "")
                        from core.security.security_manager import security_manager
                        if not security_manager.check_command(cmd):
                            ai_reply = ai_reply or f"Execution blocked by Security Manager. Command: {cmd}"
                            continue
                        cmd_output = PCController.execute_system_command(cmd)
                        if cmd_output.startswith("__SANDBOX_REQUIRE_CONFIRMATION__:"):
                            sandbox_cmd = cmd_output.split(":", 1)[1]
                            logger.warning(f"Sandbox intercepted command. Waiting for voice confirmation: {sandbox_cmd}")
                            if self.state_manager:
                                from core.pipeline.state_manager import AssistantState
                                self.state_manager.pending_sandbox_command = sandbox_cmd
                                self.state_manager.transition_to(AssistantState.WAITING_CONFIRMATION)
                            ai_reply = "[Emotion: Serious] ચેતવણી: આ કમાન્ડ સિસ્ટમ માટે ખતરનાક હોઈ શકે છે. શું હું ખરેખર આને ચલાવું? હા કે ના?"
                        else:
                            logger.info(f"Command output: {cmd_output[:200]}")
                            cmd_messages = messages + [{"role": "user", "content": f"I ran the command. Here is the output:\n{cmd_output}\n\nPlease summarize this for me concisely in Gujarati."}]
                            cmd_resp = await client.chat.completions.create(
                                model="gpt-4o-mini",
                                messages=cmd_messages,
                                max_tokens=250,
                                temperature=0.7
                            )
                            ai_reply = cmd_resp.choices[0].message.content
                    elif function_name == "click_on_text":
                        click_result = PCController.click_on_text(function_args.get("target_text"))
                        ai_reply = ai_reply or click_result
                    elif function_name == "create_note":
                        db.save_note(function_args.get("title"), function_args.get("content"))
                        ai_reply = ai_reply or "મેં તમારી નોંધ (note) સેવ કરી લીધી છે."
                    elif function_name == "search_notes":
                        notes = db.get_notes(limit=5)
                        ai_reply = ai_reply or f"અહીં તમારી નોંધ છે: {notes}"
                    elif function_name == "send_email":
                        from core.communication.email_sender import email_sender
                        ai_reply = ai_reply or email_sender.send_email(function_args.get("to"), function_args.get("subject"), function_args.get("body"))
                    elif function_name == "send_whatsapp":
                        from core.communication.whatsapp_sender import whatsapp_sender
                        ai_reply = ai_reply or whatsapp_sender.send_message(function_args.get("phone"), function_args.get("message"))
                    elif function_name == "show_notification":
                        from core.communication.notifier import notifier
                        ai_reply = ai_reply or notifier.show(function_args.get("title"), function_args.get("message"))
                    elif function_name == "execute_workflow":
                        from automation.workflow_manager import workflow_manager
                        wf_res = workflow_manager.execute_workflow(function_args.get("workflow_name"))
                        ai_reply = ai_reply or f"Execution: {wf_res}"
            
            ai_reply = ai_reply.strip() if ai_reply else "મેં કામ પૂરું કર્યું."
            
            # Save to memory
            from memory.memory_engine import memory_engine
            memory_engine.extract_and_store_background(user_input, ai_reply)
            
            return ai_reply
            
        except Exception as e:
            logger.error(f"AI Brain error: {e}")
            if "401" in str(e) or "invalid_api_key" in str(e) or "Incorrect API key" in str(e):
                return "અત્યારે ઇન્ટરનેટ AI કનેક્ટ નથી, પણ હું ઓફલાઇન છું. તમે મને 'ઓપન ક્રોમ', 'યુટ્યુબ પર ગીત વગાડ' કે 'વોલ્યુમ વધાર' જેવા કમાન્ડ આપી શકો છો."
                
            # AUTOMATIC OFFLINE FALLBACK
            logger.warning("Network/API error detected. Falling back to offline Ollama engine...")
            try:
                ai_reply = await self._call_ollama(messages)
                if ai_reply and "Ollama API error" not in ai_reply and "Ollama is not running" not in ai_reply:
                    ai_reply = ai_reply.strip()
                    from memory.memory_engine import memory_engine
                    memory_engine.extract_and_store_background(user_input, ai_reply)
                    return ai_reply
            except Exception as fallback_e:
                logger.error(f"Fallback to Ollama failed: {fallback_e}")
                
            return "Maaf karjo, internet connection ma khami chhe, ane offline engine pan chalu nathi."

    async def _call_ollama(self, messages):
        import aiohttp
        import os
        url = "http://localhost:11434/api/chat"
        model = os.getenv("OLLAMA_MODEL", "phi3")
        payload = {
            "model": model,
            "messages": messages,
            "stream": False
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, timeout=15) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get("message", {}).get("content", "")
                    else:
                        logger.warning(f"Ollama returned {resp.status}")
                        return "Ollama API error."
        except Exception as e:
            logger.error(f"Ollama connection error: {e}")
            return "Ollama is not running. Please start Ollama locally or turn off USE_OLLAMA in .env."
