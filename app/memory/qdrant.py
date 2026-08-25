"""Qdrant Long-Term Semantic Vector Memory for JARVIS."""

from __future__ import annotations

import atexit
import hashlib
import math
import os
from pathlib import Path
from typing import Any, Dict, List, Optional
from app.config import get_config


class QdrantMemory:
    """Semantic vector memory layer using Qdrant for technical knowledge retrieval."""

    def __init__(self) -> None:
        self.config = get_config()
        self.client: Optional[Any] = None
        self.collection_name = self.config.memory.qdrant.collection_name
        self.vector_size = self.config.memory.qdrant.vector_size
        self._init_qdrant()
        atexit.register(self.close)

    def close(self) -> None:
        """Cleanly close Qdrant client connection."""
        if self.client is not None:
            try:
                self.client.close()
            except Exception:
                pass
            self.client = None

    def _init_qdrant(self) -> None:
        """Initialize Qdrant client with local or server backend."""
        try:
            from qdrant_client import QdrantClient
            from qdrant_client.models import Distance, VectorParams

            storage_path = Path(self.config.memory.qdrant.storage_path)
            storage_path.mkdir(parents=True, exist_ok=True)

            # Try local embedded storage first
            try:
                self.client = QdrantClient(path=str(storage_path.resolve()))
            except Exception:
                # Fallback to in-memory instance
                self.client = QdrantClient(location=":memory:")

            # Ensure collection exists
            collections = self.client.get_collections().collections
            names = [c.name for c in collections]
            if self.collection_name not in names:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(size=self.vector_size, distance=Distance.COSINE),
                )
        except Exception:
            self.client = None

    def store_memory(
        self,
        memory_id: str,
        text: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Embed and store memory record in Qdrant."""
        if not self.client:
            return False

        try:
            from qdrant_client.models import PointStruct

            vector = self._embed_text(text)
            meta = metadata or {}
            meta["text"] = text

            point_id = int(hashlib.md5(memory_id.encode("utf-8")).hexdigest()[:8], 16)

            self.client.upsert(
                collection_name=self.collection_name,
                points=[
                    PointStruct(
                        id=point_id,
                        vector=vector,
                        payload=meta,
                    )
                ],
            )
            return True
        except Exception:
            return False

    def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search semantic memories matching query."""
        if not self.client:
            return []

        try:
            query_vector = self._embed_text(query)
            # Use query_points or search
            try:
                hits = self.client.search(
                    collection_name=self.collection_name,
                    query_vector=query_vector,
                    limit=limit,
                )
            except AttributeError:
                # Newer qdrant-client might use query_points
                response = self.client.query_points(
                    collection_name=self.collection_name,
                    query=query_vector,
                    limit=limit,
                )
                hits = response.points

            results = []
            for hit in hits:
                results.append({
                    "score": hit.score if hasattr(hit, "score") else 1.0,
                    "payload": hit.payload if hasattr(hit, "payload") else {},
                    "text": hit.payload.get("text", "") if hasattr(hit, "payload") and hit.payload else "",
                })
            return results
        except Exception:
            return []

    def _embed_text(self, text: str) -> List[float]:
        """Generate deterministic dense vector embedding (with OpenAI support or deterministic hashing)."""
        cfg = self.config
        if cfg.openai_api_key:
            try:
                from langchain_openai import OpenAIEmbeddings
                embedder = OpenAIEmbeddings(api_key=cfg.openai_api_key)
                vec = embedder.embed_query(text)
                if len(vec) == self.vector_size:
                    return vec
                elif len(vec) > self.vector_size:
                    return vec[:self.vector_size]
            except Exception:
                pass

        # High-entropy deterministic pseudo-embedding (normalized unit vector of dimension vector_size)
        vec = [0.0] * self.vector_size
        words = text.lower().split()
        for idx, word in enumerate(words):
            h = int(hashlib.sha256(word.encode("utf-8")).hexdigest(), 16)
            pos = h % self.vector_size
            val = ((h >> 8) % 1000) / 500.0 - 1.0
            vec[pos] += val * (1.0 / (1.0 + idx * 0.05))

        # Normalize vector
        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0:
            vec = [x / norm for x in vec]
        else:
            vec[0] = 1.0
        return vec
