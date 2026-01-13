# Backend configuration
from pydantic_settings import BaseSettings
from functools import lru_cache
from pathlib import Path


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # OpenAI Configuration
    openai_api_key: str
    openai_model: str = "gpt-4o"  # Fallback if GPT-5 not available
    openai_embedding_model: str = "text-embedding-3-small"
    
    # RAG Configuration
    chunk_size: int = 500  # tokens
    chunk_overlap: int = 50  # tokens
    top_k: int = 4  # number of chunks to retrieve
    
    # Paths
    policies_dir: str = "data/policies"
    
    class Config:
        # Look for .env in project root (parent of backend/)
        env_file = str(Path(__file__).resolve().parent.parent.parent / ".env")
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
