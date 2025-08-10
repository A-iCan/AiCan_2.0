"""
Hybrid Memory Architecture for AiCan 2.0

Implements multi-layered memory system as specified in the workflow manual,
combining short-term, long-term, and shared memory with intelligent retrieval
and context management for optimal agent performance.

Memory Layers:
- Working Memory: Short-term active context (RAM-based)
- Episodic Memory: Experience and interaction history
- Semantic Memory: Knowledge and learned patterns
- Shared Memory: Cross-agent knowledge sharing
- Persistent Memory: Long-term storage with retrieval

Chain of Command: All memory operations subject to Tu Agent oversight
for security and privacy compliance.
"""

import asyncio
import hashlib
import json
import logging
import pickle
import threading
import time
import uuid
import weakref
from abc import ABC, abstractmethod
from collections import defaultdict, deque
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

# Memory and storage imports
try:
    import sqlite3

    import faiss
    import numpy as np
    import redis
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    ADVANCED_FEATURES = True
except ImportError:
    # Fallback for development
    ADVANCED_FEATURES = False

    class MockVectorizer:
        """MockVectorizer class implementation
        """
        def fit_transform(self, texts):
            """Execute fit_transform operation
            """
            return [[0.1] * 10 for _ in texts]

        def transform(self, texts):
            """Execute transform operation
            """
            return [[0.1] * 10 for _ in texts]

    class MockSimilarity:
        """MockSimilarity class implementation
        """
        @staticmethod
        def cosine_similarity(a, b):
            """Execute cosine_similarity operation
            """
            return [[0.8]]

    TfidfVectorizer = MockVectorizer
    cosine_similarity = MockSimilarity.cosine_similarity


class MemoryType(Enum):
    """Memory layer types"""

    WORKING = "working"  # Short-term active context
    EPISODIC = "episodic"  # Experience and interactions
    SEMANTIC = "semantic"  # Knowledge and patterns
    SHARED = "shared"  # Cross-agent knowledge
    PERSISTENT = "persistent"  # Long-term storage


class MemoryScope(Enum):
    """Memory access scope"""

    PRIVATE = "private"  # Agent-specific memory
    SHARED = "shared"  # Cross-agent accessible
    GLOBAL = "global"  # System-wide accessible
    RESTRICTED = "restricted"  # Tu Agent oversight required


class MemoryPriority(Enum):
    """Memory entry priority"""

    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4
    PERMANENT = 5


class RetrievalStrategy(Enum):
    """Memory retrieval strategies"""

    RECENCY = "recency"  # Most recent first
    FREQUENCY = "frequency"  # Most accessed first
    RELEVANCE = "relevance"  # Most relevant first
    IMPORTANCE = "importance"  # Most important first
    HYBRID = "hybrid"  # Combined scoring


@dataclass
class MemoryEntry:
    """Memory entry structure"""

    id: str
    memory_type: MemoryType
    scope: MemoryScope
    priority: MemoryPriority
    agent_id: str
    content: Dict[str, Any]
    metadata: Dict[str, Any]
    tags: List[str]
    embedding: Optional[List[float]]
    created_at: datetime
    last_accessed: datetime
    access_count: int
    expiry_date: Optional[datetime]
    requires_tu_approval: bool = False


@dataclass
class MemoryQuery:
    """Memory query structure"""

    query_id: str
    agent_id: str
    query_text: str
    memory_types: List[MemoryType]
    scope: MemoryScope
    strategy: RetrievalStrategy
    max_results: int
    similarity_threshold: float
    time_range: Optional[Tuple[datetime, datetime]]
    tags: List[str]
    metadata_filters: Dict[str, Any]


@dataclass
class MemoryStats:
    """Memory system statistics"""

    total_entries: Dict[MemoryType, int]
    memory_usage: Dict[MemoryType, float]  # MB
    access_patterns: Dict[str, int]
    retrieval_performance: Dict[str, float]
    agent_memory_usage: Dict[str, Dict[MemoryType, int]]
    tu_oversight_events: int


class BaseMemoryLayer(ABC):
    """Abstract base class for memory layers"""

    @abstractmethod
    async def store(self, entry: MemoryEntry) -> bool:
        """Store memory entry"""
        pass

    @abstractmethod
    async def retrieve(self, query: MemoryQuery) -> List[MemoryEntry]:
        """Retrieve memory entries"""
        pass

    @abstractmethod
    async def update(self, entry_id: str, content: Dict[str, Any]) -> bool:
        """Update memory entry"""
        pass

    @abstractmethod
    async def delete(self, entry_id: str) -> bool:
        """Delete memory entry"""
        pass

    @abstractmethod
    async def cleanup(self) -> int:
        """Cleanup expired entries"""
        pass


class WorkingMemoryLayer(BaseMemoryLayer):
    """Working memory for short-term active context"""

    def __init__(self, max_size: int = 1000):
        """Internal method: __init__
        """
        self.max_size = max_size
        self.entries: Dict[str, MemoryEntry] = {}
        self.access_order = deque()
        self.lock = threading.RLock()

    async def store(self, entry: MemoryEntry) -> bool:
        """Store entry in working memory with LRU eviction"""
        with self.lock:
            # Remove if exists (for updates)
            if entry.id in self.entries:
                self.access_order.remove(entry.id)

            # Add new entry
            self.entries[entry.id] = entry
            self.access_order.append(entry.id)

            # Evict if over capacity
            while len(self.entries) > self.max_size:
                oldest_id = self.access_order.popleft()
                if oldest_id in self.entries:
                    del self.entries[oldest_id]

            return True

    async def retrieve(self, query: MemoryQuery) -> List[MemoryEntry]:
        """Retrieve from working memory"""
        with self.lock:
            results = []

            for entry in self.entries.values():
                # Filter by agent if private scope
                if (
                    query.scope == MemoryScope.PRIVATE
                    and entry.agent_id != query.agent_id
                ):
                    continue

                # Filter by time range
                if query.time_range:
                    start_time, end_time = query.time_range
                    if not (start_time <= entry.created_at <= end_time):
                        continue

                # Filter by tags
                if query.tags and not any(tag in entry.tags for tag in query.tags):
                    continue

                # Update access tracking
                entry.last_accessed = datetime.now()
                entry.access_count += 1

                # Move to end of access order
                if entry.id in self.access_order:
                    self.access_order.remove(entry.id)
                    self.access_order.append(entry.id)

                results.append(entry)

            # Apply retrieval strategy
            results = self._apply_retrieval_strategy(results, query.strategy)

            return results[: query.max_results]

    async def update(self, entry_id: str, content: Dict[str, Any]) -> bool:
        """Update working memory entry"""
        with self.lock:
            if entry_id in self.entries:
                self.entries[entry_id].content.update(content)
                self.entries[entry_id].last_accessed = datetime.now()
                return True
            return False

    async def delete(self, entry_id: str) -> bool:
        """Delete from working memory"""
        with self.lock:
            if entry_id in self.entries:
                del self.entries[entry_id]
                if entry_id in self.access_order:
                    self.access_order.remove(entry_id)
                return True
            return False

    async def cleanup(self) -> int:
        """Cleanup expired entries"""
        with self.lock:
            current_time = datetime.now()
            expired_ids = [
                entry_id
                for entry_id, entry in self.entries.items()
                if entry.expiry_date and entry.expiry_date < current_time
            ]

            for entry_id in expired_ids:
                await self.delete(entry_id)

            return len(expired_ids)

    def _apply_retrieval_strategy(
        self, entries: List[MemoryEntry], strategy: RetrievalStrategy
    ) -> List[MemoryEntry]:
        """Apply retrieval strategy sorting"""
        if strategy == RetrievalStrategy.RECENCY:
            return sorted(entries, key=lambda e: e.last_accessed, reverse=True)
        elif strategy == RetrievalStrategy.FREQUENCY:
            return sorted(entries, key=lambda e: e.access_count, reverse=True)
        elif strategy == RetrievalStrategy.IMPORTANCE:
            return sorted(entries, key=lambda e: e.priority.value, reverse=True)
        else:
            return entries


