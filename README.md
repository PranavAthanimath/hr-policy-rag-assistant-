# HR Policy RAG Assistant

A production-ready **Retrieval-Augmented Generation (RAG)** system for answering HR policy questions. Built with FastAPI, React, and OpenAI embeddings.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![TypeScript](https://img.shields.io/badge/TypeScript-5.0+-blue?logo=typescript)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green?logo=fastapi)
![React](https://img.shields.io/badge/React-18+-61DAFB?logo=react)
![License](https://img.shields.io/badge/License-MIT-yellow)

## 🎯 Features

- **RAG Pipeline** - Semantic search with FAISS vector store + GPT-4 generation
- **Streaming Responses** - Real-time SSE streaming for better UX
- **Multilingual Support** - English and German HR documents
- **Evaluation Dashboard** - Built-in quality metrics (70% pass rate, 100% citation accuracy)
- **Production Ready** - Docker, health checks, structured logging

## 🏗️ Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   React     │────▶│   FastAPI   │────▶│   OpenAI    │
│  Frontend   │◀────│   Backend   │◀────│  GPT-4/Ada  │
└─────────────┘     └──────┬──────┘     └─────────────┘
                           │
                    ┌──────▼──────┐
                    │    FAISS    │
                    │ Vector Store│
                    └─────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- OpenAI API key

### Setup

```bash
# Clone
git clone https://github.com/PranavAthanimath/hr-policy-rag-assistant-.git
cd hr-policy-rag-assistant-

# Backend
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
echo "OPENAI_API_KEY=your-key" > .env
uvicorn app.main:app --port 8001

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

## 📊 Evaluation

Run the evaluation suite to test RAG quality:

```bash
python evaluation/evaluate.py
```

**Current Metrics:**
| Metric | Score |
|--------|-------|
| Pass Rate | 70% (7/10) |
| Keyword Accuracy | 57% |
| Citation Accuracy | 100% |
| Avg Latency | 2.3s |

## 📁 Project Structure

```
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI app + endpoints
│   │   ├── rag.py           # RAG pipeline
│   │   ├── vector_store.py  # FAISS embeddings
│   │   └── document_processor.py
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── App.tsx          # Main chat UI
│   │   └── Dashboard.tsx    # Evaluation metrics
├── evaluation/
│   └── evaluate.py          # RAG evaluation framework
└── data/policies/           # HR documents (EN + DE)
```

## 🔧 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/ask` | Ask a question (sync) |
| POST | `/ask/stream` | Ask with SSE streaming |
| GET | `/health` | Health check |
| GET | `/dashboard` | Evaluation results |

## 🐳 Docker

```bash
docker-compose up --build
```

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

Built for demonstrating RAG systems in enterprise HR applications.
