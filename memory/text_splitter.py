from logs.logger import logger

class TextSplitter:
    """Splits large texts into smaller chunks for Vector DB insertion."""
    
    @staticmethod
    def chunk_text(text: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> list[str]:
        """
        Chunks text using langchain's RecursiveCharacterTextSplitter if available,
        otherwise falls back to a simple chunking method.
        """
        if not text or not text.strip():
            return []
            
        try:
            from langchain_text_splitters import RecursiveCharacterTextSplitter
            splitter = RecursiveCharacterTextSplitter(
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                separators=["\n\n", "\n", ".", " ", ""]
            )
            return splitter.split_text(text)
        except ImportError:
            logger.warning("langchain-text-splitters not found. Falling back to naive chunking.")
            return TextSplitter._naive_chunk(text, chunk_size, chunk_overlap)

    @staticmethod
    def _naive_chunk(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
        """A very basic sliding window character chunker."""
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            end = start + chunk_size
            chunks.append(text[start:end])
            if end >= text_length:
                break
            start += (chunk_size - chunk_overlap)
            
        return chunks