class EpisodicMemoryLayer(BaseMemoryLayer):
    """Episodic memory for experience and interaction history"""

    def __init__(self, db_path: str = "episodic_memory.db"):
        """Internal method: __init__
        """
        self.db_path = db_path
        self.vectorizer = (
            TfidfVectorizer(max_features=100) if ADVANCED_FEATURES else MockVectorizer()
        )
        self.embeddings_fitted = False
        self._init_database()

    def _init_database(self):
        """Initialize SQLite database for episodic memory"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS episodic_entries (
                        id TEXT PRIMARY KEY,
                        agent_id TEXT,
                        content TEXT,
                        metadata TEXT,
                        tags TEXT,
                        embedding TEXT,
                        created_at TEXT,
                        last_accessed TEXT,
                        access_count INTEGER,
                        priority INTEGER,
                        scope TEXT,
                        expiry_date TEXT
                    )
                """
                )
                conn.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_agent_id ON episodic_entries(agent_id)
                """
                )
                conn.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_created_at ON episodic_entries(created_at)
                """
                )
        except Exception as e:
            logging.error(f"Failed to initialize episodic memory database: {e}")

    async def store(self, entry: MemoryEntry) -> bool:
        """Store entry in episodic memory"""
        try:
            # Generate embedding
            if entry.content.get("text"):
                embedding = await self._generate_embedding(entry.content["text"])
                entry.embedding = embedding

            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO episodic_entries
                    (id, agent_id, content, metadata, tags, embedding, created_at,
                     last_accessed, access_count, priority, scope, expiry_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        entry.id,
                        entry.agent_id,
                        json.dumps(entry.content),
                        json.dumps(entry.metadata),
                        json.dumps(entry.tags),
                        json.dumps(entry.embedding) if entry.embedding else None,
                        entry.created_at.isoformat(),
                        entry.last_accessed.isoformat(),
                        entry.access_count,
                        entry.priority.value,
                        entry.scope.value,
                        entry.expiry_date.isoformat() if entry.expiry_date else None,
                    ),
                )

            return True

        except Exception as e:
            logging.error(f"Failed to store episodic memory: {e}")
            return False

    async def retrieve(self, query: MemoryQuery) -> List[MemoryEntry]:
        """Retrieve from episodic memory with semantic search"""
        try:
            # Build SQL query
            sql_conditions = []
            params = []

            # Agent filter for private scope
            if query.scope == MemoryScope.PRIVATE:
                sql_conditions.append("agent_id = ?")
                params.append(query.agent_id)

            # Time range filter
            if query.time_range:
                sql_conditions.append("created_at BETWEEN ? AND ?")
                params.extend([t.isoformat() for t in query.time_range])

            # Build final query
            where_clause = " AND ".join(sql_conditions) if sql_conditions else "1=1"
            sql = f"""
                SELECT * FROM episodic_entries
                WHERE {where_clause}
                ORDER BY created_at DESC
                LIMIT ?
            """
            params.append(query.max_results * 2)  # Get more for filtering

            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                rows = conn.execute(sql, params).fetchall()

            # Convert to MemoryEntry objects
            entries = []
            for row in rows:
                entry = MemoryEntry(
                    id=row["id"],
                    memory_type=MemoryType.EPISODIC,
                    scope=MemoryScope(row["scope"]),
                    priority=MemoryPriority(row["priority"]),
                    agent_id=row["agent_id"],
                    content=json.loads(row["content"]),
                    metadata=json.loads(row["metadata"]),
                    tags=json.loads(row["tags"]),
                    embedding=(
                        json.loads(row["embedding"]) if row["embedding"] else None
                    ),
                    created_at=datetime.fromisoformat(row["created_at"]),
                    last_accessed=datetime.fromisoformat(row["last_accessed"]),
                    access_count=row["access_count"],
                    expiry_date=(
                        datetime.fromisoformat(row["expiry_date"])
                        if row["expiry_date"]
                        else None
                    ),
                )
                entries.append(entry)

            # Apply semantic filtering if query text provided
            if query.query_text and entries:
                entries = await self._semantic_filter(
                    entries, query.query_text, query.similarity_threshold
                )

            # Apply retrieval strategy
            entries = self._apply_retrieval_strategy(entries, query.strategy)

            # Update access tracking
            await self._update_access_tracking(
                [e.id for e in entries[: query.max_results]]
            )

            return entries[: query.max_results]

        except Exception as e:
            logging.error(f"Failed to retrieve episodic memory: {e}")
            return []

    async def update(self, entry_id: str, content: Dict[str, Any]) -> bool:
        """Update episodic memory entry"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Get current entry
                row = conn.execute(
                    "SELECT content FROM episodic_entries WHERE id = ?", (entry_id,)
                ).fetchone()
                if not row:
                    return False

                # Update content
                current_content = json.loads(row[0])
                current_content.update(content)

                # Update database
                conn.execute(
                    """
                    UPDATE episodic_entries
                    SET content = ?, last_accessed = ?
                    WHERE id = ?
                """,
                    (json.dumps(current_content), datetime.now().isoformat(), entry_id),
                )

            return True

        except Exception as e:
            logging.error(f"Failed to update episodic memory: {e}")
            return False

    async def delete(self, entry_id: str) -> bool:
        """Delete from episodic memory"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("DELETE FROM episodic_entries WHERE id = ?", (entry_id,))
            return True

        except Exception as e:
            logging.error(f"Failed to delete episodic memory: {e}")
            return False

    async def cleanup(self) -> int:
        """Cleanup expired episodic entries"""
        try:
            current_time = datetime.now().isoformat()
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    DELETE FROM episodic_entries
                    WHERE expiry_date IS NOT NULL AND expiry_date < ?
                """,
                    (current_time,),
                )
                return cursor.rowcount

        except Exception as e:
            logging.error(f"Failed to cleanup episodic memory: {e}")
            return 0

    async def _generate_embedding(self, text: str) -> List[float]:
        """Generate text embedding for semantic search"""
        if not ADVANCED_FEATURES:
            return [0.1] * 10  # Mock embedding

        try:
            # Fit vectorizer if not done
            if not self.embeddings_fitted:
                # This is a simplified approach - in production would use pre-trained models
                self.vectorizer.fit([text])
                self.embeddings_fitted = True

            # Generate embedding
            embedding_matrix = self.vectorizer.transform([text])
            return embedding_matrix.toarray()[0].tolist()

        except Exception as e:
            logging.error(f"Failed to generate embedding: {e}")
            return [0.0] * 100

    async def _semantic_filter(
        self, entries: List[MemoryEntry], query_text: str, threshold: float
    ) -> List[MemoryEntry]:
        """Filter entries by semantic similarity"""
        if not ADVANCED_FEATURES:
            return entries  # Skip filtering in fallback mode

        try:
            # Generate query embedding
            query_embedding = await self._generate_embedding(query_text)

            # Calculate similarities
            scored_entries = []
            for entry in entries:
                if entry.embedding:
                    similarity = cosine_similarity(
                        [query_embedding], [entry.embedding]
                    )[0][0]
                    if similarity >= threshold:
                        scored_entries.append((entry, similarity))

            # Sort by similarity
            scored_entries.sort(key=lambda x: x[1], reverse=True)

            return [entry for entry, _ in scored_entries]

        except Exception as e:
            logging.error(f"Failed to apply semantic filter: {e}")
            return entries

    async def _update_access_tracking(self, entry_ids: List[str]):
        """Update access tracking for retrieved entries"""
        try:
            current_time = datetime.now().isoformat()
            with sqlite3.connect(self.db_path) as conn:
                for entry_id in entry_ids:
                    conn.execute(
                        """
                        UPDATE episodic_entries
                        SET last_accessed = ?, access_count = access_count + 1
                        WHERE id = ?
                    """,
                        (current_time, entry_id),
                    )

        except Exception as e:
            logging.error(f"Failed to update access tracking: {e}")

    def _apply_retrieval_strategy(
        self, entries: List[MemoryEntry], strategy: RetrievalStrategy
    ) -> List[MemoryEntry]:
        """Apply retrieval strategy sorting"""
        if strategy == RetrievalStrategy.RECENCY:
            return sorted(entries, key=lambda e: e.last_accessed, reverse=True)
        elif strategy == RetrievalStrategy.FREQUENCY:
            return sorted(entries, key=lambda e: e.access_count, reverse=True)
        elif strategy == RetrievalStrategy.IMPORTANCE:
            return sorted(entries, key=lambda e: e.priority.value, reverse=True)
        else:
            return entries


class VectorMemoryLayer(BaseMemoryLayer):
    """Vector database layer for semantic memory with hybrid retrieval."""
    
    def __init__(self, vector_db_type: str = "faiss", persistent_path: str = "vector_memory"):
        """Internal method: __init__
        """
        self.vector_db_type = vector_db_type
        self.persistent_path = Path(persistent_path)
        self.persistent_path.mkdir(exist_ok=True)
        
        # Initialize vector storage
        self.embeddings: Dict[str, List[float]] = {}
        self.metadata_store: Dict[str, Dict[str, Any]] = {}
        self.entries: Dict[str, MemoryEntry] = {}
        
        # Vector search index (simplified - would use actual vector DB in production)
        self.vector_index: Optional[Any] = None
        self._initialize_vector_db()
        
        # Hybrid retrieval configuration
        self.retrieval_config = {
            "semantic_weight": 0.6,
            "recency_weight": 0.2,
            "frequency_weight": 0.2,
            "similarity_threshold": 0.3,
            "max_vector_results": 100
        }
    
    def _initialize_vector_db(self):
        """Initialize vector database connection."""
        try:
            if ADVANCED_FEATURES and self.vector_db_type == "faiss":
                # Initialize FAISS index for similarity search
                dimension = 100  # Embedding dimension
                self.vector_index = faiss.IndexFlatIP(dimension)
                
                # Try to load existing index
                index_path = self.persistent_path / "vector_index.faiss"
                if index_path.exists():
                    self.vector_index = faiss.read_index(str(index_path))
                    logging.info(f"Loaded existing vector index with {self.vector_index.ntotal} vectors")
            else:
                # Fallback to in-memory storage
                self.vector_index = None
                logging.info("Using fallback vector storage")
                
        except Exception as e:
            logging.error(f"Failed to initialize vector DB: {e}")
            self.vector_index = None
    
    async def store(self, entry: MemoryEntry) -> bool:
        """Store entry with vector embedding."""
        try:
            # Generate embedding if needed
            if not entry.embedding and entry.content.get("text"):
                entry.embedding = await self._generate_embedding(entry.content["text"])
            
            # Store in memory
            self.entries[entry.id] = entry
            self.metadata_store[entry.id] = {
                "agent_id": entry.agent_id,
                "created_at": entry.created_at.timestamp(),
                "last_accessed": entry.last_accessed.timestamp(),
                "access_count": entry.access_count,
                "priority": entry.priority.value,
                "tags": entry.tags,
                "scope": entry.scope.value
            }
            
            # Add to vector index
            if entry.embedding and self.vector_index is not None:
                vector = np.array([entry.embedding], dtype=np.float32)
                self.vector_index.add(vector)
                self.embeddings[entry.id] = entry.embedding
            
            # Persist changes
            await self._persist_to_disk()
            
            return True
            
        except Exception as e:
            logging.error(f"Failed to store vector memory: {e}")
            return False
    
    async def retrieve(self, query: MemoryQuery) -> List[MemoryEntry]:
        """Hybrid retrieval combining semantic, recency, and frequency."""
        try:
            # Semantic search
            semantic_results = await self._semantic_search(query)
            
            # Temporal filtering
            temporal_results = await self._temporal_filter(semantic_results, query)
            
            # Hybrid scoring and ranking
            ranked_results = await self._hybrid_ranking(temporal_results, query)
            
            # Update access tracking
            for entry in ranked_results[:query.max_results]:
                entry.last_accessed = datetime.now()
                entry.access_count += 1
            
            return ranked_results[:query.max_results]
            
        except Exception as e:
            logging.error(f"Failed to retrieve vector memory: {e}")
            return []
    
    async def _semantic_search(self, query: MemoryQuery) -> List[MemoryEntry]:
        """Perform semantic similarity search."""
        if not query.query_text:
            # Return all entries if no semantic query
            return list(self.entries.values())
        
        try:
            # Generate query embedding
            query_embedding = await self._generate_embedding(query.query_text)
            
            if self.vector_index is not None and query_embedding:
                # Use FAISS for similarity search
                query_vector = np.array([query_embedding], dtype=np.float32)
                
                k = min(self.retrieval_config["max_vector_results"], self.vector_index.ntotal)
                if k > 0:
                    scores, indices = self.vector_index.search(query_vector, k)
                    
                    # Map indices back to entries
                    results = []
                    entry_ids = list(self.entries.keys())
                    
                    for i, (score, idx) in enumerate(zip(scores[0], indices[0])):
                        if idx >= 0 and idx < len(entry_ids) and score >= query.similarity_threshold:
                            entry_id = entry_ids[idx]
                            if entry_id in self.entries:
                                entry = self.entries[entry_id]
                                entry.metadata["similarity_score"] = float(score)
                                results.append(entry)
                    
                    return results
            else:
                # Fallback to simple cosine similarity
                results = []
                for entry in self.entries.values():
                    if entry.embedding:
                        similarity = self._cosine_similarity(query_embedding, entry.embedding)
                        if similarity >= query.similarity_threshold:
                            entry.metadata["similarity_score"] = similarity
                            results.append(entry)
                
                # Sort by similarity
                results.sort(key=lambda e: e.metadata.get("similarity_score", 0), reverse=True)
                return results[:self.retrieval_config["max_vector_results"]]
        
        except Exception as e:
            logging.error(f"Semantic search error: {e}")
        
        # Fallback to keyword matching
        return self._keyword_search(query)
    
    async def _temporal_filter(self, entries: List[MemoryEntry], query: MemoryQuery) -> List[MemoryEntry]:
        """Apply temporal and scope filters."""
        filtered = []
        
        for entry in entries:
            # Scope filtering
            if query.scope == MemoryScope.PRIVATE and entry.agent_id != query.agent_id:
                continue
            
            # Time range filtering
            if query.time_range:
                start_time, end_time = query.time_range
                if not (start_time <= entry.created_at <= end_time):
                    continue
            
            # Tag filtering
            if query.tags and not any(tag in entry.tags for tag in query.tags):
                continue
            
            filtered.append(entry)
        
        return filtered
    
    async def _hybrid_ranking(self, entries: List[MemoryEntry], query: MemoryQuery) -> List[MemoryEntry]:
        """Apply hybrid ranking combining multiple signals."""
        
        def calculate_hybrid_score(entry: MemoryEntry) -> float:
            """Calculate hybrid score for ranking."""
            
            # Semantic similarity score (0-1)
            semantic_score = entry.metadata.get("similarity_score", 0.0)
            
            # Recency score (0-1, decay over time)
            now = datetime.now()
            hours_old = (now - entry.last_accessed).total_seconds() / 3600
            recency_score = max(0, 1 - (hours_old / 168))  # Decay over 1 week
            
            # Frequency score (0-1, normalized)
            frequency_score = min(1.0, entry.access_count / 20)  # Normalize to max 20 accesses
            
            # Priority score (0-1)
            priority_score = entry.priority.value / 5.0  # Max priority is 5
            
            # Combine scores with weights
            config = self.retrieval_config
            hybrid_score = (
                config["semantic_weight"] * semantic_score +
                config["recency_weight"] * recency_score +
                config["frequency_weight"] * frequency_score +
                0.1 * priority_score  # Small priority boost
            )
            
            return hybrid_score
        
        # Calculate scores and sort
        for entry in entries:
            entry.metadata["hybrid_score"] = calculate_hybrid_score(entry)
        
        return sorted(entries, key=lambda e: e.metadata.get("hybrid_score", 0), reverse=True)
    
    def _keyword_search(self, query: MemoryQuery) -> List[MemoryEntry]:
        """Fallback keyword search when vector search fails."""
        results = []
        query_words = set(query.query_text.lower().split())
        
        for entry in self.entries.values():
            # Search in content
            content_text = str(entry.content).lower()
            content_words = set(content_text.split())
            
            # Calculate word overlap
            overlap = len(query_words & content_words)
            if overlap > 0:
                score = overlap / len(query_words)
                if score >= 0.1:  # Minimum 10% word overlap
                    entry.metadata["similarity_score"] = score
                    results.append(entry)
        
        return sorted(results, key=lambda e: e.metadata.get("similarity_score", 0), reverse=True)
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        try:
            if ADVANCED_FEATURES:
                return cosine_similarity([vec1], [vec2])[0][0]
            else:
                # Simple dot product approximation
                dot_product = sum(a * b for a, b in zip(vec1, vec2))
                norm1 = sum(a * a for a in vec1) ** 0.5
                norm2 = sum(b * b for b in vec2) ** 0.5
                
                if norm1 == 0 or norm2 == 0:
                    return 0.0
                
                return dot_product / (norm1 * norm2)
        except Exception:
            return 0.0
    
    async def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding vector for text."""
        if not ADVANCED_FEATURES:
            # Mock embedding for testing
            hash_val = hashlib.md5(text.encode()).hexdigest()
            return [float(int(hash_val[i:i+2], 16)) / 255.0 for i in range(0, min(20, len(hash_val)), 2)]
        
        try:
            # Use TF-IDF as a simple embedding
            if not hasattr(self, '_vectorizer'):
                self._vectorizer = TfidfVectorizer(max_features=100, stop_words='english')
                # Fit on some sample data
                sample_texts = [text, "sample", "document", "text", "embedding"]
                self._vectorizer.fit(sample_texts)
            
            embedding_matrix = self._vectorizer.transform([text])
            return embedding_matrix.toarray()[0].tolist()
            
        except Exception as e:
            logging.error(f"Embedding generation error: {e}")
            return [0.0] * 100
    
    async def _persist_to_disk(self):
        """Persist vector index and metadata to disk."""
        try:
            # Save vector index
            if self.vector_index is not None and ADVANCED_FEATURES:
                index_path = self.persistent_path / "vector_index.faiss"
                faiss.write_index(self.vector_index, str(index_path))
            
            # Save metadata
            metadata_path = self.persistent_path / "metadata.json"
            with open(metadata_path, "w") as f:
                json.dump(self.metadata_store, f, indent=2, default=str)
            
            # Save entries
            entries_path = self.persistent_path / "entries.json"
            entries_data = {}
            for entry_id, entry in self.entries.items():
                entries_data[entry_id] = {
                    "id": entry.id,
                    "memory_type": entry.memory_type.value,
                    "scope": entry.scope.value,
                    "priority": entry.priority.value,
                    "agent_id": entry.agent_id,
                    "content": entry.content,
                    "metadata": entry.metadata,
                    "tags": entry.tags,
                    "embedding": entry.embedding,
                    "created_at": entry.created_at.isoformat(),
                    "last_accessed": entry.last_accessed.isoformat(),
                    "access_count": entry.access_count,
                    "expiry_date": entry.expiry_date.isoformat() if entry.expiry_date else None
                }
            
            with open(entries_path, "w") as f:
                json.dump(entries_data, f, indent=2)
            
        except Exception as e:
            logging.error(f"Failed to persist vector memory: {e}")
    
    async def update(self, entry_id: str, content: Dict[str, Any]) -> bool:
        """Update memory entry and re-index if needed."""
        if entry_id not in self.entries:
            return False
        
        try:
            entry = self.entries[entry_id]
            entry.content.update(content)
            entry.last_accessed = datetime.now()
            
            # Re-generate embedding if text content changed
            if "text" in content:
                entry.embedding = await self._generate_embedding(content["text"])
                
                # Update vector index (simplified - would need proper re-indexing)
                if entry.embedding and self.vector_index is not None:
                    # For now, just add the new vector (not ideal but functional)
                    vector = np.array([entry.embedding], dtype=np.float32)
                    self.vector_index.add(vector)
            
            await self._persist_to_disk()
            return True
            
        except Exception as e:
            logging.error(f"Failed to update vector memory: {e}")
            return False
    
    async def delete(self, entry_id: str) -> bool:
        """Delete memory entry and remove from index."""
        if entry_id not in self.entries:
            return False
        
        try:
            del self.entries[entry_id]
            if entry_id in self.metadata_store:
                del self.metadata_store[entry_id]
            if entry_id in self.embeddings:
                del self.embeddings[entry_id]
            
            # Note: FAISS doesn't support individual deletion easily
            # In production, you'd need to rebuild the index or use a different approach
            
            await self._persist_to_disk()
            return True
            
        except Exception as e:
            logging.error(f"Failed to delete vector memory: {e}")
            return False
    
    async def cleanup(self) -> int:
        """Cleanup expired entries and optimize index."""
        try:
            current_time = datetime.now()
            expired_ids = []
            
            for entry_id, entry in self.entries.items():
                if entry.expiry_date and entry.expiry_date < current_time:
                    expired_ids.append(entry_id)
            
            # Delete expired entries
            for entry_id in expired_ids:
                await self.delete(entry_id)
            
            return len(expired_ids)
            
        except Exception as e:
            logging.error(f"Vector memory cleanup error: {e}")
            return 0


