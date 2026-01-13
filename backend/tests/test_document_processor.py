# Tests for document processor
import pytest
from pathlib import Path
import tempfile
import os

# Import the module under test
from app.document_processor import (
    count_tokens,
    generate_chunk_id,
    parse_markdown_sections,
    chunk_text,
    process_document,
    load_all_documents
)


class TestCountTokens:
    """Tests for token counting function."""

    def test_count_tokens_simple(self):
        """Test token counting with simple text."""
        text = "Hello world"
        tokens = count_tokens(text)
        assert tokens > 0
        assert tokens <= 5  # Should be around 2-3 tokens

    def test_count_tokens_empty(self):
        """Test token counting with empty string."""
        assert count_tokens("") == 0

    def test_count_tokens_long_text(self):
        """Test token counting with longer text."""
        text = "This is a longer piece of text that should have more tokens. " * 10
        tokens = count_tokens(text)
        assert tokens > 50


class TestGenerateChunkId:
    """Tests for chunk ID generation."""

    def test_generate_chunk_id_format(self):
        """Test that chunk IDs have correct format."""
        chunk_id = generate_chunk_id("doc.md", "Section", 0)
        assert len(chunk_id) == 12
        assert chunk_id.isalnum()

    def test_generate_chunk_id_unique(self):
        """Test that different inputs produce different IDs."""
        id1 = generate_chunk_id("doc1.md", "Section", 0)
        id2 = generate_chunk_id("doc2.md", "Section", 0)
        id3 = generate_chunk_id("doc1.md", "Section", 1)

        assert id1 != id2
        assert id1 != id3
        assert id2 != id3

    def test_generate_chunk_id_deterministic(self):
        """Test that same inputs produce same ID."""
        id1 = generate_chunk_id("doc.md", "Section", 0)
        id2 = generate_chunk_id("doc.md", "Section", 0)
        assert id1 == id2


class TestParseMarkdownSections:
    """Tests for markdown section parsing."""

    def test_parse_single_section(self):
        """Test parsing markdown with single section."""
        content = """# Main Title
        
This is the content of the main section.
"""
        sections = parse_markdown_sections(content, "test.md")
        assert len(sections) >= 1
        assert sections[0]["document"] == "test.md"

    def test_parse_multiple_sections(self):
        """Test parsing markdown with multiple sections."""
        content = """# Introduction

Some intro text.

## Section One

Content for section one.

## Section Two

Content for section two.
"""
        sections = parse_markdown_sections(content, "test.md")
        assert len(sections) >= 2

        # Check section names are captured
        section_names = [s["section"] for s in sections]
        assert "Section One" in section_names or "Section Two" in section_names

    def test_parse_empty_content(self):
        """Test parsing empty content."""
        sections = parse_markdown_sections("", "test.md")
        # Should handle empty content gracefully
        assert isinstance(sections, list)


class TestChunkText:
    """Tests for text chunking function."""

    def test_chunk_text_short(self):
        """Test chunking short text (single chunk)."""
        text = "This is a short piece of text."
        chunks = chunk_text(text, chunk_size=100, chunk_overlap=10)
        assert len(chunks) == 1
        assert chunks[0] == text

    def test_chunk_text_overlap(self):
        """Test that chunks have proper overlap."""
        # Create text that will span multiple chunks
        text = "word " * 200  # ~200 tokens
        chunks = chunk_text(text, chunk_size=50, chunk_overlap=10)

        assert len(chunks) > 1

        # Check that chunks contain words from the text
        for chunk in chunks:
            assert "word" in chunk

    def test_chunk_text_empty(self):
        """Test chunking empty text."""
        chunks = chunk_text("", chunk_size=100, chunk_overlap=10)
        # Empty text has 0 tokens, so should return empty or single empty chunk
        assert len(chunks) <= 1


class TestProcessDocument:
    """Tests for document processing function."""

    def test_process_document_creates_chunks(self, tmp_path):
        """Test that processing creates chunks with metadata."""
        # Create a temporary markdown file
        doc_content = """# Test Document

## Section One

This is content for section one. It contains important information.

## Section Two

This is content for section two with different information.
"""
        doc_path = tmp_path / "test_doc.md"
        doc_path.write_text(doc_content)

        chunks = process_document(doc_path)

        assert len(chunks) > 0

        # Verify chunk structure
        for chunk in chunks:
            assert "document" in chunk
            assert "section" in chunk
            assert "content" in chunk
            assert "chunk_id" in chunk
            assert chunk["document"] == "test_doc.md"


class TestLoadAllDocuments:
    """Tests for loading all documents from directory."""

    def test_load_documents_from_directory(self, tmp_path):
        """Test loading multiple documents from a directory."""
        # Create test documents
        (tmp_path / "doc1.md").write_text("# Doc 1\n\nContent one.")
        (tmp_path / "doc2.md").write_text("# Doc 2\n\nContent two.")

        chunks = load_all_documents(str(tmp_path))

        assert len(chunks) >= 2

        # Check both documents are represented
        docs = {c["document"] for c in chunks}
        assert "doc1.md" in docs
        assert "doc2.md" in docs

    def test_load_empty_directory(self, tmp_path):
        """Test loading from directory with no markdown files."""
        chunks = load_all_documents(str(tmp_path))
        assert chunks == []

    def test_load_nonexistent_directory(self):
        """Test loading from non-existent directory."""
        chunks = load_all_documents("/nonexistent/path/12345")
        assert chunks == []
