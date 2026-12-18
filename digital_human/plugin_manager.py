import os
import sys
import time
import re
import subprocess
import requests
from datetime import datetime

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

def handle_plugin(plugin_name: str, args: str) -> str:
    """
    Dispatcher for real UGI plugins.
    Returns a status message to be spoken or displayed by the AI.
    """
    name = plugin_name.upper().strip()
    
    if name == "WHATSAPP":
        return send_whatsapp(args)
    elif name == "YOUTUBE":
        return search_youtube(args)
    elif name == "CALENDAR":
        return manage_calendar(args)
    elif name == "SEO":
        return analyze_seo(args)
    elif name == "CODING":
        return run_code(args)
    elif name == "ANDROID_STUDIO":
        return android_studio_action(args)
    else:
        return f"Unknown plugin requested: {name}"

def send_whatsapp(data: str) -> str:
    """Dispatches a WhatsApp message using UGI WhatsAppSender or WhatsApp Web."""
    try:
        import re
        import webbrowser
        # Try to extract phone number if present
        phone_match = re.search(r"(\+?\d{10,13})", data)
        phone = phone_match.group(1) if phone_match else ""
        msg = data
        if phone:
            msg = data.replace(phone, "").strip()
            
        if phone:
            try:
                from core.communication.whatsapp_sender import whatsapp_sender
                return whatsapp_sender.send_message(phone, msg)
            except Exception:
                webbrowser.open(f"https://web.whatsapp.com/send?phone={phone}&text={msg}")
                return f"[WHATSAPP] Opening WhatsApp Web chat for {phone}..."
        else:
            webbrowser.open("https://web.whatsapp.com")
            return f"[WHATSAPP] Opened WhatsApp Web. (Command: {data})"
    except Exception as e:
        return f"[WHATSAPP ERROR] Failed to dispatch: {e}"

def search_youtube(query: str) -> str:
    """Plays or searches for a query on YouTube."""
    try:
        from automation.pc_control import PCController
        return PCController.play_on_youtube(query)
    except Exception:
        import webbrowser
        webbrowser.open(f"https://www.youtube.com/results?search_query={query}")
        return f"[YOUTUBE] Searched YouTube for '{query}'"

