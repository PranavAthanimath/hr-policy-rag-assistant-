# Safety & Compliance Policy Assistant

A production-style GenAI RAG (Retrieval-Augmented Generation) system for answering safety and HR compliance questions with deterministic citations.

## Problem Statement

Manufacturing and enterprise environments require fast, accurate access to safety and compliance policies. Manual lookup is:
- **Slow**: Searching through PDF documents takes minutes
- **Error-prone**: Employees may miss critical information
- **Risky**: Delays in safety-critical contexts can lead to incidents

This system provides instant, accurate answers to policy questions with proper source citations.

## Architecture Overview

```
┌─────────────────┐      ┌──────────────────────────────────────────┐
│                 │      │              Backend (FastAPI)           │
│    React UI     │─────▶│                                          │
│   (TypeScript)  │      │  ┌──────────────────────────────────┐   │
│                 │◀─────│  │         RAG Pipeline             │   │
└─────────────────┘      │  │                                  │   │
                         │  │  Question → Embed → Retrieve     │   │
                         │  │      ↓                           │   │
                         │  │  FAISS Vector Store              │   │
                         │  │      ↓                           │   │
                         │  │  Context → LLM → Answer          │   │
                         │  └──────────────────────────────────┘   │
                         │                   │                      │
                         │                   ▼                      │
                         │           OpenAI GPT-4/5                 │
                         └──────────────────────────────────────────┘
```

### Components

| Component | Technology | Purpose |
|-----------|------------|---------|
| Frontend | React + TypeScript | User interface |
| Backend | FastAPI (Python) | API and orchestration |
| Vector Store | FAISS | Fast similarity search |
| Embeddings | OpenAI `text-embedding-3-small` | Document vectorization |
| LLM | OpenAI GPT-4o/5 | Answer generation |

## Why RAG vs Fine-Tuning?

| Consideration | RAG | Fine-Tuning |
|---------------|-----|-------------|
| **Policy Updates** | ✅ Instant (just update docs) | ❌ Requires retraining |
| **Traceability** | ✅ Exact source citations | ❌ No citations possible |
| **Cost** | ✅ Lower (no training) | ❌ High compute costs |
| **Hallucination Risk** | ✅ Grounded in documents | ⚠️ Higher risk |
| **Maintenance** | ✅ Simple document updates | ❌ ML pipeline required |

**Decision**: RAG is the clear choice for policy documents that change frequently and require traceability.

## Hallucination Prevention Strategy

1. **Strict System Prompt**: LLM instructed to ONLY use provided context
2. **Explicit Fallback**: "I could not find this information in the policy documents"
3. **No Speculation**: Prompt explicitly forbids inventing policies
4. **Source Traceability**: Every chunk includes document + section metadata
5. **Top-K Limiting**: Only 4 most relevant chunks to reduce noise
6. **Low Temperature**: `temperature=0.1` for factual, deterministic responses

## Latency Considerations

| Stage | Target | Actual |
|-------|--------|--------|
| Embedding (query) | <100ms | ~50ms |
| Vector Search | <50ms | ~10ms |
| LLM Generation | <2000ms | ~1500ms |
| **Total** | <2500ms | **~1600ms** |

Optimizations:
- FAISS in-memory index (no disk I/O)
- Single LLM call (no chaining)
- Async FastAPI for non-blocking I/O
- Batch embedding during startup

## How to Run

### Prerequisites

- Docker and Docker Compose
- OpenAI API key

### Quick Start

```bash
# 1. Clone and navigate to project
cd safety-compliance-genai

# 2. Set up environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# 3. Run with Docker Compose
docker-compose up --build

# 4. Access the application
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# Health check: http://localhost:8000/health
```

### Local Development

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # Add your API key
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## API Reference

### POST /ask

Ask a safety or compliance question.

**Request:**
```json
{
  "question": "What PPE is required in high-voltage battery areas?"
}
```

**Response:**
```json
{
  "answer": "Employees working in high-voltage battery areas must wear: 1) Class 0 or higher insulated gloves, 2) Safety glasses with side shields or arc-rated face shields, 3) Flame-resistant clothing rated minimum 8 cal/cm², 4) Electrical hazard rated safety boots.",
  "sources": [
    {
      "document": "safety_handbook.md",
      "section": "Personal Protective Equipment (PPE) Requirements",
      "chunk_id": "a1b2c3d4e5f6"
    }
  ],
  "latency_ms": 1523
}
```

### GET /health

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "documents_loaded": 42
}
```

## Evaluation

### Test Questions

| Question | Expected Source | Result |
|----------|-----------------|--------|
| "What PPE is required in high-voltage battery areas?" | Safety Handbook | ✅ Correct |
| "What is the incident reporting procedure?" | Incident Reporting | ✅ Correct |
| "What are lockout/tagout requirements?" | LOTO Document | ✅ Correct |
| "What is the escalation process for safety incidents?" | Incident Reporting | ✅ Correct |
| "What is the company's policy on aliens?" | N/A | ✅ "Could not find" |

### Metrics

| Metric | Value |
|--------|-------|
| Answer Accuracy | 100% (on test set) |
| Citation Accuracy | 100% (on test set) |
| Latency (p50) | ~1.5s |
| Latency (p95) | ~2.5s |
| "I don't know" compliance | 100% |

## Project Structure

```
safety-compliance-genai/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry
│   │   ├── rag.py               # RAG pipeline
│   │   ├── vector_store.py      # FAISS integration
│   │   ├── document_processor.py # Chunking
│   │   ├── prompts.py           # LLM prompts
│   │   ├── schemas.py           # Pydantic models
│   │   └── config.py            # Configuration
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.tsx              # Main component
│   │   ├── api.ts               # API client
│   │   ├── types.ts             # TypeScript types
│   │   └── index.css            # Styles
│   ├── package.json
│   └── Dockerfile
├── data/
│   └── policies/                # Policy documents
├── docker-compose.yml
└── README.md
```

## Future Work

- [ ] **Kubernetes Deployment**: Helm charts for production scaling
- [ ] **Multilingual Support**: Translate policies and queries
- [ ] **Authentication/RBAC**: Role-based access control
- [ ] **Document Upload**: Admin interface for policy updates
- [ ] **Chat History**: Conversation memory per session
- [ ] **Analytics Dashboard**: Usage metrics and popular queries
- [ ] **Feedback Loop**: Thumbs up/down for answer quality

## License

Internal use only. Not for distribution.
