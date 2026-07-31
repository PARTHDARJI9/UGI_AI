import os
import json
import logging
from duckduckgo_search import DDGS
import requests
from bs4 import BeautifulSoup
from config.settings import settings

logger = logging.getLogger("ugi_core.agent.tools")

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

AVAILABLE_TOOLS = {
    "search_web": search_web,
    "read_website": read_website,
    "save_report": save_report
}
