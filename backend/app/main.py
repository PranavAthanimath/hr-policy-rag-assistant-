# FastAPI main application
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .schemas import AskRequest, AskResponse, HealthResponse
from .document_processor import load_all_documents
from .vector_store import get_vector_store
from .rag import get_rag_pipeline


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup/shutdown events."""
    # Startup: Load documents into vector store
    print("Starting Safety & Compliance Policy Assistant...")

    # Determine the correct path for policies
    # When running from backend directory, data is at ../data/policies
    # When running from project root, data is at data/policies
    policies_dir = os.environ.get("POLICIES_DIR", "data/policies")

    # Try multiple paths
    possible_paths = [
        policies_dir,
        os.path.join(os.path.dirname(__file__),
                     "..", "..", "data", "policies"),
        "../data/policies",
        "../../data/policies"
    ]

    actual_path = None
    for path in possible_paths:
        if os.path.exists(path):
            actual_path = path
            break

    if actual_path:
        print(f"Loading documents from: {actual_path}")
        chunks = load_all_documents(actual_path)

        if chunks:
            vector_store = get_vector_store()
            vector_store.add_documents(chunks)
            print(f"Vector store initialized with {len(chunks)} chunks")
        else:
            print("Warning: No documents found to load")
    else:
        print(f"Warning: Could not find policies directory")

    yield

    # Shutdown
    print("Shutting down...")


# Create FastAPI app
app = FastAPI(
    title="Safety & Compliance Policy Assistant",
    description="GenAI RAG system for answering safety and HR compliance questions",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    vector_store = get_vector_store()
    return HealthResponse(
        status="healthy",
        documents_loaded=vector_store.document_count
    )


@app.post("/ask", response_model=AskResponse)
async def ask_question(request: AskRequest):
    """
    Answer a safety or compliance question using RAG.

    Returns the answer with source citations and latency measurement.
    """
    try:
        pipeline = get_rag_pipeline()
        response = pipeline.ask(request.question)
        return response
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing question: {str(e)}"
        )


@app.post("/ask/stream")
async def ask_question_stream(request: AskRequest):
    """
    Stream an answer to a safety or compliance question using SSE.

    Returns Server-Sent Events with:
    - 'sources' event: Citations from policy documents
    - 'token' events: Answer text chunks as they're generated
    - 'done' event: Completion with latency measurement
    """
    try:
        pipeline = get_rag_pipeline()
        return StreamingResponse(
            pipeline.ask_stream(request.question),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",  # Disable nginx buffering
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing question: {str(e)}"
        )


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Tesla HR Policy Assistant",
        "version": "1.0.0",
        "endpoints": {
            "POST /ask": "Ask an HR or compliance question",
            "POST /ask/stream": "Ask with streaming response (SSE)",
            "GET /health": "Health check",
            "GET /dashboard": "Get evaluation results",
            "POST /evaluate": "Run RAG evaluation"
        }
    }


@app.get("/dashboard")
async def get_dashboard():
    """Get latest evaluation results for dashboard."""
    import json
    import os

    # Try to find results.json in evaluation directory
    possible_paths = [
        "evaluation/results.json",
        "../evaluation/results.json",
        os.path.join(os.path.dirname(__file__), "..",
                     "..", "evaluation", "results.json")
    ]

    for path in possible_paths:
        if os.path.exists(path):
            with open(path, 'r') as f:
                return json.load(f)

    raise HTTPException(status_code=404, detail="No evaluation results found")


@app.post("/evaluate")
async def run_evaluation():
    """Run RAG evaluation and return results."""
    import sys
    import os

    # Add evaluation directory to path
    eval_dir = os.path.join(os.path.dirname(
        __file__), "..", "..", "evaluation")
    sys.path.insert(0, eval_dir)

    try:
        from evaluate import RAGEvaluator
        evaluator = RAGEvaluator(api_url="http://localhost:8001")
        report = evaluator.run_evaluation()
        evaluator.save_report(os.path.join(eval_dir, "results.json"))
        return report
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Evaluation failed: {str(e)}")
