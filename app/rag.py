"""RAG over gold-layer summaries + company docs.

Default retrieval is TF-IDF (stdlib, free, offline) and answers are extractive
with citations. Set OPENAI_API_KEY to get an LLM-written answer grounded in
the same retrieved chunks; retrieval and citations stay identical.
"""
from __future__ import annotations

import json
import math
import os
import re
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STOP = set("the a an and or of to in is are was were for on with by at from as it this that".split())


def _tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP and len(t) > 2]


def load_chunks() -> list[dict]:
    chunks = []
    for md in sorted((ROOT / "data" / "seed" / "docs").glob("*.md")):
        for para in md.read_text(encoding="utf-8").split("\n\n"):
            text = para.strip().lstrip("# ").strip()
            if len(text) > 40:  # skip heading-only chunks
                chunks.append({"source": md.name, "text": text})
    summary_path = ROOT / "data" / "gold" / "summary.json"
    if summary_path.exists():
        s = json.loads(summary_path.read_text(encoding="utf-8"))
        chunks.append({"source": "gold/summary.json", "text":
                       f"Total orders {s['total_orders']}, completed {s['completed_orders']}, "
                       f"total revenue {s['total_revenue']}, return rate {s['return_rate_pct']} percent."})
        for row in s["revenue_by_category"]:
            chunks.append({"source": "gold/revenue_by_category", "text":
                           f"Category {row['name']}: {row['orders']} orders, {row['units']} units, "
                           f"revenue {row['revenue']}, {row['returns']} returns."})
        for row in s["revenue_by_region"]:
            chunks.append({"source": "gold/revenue_by_region", "text":
                           f"Region {row['name']}: {row['orders']} orders, revenue {row['revenue']}, "
                           f"{row['returns']} returns."})
    return chunks


class Retriever:
    def __init__(self, chunks: list[dict] | None = None):
        self.chunks = chunks if chunks is not None else load_chunks()
        self.tf = [Counter(_tokens(c["text"])) for c in self.chunks]
        df = Counter(t for counts in self.tf for t in counts)
        n = max(len(self.chunks), 1)
        self.idf = {t: math.log((n + 1) / (c + 1)) + 1 for t, c in df.items()}

    def search(self, query: str, k: int = 3) -> list[dict]:
        q = Counter(_tokens(query))
        scored = []
        for chunk, counts in zip(self.chunks, self.tf):
            score = sum(q[t] * counts.get(t, 0) * self.idf.get(t, 1.0) ** 2 for t in q)
            if chunk["source"].startswith("gold/") and q.keys() & {
                    "revenue", "category", "region", "orders", "sales", "highest", "top"}:
                score *= 2  # metric questions should land on gold data, not docs
            if score > 0:
                scored.append({**chunk, "score": round(score, 3)})
        return sorted(scored, key=lambda c: -c["score"])[:k]


def _llm_answer(question: str, hits: list[dict]) -> str | None:
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        return None
    context = "\n".join(f"[{i+1}] ({h['source']}) {h['text']}" for i, h in enumerate(hits))
    body = json.dumps({
        "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        "messages": [
            {"role": "system", "content": "Answer only from the context. Cite sources like [1]."},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ],
    }).encode()
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions", data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)["choices"][0]["message"]["content"]
    except Exception:
        return None  # fall back to extractive answer, never fail the request


def ask(question: str, retriever: Retriever | None = None) -> dict:
    hits = (retriever or Retriever()).search(question)
    if not hits:
        return {"answer": "No matching information in the knowledge base.",
                "citations": [], "mode": "extractive"}
    llm = _llm_answer(question, hits)
    answer = llm or " ".join(f"{h['text']} [{i+1}]" for i, h in enumerate(hits))
    return {"answer": answer, "mode": "llm" if llm else "extractive",
            "citations": [{"n": i + 1, "source": h["source"], "score": h["score"]}
                          for i, h in enumerate(hits)]}
