# Tests for Pydantic schemas
import pytest
from pydantic import ValidationError

from app.schemas import AskRequest, AskResponse, Source, HealthResponse


class TestAskRequest:
    """Tests for AskRequest schema."""

    def test_valid_request(self):
        """Test creating valid request."""
        request = AskRequest(question="What is the PPE policy?")
        assert request.question == "What is the PPE policy?"

    def test_empty_question_rejected(self):
        """Test that empty question is rejected."""
        with pytest.raises(ValidationError):
            AskRequest(question="")

    def test_question_too_long_rejected(self):
        """Test that question exceeding max length is rejected."""
        long_question = "a" * 1001
        with pytest.raises(ValidationError):
            AskRequest(question=long_question)

    def test_question_at_max_length(self):
        """Test question at exactly max length is accepted."""
        question = "a" * 1000
        request = AskRequest(question=question)
        assert len(request.question) == 1000


class TestSource:
    """Tests for Source schema."""

    def test_valid_source(self):
        """Test creating valid source."""
        source = Source(
            document="safety_handbook.md",
            section="PPE Requirements",
            chunk_id="abc123"
        )
        assert source.document == "safety_handbook.md"
        assert source.section == "PPE Requirements"
        assert source.chunk_id == "abc123"

    def test_source_serialization(self):
        """Test source serializes to dict correctly."""
        source = Source(
            document="doc.md",
            section="Section",
            chunk_id="id123"
        )
        data = source.model_dump()
        assert data["document"] == "doc.md"
        assert data["section"] == "Section"
        assert data["chunk_id"] == "id123"


class TestAskResponse:
    """Tests for AskResponse schema."""

    def test_valid_response(self):
        """Test creating valid response."""
        response = AskResponse(
            answer="The answer is...",
            sources=[
                Source(document="doc.md", section="Sec", chunk_id="id1")
            ],
            latency_ms=150
        )
        assert response.answer == "The answer is..."
        assert len(response.sources) == 1
        assert response.latency_ms == 150

    def test_response_with_empty_sources(self):
        """Test response with no sources."""
        response = AskResponse(
            answer="Could not find information.",
            sources=[],
            latency_ms=100
        )
        assert response.sources == []

    def test_response_serialization(self):
        """Test response serializes to JSON-compatible dict."""
        response = AskResponse(
            answer="Answer text",
            sources=[
                Source(document="doc.md", section="Sec", chunk_id="id")
            ],
            latency_ms=200
        )
        data = response.model_dump()

        assert "answer" in data
        assert "sources" in data
        assert "latency_ms" in data
        assert isinstance(data["sources"], list)


class TestHealthResponse:
    """Tests for HealthResponse schema."""

    def test_default_values(self):
        """Test health response with default values."""
        health = HealthResponse()
        assert health.status == "healthy"
        assert health.documents_loaded == 0

    def test_custom_values(self):
        """Test health response with custom values."""
        health = HealthResponse(status="healthy", documents_loaded=42)
        assert health.documents_loaded == 42
