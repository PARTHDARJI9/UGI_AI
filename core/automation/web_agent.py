"""
PENTHER / UGI — Agentic Web Reader & Automation Helper
Safely extracts readable text and links from web pages for AI summarization
without requiring paid APIs or heavy browser overhead.
"""

from __future__ import annotations

import re
import urllib.request


class WebAgent:
    """Fetches and cleans web page text for AI summarization and form/link inspection."""

    @staticmethod
    def extract_text_from_html(html: str, max_chars: int = 2500) -> str:
        clean = re.sub(r"(?is)<(script|style|noscript).*?>.*?</\1>", " ", html)
        clean = re.sub(r"<[^>]+>", " ", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        return clean[:max_chars]

    @classmethod
    def read_url(cls, url: str, max_chars: int = 2500) -> dict:
        target = url.strip()
        if not target.startswith(("http://", "https://")):
            target = "https://" + target
        try:
            req = urllib.request.Request(
                target,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw_html = resp.read().decode("utf-8", errors="ignore")
            title_m = re.search(r"(?is)<title[^>]*>(.*?)</title>", raw_html)
            title = re.sub(r"\s+", " ", title_m.group(1)).strip() if title_m else target
            text = cls.extract_text_from_html(raw_html, max_chars=max_chars)
            return {"ok": True, "url": target, "title": title, "text": text}
        except Exception as exc:
            return {"ok": False, "url": target, "title": "", "text": "", "error": str(exc)}