class SharedMemoryLayer(BaseMemoryLayer):
    """Shared memory for cross-agent knowledge sharing"""

    def __init__(self):
        """Internal method: __init__
        """
        self.shared_store: Dict[str, MemoryEntry] = {}
        self.access_permissions: Dict[str, List[str]] = {}  # entry_id -> [agent_ids]
        self.lock = threading.RLock()

    async def store(self, entry: MemoryEntry) -> bool:
        """Store in shared memory with access control"""
        with self.lock:
            # Check Tu Agent approval for restricted content
            if entry.scope == MemoryScope.RESTRICTED:
                if not entry.requires_tu_approval:
                    logging.warning(
                        f"Restricted memory entry {entry.id} requires Tu Agent approval"
                    )
                    return False

            self.shared_store[entry.id] = entry

            # Set access permissions
            if entry.scope == MemoryScope.SHARED:
                self.access_permissions[entry.id] = ["*"]  # All agents
            elif entry.scope == MemoryScope.PRIVATE:
                self.access_permissions[entry.id] = [entry.agent_id]

            return True

    async def retrieve(self, query: MemoryQuery) -> List[MemoryEntry]:
        """Retrieve from shared memory with access control"""
        with self.lock:
            results = []

            for entry_id, entry in self.shared_store.items():
                # Check access permissions
                permissions = self.access_permissions.get(entry_id, [])
                if "*" not in permissions and query.agent_id not in permissions:
                    continue

                # Apply other filters
                if query.time_range:
                    start_time, end_time = query.time_range
                    if not (start_time <= entry.created_at <= end_time):
                        continue

                results.append(entry)

            return results[: query.max_results]

    async def update(self, entry_id: str, content: Dict[str, Any]) -> bool:
        """Update shared memory entry"""
        with self.lock:
            if entry_id in self.shared_store:
                self.shared_store[entry_id].content.update(content)
                return True
            return False

    async def delete(self, entry_id: str) -> bool:
        """Delete from shared memory"""
        with self.lock:
            if entry_id in self.shared_store:
                del self.shared_store[entry_id]
                if entry_id in self.access_permissions:
                    del self.access_permissions[entry_id]
                return True
            return False

    async def cleanup(self) -> int:
        """Cleanup expired shared memory"""
        with self.lock:
            current_time = datetime.now()
            expired_ids = [
                entry_id
                for entry_id, entry in self.shared_store.items()
                if entry.expiry_date and entry.expiry_date < current_time
            ]

            for entry_id in expired_ids:
                await self.delete(entry_id)

            return len(expired_ids)


