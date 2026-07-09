import numpy as np
import hashlib
from typing import Dict, List, Optional
import chromadb
from app.services.embeddings import EmbeddingService
from app.utils.logging import get_logger

logger = get_logger("services.website_rag")


class WebsiteRAGService:
    def __init__(
        self,
        embedding_service: EmbeddingService,
        chroma_path: str = "./chroma_db",
    ):
        self.embedding_service = embedding_service
        self._client = chromadb.PersistentClient(path=chroma_path)
        self._collection_name = "website_docs"
        self._collection = self._get_or_create_collection()
        
        # In-memory cache for session website tracking
        self._session_websites: Dict[str, str] = {}  # session_id -> url_hash

    def _get_or_create_collection(self):
        """Get or create the ChromaDB collection for website content."""
        try:
            return self._client.get_or_create_collection(self._collection_name)
        except Exception as e:
            logger.error(f"Failed to access collection '{self._collection_name}': {e}")
            raise

    def chunk_text(
        self,
        text: str,
        size: int = 800,
        overlap: int = 100,
    ) -> list[str]:
        """Split text into overlapping chunks to preserve context."""
        if not text:
            return []
        
        # Simple paragraph-based chunking with overlap
        paragraphs = text.split("\n")
        chunks = []
        current_chunk = ""
        
        for para in paragraphs:
            if len(current_chunk) + len(para) < size:
                current_chunk += " " + para if current_chunk else para
            else:
                if current_chunk.strip():
                    chunks.append(current_chunk.strip())
                # Start new chunk with overlap from previous
                if overlap > 0 and len(current_chunk) > overlap:
                    overlap_text = current_chunk[-overlap:]
                    current_chunk = overlap_text + " " + para
                else:
                    current_chunk = para
        
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
        
        return chunks

    async def index_website(
        self, 
        session_id: str, 
        url: str, 
        text: str
    ) -> int:
        """Index a website's content for a specific session."""
        url_hash = hashlib.md5(url.encode("utf-8")).hexdigest()[:12]
        session_url_key = f"{session_id}_{url_hash}"
        
        # Check if already indexed for this session
        existing = self._collection.get(ids=[session_url_key])
        if existing and existing['ids']:
            logger.info(f"Website {url} already indexed for session {session_id}")
            return len(existing['ids'])
        
        # Chunk the text
        chunks = self.chunk_text(text)
        
        if not chunks:
            logger.warning(f"No chunks generated for {url}")
            return 0
        
        # Generate embeddings
        embeddings = self.embedding_service.encode_batch(chunks)
        
        # Create IDs and metadata
        ids = [f"{session_url_key}_{i}" for i in range(len(chunks))]
        metadatas = [{"url": url, "session_id": session_id, "chunk_index": i} for i in range(len(chunks))]
        
        # Store in ChromaDB
        self._collection.add(
            documents=chunks,
            embeddings=embeddings,
            ids=ids,
            metadatas=metadatas
        )
        
        # Track that this website is indexed for this session
        self._session_websites[session_url_key] = url
        
        logger.info(f"Indexed {len(chunks)} chunks for {url} (session: {session_id})")
        return len(chunks)

    def retrieve_for_session(
        self,
        session_id: str,
        question: str,
        url: Optional[str] = None,
        top_k: int = 5,
    ) -> str:
        """Retrieve relevant chunks for a session, optionally filtered by URL."""
        if url:
            url_hash = hashlib.md5(url.encode("utf-8")).hexdigest()[:12]
            session_url_key = f"{session_id}_{url_hash}"
            
            # Check if this website is indexed for this session
            if session_url_key not in self._session_websites:
                logger.info(f"No indexed content found for {url} in session {session_id}")
                return ""
        
        # Build filter for ChromaDB - ChromaDB requires special syntax for multiple conditions
        where_filter = None
        if url:
            # Use $and operator for multiple conditions
            where_filter = {
                "$and": [
                    {"session_id": session_id},
                    {"url": url}
                ]
            }
        else:
            where_filter = {"session_id": session_id}
        
        try:
            # Count documents for this session
            count = self._collection.count()
            if count == 0:
                return ""
            
            # Generate query embedding
            query_embedding = self.embedding_service.encode(question)
            
            # Query ChromaDB with filter
            results = self._collection.query(
                query_embeddings=[query_embedding],
                n_results=min(top_k, count),
                where=where_filter  # Now using proper syntax
            )
            
            documents = results.get("documents", [[]])[0]
            
            if documents:
                context = "\n\n---\n\n".join(documents)
                logger.info(f"Retrieved {len(documents)} chunks for session {session_id}")
                return context
            else:
                logger.info(f"No relevant chunks found for question in session {session_id}")
                return ""
                    
        except Exception as e:
            logger.error(f"Retrieval failed for session {session_id}: {e}")
            return ""

    def clear_session_websites(self, session_id: str) -> int:
        """Clear all indexed websites for a session."""
        try:
            # Get all IDs for this session
            results = self._collection.get(
                where={"session_id": session_id}
            )
            
            if results and results['ids']:
                self._collection.delete(ids=results['ids'])
                
                # Clear from tracking dict
                keys_to_delete = [k for k in self._session_websites.keys() if k.startswith(session_id)]
                for key in keys_to_delete:
                    del self._session_websites[key]
                
                logger.info(f"Cleared {len(results['ids'])} chunks for session {session_id}")
                return len(results['ids'])
            
            return 0
            
        except Exception as e:
            logger.error(f"Failed to clear session {session_id}: {e}")
            return 0

    def has_website_indexed(self, session_id: str, url: str) -> bool:
        """Check if a website has been indexed for a session."""
        url_hash = hashlib.md5(url.encode("utf-8")).hexdigest()[:12]
        session_url_key = f"{session_id}_{url_hash}"
        return session_url_key in self._session_websites