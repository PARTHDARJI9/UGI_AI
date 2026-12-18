import os
import uuid
import threading
from logs.logger import logger
from memory.document_parsers import DocumentParser
from memory.text_splitter import TextSplitter
from memory.db_manager import db

class KnowledgeManager:
    """RAG-enabled Knowledge Base for UGI."""
    
    def __init__(self):
        self.kb_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "knowledge_base")
        os.makedirs(self.kb_dir, exist_ok=True)
        
        self.chroma_db_dir = os.path.join(self.kb_dir, "chroma_db")
        os.makedirs(self.chroma_db_dir, exist_ok=True)
        
        self.collection = None
        self.memory_collection = None
        self.client = None
        self._init_lock = threading.Lock()
        self._is_initialized = False

    def _ensure_initialized(self):
        if self._is_initialized:
            return
        
        with self._init_lock:
            if self._is_initialized:
                return
            
            try:
                import chromadb
                from chromadb.utils import embedding_functions
                
                logger.info("[KnowledgeBase] Initializing ChromaDB for RAG...")
                self.client = chromadb.PersistentClient(path=self.chroma_db_dir)
                self.sentence_transformer_ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
                self.collection = self.client.get_or_create_collection(
                    name="offline_kb",
                    embedding_function=self.sentence_transformer_ef
                )
                self.memory_collection = self.client.get_or_create_collection(
                    name="conversational_memory",
                    embedding_function=self.sentence_transformer_ef
                )
                logger.info("[KnowledgeBase] ChromaDB initialized successfully.")
                self._is_initialized = True
            except Exception as e:
                logger.error(f"[KnowledgeBase] Failed to initialize ChromaDB: {e}")
                self.collection = None
                self.memory_collection = None

    def refresh_knowledge_base(self):
        """Wipes the existing vector DB and re-indexes everything from scratch."""
        self._ensure_initialized()
        if not self.collection:
            return "Knowledge base not initialized."
            
        try:
            logger.info("[KnowledgeBase] Clearing existing vectors...")
            # We recreate the collection by deleting it and recreating
            self.client.delete_collection("offline_kb")
            self.collection = self.client.create_collection(
                name="offline_kb",
                embedding_function=self.sentence_transformer_ef
            )
            
            total_chunks = 0
            
            # 1. Index local files
            docs = []
            ids = []
            metadatas = []
            
            for filename in os.listdir(self.kb_dir):
                filepath = os.path.join(self.kb_dir, filename)
                if os.path.isfile(filepath):
                    text = DocumentParser.parse_file(filepath)
                    if text:
                        chunks = TextSplitter.chunk_text(text)
                        for i, chunk in enumerate(chunks):
                            docs.append(chunk)
                            ids.append(f"{filename}_chunk_{i}")
                            metadatas.append({"source": f"File: {filename}"})
                            
            # 2. Index Notes from SQLite
            notes = db.get_notes(limit=100) # Get all recent notes
            for note in notes:
                # Assuming note is a tuple (id, title, content, timestamp) or dict
                title = note.get("title", "Note") if isinstance(note, dict) else (note[1] if len(note) > 1 else "Note")
                content = note.get("content", "") if isinstance(note, dict) else (note[2] if len(note) > 2 else str(note))
                
                chunks = TextSplitter.chunk_text(content)
                for i, chunk in enumerate(chunks):
                    docs.append(chunk)
                    ids.append(f"note_{uuid.uuid4().hex[:8]}_chunk_{i}")
                    metadatas.append({"source": f"Note: {title}"})

            # Add to Chroma
            if docs:
                # Add in batches to avoid size limits
                batch_size = 100
                for i in range(0, len(docs), batch_size):
                    self.collection.add(
                        documents=docs[i:i+batch_size],
                        ids=ids[i:i+batch_size],
                        metadatas=metadatas[i:i+batch_size]
                    )
                total_chunks = len(docs)
                logger.info(f"[KnowledgeBase] Successfully indexed {total_chunks} chunks.")
                return f"Knowledge Base Refreshed. Indexed {total_chunks} blocks of information."
            
            return "No documents or notes found to index."
        except Exception as e:
            logger.error(f"[KnowledgeBase] Error refreshing KB: {e}")
            return f"Error refreshing knowledge: {e}"

    def add_memory(self, fact: str):
        """Upserts a new long-term conversational memory fact into ChromaDB."""
        self._ensure_initialized()
        if not self.memory_collection:
            return
        
        try:
            memory_id = f"mem_{uuid.uuid4().hex[:12]}"
            self.memory_collection.add(
                documents=[fact],
                ids=[memory_id],
                metadatas=[{"source": "Conversational Memory", "type": "fact"}]
            )
            logger.info(f"[KnowledgeBase] Added long-term memory: {fact}")
        except Exception as e:
            logger.error(f"[KnowledgeBase] Error adding memory to ChromaDB: {e}")

    def build_context(self, query: str, n_results: int = 3) -> str:
        """Performs semantic search across both Offline KB and Conversational Memory."""
        self._ensure_initialized()
        
        context_blocks = []
        
        # 1. Query Conversational Memory
        if self.memory_collection:
            try:
                mem_results = self.memory_collection.query(
                    query_texts=[query],
                    n_results=n_results
                )
                if mem_results and mem_results['documents'] and mem_results['documents'][0]:
                    docs = mem_results['documents'][0]
                    metas = mem_results['metadatas'][0] if mem_results.get('metadatas') and mem_results['metadatas'][0] else [{}] * len(docs)
                    for doc, meta in zip(docs, metas):
                        source = meta.get('source', 'Memory')
                        context_blocks.append(f"[{source}]: {doc}")
            except Exception as e:
                logger.error(f"[KnowledgeBase] Error querying conversational memory: {e}")

        # 2. Query Offline KB
        if self.collection:
            try:
                kb_results = self.collection.query(
                    query_texts=[query],
                    n_results=n_results
                )
                if kb_results and kb_results['documents'] and kb_results['documents'][0]:
                    docs = kb_results['documents'][0]
                    metas = kb_results['metadatas'][0] if kb_results.get('metadatas') and kb_results['metadatas'][0] else [{}] * len(docs)
                    for doc, meta in zip(docs, metas):
                        source = meta.get('source', 'Offline KB')
                        context_blocks.append(f"[{source}]: {doc}")
            except Exception as e:
                logger.error(f"[KnowledgeBase] Error querying offline KB: {e}")
                
        return "\n\n".join(context_blocks)

knowledge_manager = KnowledgeManager()
