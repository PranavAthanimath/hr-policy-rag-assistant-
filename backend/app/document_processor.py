# Document processor for chunking policy documents
import os
import re
import hashlib
from pathlib import Path
from typing import List, Dict
import tiktoken

from .config import get_settings


def count_tokens(text: str, model: str = "gpt-4") -> int:
    """Count the number of tokens in a text string."""
    try:
        encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
    return len(encoding.encode(text))


def generate_chunk_id(document: str, section: str, chunk_index: int) -> str:
    """Generate a unique chunk ID based on document, section, and index."""
    content = f"{document}:{section}:{chunk_index}"
    return hashlib.md5(content.encode()).hexdigest()[:12]


def parse_markdown_sections(content: str, document_name: str) -> List[Dict]:
    """Parse markdown content into sections based on headers."""
    sections = []
    current_section = "Introduction"
    current_content = []

    lines = content.split('\n')

    for line in lines:
        # Match markdown headers (## or ###)
        header_match = re.match(r'^#{1,3}\s+(.+)$', line)
        if header_match:
            # Save previous section if it has content
            if current_content:
                sections.append({
                    'document': document_name,
                    'section': current_section,
                    'content': '\n'.join(current_content).strip()
                })
            current_section = header_match.group(1).strip()
            current_content = []
        else:
            current_content.append(line)

    # Add the last section
    if current_content:
        sections.append({
            'document': document_name,
            'section': current_section,
            'content': '\n'.join(current_content).strip()
        })

    return sections


def chunk_text(
    text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50
) -> List[str]:
    """Split text into overlapping chunks based on token count."""
    try:
        encoding = tiktoken.encoding_for_model("gpt-4")
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")

    tokens = encoding.encode(text)
    chunks = []

    start = 0
    while start < len(tokens):
        end = min(start + chunk_size, len(tokens))
        chunk_tokens = tokens[start:end]
        chunk_text = encoding.decode(chunk_tokens)
        chunks.append(chunk_text)

        # Move start position with overlap
        start = end - chunk_overlap if end < len(tokens) else len(tokens)

    return chunks


def process_document(file_path: Path, settings=None) -> List[Dict]:
    """Process a single document into chunks with metadata."""
    if settings is None:
        settings = get_settings()

    document_name = file_path.name

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Parse into sections
    sections = parse_markdown_sections(content, document_name)

    # Chunk each section
    all_chunks = []
    for section in sections:
        if not section['content'].strip():
            continue

        text_chunks = chunk_text(
            section['content'],
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap
        )

        for idx, chunk_content in enumerate(text_chunks):
            chunk_id = generate_chunk_id(
                section['document'],
                section['section'],
                idx
            )
            all_chunks.append({
                'document': section['document'],
                'section': section['section'],
                'content': chunk_content,
                'chunk_id': chunk_id
            })

    return all_chunks


def load_all_documents(policies_dir: str = None) -> List[Dict]:
    """Load and process all markdown documents from the policies directory."""
    if policies_dir is None:
        settings = get_settings()
        policies_dir = settings.policies_dir

    policies_path = Path(policies_dir)

    if not policies_path.exists():
        print(f"Warning: Policies directory not found: {policies_path}")
        return []

    all_chunks = []

    # Process all markdown files
    for file_path in policies_path.glob("*.md"):
        print(f"Processing: {file_path.name}")
        chunks = process_document(file_path)
        all_chunks.extend(chunks)
        print(f"  -> {len(chunks)} chunks created")

    print(f"Total chunks loaded: {len(all_chunks)}")
    return all_chunks
