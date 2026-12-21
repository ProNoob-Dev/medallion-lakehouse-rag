# Data Platform

The lakehouse follows medallion architecture. Bronze lands raw orders with lineage metadata. Silver cleans, deduplicates and validates rows, quarantining bad records. Gold aggregates revenue by category, region and month for analytics and the RAG knowledge base.

Data quality checks run on every pipeline execution. If a check fails, the pipeline stops and gold data is not published.
