"""
PENTHER PC — File Intelligence Service (Phase 8)
Natural-language filename & content search, PDF / DOCX / Excel / Text reading,
summarization, and SHA-256 duplicate file detection (read-only, never auto-deletes).
"""

import hashlib
import os
from collections import defaultdict


class FileIntelligenceService:
    SUPPORTED_EXTS = {".txt", ".md", ".py", ".json", ".csv", ".log", ".pdf", ".docx", ".xlsx"}

    @staticmethod
    def extract_text(path: str, max_chars: int = 12000) -> str:
        ext = os.path.splitext(path)[1].lower()
        try:
            if ext == ".pdf":
                from pypdf import PdfReader
                reader = PdfReader(path)
                chunks = [(page.extract_text() or "") for page in reader.pages[:12]]
                return "\n".join(chunks)[:max_chars]
            if ext == ".docx":
                import docx
                doc = docx.Document(path)
                return "\n".join(p.text for p in doc.paragraphs)[:max_chars]
            if ext == ".xlsx":
                import openpyxl
                wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
                lines = []
                for sheet in wb.sheetnames[:3]:
                    ws = wb[sheet]
                    lines.append(f"[Sheet: {sheet}]")
                    for i, row in enumerate(ws.iter_rows(values_only=True)):
                        if i >= 40:
                            break
                        vals = [str(v) for v in row if v is not None]
                        if vals:
                            lines.append(" | ".join(vals))
                wb.close()
                return "\n".join(lines)[:max_chars]
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read(max_chars)
        except Exception as e:
            return f"Could not extract text: {e}"

    @classmethod
    def summarize_file(cls, path: str) -> str:
        text = cls.extract_text(path, max_chars=8000).strip()
        if not text:
            return "(No readable text found)"
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        preview = "\n".join(lines[:6])
        return f"File: {os.path.basename(path)} ({os.path.getsize(path)/1024:.1f} KB)\n\nKey Highlights:\n{preview}"

    @classmethod
    def search_files(cls, folder: str, query: str, search_content: bool = True, limit: int = 40) -> list[dict]:
        q = query.strip().lower()
        results = []
        if not os.path.isdir(folder):
            return results
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if d not in {"venv", ".git", "__pycache__", "node_modules", "build", "dist"}]
            for fn in files:
                full = os.path.join(root, fn)
                ext = os.path.splitext(fn)[1].lower()
                matched_by = None
                if q in fn.lower():
                    matched_by = "Filename"
                elif search_content and ext in cls.SUPPORTED_EXTS and os.path.getsize(full) < 3_000_000:
                    txt = cls.extract_text(full, max_chars=6000).lower()
                    if q in txt:
                        matched_by = "Content"
                if matched_by:
                    results.append({"name": fn, "path": full, "match": matched_by})
                    if len(results) >= limit:
                        return results
        return results

    @staticmethod
    def find_duplicates(folder: str, max_files: int = 600) -> list[list[str]]:
        by_size: dict[int, list[str]] = defaultdict(list)
        count = 0
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if d not in {"venv", ".git", "__pycache__", "node_modules", "build", "dist"}]
            for fn in files:
                full = os.path.join(root, fn)
                try:
                    sz = os.path.getsize(full)
                    if sz > 0:
                        by_size[sz].append(full)
                        count += 1
                        if count >= max_files:
                            break
                except Exception:
                    pass
            if count >= max_files:
                break

        by_hash: dict[str, list[str]] = defaultdict(list)
        for sz, paths in by_size.items():
            if len(paths) < 2:
                continue
            for p in paths:
                try:
                    h = hashlib.sha256()
                    with open(p, "rb") as f:
                        while chunk := f.read(65536):
                            h.update(chunk)
                    by_hash[h.hexdigest()].append(p)
                except Exception:
                    pass
        return [grp for grp in by_hash.values() if len(grp) > 1]
