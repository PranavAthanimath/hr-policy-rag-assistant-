# FAISS vector store for document retrieval
import numpy as np
from typing import List, Dict, Optional
import faiss
import httpx
from openai import OpenAI

from .config import get_settings


class VectorStore:
    """FAISS-based vector store for document chunks."""

    def __init__(self):
        self.settings = get_settings()
        # Use custom httpx client to avoid Docker Desktop proxy issues
        http_client = httpx.Client()
        self.client = OpenAI(
            api_key=self.settings.openai_api_key,
            http_client=http_client
        )
        self.index: Optional[faiss.IndexFlatIP] = None
        self.chunks: List[Dict] = []
        self.dimension = 1536  # text-embedding-3-small dimension

    def _get_embedding(self, text: str) -> np.ndarray:
        """Get embedding for a single text using OpenAI."""
        response = self.client.embeddings.create(
            model=self.settings.openai_embedding_model,
            input=text
        )
        embedding = np.array(response.data[0].embedding, dtype=np.float32)
        # Normalize for cosine similarity (IndexFlatIP uses inner product)
        embedding = embedding / np.linalg.norm(embedding)
        return embedding

    def _get_embeddings_batch(self, texts: List[str]) -> np.ndarray:
        """Get embeddings for multiple texts in a batch."""
        response = self.client.embeddings.create(
            model=self.settings.openai_embedding_model,
            input=texts
        )
        embeddings = np.array(
            [item.embedding for item in response.data],
            dtype=np.float32
        )
        # Normalize each embedding
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        embeddings = embeddings / norms
        return embeddings

    def add_documents(self, chunks: List[Dict]) -> None:
        """Add document chunks to the vector store."""
        if not chunks:
            print("No chunks to add")
            return

        self.chunks = chunks

        # Extract text content for embedding
        texts = [chunk['content'] for chunk in chunks]

        # Get embeddings in batches to avoid rate limits
        batch_size = 100
        all_embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            print(
                f"Embedding batch {i//batch_size + 1}/{(len(texts) + batch_size - 1)//batch_size}")
            embeddings = self._get_embeddings_batch(batch)
            all_embeddings.append(embeddings)

        embeddings_matrix = np.vstack(all_embeddings)

        # Create FAISS index (using inner product for cosine similarity with normalized vectors)
        self.dimension = embeddings_matrix.shape[1]
        self.index = faiss.IndexFlatIP(self.dimension)
        self.index.add(embeddings_matrix)

        print(f"Added {len(chunks)} chunks to vector store")

    def search(self, query: str, top_k: int = None) -> List[Dict]:
        """Search for relevant chunks given a query."""
        if self.index is None or len(self.chunks) == 0:
            return []

        if top_k is None:
            top_k = self.settings.top_k

        # Get query embedding
        query_embedding = self._get_embedding(query)
        query_embedding = query_embedding.reshape(1, -1)

        # Search FAISS index
        scores, indices = self.index.search(query_embedding, top_k)

        # Build results with scores
        results = []
        seen_chunk_ids = set()

        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.chunks):
                continue

            chunk = self.chunks[idx]

            # Deduplicate by chunk_id
            if chunk['chunk_id'] in seen_chunk_ids:
                continue
            seen_chunk_ids.add(chunk['chunk_id'])

            results.append({
                **chunk,
                'score': float(score)
            })

        return results

    @property
    def document_count(self) -> int:
        """Return the number of chunks in the store."""
        return len(self.chunks)


# Global vector store instance
_vector_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    """Get or create the global vector store instance."""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store