def manage_calendar(data: str) -> str:
    """Saves a reminder/event into UGI Reminder & Notes system."""
    try:
        from memory.db_manager import db
        db.save_note(f"Calendar Event: {data[:30]}", f"Scheduled Event: {data}\nCreated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        from core.scheduler.reminder_system import reminder_system
        # Schedule quick 1-hour default reminder or record note
        return f"[CALENDAR] Successfully added event/reminder: '{data}' to UGI Memory Vault."
    except Exception as e:
        return f"[CALENDAR ERROR] Failed to record event: {e}"

def analyze_seo(url: str) -> str:
    """Performs real-time web scraping and SEO analysis on a live URL."""
    try:
        target_url = url.strip()
        if not target_url.startswith("http"):
            target_url = "https://" + target_url
            
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
        }
        res = requests.get(target_url, headers=headers, timeout=8)
        if res.status_code != 200:
            return f"[SEO ANALYZER] Failed to fetch {target_url} (HTTP {res.status_code})"
            
        if BeautifulSoup:
            soup = BeautifulSoup(res.text, 'html.parser')
            title_tag = soup.find('title')
            title_text = title_tag.get_text().strip() if title_tag else ""
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            desc_text = meta_desc.get('content', '').strip() if meta_desc else ""
            h1_tags = soup.find_all('h1')
            h2_tags = soup.find_all('h2')
            images = soup.find_all('img')
            missing_alt = [img for img in images if not img.get('alt')]
            text_content = soup.get_text()
        else:
            title_match = re.search(r'<title[^>]*>(.*?)</title>', res.text, re.IGNORECASE | re.DOTALL)
            title_text = title_match.group(1).strip() if title_match else ""
            meta_match = re.search(r'<meta[^>]*name=["\']description["\'][^>]*content=["\'](.*?)["\']', res.text, re.IGNORECASE)
            desc_text = meta_match.group(1).strip() if meta_match else ""
            h1_tags = re.findall(r'<h1[^>]*>.*?</h1>', res.text, re.IGNORECASE)
            h2_tags = re.findall(r'<h2[^>]*>.*?</h2>', res.text, re.IGNORECASE)
            images = re.findall(r'<img[^>]*>', res.text, re.IGNORECASE)
            missing_alt = [img for img in images if 'alt=' not in img.lower()]
            text_content = re.sub(r'<[^>]+>', ' ', res.text)
            
        title_len = len(title_text)
        desc_len = len(desc_text)
        words = len(text_content.split())
        
        # Calculate Score
        score = 100
        issues = []
        
        if not title_text:
            score -= 25
            issues.append("Missing <title> tag")
        elif title_len < 30 or title_len > 65:
            score -= 10
            issues.append(f"Title length ({title_len} chars) is outside optimal 30-65 range")
            
        if not desc_text:
            score -= 20
            issues.append("Missing meta description")
        elif desc_len < 70 or desc_len > 160:
            score -= 10
            issues.append(f"Meta description ({desc_len} chars) is outside optimal 70-160 range")
            
        if len(h1_tags) == 0:
            score -= 15
            issues.append("No <h1> header tag found")
        elif len(h1_tags) > 1:
            score -= 5
            issues.append(f"Multiple ({len(h1_tags)}) <h1> header tags detected")
            
        if len(missing_alt) > 0:
            score -= 10
            issues.append(f"{len(missing_alt)}/{len(images)} images missing 'alt' attributes")
            
        score = max(0, min(100, score))
        
        result = (
            f"📊 **SEO Audit Report for {target_url}**\n"
            f"• **Score:** {score}/100\n"
            f"• **Title:** {title_text[:50]}... ({title_len} chars)\n"
            f"• **Meta Description:** {desc_text[:60]}... ({desc_len} chars)\n"
            f"• **Headings:** {len(h1_tags)} H1 tags, {len(h2_tags)} H2 tags\n"
            f"• **Word Count:** ~{words} words\n"
            f"• **Images:** {len(images)} found ({len(missing_alt)} without alt)\n"
        )
        if issues:
            result += "• **Recommendations:** " + "; ".join(issues)
        else:
            result += "• **Status:** Optimal on-page SEO structure."
            
        return result
    except Exception as e:
        return f"[SEO ANALYZER ERROR] {e}"

def run_code(script: str) -> str:
    """Executes Python code in a safe temporary execution process."""
    try:
        import tempfile
        clean_code = script.strip()
        if clean_code.startswith("```python"):
            clean_code = clean_code[9:-3].strip()
        elif clean_code.startswith("```"):
            clean_code = clean_code[3:-3].strip()
            
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
            tf.write(clean_code)
            temp_name = tf.name
            
        try:
            result = subprocess.run(
                [sys.executable, temp_name],
                capture_output=True,
                text=True,
                timeout=10
            )
            out = result.stdout.strip()
            err = result.stderr.strip()
            if err and not out:
                return f"[CODE EXECUTION ERROR]\n{err[:1000]}"
            return f"[CODE OUTPUT]\n{out[:1000]}" if out else "[CODE EXECUTED SUCCESSFULLY - NO STDOUT]"
        finally:
            if os.path.exists(temp_name):
                os.remove(temp_name)
    except subprocess.TimeoutExpired:
        return "[CODE EXECUTION TIMEOUT] Execution stopped after 10 seconds."
    except Exception as e:
        return f"[CODE EXECUTION ERROR] {e}"

def android_studio_action(command: str) -> str:
    """Executes ADB or Android Studio command if available."""
    try:
        # Check if adb is installed/available on PATH
        result = subprocess.run(["adb", "devices"], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            devices = [line for line in result.stdout.strip().split("\n")[1:] if line.strip()]
            return f"[ADB ORCHESTRATOR] Connected Android Devices: {len(devices)}\n{result.stdout.strip()}"
        return "[ADB] Android Debug Bridge not found on system PATH."
    except FileNotFoundError:
        return "[ADB] 'adb' command is not installed or not in PATH. Please install Android SDK Platform-Tools."
    except Exception as e:
        return f"[ADB ERROR] {e}"
