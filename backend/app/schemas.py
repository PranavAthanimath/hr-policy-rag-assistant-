# Pydantic schemas for API request/response
from pydantic import BaseModel, Field
from typing import List, Optional


class AskRequest(BaseModel):
    """Request model for the /ask endpoint."""
    question: str = Field(
        ...,
        description="The safety or compliance question to answer",
        min_length=1,
        max_length=1000,
        examples=["What PPE is required in high-voltage battery areas?"]
    )


class Source(BaseModel):
    """Source citation for an answer."""
    document: str = Field(..., description="Source document name")
    section: str = Field(..., description="Section title within the document")
    chunk_id: str = Field(..., description="Unique identifier for the chunk")


class TokenUsage(BaseModel):
    """Token usage statistics for a response."""
    prompt_tokens: int = Field(..., description="Number of tokens in the prompt")
    completion_tokens: int = Field(..., description="Number of tokens in the completion")
    total_tokens: int = Field(..., description="Total tokens used")


class AskResponse(BaseModel):
    """Response model for the /ask endpoint."""
    answer: str = Field(...,
                        description="The generated answer based on retrieved context")
    sources: List[Source] = Field(
        default_factory=list,
        description="List of source citations"
    )
    latency_ms: int = Field(...,
                            description="Total response time in milliseconds")
    token_usage: Optional[TokenUsage] = Field(
        default=None,
        description="Token usage statistics"
    )


class HealthResponse(BaseModel):
    """Response model for health check endpoint."""
    status: str = "healthy"
    documents_loaded: int = 0