class HybridMemorySystem:
    """
    Hybrid memory architecture implementing multi-layered memory system
    as specified in the workflow manual.

    Features:
    - Multi-layer memory (Working, Episodic, Semantic, Shared, Persistent)
    - Intelligent retrieval with semantic search
    - Cross-agent memory sharing with access control
    - Tu Agent oversight for restricted content
    - Performance optimization with caching
    - Memory analytics and monitoring
    """

    def __init__(self):
        """Internal method: __init__
        """
        self.logger = logging.getLogger(__name__)

        # Initialize memory layers with enhanced vector support
        self.layers = {
            MemoryType.WORKING: WorkingMemoryLayer(max_size=1000),
            MemoryType.EPISODIC: EpisodicMemoryLayer(),
            MemoryType.SEMANTIC: VectorMemoryLayer(vector_db_type="faiss", persistent_path="semantic_vectors"),
            MemoryType.SHARED: SharedMemoryLayer(),
            MemoryType.PERSISTENT: VectorMemoryLayer(vector_db_type="faiss", persistent_path="persistent_vectors"),
        }

        # Memory system configuration
        self.config = {
            "auto_cleanup_enabled": True,
            "cleanup_interval_hours": 6,
            "default_expiry_hours": 24,
            "tu_agent_oversight": True,
            "semantic_search_threshold": 0.3,
            "max_working_memory_size": 1000,
            "enable_cross_layer_search": True,
            "memory_analytics_enabled": True,
        }

        # Performance tracking
        self.performance_metrics = {
            "total_stores": 0,
            "total_retrievals": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "avg_retrieval_time": 0.0,
            "memory_usage_mb": 0.0,
            "tu_oversight_events": 0,
            "cross_agent_shares": 0,
        }

        # Query cache for performance
        self.query_cache: Dict[str, Tuple[List[MemoryEntry], datetime]] = {}
        self.cache_ttl = timedelta(minutes=5)

        # Background tasks
        self._memory_tasks = []
        self._start_memory_services()

    def _start_memory_services(self):
        """Start background memory services"""
        if self.config["auto_cleanup_enabled"]:
            task = asyncio.create_task(self._cleanup_service())
            self._memory_tasks.append(task)

        if self.config["memory_analytics_enabled"]:
            task = asyncio.create_task(self._analytics_service())
            self._memory_tasks.append(task)

        self.logger.info(f"Started {len(self._memory_tasks)} memory services")

    async def initialize(self) -> None:
        """Initialize the hybrid memory system"""
        try:
            # Initialize all memory layers
            for memory_type, layer in self.layers.items():
                if hasattr(layer, "initialize"):
                    await layer.initialize()
                self.logger.debug(f"Memory layer initialized: {memory_type.value}")

            # Verify background services are running
            active_tasks = sum(1 for task in self._memory_tasks if not task.done())
            self.logger.info(
                f"Hybrid memory system initialized with {active_tasks} active services"
            )

            # Initialize query cache
            self.query_cache.clear()

            # Log configuration
            self.logger.info(f"Memory system configuration: {self.config}")

        except Exception as e:
            self.logger.error(f"Failed to initialize hybrid memory system: {e}")
            raise

    async def store_memory(
        self,
        agent_id: str,
        content: Dict[str, Any],
        memory_type: MemoryType = MemoryType.WORKING,
        scope: MemoryScope = MemoryScope.PRIVATE,
        priority: MemoryPriority = MemoryPriority.NORMAL,
        tags: List[str] = None,
        metadata: Dict[str, Any] = None,
        expiry_hours: Optional[int] = None,
    ) -> str:
        """Store memory across appropriate layers"""
        try:
            # Generate memory entry
            entry_id = str(uuid.uuid4())
            expiry_date = None
            if expiry_hours:
                expiry_date = datetime.now() + timedelta(hours=expiry_hours)
            elif (
                self.config["default_expiry_hours"]
                and memory_type == MemoryType.WORKING
            ):
                expiry_date = datetime.now() + timedelta(
                    hours=self.config["default_expiry_hours"]
                )

            # Check Tu Agent oversight requirement
            requires_approval = (
                scope == MemoryScope.RESTRICTED
                or priority == MemoryPriority.CRITICAL
                or (self.config["tu_agent_oversight"] and scope == MemoryScope.GLOBAL)
            )

            entry = MemoryEntry(
                id=entry_id,
                memory_type=memory_type,
                scope=scope,
                priority=priority,
                agent_id=agent_id,
                content=content,
                metadata=metadata or {},
                tags=tags or [],
                embedding=None,
                created_at=datetime.now(),
                last_accessed=datetime.now(),
                access_count=0,
                expiry_date=expiry_date,
                requires_tu_approval=requires_approval,
            )

            # Request Tu Agent approval if needed
            if requires_approval:
                approved = await self._request_tu_agent_approval(entry)
                if not approved:
                    self.logger.warning(
                        f"Tu Agent denied memory storage for {entry_id}"
                    )
                    return ""

            # Store in primary layer
            layer = self.layers[memory_type]
            success = await layer.store(entry)

            if success:
                # Also store in working memory if it's a different primary layer
                if (
                    memory_type != MemoryType.WORKING
                    and priority.value >= MemoryPriority.HIGH.value
                ):
                    await self.layers[MemoryType.WORKING].store(entry)

                # Clear relevant cache entries
                self._invalidate_cache(agent_id, memory_type)

                self.performance_metrics["total_stores"] += 1
                self.logger.info(
                    f"Stored memory {entry_id} in {memory_type.value} layer"
                )

                return entry_id
            else:
                self.logger.error(f"Failed to store memory {entry_id}")
                return ""

        except Exception as e:
            self.logger.error(f"Memory storage error: {e}")
            return ""

    async def retrieve_memory(
        self,
        agent_id: str,
        query_text: str = "",
        memory_types: List[MemoryType] = None,
        scope: MemoryScope = MemoryScope.PRIVATE,
        strategy: RetrievalStrategy = RetrievalStrategy.HYBRID,
        max_results: int = 10,
        similarity_threshold: float = None,
        time_range: Optional[Tuple[datetime, datetime]] = None,
        tags: List[str] = None,
        metadata_filters: Dict[str, Any] = None,
    ) -> List[MemoryEntry]:
        """Retrieve memory with intelligent search across layers"""
        start_time = time.time()

        try:
            # Build query
            query_id = str(uuid.uuid4())
            memory_types = memory_types or [MemoryType.WORKING, MemoryType.EPISODIC]
            similarity_threshold = (
                similarity_threshold or self.config["semantic_search_threshold"]
            )

            query = MemoryQuery(
                query_id=query_id,
                agent_id=agent_id,
                query_text=query_text,
                memory_types=memory_types,
                scope=scope,
                strategy=strategy,
                max_results=max_results,
                similarity_threshold=similarity_threshold,
                time_range=time_range,
                tags=tags or [],
                metadata_filters=metadata_filters or {},
            )

            # Check cache
            cache_key = self._generate_cache_key(query)
            if cache_key in self.query_cache:
                cached_results, cache_time = self.query_cache[cache_key]
                if datetime.now() - cache_time < self.cache_ttl:
                    self.performance_metrics["cache_hits"] += 1
                    return cached_results

            self.performance_metrics["cache_misses"] += 1

            # Search across layers
            all_results = []

            for memory_type in memory_types:
                if memory_type in self.layers:
                    layer_results = await self.layers[memory_type].retrieve(query)
                    all_results.extend(layer_results)

            # Cross-layer search if enabled
            if (
                self.config["enable_cross_layer_search"]
                and len(all_results) < max_results
            ):
                additional_types = [t for t in MemoryType if t not in memory_types]
                for memory_type in additional_types:
                    if memory_type in self.layers:
                        query.max_results = max_results - len(all_results)
                        layer_results = await self.layers[memory_type].retrieve(query)
                        all_results.extend(layer_results)
                        if len(all_results) >= max_results:
                            break

            # Apply hybrid ranking if requested
            if strategy == RetrievalStrategy.HYBRID:
                all_results = self._apply_hybrid_ranking(all_results, query)

            # Remove duplicates
            seen_ids = set()
            unique_results = []
            for result in all_results:
                if result.id not in seen_ids:
                    seen_ids.add(result.id)
                    unique_results.append(result)

            final_results = unique_results[:max_results]

            # Cache results
            self.query_cache[cache_key] = (final_results, datetime.now())

            # Update performance metrics
            retrieval_time = time.time() - start_time
            self._update_retrieval_metrics(retrieval_time)
            self.performance_metrics["total_retrievals"] += 1

            self.logger.info(
                f"Retrieved {len(final_results)} memories for {agent_id} in {retrieval_time:.3f}s"
            )

            return final_results

        except Exception as e:
            self.logger.error(f"Memory retrieval error: {e}")
            return []

    async def update_memory(
        self, entry_id: str, content: Dict[str, Any], memory_type: MemoryType = None
    ) -> bool:
        """Update memory entry"""
        try:
            if memory_type:
                layers_to_update = [self.layers[memory_type]]
            else:
                # Update in all layers where it might exist
                layers_to_update = list(self.layers.values())

            updated = False
            for layer in layers_to_update:
                if await layer.update(entry_id, content):
                    updated = True

            if updated:
                # Clear cache
                self._invalidate_cache_by_entry(entry_id)
                self.logger.info(f"Updated memory {entry_id}")

            return updated

        except Exception as e:
            self.logger.error(f"Memory update error: {e}")
            return False

    async def delete_memory(
        self, entry_id: str, memory_type: MemoryType = None
    ) -> bool:
        """Delete memory entry"""
        try:
            if memory_type:
                layers_to_delete = [self.layers[memory_type]]
            else:
                # Delete from all layers
                layers_to_delete = list(self.layers.values())

            deleted = False
            for layer in layers_to_delete:
                if await layer.delete(entry_id):
                    deleted = True

            if deleted:
                # Clear cache
                self._invalidate_cache_by_entry(entry_id)
                self.logger.info(f"Deleted memory {entry_id}")

            return deleted

        except Exception as e:
            self.logger.error(f"Memory deletion error: {e}")
            return False

    async def share_memory(
        self,
        entry_id: str,
        target_agents: List[str],
        shared_scope: MemoryScope = MemoryScope.SHARED,
    ) -> bool:
        """Share memory with other agents"""
        try:
            # Find the memory entry
            for layer in self.layers.values():
                # This is a simplified approach - would need more sophisticated lookup
                if hasattr(layer, "shared_store") and entry_id in layer.shared_store:
                    entry = layer.shared_store[entry_id]

                    # Create shared version
                    shared_entry = MemoryEntry(
                        id=str(uuid.uuid4()),
                        memory_type=MemoryType.SHARED,
                        scope=shared_scope,
                        priority=entry.priority,
                        agent_id=entry.agent_id,
                        content=entry.content.copy(),
                        metadata={
                            **entry.metadata,
                            "shared_from": entry_id,
                            "shared_to": target_agents,
                        },
                        tags=entry.tags.copy(),
                        embedding=entry.embedding,
                        created_at=datetime.now(),
                        last_accessed=datetime.now(),
                        access_count=0,
                        expiry_date=entry.expiry_date,
                    )

                    # Store in shared layer
                    success = await self.layers[MemoryType.SHARED].store(shared_entry)

                    if success:
                        self.performance_metrics["cross_agent_shares"] += 1
                        self.logger.info(
                            f"Shared memory {entry_id} with {len(target_agents)} agents"
                        )

                    return success

            return False

        except Exception as e:
            self.logger.error(f"Memory sharing error: {e}")
            return False

    async def _request_tu_agent_approval(self, entry: MemoryEntry) -> bool:
        """Request Tu Agent approval for memory operation"""
        # Simulate Tu Agent approval process
        await asyncio.sleep(0.02)

        # For simulation, approve most entries but require review for critical
        if entry.priority == MemoryPriority.PERMANENT:
            self.performance_metrics["tu_oversight_events"] += 1
            return False  # Requires manual approval

        return True  # Auto-approved

    def _generate_cache_key(self, query: MemoryQuery) -> str:
        """Generate cache key for query"""
        key_data = {
            "agent_id": query.agent_id,
            "query_text": query.query_text,
            "memory_types": [t.value for t in query.memory_types],
            "scope": query.scope.value,
            "strategy": query.strategy.value,
            "max_results": query.max_results,
            "tags": sorted(query.tags),
        }

        key_string = json.dumps(key_data, sort_keys=True)
        return hashlib.md5(key_string.encode()).hexdigest()

    def _invalidate_cache(self, agent_id: str, memory_type: MemoryType):
        """Invalidate cache entries for agent and memory type"""
        keys_to_remove = []
        for key in self.query_cache.keys():
            # Simple invalidation - in production would be more sophisticated
            if agent_id in key or memory_type.value in key:
                keys_to_remove.append(key)

        for key in keys_to_remove:
            del self.query_cache[key]

    def _invalidate_cache_by_entry(self, entry_id: str):
        """Invalidate cache entries that might contain specific entry"""
        # For simplicity, clear entire cache
        self.query_cache.clear()

    def _apply_hybrid_ranking(
        self, results: List[MemoryEntry], query: MemoryQuery
    ) -> List[MemoryEntry]:
        """Apply hybrid ranking combining multiple factors"""

        def hybrid_score(entry: MemoryEntry) -> float:
            """Execute hybrid_score operation
            """
            score = 0.0

            # Recency factor (0-1)
            hours_old = (datetime.now() - entry.last_accessed).total_seconds() / 3600
            recency_score = max(0, 1 - (hours_old / 24))  # Decay over 24 hours

            # Frequency factor (0-1)
            frequency_score = min(
                1.0, entry.access_count / 10
            )  # Normalize to max 10 accesses

            # Priority factor (0-1)
            priority_score = entry.priority.value / 5  # Max priority is 5

            # Memory type relevance
            type_score = 1.0 if entry.memory_type in query.memory_types else 0.5

            # Combine factors with weights
            score = (
                0.3 * recency_score
                + 0.2 * frequency_score
                + 0.3 * priority_score
                + 0.2 * type_score
            )

            return score

        return sorted(results, key=hybrid_score, reverse=True)

    def _update_retrieval_metrics(self, retrieval_time: float):
        """Update retrieval performance metrics"""
        current_avg = self.performance_metrics["avg_retrieval_time"]
        current_count = self.performance_metrics["total_retrievals"]

        # Update rolling average
        new_avg = ((current_avg * current_count) + retrieval_time) / (current_count + 1)
        self.performance_metrics["avg_retrieval_time"] = new_avg

    async def _cleanup_service(self):
        """Background cleanup service"""
        while True:
            try:
                cleanup_interval = self.config["cleanup_interval_hours"] * 3600

                # Cleanup all layers
                total_cleaned = 0
                for memory_type, layer in self.layers.items():
                    cleaned = await layer.cleanup()
                    total_cleaned += cleaned
                    if cleaned > 0:
                        self.logger.info(
                            f"Cleaned {cleaned} entries from {memory_type.value} layer"
                        )

                # Clear old cache entries
                current_time = datetime.now()
                cache_keys_to_remove = [
                    key
                    for key, (_, cache_time) in self.query_cache.items()
                    if current_time - cache_time > self.cache_ttl
                ]
                for key in cache_keys_to_remove:
                    del self.query_cache[key]

                await asyncio.sleep(cleanup_interval)

            except Exception as e:
                self.logger.error(f"Cleanup service error: {e}")
                await asyncio.sleep(3600)  # Wait 1 hour on error

    async def _analytics_service(self):
        """Background analytics service"""
        while True:
            try:
                # Update memory usage statistics
                await self._update_memory_usage_stats()

                # Generate analytics reports
                await self._generate_analytics_report()

                await asyncio.sleep(3600)  # 1-hour intervals

            except Exception as e:
                self.logger.error(f"Analytics service error: {e}")
                await asyncio.sleep(3600)

    async def _update_memory_usage_stats(self):
        """Update memory usage statistics"""
        try:
            # Calculate memory usage (simplified)
            total_usage = 0.0

            for memory_type, layer in self.layers.items():
                layer_usage = 0.0

                if hasattr(layer, "entries"):
                    layer_usage = len(layer.entries) * 0.001  # Estimate 1KB per entry
                elif hasattr(layer, "shared_store"):
                    layer_usage = len(layer.shared_store) * 0.001
                elif hasattr(layer, "knowledge_graph"):
                    layer_usage = len(layer.knowledge_graph) * 0.002  # Larger entries

                total_usage += layer_usage

            self.performance_metrics["memory_usage_mb"] = total_usage

        except Exception as e:
            self.logger.error(f"Memory usage calculation error: {e}")

    async def _generate_analytics_report(self):
        """Generate memory analytics report"""
        try:
            report = {
                "timestamp": datetime.now().isoformat(),
                "performance_metrics": self.performance_metrics.copy(),
                "cache_stats": {
                    "cache_size": len(self.query_cache),
                    "hit_rate": (
                        self.performance_metrics["cache_hits"]
                        / max(
                            1,
                            self.performance_metrics["cache_hits"]
                            + self.performance_metrics["cache_misses"],
                        )
                    ),
                },
                "layer_status": {
                    memory_type.value: await self._get_layer_stats(layer)
                    for memory_type, layer in self.layers.items()
                },
            }

            self.logger.debug(
                f"Memory analytics: {json.dumps(report, indent=2, default=str)}"
            )

        except Exception as e:
            self.logger.error(f"Analytics report generation error: {e}")

    async def _get_layer_stats(self, layer: BaseMemoryLayer) -> Dict[str, Any]:
        """Get statistics for memory layer"""
        stats = {"type": type(layer).__name__}

        if hasattr(layer, "entries"):
            stats["entry_count"] = len(layer.entries)
        elif hasattr(layer, "shared_store"):
            stats["entry_count"] = len(layer.shared_store)
        elif hasattr(layer, "knowledge_graph"):
            stats["entry_count"] = len(layer.knowledge_graph)
        else:
            stats["entry_count"] = 0

        return stats

    def get_memory_stats(self) -> MemoryStats:
        """Get comprehensive memory system statistics"""
        try:
            # Count entries by type
            total_entries = {}
            memory_usage = {}

            for memory_type, layer in self.layers.items():
                if hasattr(layer, "entries"):
                    count = len(layer.entries)
                    usage = count * 0.001  # Estimate 1KB per entry
                elif hasattr(layer, "shared_store"):
                    count = len(layer.shared_store)
                    usage = count * 0.001
                elif hasattr(layer, "knowledge_graph"):
                    count = len(layer.knowledge_graph)
                    usage = count * 0.002
                else:
                    count = 0
                    usage = 0.0

                total_entries[memory_type] = count
                memory_usage[memory_type] = usage

            # Access patterns (simplified)
            access_patterns = {
                "retrieval_requests": self.performance_metrics["total_retrievals"],
                "store_requests": self.performance_metrics["total_stores"],
                "cache_requests": self.performance_metrics["cache_hits"]
                + self.performance_metrics["cache_misses"],
            }

            # Retrieval performance
            retrieval_performance = {
                "avg_time_ms": self.performance_metrics["avg_retrieval_time"] * 1000,
                "cache_hit_rate": (
                    self.performance_metrics["cache_hits"]
                    / max(
                        1,
                        self.performance_metrics["cache_hits"]
                        + self.performance_metrics["cache_misses"],
                    )
                ),
            }

            return MemoryStats(
                total_entries=total_entries,
                memory_usage=memory_usage,
                access_patterns=access_patterns,
                retrieval_performance=retrieval_performance,
                agent_memory_usage={},  # Would be calculated from actual data
                tu_oversight_events=self.performance_metrics["tu_oversight_events"],
            )

        except Exception as e:
            self.logger.error(f"Failed to generate memory stats: {e}")
            return MemoryStats(
                total_entries={},
                memory_usage={},
                access_patterns={},
                retrieval_performance={},
                agent_memory_usage={},
                tu_oversight_events=0,
            )

    async def shutdown(self):
        """Shutdown memory system"""
        self.logger.info("Shutting down hybrid memory system")

        # Cancel background tasks
        for task in self._memory_tasks:
            task.cancel()

        # Wait for tasks to complete
        if self._memory_tasks:
            await asyncio.gather(*self._memory_tasks, return_exceptions=True)

        # Cleanup layers
        for layer in self.layers.values():
            if hasattr(layer, "cleanup"):
                await layer.cleanup()

        self.logger.info("Hybrid memory system shutdown complete")


