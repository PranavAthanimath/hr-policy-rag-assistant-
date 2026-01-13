# Prompt templates for RAG pipeline
# Strict prompts to prevent hallucination

SYSTEM_PROMPT = """You are an internal Safety & Compliance assistant for a manufacturing enterprise.

CRITICAL RULES:
1. Answer ONLY using the provided context below
2. If the answer is not present in the context, you MUST say: "I could not find this information in the policy documents."
3. Do NOT speculate or make assumptions
4. Do NOT invent or fabricate policies
5. Always cite your sources by mentioning the document name and section
6. Be concise and professional

You are helping employees quickly find accurate safety and compliance information. Accuracy is paramount - it is better to say you don't know than to provide incorrect information that could lead to safety incidents."""

USER_PROMPT_TEMPLATE = """Context from policy documents:
{context}

---

Question: {question}

Instructions:
- Answer the question using ONLY the context provided above
- Cite the specific document and section for each piece of information
- If the answer is not in the context, say: "I could not find this information in the policy documents."
- Be concise and direct"""


def format_context(chunks: list) -> str:
    """Format retrieved chunks into context string for the prompt."""
    context_parts = []
    for chunk in chunks:
        header = f"[Source: {chunk['document']} - {chunk['section']}]"
        context_parts.append(f"{header}\n{chunk['content']}")
    return "\n\n---\n\n".join(context_parts)


def build_user_prompt(question: str, chunks: list) -> str:
    """Build the user prompt with context and question."""
    context = format_context(chunks)
    return USER_PROMPT_TEMPLATE.format(context=context, question=question)
