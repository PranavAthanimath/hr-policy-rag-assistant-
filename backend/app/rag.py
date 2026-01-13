# RAG pipeline orchestration
import time
import json
from typing import List, AsyncGenerator, Tuple, Optional
import httpx
from openai import OpenAI

from .config import get_settings
from .schemas import AskResponse, Source, TokenUsage
from .prompts import SYSTEM_PROMPT, build_user_prompt
from .vector_store import get_vector_store


class RAGPipeline:
    """Retrieval-Augmented Generation pipeline for answering questions."""

    def __init__(self):
        self.settings = get_settings()
        # Use custom httpx client to avoid Docker Desktop proxy issues
        http_client = httpx.Client()
        self.client = OpenAI(
            api_key=self.settings.openai_api_key,
            http_client=http_client
        )
        self.vector_store = get_vector_store()

    def _retrieve_context(self, question: str) -> List[dict]:
        """Retrieve relevant chunks from vector store."""
        return self.vector_store.search(question, top_k=self.settings.top_k)

    def _generate_answer(self, question: str, chunks: List[dict]) -> Tuple[str, Optional[TokenUsage]]:
        """Generate answer using LLM with retrieved context."""
        if not chunks:
            return "I could not find this information in the policy documents.", None

        user_prompt = build_user_prompt(question, chunks)

        response = self.client.chat.completions.create(
            model=self.settings.openai_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,  # Low temperature for factual responses
            max_tokens=1000
        )

        # Extract token usage
        token_usage = None
        if response.usage:
            token_usage = TokenUsage(
                prompt_tokens=response.usage.prompt_tokens,
                completion_tokens=response.usage.completion_tokens,
                total_tokens=response.usage.total_tokens
            )

        return response.choices[0].message.content, token_usage

    def _extract_sources(self, chunks: List[dict]) -> List[Source]:
        """Extract source citations from retrieved chunks."""
        sources = []
        seen = set()

        for chunk in chunks:
            # Create unique key to avoid duplicate sources
            key = (chunk['document'], chunk['section'])
            if key in seen:
                continue
            seen.add(key)

            sources.append(Source(
                document=chunk['document'],
                section=chunk['section'],
                chunk_id=chunk['chunk_id']
            ))

        return sources

    def ask(self, question: str) -> AskResponse:
        """
        Process a question through the RAG pipeline.

        Returns an AskResponse with answer, sources, latency, and token usage.
        """
        start_time = time.time()

        # Step 1: Retrieve relevant chunks
        chunks = self._retrieve_context(question)

        # Step 2: Generate answer with LLM
        answer, token_usage = self._generate_answer(question, chunks)

        # Step 3: Extract sources
        sources = self._extract_sources(chunks)

        # Calculate latency
        latency_ms = int((time.time() - start_time) * 1000)

        return AskResponse(
            answer=answer,
            sources=sources,
            latency_ms=latency_ms,
            token_usage=token_usage
        )

    async def ask_stream(self, question: str) -> AsyncGenerator[str, None]:
        """
        Stream a response through the RAG pipeline using SSE.

        Yields SSE-formatted events:
        - 'token' events with answer chunks
        - 'sources' event with citation data
        - 'done' event when complete (includes token usage)
        """
        start_time = time.time()

        # Step 1: Retrieve relevant chunks (not streamed)
        chunks = self._retrieve_context(question)
        sources = self._extract_sources(chunks)

        # Send sources first so frontend can display them
        yield f"event: sources\ndata: {json.dumps([s.model_dump() for s in sources])}\n\n"

        if not chunks:
            yield f"event: token\ndata: {json.dumps({'content': 'I could not find this information in the policy documents.'})}\n\n"
            yield f"event: done\ndata: {json.dumps({'latency_ms': int((time.time() - start_time) * 1000)})}\n\n"
            return

        # Step 2: Stream LLM response
        user_prompt = build_user_prompt(question, chunks)

        stream = self.client.chat.completions.create(
            model=self.settings.openai_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,
            max_tokens=1000,
            stream=True,  # Enable streaming
            stream_options={"include_usage": True}  # Include token usage in stream
        )

        # Yield each token as it arrives and track usage
        token_usage = None
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                yield f"event: token\ndata: {json.dumps({'content': content})}\n\n"
            # Capture token usage from the final chunk
            if chunk.usage:
                token_usage = {
                    "prompt_tokens": chunk.usage.prompt_tokens,
                    "completion_tokens": chunk.usage.completion_tokens,
                    "total_tokens": chunk.usage.total_tokens
                }

        # Send completion event with latency and token usage
        latency_ms = int((time.time() - start_time) * 1000)
        done_data = {'latency_ms': latency_ms}
        if token_usage:
            done_data['token_usage'] = token_usage
        yield f"event: done\ndata: {json.dumps(done_data)}\n\n"


# Global pipeline instance
_pipeline: RAGPipeline = None


def get_rag_pipeline() -> RAGPipeline:
    """Get or create the global RAG pipeline instance."""
    global _pipeline
    if _pipeline is None:
        _pipeline = RAGPipeline()
    return _pipeline
