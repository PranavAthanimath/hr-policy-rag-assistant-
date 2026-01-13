# Tests for FastAPI endpoints
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

# We need to mock the vector store and OpenAI before importing the app
# to prevent actual API calls during testing


@pytest.fixture
def mock_vector_store():
    """Mock vector store that returns sample chunks."""
    mock_store = MagicMock()
    mock_store.document_count = 42
    mock_store.search.return_value = [
        {
            "document": "safety_handbook.md",
            "section": "PPE Requirements",
            "content": "Employees must wear insulated gloves.",
            "chunk_id": "test123",
            "score": 0.95
        }
    ]
    return mock_store


@pytest.fixture
def mock_rag_pipeline(mock_vector_store):
    """Mock RAG pipeline."""
    from app.schemas import AskResponse, Source

    mock_pipeline = MagicMock()
    mock_pipeline.ask.return_value = AskResponse(
        answer="Employees must wear insulated gloves and protective eyewear.",
        sources=[
            Source(
                document="safety_handbook.md",
                section="PPE Requirements",
                chunk_id="test123"
            )
        ],
        latency_ms=150
    )
    return mock_pipeline


@pytest.fixture
def test_client(mock_vector_store, mock_rag_pipeline):
    """Create test client with mocked dependencies."""
    with patch('app.main.get_vector_store') as mock_get_vs, \
            patch('app.main.get_rag_pipeline') as mock_get_rag, \
            patch('app.main.load_all_documents') as mock_load:

        mock_get_vs.return_value = mock_vector_store
        mock_get_rag.return_value = mock_rag_pipeline
        mock_load.return_value = []

        from app.main import app
        client = TestClient(app)
        yield client


class TestHealthEndpoint:
    """Tests for /health endpoint."""

    def test_health_returns_200(self, test_client):
        """Test health endpoint returns 200."""
        response = test_client.get("/health")
        assert response.status_code == 200

    def test_health_returns_status(self, test_client):
        """Test health endpoint returns status field."""
        response = test_client.get("/health")
        data = response.json()

        assert "status" in data
        assert data["status"] == "healthy"

    def test_health_returns_document_count(self, test_client):
        """Test health endpoint returns document count."""
        response = test_client.get("/health")
        data = response.json()

        assert "documents_loaded" in data
        assert isinstance(data["documents_loaded"], int)


class TestRootEndpoint:
    """Tests for root endpoint."""

    def test_root_returns_200(self, test_client):
        """Test root endpoint returns 200."""
        response = test_client.get("/")
        assert response.status_code == 200

    def test_root_returns_api_info(self, test_client):
        """Test root endpoint returns API information."""
        response = test_client.get("/")
        data = response.json()

        assert "name" in data
        assert "version" in data
        assert "endpoints" in data


class TestAskEndpoint:
    """Tests for /ask endpoint."""

    def test_ask_returns_200(self, test_client):
        """Test ask endpoint returns 200 for valid request."""
        response = test_client.post(
            "/ask",
            json={"question": "What PPE is required?"}
        )
        assert response.status_code == 200

    def test_ask_returns_answer(self, test_client):
        """Test ask endpoint returns answer in response."""
        response = test_client.post(
            "/ask",
            json={"question": "What PPE is required?"}
        )
        data = response.json()

        assert "answer" in data
        assert len(data["answer"]) > 0

    def test_ask_returns_sources(self, test_client):
        """Test ask endpoint returns sources."""
        response = test_client.post(
            "/ask",
            json={"question": "What PPE is required?"}
        )
        data = response.json()

        assert "sources" in data
        assert isinstance(data["sources"], list)

    def test_ask_returns_latency(self, test_client):
        """Test ask endpoint returns latency measurement."""
        response = test_client.post(
            "/ask",
            json={"question": "What PPE is required?"}
        )
        data = response.json()

        assert "latency_ms" in data
        assert isinstance(data["latency_ms"], int)

    def test_ask_rejects_empty_question(self, test_client):
        """Test ask endpoint rejects empty question."""
        response = test_client.post(
            "/ask",
            json={"question": ""}
        )
        assert response.status_code == 422  # Validation error

    def test_ask_rejects_missing_question(self, test_client):
        """Test ask endpoint rejects missing question field."""
        response = test_client.post(
            "/ask",
            json={}
        )
        assert response.status_code == 422

    def test_ask_source_has_required_fields(self, test_client):
        """Test that sources have document, section, and chunk_id."""
        response = test_client.post(
            "/ask",
            json={"question": "What PPE is required?"}
        )
        data = response.json()

        if data["sources"]:
            source = data["sources"][0]
            assert "document" in source
            assert "section" in source
            assert "chunk_id" in source
