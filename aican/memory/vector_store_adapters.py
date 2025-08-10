"""
Vector Store Adapters for External Vector Databases

Provides pluggable interfaces and adapters for external vector stores
(pgvector, Chroma, FAISS) as specified in P1 requirements.
"""

import asyncio
import json
import logging
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, Union
from pathlib import Path

import numpy as np

# Optional imports for external vector stores
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

try:
    import chromadb
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False

try:
    import psycopg2
    from pgvector.psycopg2 import register_vector
    PGVECTOR_AVAILABLE = True
except ImportError:
    PGVECTOR_AVAILABLE = False


@dataclass
class VectorStoreConfig:
    """Configuration for vector store connections"""
    store_type: str  # "faiss", "chroma", "pgvector", "in_memory"
    connection_params: Dict[str, Any] = field(default_factory=dict)
    embedding_dimension: int = 512
    index_params: Dict[str, Any] = field(default_factory=dict)
    collection_name: str = "aican_vectors"
    
    # Performance settings
    batch_size: int = 100
    max_connections: int = 10
    timeout_seconds: int = 30
    
    # Memory settings for deterministic runs
    enable_memory: bool = True
    memory_persistence: bool = True
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class VectorDocument:
    """Document with vector embedding and metadata"""
    id: str
    content: str
    embedding: Optional[List[float]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class SearchResult:
    """Vector search result with similarity score"""
    document: VectorDocument
    similarity_score: float
    rank: int
    search_metadata: Dict[str, Any] = field(default_factory=dict)


class VectorStoreInterface(ABC):
    """Abstract interface for vector store implementations"""
    
    @abstractmethod
    async def initialize(self) -> bool:
        """Initialize the vector store connection"""
        pass
    
    @abstractmethod
    async def add_documents(self, documents: List[VectorDocument]) -> bool:
        """Add documents to the vector store"""
        pass
    
    @abstractmethod
    async def search(
        self, 
        query_embedding: List[float], 
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """Search for similar vectors"""
        pass
    
    @abstractmethod
    async def update_document(self, document_id: str, document: VectorDocument) -> bool:
        """Update an existing document"""
        pass
    
    @abstractmethod
    async def delete_document(self, document_id: str) -> bool:
        """Delete a document"""
        pass
    
    @abstractmethod
    async def get_document(self, document_id: str) -> Optional[VectorDocument]:
        """Get a document by ID"""
        pass
    
    @abstractmethod
    async def list_documents(
        self, 
        offset: int = 0, 
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[VectorDocument]:
        """List documents with pagination"""
        pass
    
    @abstractmethod
    async def get_stats(self) -> Dict[str, Any]:
        """Get vector store statistics"""
        pass
    
    @abstractmethod
    async def clear(self) -> bool:
        """Clear all documents"""
        pass
    
    @abstractmethod
    async def close(self) -> None:
        """Close the vector store connection"""
        pass


class InMemoryVectorStore(VectorStoreInterface):
    """In-memory vector store implementation for development and testing"""
    
    def __init__(self, config: VectorStoreConfig):
        self.config = config
        self.documents: Dict[str, VectorDocument] = {}
        self.embeddings: np.ndarray = np.array([])
        self.document_ids: List[str] = []
        self.logger = logging.getLogger(__name__)
        self.initialized = False
    
    async def initialize(self) -> bool:
        """Initialize in-memory store"""
        try:
            self.documents.clear()
            self.embeddings = np.array([])
            self.document_ids.clear()
            self.initialized = True
            self.logger.info("In-memory vector store initialized")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize in-memory store: {e}")
            return False
    
    async def add_documents(self, documents: List[VectorDocument]) -> bool:
        """Add documents to in-memory store"""
        try:
            for doc in documents:
                if not doc.embedding:
                    continue
                
                self.documents[doc.id] = doc
                
                # Add to embeddings array
                embedding_array = np.array(doc.embedding).reshape(1, -1)
                if self.embeddings.size == 0:
                    self.embeddings = embedding_array
                else:
                    self.embeddings = np.vstack([self.embeddings, embedding_array])
                
                self.document_ids.append(doc.id)
            
            self.logger.info(f"Added {len(documents)} documents to in-memory store")
            return True
        except Exception as e:
            self.logger.error(f"Failed to add documents: {e}")
            return False
    
    async def search(
        self, 
        query_embedding: List[float], 
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """Search using cosine similarity"""
        try:
            if self.embeddings.size == 0:
                return []
            
            query_array = np.array(query_embedding).reshape(1, -1)
            
            # Calculate cosine similarity
            similarities = np.dot(self.embeddings, query_array.T).flatten()
            norms = np.linalg.norm(self.embeddings, axis=1) * np.linalg.norm(query_array)
            similarities = similarities / norms
            
            # Get top results
            top_indices = np.argsort(similarities)[-limit:][::-1]
            
            results = []
            for rank, idx in enumerate(top_indices):
                doc_id = self.document_ids[idx]
                document = self.documents[doc_id]
                
                # Apply filters if specified
                if filters and not self._matches_filters(document, filters):
                    continue
                
                result = SearchResult(
                    document=document,
                    similarity_score=float(similarities[idx]),
                    rank=rank,
                    search_metadata={"method": "cosine_similarity"}
                )
                results.append(result)
            
            return results[:limit]
        except Exception as e:
            self.logger.error(f"Search failed: {e}")
            return []
    
    def _matches_filters(self, document: VectorDocument, filters: Dict[str, Any]) -> bool:
        """Check if document matches filters"""
        for key, value in filters.items():
            if key not in document.metadata:
                return False
            if document.metadata[key] != value:
                return False
        return True
    
    async def update_document(self, document_id: str, document: VectorDocument) -> bool:
        """Update document in in-memory store"""
        try:
            if document_id not in self.documents:
                return False
            
            # Find index in embeddings array
            idx = self.document_ids.index(document_id)
            
            # Update document
            self.documents[document_id] = document
            
            # Update embedding if provided
            if document.embedding:
                self.embeddings[idx] = np.array(document.embedding)
            
            return True
        except Exception as e:
            self.logger.error(f"Failed to update document {document_id}: {e}")
            return False
    
    async def delete_document(self, document_id: str) -> bool:
        """Delete document from in-memory store"""
        try:
            if document_id not in self.documents:
                return False
            
            # Find and remove from embeddings
            idx = self.document_ids.index(document_id)
            self.embeddings = np.delete(self.embeddings, idx, axis=0)
            self.document_ids.pop(idx)
            del self.documents[document_id]
            
            return True
        except Exception as e:
            self.logger.error(f"Failed to delete document {document_id}: {e}")
            return False
    
    async def get_document(self, document_id: str) -> Optional[VectorDocument]:
        """Get document by ID"""
        return self.documents.get(document_id)
    
    async def list_documents(
        self, 
        offset: int = 0, 
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[VectorDocument]:
        """List documents with pagination"""
        all_docs = list(self.documents.values())
        
        # Apply filters
        if filters:
            all_docs = [doc for doc in all_docs if self._matches_filters(doc, filters)]
        
        # Apply pagination
        return all_docs[offset:offset + limit]
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get store statistics"""
        return {
            "total_documents": len(self.documents),
            "embedding_dimension": self.embeddings.shape[1] if self.embeddings.size > 0 else 0,
            "store_type": "in_memory",
            "memory_usage_mb": self.embeddings.nbytes / (1024 * 1024) if self.embeddings.size > 0 else 0
        }
    
    async def clear(self) -> bool:
        """Clear all documents"""
        try:
            self.documents.clear()
            self.embeddings = np.array([])
            self.document_ids.clear()
            return True
        except Exception as e:
            self.logger.error(f"Failed to clear store: {e}")
            return False
    
    async def close(self) -> None:
        """Close in-memory store"""
        await self.clear()
        self.initialized = False


class FAISSVectorStore(VectorStoreInterface):
    """FAISS vector store implementation for high-performance search"""
    
    def __init__(self, config: VectorStoreConfig):
        if not FAISS_AVAILABLE:
            raise ImportError("FAISS is not available. Install with: pip install faiss-cpu")
        
        self.config = config
        self.index = None
        self.documents: Dict[str, VectorDocument] = {}
        self.document_ids: List[str] = []
        self.logger = logging.getLogger(__name__)
        self.initialized = False
    
    async def initialize(self) -> bool:
        """Initialize FAISS index"""
        try:
            dimension = self.config.embedding_dimension
            
            # Create FAISS index based on configuration
            index_type = self.config.index_params.get("type", "flat")
            
            if index_type == "flat":
                self.index = faiss.IndexFlatIP(dimension)  # Inner product for cosine similarity
            elif index_type == "ivf":
                nlist = self.config.index_params.get("nlist", 100)
                quantizer = faiss.IndexFlatIP(dimension)
                self.index = faiss.IndexIVFFlat(quantizer, dimension, nlist)
            elif index_type == "hnsw":
                M = self.config.index_params.get("M", 16)
                self.index = faiss.IndexHNSWFlat(dimension, M)
            else:
                raise ValueError(f"Unsupported FAISS index type: {index_type}")
            
            # Load existing index if available
            index_path = self.config.connection_params.get("index_path")
            if index_path and Path(index_path).exists():
                self.index = faiss.read_index(index_path)
                self.logger.info(f"Loaded existing FAISS index from {index_path}")
            
            self.initialized = True
            self.logger.info(f"FAISS vector store initialized with {index_type} index")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize FAISS store: {e}")
            return False
    
    async def add_documents(self, documents: List[VectorDocument]) -> bool:
        """Add documents to FAISS index"""
        try:
            embeddings = []
            valid_docs = []
            
            for doc in documents:
                if doc.embedding:
                    embeddings.append(doc.embedding)
                    valid_docs.append(doc)
                    self.documents[doc.id] = doc
                    self.document_ids.append(doc.id)
            
            if embeddings:
                embedding_array = np.array(embeddings, dtype=np.float32)
                
                # Normalize for cosine similarity
                faiss.normalize_L2(embedding_array)
                
                # Train index if needed
                if hasattr(self.index, 'is_trained') and not self.index.is_trained:
                    self.index.train(embedding_array)
                
                # Add to index
                self.index.add(embedding_array)
                
                # Save index if path specified
                index_path = self.config.connection_params.get("index_path")
                if index_path:
                    faiss.write_index(self.index, index_path)
            
            self.logger.info(f"Added {len(valid_docs)} documents to FAISS store")
            return True
        except Exception as e:
            self.logger.error(f"Failed to add documents to FAISS: {e}")
            return False
    
    async def search(
        self, 
        query_embedding: List[float], 
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """Search using FAISS index"""
        try:
            query_array = np.array([query_embedding], dtype=np.float32)
            faiss.normalize_L2(query_array)
            
            # Search FAISS index
            similarities, indices = self.index.search(query_array, limit)
            
            results = []
            for rank, (similarity, idx) in enumerate(zip(similarities[0], indices[0])):
                if idx == -1:  # FAISS returns -1 for invalid results
                    continue
                
                if idx >= len(self.document_ids):
                    continue
                
                doc_id = self.document_ids[idx]
                document = self.documents.get(doc_id)
                
                if not document:
                    continue
                
                # Apply filters
                if filters and not self._matches_filters(document, filters):
                    continue
                
                result = SearchResult(
                    document=document,
                    similarity_score=float(similarity),
                    rank=rank,
                    search_metadata={"method": "faiss_search", "index_type": type(self.index).__name__}
                )
                results.append(result)
            
            return results
        except Exception as e:
            self.logger.error(f"FAISS search failed: {e}")
            return []
    
    def _matches_filters(self, document: VectorDocument, filters: Dict[str, Any]) -> bool:
        """Check if document matches filters"""
        for key, value in filters.items():
            if key not in document.metadata:
                return False
            if document.metadata[key] != value:
                return False
        return True
    
    async def update_document(self, document_id: str, document: VectorDocument) -> bool:
        """Update document (requires rebuild for FAISS)"""
        try:
            if document_id not in self.documents:
                return False
            
            # For FAISS, updates require rebuilding the index
            # This is a simplified implementation
            self.documents[document_id] = document
            self.logger.warning("FAISS document update requires index rebuild for full effect")
            return True
        except Exception as e:
            self.logger.error(f"Failed to update document in FAISS: {e}")
            return False
    
    async def delete_document(self, document_id: str) -> bool:
        """Delete document (requires rebuild for FAISS)"""
        try:
            if document_id not in self.documents:
                return False
            
            del self.documents[document_id]
            if document_id in self.document_ids:
                self.document_ids.remove(document_id)
            
            self.logger.warning("FAISS document deletion requires index rebuild for full effect")
            return True
        except Exception as e:
            self.logger.error(f"Failed to delete document from FAISS: {e}")
            return False
    
    async def get_document(self, document_id: str) -> Optional[VectorDocument]:
        """Get document by ID"""
        return self.documents.get(document_id)
    
    async def list_documents(
        self, 
        offset: int = 0, 
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[VectorDocument]:
        """List documents with pagination"""
        all_docs = list(self.documents.values())
        
        if filters:
            all_docs = [doc for doc in all_docs if self._matches_filters(doc, filters)]
        
        return all_docs[offset:offset + limit]
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get FAISS store statistics"""
        return {
            "total_documents": len(self.documents),
            "index_size": self.index.ntotal if self.index else 0,
            "embedding_dimension": self.config.embedding_dimension,
            "store_type": "faiss",
            "index_type": type(self.index).__name__ if self.index else "none",
            "is_trained": getattr(self.index, 'is_trained', True) if self.index else False
        }
    
    async def clear(self) -> bool:
        """Clear FAISS store"""
        try:
            self.documents.clear()
            self.document_ids.clear()
            # Reset index
            await self.initialize()
            return True
        except Exception as e:
            self.logger.error(f"Failed to clear FAISS store: {e}")
            return False
    
    async def close(self) -> None:
        """Close FAISS store"""
        # Save index if path specified
        index_path = self.config.connection_params.get("index_path")
        if index_path and self.index:
            try:
                faiss.write_index(self.index, index_path)
                self.logger.info(f"Saved FAISS index to {index_path}")
            except Exception as e:
                self.logger.error(f"Failed to save FAISS index: {e}")
        
        self.initialized = False


class ChromaVectorStore(VectorStoreInterface):
    """Chroma vector store implementation"""
    
    def __init__(self, config: VectorStoreConfig):
        if not CHROMA_AVAILABLE:
            raise ImportError("Chroma is not available. Install with: pip install chromadb")
        
        self.config = config
        self.client = None
        self.collection = None
        self.logger = logging.getLogger(__name__)
        self.initialized = False
    
    async def initialize(self) -> bool:
        """Initialize Chroma client and collection"""
        try:
            # Create Chroma client
            persist_directory = self.config.connection_params.get("persist_directory")
            
            if persist_directory:
                self.client = chromadb.PersistentClient(path=persist_directory)
            else:
                self.client = chromadb.Client()
            
            # Get or create collection
            collection_name = self.config.collection_name
            
            try:
                self.collection = self.client.get_collection(collection_name)
            except Exception:
                # Collection doesn't exist, create it
                self.collection = self.client.create_collection(
                    name=collection_name,
                    metadata={"description": "AiCan vector embeddings"}
                )
            
            self.initialized = True
            self.logger.info(f"Chroma vector store initialized with collection '{collection_name}'")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize Chroma store: {e}")
            return False
    
    async def add_documents(self, documents: List[VectorDocument]) -> bool:
        """Add documents to Chroma collection"""
        try:
            ids = []
            embeddings = []
            metadatas = []
            contents = []
            
            for doc in documents:
                if doc.embedding:
                    ids.append(doc.id)
                    embeddings.append(doc.embedding)
                    metadatas.append({
                        **doc.metadata,
                        "created_at": doc.created_at.isoformat(),
                        "updated_at": doc.updated_at.isoformat()
                    })
                    contents.append(doc.content)
            
            if ids:
                self.collection.add(
                    ids=ids,
                    embeddings=embeddings,
                    metadatas=metadatas,
                    documents=contents
                )
            
            self.logger.info(f"Added {len(ids)} documents to Chroma store")
            return True
        except Exception as e:
            self.logger.error(f"Failed to add documents to Chroma: {e}")
            return False
    
    async def search(
        self, 
        query_embedding: List[float], 
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """Search Chroma collection"""
        try:
            # Build where clause for filters
            where_clause = filters if filters else None
            
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                where=where_clause
            )
            
            search_results = []
            if results["ids"] and results["ids"][0]:
                for rank, (doc_id, distance, metadata, content) in enumerate(zip(
                    results["ids"][0],
                    results["distances"][0],
                    results["metadatas"][0],
                    results["documents"][0]
                )):
                    # Convert distance to similarity (Chroma uses L2 distance)
                    similarity = 1.0 / (1.0 + distance)
                    
                    # Create document
                    document = VectorDocument(
                        id=doc_id,
                        content=content,
                        metadata=metadata,
                        created_at=datetime.fromisoformat(metadata.get("created_at", datetime.now().isoformat())),
                        updated_at=datetime.fromisoformat(metadata.get("updated_at", datetime.now().isoformat()))
                    )
                    
                    result = SearchResult(
                        document=document,
                        similarity_score=similarity,
                        rank=rank,
                        search_metadata={"method": "chroma_search", "distance": distance}
                    )
                    search_results.append(result)
            
            return search_results
        except Exception as e:
            self.logger.error(f"Chroma search failed: {e}")
            return []
    
    async def update_document(self, document_id: str, document: VectorDocument) -> bool:
        """Update document in Chroma"""
        try:
            if document.embedding:
                self.collection.update(
                    ids=[document_id],
                    embeddings=[document.embedding],
                    metadatas=[{
                        **document.metadata,
                        "updated_at": datetime.now().isoformat()
                    }],
                    documents=[document.content]
                )
            return True
        except Exception as e:
            self.logger.error(f"Failed to update document in Chroma: {e}")
            return False
    
    async def delete_document(self, document_id: str) -> bool:
        """Delete document from Chroma"""
        try:
            self.collection.delete(ids=[document_id])
            return True
        except Exception as e:
            self.logger.error(f"Failed to delete document from Chroma: {e}")
            return False
    
    async def get_document(self, document_id: str) -> Optional[VectorDocument]:
        """Get document by ID from Chroma"""
        try:
            results = self.collection.get(ids=[document_id])
            
            if results["ids"] and results["ids"][0]:
                metadata = results["metadatas"][0] if results["metadatas"] else {}
                content = results["documents"][0] if results["documents"] else ""
                
                return VectorDocument(
                    id=document_id,
                    content=content,
                    metadata=metadata,
                    created_at=datetime.fromisoformat(metadata.get("created_at", datetime.now().isoformat())),
                    updated_at=datetime.fromisoformat(metadata.get("updated_at", datetime.now().isoformat()))
                )
            
            return None
        except Exception as e:
            self.logger.error(f"Failed to get document from Chroma: {e}")
            return None
    
    async def list_documents(
        self, 
        offset: int = 0, 
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[VectorDocument]:
        """List documents from Chroma"""
        try:
            where_clause = filters if filters else None
            
            results = self.collection.get(
                where=where_clause,
                offset=offset,
                limit=limit
            )
            
            documents = []
            if results["ids"]:
                for doc_id, metadata, content in zip(
                    results["ids"],
                    results["metadatas"] or [{}] * len(results["ids"]),
                    results["documents"] or [""] * len(results["ids"])
                ):
                    document = VectorDocument(
                        id=doc_id,
                        content=content,
                        metadata=metadata,
                        created_at=datetime.fromisoformat(metadata.get("created_at", datetime.now().isoformat())),
                        updated_at=datetime.fromisoformat(metadata.get("updated_at", datetime.now().isoformat()))
                    )
                    documents.append(document)
            
            return documents
        except Exception as e:
            self.logger.error(f"Failed to list documents from Chroma: {e}")
            return []
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get Chroma store statistics"""
        try:
            count = self.collection.count()
            return {
                "total_documents": count,
                "collection_name": self.config.collection_name,
                "store_type": "chroma",
                "embedding_dimension": self.config.embedding_dimension
            }
        except Exception as e:
            self.logger.error(f"Failed to get Chroma stats: {e}")
            return {"total_documents": 0, "store_type": "chroma"}
    
    async def clear(self) -> bool:
        """Clear Chroma collection"""
        try:
            # Delete and recreate collection
            self.client.delete_collection(self.config.collection_name)
            self.collection = self.client.create_collection(
                name=self.config.collection_name,
                metadata={"description": "AiCan vector embeddings"}
            )
            return True
        except Exception as e:
            self.logger.error(f"Failed to clear Chroma store: {e}")
            return False
    
    async def close(self) -> None:
        """Close Chroma store"""
        self.initialized = False


class PgVectorStore(VectorStoreInterface):
    """PostgreSQL with pgvector extension implementation"""
    
    def __init__(self, config: VectorStoreConfig):
        if not PGVECTOR_AVAILABLE:
            raise ImportError("pgvector is not available. Install with: pip install pgvector")
        
        self.config = config
        self.connection = None
        self.logger = logging.getLogger(__name__)
        self.initialized = False
    
    async def initialize(self) -> bool:
        """Initialize PostgreSQL connection with pgvector"""
        try:
            # Connect to PostgreSQL
            connection_params = self.config.connection_params
            self.connection = psycopg2.connect(
                host=connection_params.get("host", "localhost"),
                port=connection_params.get("port", 5432),
                database=connection_params.get("database", "aican"),
                user=connection_params.get("user", "postgres"),
                password=connection_params.get("password", "")
            )
            
            # Register vector type
            register_vector(self.connection)
            
            # Create table if not exists
            await self._create_table()
            
            self.initialized = True
            self.logger.info("PgVector store initialized")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize PgVector store: {e}")
            return False
    
    async def _create_table(self):
        """Create vector table if not exists"""
        table_name = self.config.collection_name
        dimension = self.config.embedding_dimension
        
        with self.connection.cursor() as cursor:
            cursor.execute(f"""
                CREATE EXTENSION IF NOT EXISTS vector;
                
                CREATE TABLE IF NOT EXISTS {table_name} (
                    id TEXT PRIMARY KEY,
                    content TEXT,
                    embedding vector({dimension}),
                    metadata JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                
                CREATE INDEX IF NOT EXISTS {table_name}_embedding_idx 
                ON {table_name} USING ivfflat (embedding vector_cosine_ops);
            """)
            self.connection.commit()
    
    async def add_documents(self, documents: List[VectorDocument]) -> bool:
        """Add documents to PostgreSQL"""
        try:
            table_name = self.config.collection_name
            
            with self.connection.cursor() as cursor:
                for doc in documents:
                    if doc.embedding:
                        cursor.execute(f"""
                            INSERT INTO {table_name} (id, content, embedding, metadata, created_at, updated_at)
                            VALUES (%s, %s, %s, %s, %s, %s)
                            ON CONFLICT (id) DO UPDATE SET
                                content = EXCLUDED.content,
                                embedding = EXCLUDED.embedding,
                                metadata = EXCLUDED.metadata,
                                updated_at = EXCLUDED.updated_at
                        """, (
                            doc.id,
                            doc.content,
                            doc.embedding,
                            json.dumps(doc.metadata),
                            doc.created_at,
                            doc.updated_at
                        ))
                
                self.connection.commit()
            
            self.logger.info(f"Added {len(documents)} documents to PgVector store")
            return True
        except Exception as e:
            self.logger.error(f"Failed to add documents to PgVector: {e}")
            return False
    
    async def search(
        self, 
        query_embedding: List[float], 
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """Search using PostgreSQL vector similarity"""
        try:
            table_name = self.config.collection_name
            
            # Build WHERE clause for filters
            where_clause = ""
            params = [query_embedding, limit]
            
            if filters:
                filter_conditions = []
                for key, value in filters.items():
                    filter_conditions.append(f"metadata->>%s = %s")
                    params.insert(-1, key)
                    params.insert(-1, str(value))
                
                if filter_conditions:
                    where_clause = "WHERE " + " AND ".join(filter_conditions)
            
            query = f"""
                SELECT id, content, embedding, metadata, created_at, updated_at,
                       1 - (embedding <=> %s) AS similarity
                FROM {table_name}
                {where_clause}
                ORDER BY embedding <=> %s
                LIMIT %s
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                results = []
                for rank, row in enumerate(rows):
                    doc_id, content, embedding, metadata, created_at, updated_at, similarity = row
                    
                    document = VectorDocument(
                        id=doc_id,
                        content=content,
                        embedding=list(embedding) if embedding else None,
                        metadata=json.loads(metadata) if metadata else {},
                        created_at=created_at,
                        updated_at=updated_at
                    )
                    
                    result = SearchResult(
                        document=document,
                        similarity_score=float(similarity),
                        rank=rank,
                        search_metadata={"method": "pgvector_cosine"}
                    )
                    results.append(result)
                
                return results
        except Exception as e:
            self.logger.error(f"PgVector search failed: {e}")
            return []
    
    async def update_document(self, document_id: str, document: VectorDocument) -> bool:
        """Update document in PostgreSQL"""
        try:
            table_name = self.config.collection_name
            
            with self.connection.cursor() as cursor:
                cursor.execute(f"""
                    UPDATE {table_name}
                    SET content = %s, embedding = %s, metadata = %s, updated_at = %s
                    WHERE id = %s
                """, (
                    document.content,
                    document.embedding,
                    json.dumps(document.metadata),
                    datetime.now(),
                    document_id
                ))
                self.connection.commit()
                
                return cursor.rowcount > 0
        except Exception as e:
            self.logger.error(f"Failed to update document in PgVector: {e}")
            return False
    
    async def delete_document(self, document_id: str) -> bool:
        """Delete document from PostgreSQL"""
        try:
            table_name = self.config.collection_name
            
            with self.connection.cursor() as cursor:
                cursor.execute(f"DELETE FROM {table_name} WHERE id = %s", (document_id,))
                self.connection.commit()
                
                return cursor.rowcount > 0
        except Exception as e:
            self.logger.error(f"Failed to delete document from PgVector: {e}")
            return False
    
    async def get_document(self, document_id: str) -> Optional[VectorDocument]:
        """Get document by ID from PostgreSQL"""
        try:
            table_name = self.config.collection_name
            
            with self.connection.cursor() as cursor:
                cursor.execute(f"""
                    SELECT id, content, embedding, metadata, created_at, updated_at
                    FROM {table_name}
                    WHERE id = %s
                """, (document_id,))
                
                row = cursor.fetchone()
                if row:
                    doc_id, content, embedding, metadata, created_at, updated_at = row
                    return VectorDocument(
                        id=doc_id,
                        content=content,
                        embedding=list(embedding) if embedding else None,
                        metadata=json.loads(metadata) if metadata else {},
                        created_at=created_at,
                        updated_at=updated_at
                    )
                
                return None
        except Exception as e:
            self.logger.error(f"Failed to get document from PgVector: {e}")
            return None
    
    async def list_documents(
        self, 
        offset: int = 0, 
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[VectorDocument]:
        """List documents from PostgreSQL"""
        try:
            table_name = self.config.collection_name
            
            where_clause = ""
            params = []
            
            if filters:
                filter_conditions = []
                for key, value in filters.items():
                    filter_conditions.append(f"metadata->>%s = %s")
                    params.extend([key, str(value)])
                
                if filter_conditions:
                    where_clause = "WHERE " + " AND ".join(filter_conditions)
            
            params.extend([limit, offset])
            
            with self.connection.cursor() as cursor:
                cursor.execute(f"""
                    SELECT id, content, embedding, metadata, created_at, updated_at
                    FROM {table_name}
                    {where_clause}
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                """, params)
                
                rows = cursor.fetchall()
                documents = []
                
                for row in rows:
                    doc_id, content, embedding, metadata, created_at, updated_at = row
                    document = VectorDocument(
                        id=doc_id,
                        content=content,
                        embedding=list(embedding) if embedding else None,
                        metadata=json.loads(metadata) if metadata else {},
                        created_at=created_at,
                        updated_at=updated_at
                    )
                    documents.append(document)
                
                return documents
        except Exception as e:
            self.logger.error(f"Failed to list documents from PgVector: {e}")
            return []
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get PostgreSQL store statistics"""
        try:
            table_name = self.config.collection_name
            
            with self.connection.cursor() as cursor:
                cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                count = cursor.fetchone()[0]
                
                return {
                    "total_documents": count,
                    "table_name": table_name,
                    "store_type": "pgvector",
                    "embedding_dimension": self.config.embedding_dimension
                }
        except Exception as e:
            self.logger.error(f"Failed to get PgVector stats: {e}")
            return {"total_documents": 0, "store_type": "pgvector"}
    
    async def clear(self) -> bool:
        """Clear PostgreSQL table"""
        try:
            table_name = self.config.collection_name
            
            with self.connection.cursor() as cursor:
                cursor.execute(f"DELETE FROM {table_name}")
                self.connection.commit()
                
                return True
        except Exception as e:
            self.logger.error(f"Failed to clear PgVector store: {e}")
            return False
    
    async def close(self) -> None:
        """Close PostgreSQL connection"""
        if self.connection:
            self.connection.close()
        self.initialized = False


# Vector Store Factory

class VectorStoreFactory:
    """Factory for creating vector store instances"""
    
    @staticmethod
    def create_vector_store(config: VectorStoreConfig) -> VectorStoreInterface:
        """Create vector store instance based on configuration"""
        
        store_type = config.store_type.lower()
        
        if store_type == "in_memory":
            return InMemoryVectorStore(config)
        elif store_type == "faiss":
            return FAISSVectorStore(config)
        elif store_type == "chroma":
            return ChromaVectorStore(config)
        elif store_type == "pgvector":
            return PgVectorStore(config)
        else:
            raise ValueError(f"Unsupported vector store type: {store_type}")
    
    @staticmethod
    def get_available_stores() -> List[str]:
        """Get list of available vector store types"""
        available = ["in_memory"]
        
        if FAISS_AVAILABLE:
            available.append("faiss")
        if CHROMA_AVAILABLE:
            available.append("chroma")
        if PGVECTOR_AVAILABLE:
            available.append("pgvector")
        
        return available


# Configuration helpers

def create_in_memory_config(
    embedding_dimension: int = 512,
    enable_memory: bool = True
) -> VectorStoreConfig:
    """Create configuration for in-memory vector store"""
    return VectorStoreConfig(
        store_type="in_memory",
        embedding_dimension=embedding_dimension,
        enable_memory=enable_memory,
        memory_persistence=False
    )

def create_faiss_config(
    index_path: str,
    embedding_dimension: int = 512,
    index_type: str = "flat"
) -> VectorStoreConfig:
    """Create configuration for FAISS vector store"""
    return VectorStoreConfig(
        store_type="faiss",
        connection_params={"index_path": index_path},
        embedding_dimension=embedding_dimension,
        index_params={"type": index_type}
    )

def create_chroma_config(
    persist_directory: Optional[str] = None,
    collection_name: str = "aican_vectors",
    embedding_dimension: int = 512
) -> VectorStoreConfig:
    """Create configuration for Chroma vector store"""
    connection_params = {}
    if persist_directory:
        connection_params["persist_directory"] = persist_directory
    
    return VectorStoreConfig(
        store_type="chroma",
        connection_params=connection_params,
        collection_name=collection_name,
        embedding_dimension=embedding_dimension
    )

def create_pgvector_config(
    host: str,
    database: str,
    user: str,
    password: str,
    port: int = 5432,
    table_name: str = "aican_vectors",
    embedding_dimension: int = 512
) -> VectorStoreConfig:
    """Create configuration for PostgreSQL/pgvector store"""
    return VectorStoreConfig(
        store_type="pgvector",
        connection_params={
            "host": host,
            "port": port,
            "database": database,
            "user": user,
            "password": password
        },
        collection_name=table_name,
        embedding_dimension=embedding_dimension
    )