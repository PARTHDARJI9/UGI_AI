import os
from datetime import datetime
import uuid
import threading

# Define path for ChromaDB storage
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ugi_vectordb")

# Global variables for lazy loading
_client = None
_collection = None
_init_lock = threading.Lock()

def _get_collection():
    global _client, _collection
    if _collection is not None:
        return _collection
    
    with _init_lock:
        if _collection is not None:
            return _collection
        import chromadb
        _client = chromadb.PersistentClient(path=DB_PATH)
        _collection = _client.get_or_create_collection(
            name="ugi_long_term_memory",
            metadata={"hnsw:space": "cosine"}
        )
        return _collection

def store_memory(text: str, metadata: dict = None):
    """
    Stores a text snippet into the vector database.
    """
    if not text.strip():
        return
        
    doc_id = str(uuid.uuid4())
    
    if metadata is None:
        metadata = {}
        
    # Always include a timestamp in metadata
    metadata["timestamp"] = datetime.now().isoformat()
    
    try:
        collection = _get_collection()
        collection.add(
            documents=[text],
            metadatas=[metadata],
            ids=[doc_id]
        )
        # print(f"[Semantic Memory] Stored: {text[:50]}...")
    except Exception as e:
        print(f"[Semantic Memory] Failed to store memory: {e}")

def retrieve_context(query: str, n_results: int = 3) -> str:
    """
    Searches the vector database for memories relevant to the query.
    Returns a concatenated string of the most relevant memories.
    """
    if not query.strip():
        return ""
        
    try:
        collection = _get_collection()
        results = collection.query(
            query_texts=[query],
            n_results=n_results
        )
        
        if not results or not results['documents'] or not results['documents'][0]:
            return ""
            
        # Extract the documents and optionally distances
        documents = results['documents'][0]
        distances = results['distances'][0] if 'distances' in results and results['distances'] else []
        
        # Filter out results that are too far (distance > 1.5 roughly means low relevance in cosine)
        # We can just return the raw documents for simplicity, as Chroma sorts by relevance.
        
        context_lines = []
        for i, doc in enumerate(documents):
            # Optional threshold filtering can be added here
            context_lines.append(f"- {doc}")
            
        if context_lines:
            return "Relevant Past Context:\n" + "\n".join(context_lines) + "\n"
        return ""
        
    except Exception as e:
        print(f"[Semantic Memory] Failed to retrieve context: {e}")
        return ""

def get_memory_stats():
    """
    Returns statistics about the vector database.
    """
    try:
        collection = _get_collection()
        count = collection.count()
        return {"total_memories": count}
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    # Test script
    print("Initializing Semantic Memory...")
    print(get_memory_stats())
    store_memory("I am working on Project Nexus using Next.js", {"source": "test"})
    print("Querying 'What project am I working on?'")
    print(retrieve_context("What project am I working on?"))
