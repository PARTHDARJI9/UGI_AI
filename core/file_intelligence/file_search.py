import os
from memory.document_parsers import DocumentParser

class FileSearch:
    @staticmethod
    def get_summary_prompt(filepath: str) -> str:
        if not os.path.exists(filepath):
            return "File not found."
            
        ext = os.path.splitext(filepath)[1].lower()
        content = ""
        
        if ext == ".txt" or ext == ".md" or ext == ".csv":
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    content = f.read(5000)
            except: pass
        elif ext == ".pdf":
            content = DocumentParser.parse_pdf(filepath)[:5000]
        elif ext == ".docx":
            content = DocumentParser.parse_docx(filepath)[:5000]
        else:
            return f"Cannot summarize binary or unsupported file format: {ext}"
            
        return (
            "You are an AI File Assistant. Read the following document snippet and provide a clear, "
            "concise 3-sentence summary of what this file is about.\n\n"
            f"Content:\n{content}"
        )
