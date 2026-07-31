import sys

with open('core/ai_engine/ai_engine.py', 'r', encoding='utf-8') as f:
    content = f.read()

# ADD TOOLS
tools_str = """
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
"""

content = content.replace('"name": "execute_workflow",', tools_str + '            "name": "execute_workflow",', 1)

# ADD EXECUTION BRANCHES
branches_str = """
                    elif function_name == "send_email":
                        from core.communication.email_sender import email_sender
                        ai_reply = ai_reply or email_sender.send_email(function_args.get("to"), function_args.get("subject"), function_args.get("body"))
                    elif function_name == "send_whatsapp":
                        from core.communication.whatsapp_sender import whatsapp_sender
                        ai_reply = ai_reply or whatsapp_sender.send_message(function_args.get("phone"), function_args.get("message"))
                    elif function_name == "show_notification":
                        from core.communication.notifier import notifier
                        ai_reply = ai_reply or notifier.show(function_args.get("title"), function_args.get("message"))
"""

content = content.replace('elif function_name == "execute_workflow":', branches_str.strip() + '\n                    elif function_name == "execute_workflow":', 1)

with open('core/ai_engine/ai_engine.py', 'w', encoding='utf-8') as f:
    f.write(content)
print('Hooked tools successfully.')
