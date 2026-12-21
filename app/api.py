"""FastAPI backend: metrics from the gold layer + RAG question answering."""
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app import pipeline
from app.rag import Retriever, ask

ROOT = Path(__file__).resolve().parent.parent
app = FastAPI(title="Medallion Lakehouse + RAG", version="1.0.0")
_retriever: Retriever | None = None


def retriever() -> Retriever:
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever


class Question(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    path = ROOT / "data" / "gold" / "summary.json"
    if not path.exists():
        raise HTTPException(503, "pipeline has not run yet: python -m app.pipeline")
    return json.loads(path.read_text(encoding="utf-8"))


@app.post("/pipeline/run")
def run_pipeline():
    global _retriever
    summary = pipeline.run()
    _retriever = None  # reload gold chunks
    return {"total_orders": summary["total_orders"],
            "total_revenue": summary["total_revenue"],
            "quality_passed": summary["quality"]["passed"]}


@app.post("/ask")
def ask_question(q: Question):
    if not q.question.strip():
        raise HTTPException(422, "question is empty")
    return ask(q.question, retriever())


app.mount("/", StaticFiles(directory=ROOT / "docs", html=True), name="ui")