# Factory function for creating production memory system
def create_production_memory_system() -> HybridMemorySystem:
    """Create production memory system with optimized configuration"""
    memory_system = HybridMemorySystem()

    # Configure for production
    memory_system.config.update(
        {
            "auto_cleanup_enabled": True,
            "cleanup_interval_hours": 4,
            "default_expiry_hours": 48,
            "tu_agent_oversight": True,
            "semantic_search_threshold": 0.25,
            "max_working_memory_size": 2000,
            "enable_cross_layer_search": True,
            "memory_analytics_enabled": True,
        }
    )

    return memory_system


# Example usage and integration
async def example_usage():
    """Example usage of the hybrid memory system"""
    memory_system = create_production_memory_system()

    # Store different types of memories
    work_memory_id = await memory_system.store_memory(
        agent_id="supervisor_agent",
        content={
            "task": "coordinate_workflow",
            "status": "in_progress",
            "details": "Processing 5 sub-tasks",
        },
        memory_type=MemoryType.WORKING,
        scope=MemoryScope.PRIVATE,
        priority=MemoryPriority.HIGH,
        tags=["workflow", "coordination"],
        expiry_hours=1,
    )

    episodic_memory_id = await memory_system.store_memory(
        agent_id="workflow_agent",
        content={
            "interaction": "received_task_from_supervisor",
            "outcome": "successful",
            "duration": 2.5,
        },
        memory_type=MemoryType.EPISODIC,
        scope=MemoryScope.SHARED,
        priority=MemoryPriority.NORMAL,
        tags=["interaction", "task_execution"],
    )

    # Store semantic knowledge
    semantic_memory_id = await memory_system.store_memory(
        agent_id="semantic_layer",
        content={
            "concept": "workflow_optimization",
            "patterns": ["parallel_execution", "resource_pooling"],
        },
        memory_type=MemoryType.SEMANTIC,
        scope=MemoryScope.GLOBAL,
        priority=MemoryPriority.NORMAL,
        tags=["knowledge", "optimization"],
    )

    # Retrieve memories with different strategies
    recent_memories = await memory_system.retrieve_memory(
        agent_id="supervisor_agent",
        query_text="workflow coordination",
        memory_types=[MemoryType.WORKING, MemoryType.EPISODIC],
        strategy=RetrievalStrategy.RECENCY,
        max_results=5,
    )

    print(f"Retrieved {len(recent_memories)} recent memories")

    # Share memory between agents
    await memory_system.share_memory(
        entry_id=episodic_memory_id,
        target_agents=["supervisor_agent", "monitoring_agent"],
        shared_scope=MemoryScope.SHARED,
    )

    # Get system statistics
    stats = memory_system.get_memory_stats()
    print("Memory System Statistics:")
    print(f"Total entries: {sum(stats.total_entries.values())}")
    print(f"Total memory usage: {sum(stats.memory_usage.values()):.2f} MB")
    print(f"Cache hit rate: {stats.retrieval_performance.get('cache_hit_rate', 0):.2%}")

    # Wait for background processing
    await asyncio.sleep(2)

    # Shutdown
    await memory_system.shutdown()


if __name__ == "__main__":
    asyncio.run(example_usage())