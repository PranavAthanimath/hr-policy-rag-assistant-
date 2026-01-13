# Pytest configuration and shared fixtures
import pytest
import os
import sys

# IMPORTANT: Set mock environment variables BEFORE any app imports
# This prevents Pydantic Settings from failing on missing API keys
os.environ.setdefault("OPENAI_API_KEY", "test-key-for-testing-only")


# Add backend to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


@pytest.fixture
def sample_chunks():
    """Sample document chunks for testing."""
    return [
        {
            "document": "safety_handbook.md",
            "section": "PPE Requirements",
            "content": "Employees must wear insulated gloves and protective eyewear in high-voltage areas.",
            "chunk_id": "test_chunk_001"
        },
        {
            "document": "safety_handbook.md",
            "section": "Emergency Procedures",
            "content": "In case of fire, activate the nearest alarm and evacuate immediately.",
            "chunk_id": "test_chunk_002"
        },
        {
            "document": "incident_reporting.md",
            "section": "Reporting Process",
            "content": "All incidents must be reported to your supervisor within 1 hour.",
            "chunk_id": "test_chunk_003"
        },
    ]


@pytest.fixture
def sample_question():
    """Sample question for testing."""
    return "What PPE is required in high-voltage areas?"


@pytest.fixture
def mock_openai_response():
    """Mock OpenAI API response."""
    class MockChoice:
        class MockMessage:
            content = "Based on the policy documents, employees must wear insulated gloves and protective eyewear. Source: safety_handbook.md - PPE Requirements"
        message = MockMessage()

    class MockResponse:
        choices = [MockChoice()]

    return MockResponse()


@pytest.fixture
def mock_embedding():
    """Mock embedding vector (1536 dimensions)."""
    import numpy as np
    # Return normalized random vector
    vec = np.random.randn(1536).astype(np.float32)
    return vec / np.linalg.norm(vec)


@pytest.fixture
def mock_embeddings_response(mock_embedding):
    """Mock OpenAI embeddings response."""
    class MockData:
        def __init__(self, embedding):
            self.embedding = embedding.tolist()

    class MockResponse:
        def __init__(self, embedding):
            self.data = [MockData(embedding)]

    return MockResponse(mock_embedding)


@pytest.fixture(autouse=True)
def reset_singletons():
    """Reset any global singletons between tests."""
    yield
    # Clear cached settings
    from app.config import get_settings
    get_settings.cache_clear()
