# Tests for prompt templates
import pytest

from app.prompts import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE, format_context, build_user_prompt


class TestSystemPrompt:
    """Tests for system prompt."""

    def test_system_prompt_exists(self):
        """Test that system prompt is defined."""
        assert SYSTEM_PROMPT is not None
        assert len(SYSTEM_PROMPT) > 100

    def test_system_prompt_has_key_instructions(self):
        """Test that system prompt contains key anti-hallucination phrases."""
        prompt_lower = SYSTEM_PROMPT.lower()

        assert "context" in prompt_lower
        assert "cite" in prompt_lower or "source" in prompt_lower
        assert "not" in prompt_lower  # For "do not speculate"

    def test_system_prompt_has_fallback_instruction(self):
        """Test that system prompt instructs to say 'I don't know'."""
        assert "could not find" in SYSTEM_PROMPT.lower(
        ) or "don't know" in SYSTEM_PROMPT.lower()


class TestUserPromptTemplate:
    """Tests for user prompt template."""

    def test_template_has_placeholders(self):
        """Test that template has required placeholders."""
        assert "{context}" in USER_PROMPT_TEMPLATE
        assert "{question}" in USER_PROMPT_TEMPLATE

    def test_template_has_instructions(self):
        """Test that template includes instructions."""
        template_lower = USER_PROMPT_TEMPLATE.lower()
        assert "answer" in template_lower
        assert "cite" in template_lower or "source" in template_lower


class TestFormatContext:
    """Tests for context formatting function."""

    def test_format_single_chunk(self):
        """Test formatting a single chunk."""
        chunks = [
            {
                "document": "doc.md",
                "section": "Section One",
                "content": "This is the content."
            }
        ]
        result = format_context(chunks)

        assert "doc.md" in result
        assert "Section One" in result
        assert "This is the content." in result

    def test_format_multiple_chunks(self):
        """Test formatting multiple chunks."""
        chunks = [
            {"document": "doc1.md", "section": "Sec1", "content": "Content 1"},
            {"document": "doc2.md", "section": "Sec2", "content": "Content 2"},
        ]
        result = format_context(chunks)

        assert "doc1.md" in result
        assert "doc2.md" in result
        assert "Content 1" in result
        assert "Content 2" in result

    def test_format_empty_chunks(self):
        """Test formatting empty chunk list."""
        result = format_context([])
        assert result == ""


class TestBuildUserPrompt:
    """Tests for building complete user prompt."""

    def test_build_prompt_includes_question(self):
        """Test that built prompt includes the question."""
        question = "What is the PPE policy?"
        chunks = [{"document": "doc.md", "section": "Sec", "content": "Content"}]

        prompt = build_user_prompt(question, chunks)

        assert question in prompt

    def test_build_prompt_includes_context(self):
        """Test that built prompt includes formatted context."""
        question = "Test question"
        chunks = [{"document": "safety.md",
                   "section": "PPE", "content": "Wear gloves"}]

        prompt = build_user_prompt(question, chunks)

        assert "safety.md" in prompt
        assert "Wear gloves" in prompt

    def test_build_prompt_has_proper_structure(self):
        """Test that built prompt has proper structure."""
        question = "Test?"
        chunks = [{"document": "doc.md", "section": "Sec", "content": "Content"}]

        prompt = build_user_prompt(question, chunks)

        # Should have context before question
        context_pos = prompt.lower().find("context")
        question_pos = prompt.find(question)

        assert context_pos < question_pos
