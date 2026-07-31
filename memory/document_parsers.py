import os
from logs.logger import logger

class DocumentParser:
    """Handles parsing text from various file formats."""
    
    @staticmethod
    def parse_txt(filepath: str) -> str:
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            logger.error(f"Failed to parse TXT {filepath}: {e}")
            return ""

    @staticmethod
    def parse_pdf(filepath: str) -> str:
        try:
            import PyPDF2
            text = ""
            with open(filepath, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    extracted = page.extract_text()
                    if extracted:
                        text += extracted + "\n"
            return text
        except ImportError:
            logger.error("PyPDF2 is not installed. Cannot read PDF.")
            return ""
        except Exception as e:
            logger.error(f"Failed to parse PDF {filepath}: {e}")
            return ""

    @staticmethod
    def parse_docx(filepath: str) -> str:
        try:
            import docx
            doc = docx.Document(filepath)
            return "\n".join([para.text for para in doc.paragraphs])
        except ImportError:
            logger.error("python-docx is not installed. Cannot read DOCX.")
            return ""
        except Exception as e:
            logger.error(f"Failed to parse DOCX {filepath}: {e}")
            return ""

    @staticmethod
    def parse_file(filepath: str) -> str:
        """Determines file type and parses text appropriately."""
        ext = os.path.splitext(filepath)[1].lower()
        if ext in [".txt", ".md", ".json", ".csv"]:
            return DocumentParser.parse_txt(filepath)
        elif ext == ".pdf":
            return DocumentParser.parse_pdf(filepath)
        elif ext == ".docx":
            return DocumentParser.parse_docx(filepath)
        else:
            logger.warning(f"Unsupported file format for KB indexing: {ext}")
            return ""
