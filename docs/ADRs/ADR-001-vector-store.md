# ADR-001: Abstract Vector Store Strategy

## Status
Approved

## Context
Layer 4 of ScrollStop AI (Knowledge & Content Library) requires semantic search capability over video transcripts to locate content by meaning, topic, or sentiment. We need a vector store mechanism.

## Decision
We choose **ChromaDB** as the default vector storage implementation because it is lightweight, open-source, runs locally, and integrates well with Python.

However, to prevent tight coupling with ChromaDB APIs, we will build all database operations against a **`VectorStore` interface**. 

```
┌──────────────────────────────────────┐
│         VectorStore Interface        │
└──────────────────┬───────────────────┘
                   │
    ┌──────────────┴──────────────┐
    ▼                             ▼
┌──────────────────┐       ┌──────────────────┐
│ ChromaDBProvider │       │ PgVectorProvider │
└──────────────────┘       └──────────────────┘
```

## Consequences
* **Pros**: 
  * Simple local setup for desktop users out-of-the-box.
  * Allows migrating the application to Amazon RDS PostgreSQL (`pgvector`) or Qdrant later for cloud deployment without modifying the core business logic.
* **Cons**:
  * Slightly higher initial coding overhead to build the interface and adapter mappings.
