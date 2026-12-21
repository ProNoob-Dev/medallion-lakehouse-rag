# Medallion Lakehouse + Enterprise RAG

[![CI](https://github.com/ProNoob-Dev/medallion-lakehouse-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/ProNoob-Dev/medallion-lakehouse-rag/actions/workflows/ci.yml)
[![Lakehouse pipeline](https://github.com/ProNoob-Dev/medallion-lakehouse-rag/actions/workflows/pipeline.yml/badge.svg)](https://github.com/ProNoob-Dev/medallion-lakehouse-rag/actions/workflows/pipeline.yml)

A Data + AI project that **runs on GitHub itself**: a medallion (bronze → silver → gold)
ETL pipeline over e-commerce orders, refreshed daily by GitHub Actions, with a RAG
knowledge base answering questions over the gold layer and company docs — with citations.
No paid API key needed anywhere.

**Live demo:** https://pronoob-dev.github.io/medallion-lakehouse-rag/

![Animated flow: bronze to silver to gold to RAG to ask](docs/flow.svg)

![Demo](docs/banner.svg)

## Architecture

```mermaid
flowchart LR
    A[data/seed/orders.csv<br/>+ company docs] --> B[Bronze<br/>raw + lineage metadata]
    B --> C[Silver<br/>clean · dedupe · validate<br/>bad rows quarantined]
    C --> D[Gold<br/>revenue by category /<br/>region / month · Parquet]
    D --> E[RAG<br/>TF-IDF retrieval<br/>answers with citations]
    D --> F[FastAPI<br/>/metrics · /ask]
    G[GitHub Actions<br/>daily 08:00 IST] -.runs pipeline,<br/>commits gold.-> B
    D -.demo.json.-> H[GitHub Pages demo]
```

## What it does

- **Bronze** — lands raw orders untouched, stamped with source, ingest time and row hash.
- **Silver** — types, trims, deduplicates and validates. Bad rows (duplicate id, unknown
  status, negative quantity — the seed data has 3 on purpose) go to a quarantine file
  with reasons, never silently dropped.
- **Gold** — revenue aggregates by category, region and month as JSON + CSV, plus a
  Parquet table you can query with DuckDB. Revenue counts only on completed orders.
- **Data quality** — checks run on every pipeline execution; a failure stops the
  pipeline before gold is published.
- **RAG** — TF-IDF retrieval over gold summaries + company policy docs, extractive
  answers with citations by default. Set `OPENAI_API_KEY` and the same retrieved
  chunks get an LLM-written answer instead.
- **GitHub-native** — Actions runs the pipeline daily and commits fresh gold data;
  Pages serves the demo UI from precomputed `demo.json`; CI runs the tests on every push.

## Quickstart

```bash
git clone https://github.com/ProNoob-Dev/medallion-lakehouse-rag.git
cd medallion-lakehouse-rag
pip install -r requirements.txt
python -m app.pipeline          # bronze -> silver -> gold
uvicorn app.api:app --reload    # UI + API on http://localhost:8000
```

Or with Docker:

```bash
docker build -t medallion-lakehouse-rag .
docker run -p 8000:8000 medallion-lakehouse-rag
```

Or open it in **GitHub Codespaces** (Code → Codespaces → Create) and run the same
two commands — nothing else to install.

### Ask questions

```bash
curl -X POST localhost:8000/ask -H 'Content-Type: application/json' \
  -d '{"question": "Which category has the highest revenue?"}'
curl localhost:8000/metrics
```

### Query the gold layer with DuckDB

```sql
SELECT category, SUM(revenue) AS revenue
FROM 'data/gold/orders.parquet'
GROUP BY category ORDER BY revenue DESC;
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

## Project layout

```
app/pipeline.py     medallion ETL + data-quality checks (stdlib only)
app/rag.py          TF-IDF retrieval, citations, optional LLM answer
app/api.py          FastAPI: /health /metrics /pipeline/run /ask + UI
data/seed/          sample orders + company docs
data/bronze|silver|gold/   pipeline outputs (refreshed by Actions)
docs/               GitHub Pages demo (index.html + demo.json)
.github/workflows/  CI · scheduled pipeline · Pages deploy
tests/              pipeline, RAG and API tests
```

## Built by

Jaikishan Bagul — Data Engineer + Generative AI Engineer.
Sample data is synthetic; swap `data/seed/orders.csv` for real orders and the
pipeline, quality checks and RAG work unchanged.

MIT License.
