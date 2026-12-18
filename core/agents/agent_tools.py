import os
import json
import logging
from duckduckgo_search import DDGS
import requests
from bs4 import BeautifulSoup
from config.settings import settings
from core.tool_manager.permission_system import RiskLevel
from logs.logger import logger
from core.tool_manager.manager import tool_manager
from automation.pc_control import PCController

def save_memory(fact: str) -> dict:
    """Saves a fact about the user into long-term memory."""
    try:
        from memory.db_manager import db
        db.save_fact(fact)
        return {"success": True, "tool": "save_memory", "action": "save", "target": fact, "verified": True, "message": f"Saved to memory: {fact}"}
    except Exception as e:
        logger.error(f"Memory save error: {e}")
        return {"success": False, "tool": "save_memory", "action": "save", "target": fact, "verified": False, "message": str(e), "error_code": "MEMORY_ERROR"}

def search_memory(query: str) -> dict:
    """Searches long-term memory for facts matching the query."""
    try:
        from memory.memory_engine import memory_engine
        from memory.db_manager import db
        
        all_facts = db.get_all_facts()
        if not all_facts:
            return {"success": True, "tool": "search_memory", "action": "search", "target": query, "verified": True, "message": "Memory is empty."}
            
        relevant = []
        for fact in all_facts:
            score = memory_engine._calculate_relevance(query, fact)
            if score > 0:
                relevant.append((score, fact))
                
        relevant.sort(key=lambda x: x[0], reverse=True)
        if not relevant:
            return {"success": True, "tool": "search_memory", "action": "search", "target": query, "verified": True, "message": "No relevant memories found."}
            
        res_str = "\n".join([f"- {r[1]}" for r in relevant[:5]])
        return {"success": True, "tool": "search_memory", "action": "search", "target": query, "verified": True, "message": f"Relevant memories:\n{res_str}"}
    except Exception as e:
        logger.error(f"Memory search error: {e}")
        return {"success": False, "tool": "search_memory", "action": "search", "target": query, "verified": False, "message": str(e), "error_code": "MEMORY_ERROR"}

def clear_memory() -> dict:
    """Clears short-term conversation history memory."""
    try:
        from memory.db_manager import db
        db.clear_history()
        return {"success": True, "tool": "clear_memory", "action": "clear", "target": "history", "verified": True, "message": "Short-term conversation history cleared."}
    except Exception as e:
        logger.error(f"Memory clear error: {e}")
        return {"success": False, "tool": "clear_memory", "action": "clear", "target": "history", "verified": False, "message": str(e), "error_code": "MEMORY_ERROR"}

def search_web(query: str, max_results: int = 5) -> str:
    """Performs a web search using DuckDuckGo."""
    try:
        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append(f"Title: {r['title']}\nURL: {r['href']}\nSnippet: {r['body']}\n---")
        return "\n".join(results) if results else "No results found."
    except Exception as e:
        logger.error(f"Search error: {e}")
        return f"Error performing search: {e}"

def read_website(url: str) -> str:
    """Reads and extracts text content from a webpage."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "header", "aside"]):
            script.extract()
            
        text = soup.get_text(separator='\n')
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = '\n'.join(chunk for chunk in chunks if chunk)
        
        max_chars = 10000
        if len(text) > max_chars:
            text = text[:max_chars] + "\n...[Content Truncated]"
            
        return text
    except Exception as e:
        logger.error(f"Website read error: {e}")
        return f"Error reading website: {e}"

def save_report(title: str, content: str) -> str:
    """Saves a generated report to the workspace/reports directory."""
    try:
        safe_title = "".join([c if c.isalnum() or c == " " else "_" for c in title]).replace(" ", "_")
        filename = f"{safe_title}.md"
        filepath = os.path.join(settings.BASE_DIR, "workspace", "reports", filename)
        
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
            
        return f"Report successfully saved to {filepath}"
    except Exception as e:
        logger.error(f"Report save error: {e}")
        return f"Error saving report: {e}"

def tool_open_app(app_name: str) -> dict:
    ok, msg = PCController.open_app(app_name)
    return {"success": ok, "message": msg}

def tool_take_screenshot() -> dict:
    ok, msg = PCController.take_screenshot()
    return {"success": ok, "message": msg}

def tool_play_on_youtube(query: str) -> dict:
    msg = PCController.play_on_youtube(query)
    return {"success": True, "message": msg}

def tool_search_web(query: str) -> dict:
    msg = PCController.search_web(query)
    return {"success": True, "message": msg}

# Register tools
tool_manager.register_tool(name="save_memory", func=save_memory, description="Saves a fact about the user into long-term memory.", category="SYSTEM", risk_level=RiskLevel.LOW)
tool_manager.register_tool(name="search_memory", func=search_memory, description="Searches long-term memory for facts matching the query.", category="SYSTEM", risk_level=RiskLevel.LOW)
tool_manager.register_tool(name="clear_memory", func=clear_memory, description="Clears short-term conversation history memory.", category="SYSTEM", risk_level=RiskLevel.LOW)
tool_manager.register_tool(name="open_app", func=tool_open_app, description="Opens an application or folder.", category="SYSTEM", risk_level=RiskLevel.LOW)
tool_manager.register_tool(name="take_screenshot", func=tool_take_screenshot, description="Takes a screenshot.", category="SYSTEM", risk_level=RiskLevel.LOW)
tool_manager.register_tool(name="play_on_youtube", func=tool_play_on_youtube, description="Plays a query on YouTube.", category="SYSTEM", risk_level=RiskLevel.LOW)
tool_manager.register_tool(name="search_web", func=tool_search_web, description="Searches the web.", category="SYSTEM", risk_level=RiskLevel.LOW)

# Keep AVAILABLE_TOOLS for backward compatibility until completely refactored in Phase 6
AVAILABLE_TOOLS = {
    "agent_search_web": search_web,
    "read_website": read_website,
    "save_report": save_report,
    "save_memory": save_memory,
    "search_memory": search_memory,
    "clear_memory": clear_memory
}
