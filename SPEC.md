# Spec — Medallion Lakehouse + Enterprise RAG

## Goal
A free-to-run, GitHub-native Data + AI project: a medallion (bronze/silver/gold)
ETL pipeline over sample e-commerce orders, plus a RAG knowledge base over the
gold layer and company docs. Runs locally, in Docker, in Codespaces, and on
GitHub itself (Actions pipeline + Pages demo). No paid API key required.

## Acceptance criteria
- [x] Pipeline: bronze (raw + lineage) → silver (clean, deduped, validated) →
      gold (revenue by category/region/month), with a data-quality report.
- [x] RAG: TF-IDF retrieval with citations by default; optional LLM answer
      when `OPENAI_API_KEY` / Azure env vars are set.
- [x] FastAPI: `/health`, `/metrics`, `/ask`.
- [x] GitHub Actions: CI tests on push; scheduled pipeline that refreshes
      gold outputs + demo JSON and commits them back.
- [x] GitHub Pages demo UI from `docs/` using precomputed demo data.
- [x] Tests cover pipeline transforms, quality checks, retrieval, API.

## Non-goals
Real cloud warehouse, auth, multi-tenancy, streaming ingestion.
