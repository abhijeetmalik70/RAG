# NexusSearch 🔍

> **AI-Powered RAG Search Engine** — semantic search, hybrid retrieval, and agentic multi-step reasoning over your documents.

[![CI](https://github.com/abhijeetmalik/nexus-search/actions/workflows/ci.yml/badge.svg)](https://github.com/abhijeetmalik/nexus-search/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi)](https://fastapi.tiangolo.com)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.6-3178C6?logo=typescript)](https://typescriptlang.org)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react)](https://react.dev)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)](https://docker.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## Overview

NexusSearch is a full-stack AI search engine built around **Retrieval-Augmented Generation (RAG)**. It indexes documents into a vector database, retrieves the most semantically relevant chunks at query time, injects them as context into an LLM, and returns grounded answers — not hallucinations.

The system supports three search modes:

| Mode | Description |
|------|-------------|
| **Semantic** | Pure vector similarity search via ChromaDB |
| **Hybrid** | Combines vector similarity + BM25 keyword matching |
| **Agent** | ReAct-style multi-step reasoning with explicit thought trace |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Frontend (React/TS)                  │
│  SearchPage  ─── useSearch hook ─── api.ts (axios client)   │
└──────────────────────────┬──────────────────────────────────┘
                           │ REST (JSON)
┌──────────────────────────▼──────────────────────────────────┐
│                   Backend (FastAPI / Python)                 │
│                                                             │
│  POST /api/v1/search                                        │
│       │                                                     │
│       ├─ RAGService                                         │
│       │    ├─ EmbeddingService  ──► OpenAI embeddings       │
│       │    ├─ VectorStoreService ─► ChromaDB (cosine sim)   │
│       │    └─ Prompt injection  ──► OpenAI chat completion  │
│       │                                                     │
│       └─ AgentService (mode=agent)                          │
│            └─ ReAct loop: Thought → Action → Observation    │
│                                                             │
│  POST /api/v1/documents  ── chunk + embed + store           │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│               ChromaDB  (vector store)                      │
│   Collections · HNSW index · cosine distance               │
└─────────────────────────────────────────────────────────────┘
```

---

## Tech Stack

**Backend**
- 🐍 Python 3.12 + **FastAPI** — async REST API with OpenAPI docs
- 🗄️ **ChromaDB** — local or remote vector database (HNSW, cosine)
- 🤖 **OpenAI SDK** — `text-embedding-3-small` + `gpt-4o-mini`
- 🔁 **Tenacity** — retry logic for API calls
- 📋 **Pydantic v2** — request/response validation + settings
- 🪵 **structlog** — structured JSON logging

**Frontend**
- ⚛️ **React 18** + **TypeScript** — type-safe SPA
- ⚡ **Vite** — fast dev server + production build
- 🎨 **Tailwind CSS** — utility-first styling
- 🔀 **React Router v6** — client-side routing
- 📡 **Axios** — typed HTTP client

**Infrastructure**
- 🐳 **Docker** + multi-stage builds (builder → runtime)
- 📦 **Docker Compose** — one-command local stack
- ☸️ **Kubernetes** — deployment manifests + ingress
- ⚙️ **GitHub Actions** — CI (lint/test/build) + CD (push to GHCR)

---

## Getting Started

### Prerequisites

- Docker & Docker Compose  
- An OpenAI API key *(optional — the app runs in dev mode without one)*

### 1. Clone & configure

```bash
git clone https://github.com/abhijeetmalik/nexus-search.git
cd nexus-search
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### 2. Start with Docker Compose

```bash
docker compose up --build
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost |
| Backend API | http://localhost:8000 |
| API Docs (Swagger) | http://localhost:8000/api/docs |
| ChromaDB | http://localhost:8001 |

### 3. Local development (hot reload)

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

---

## Usage

### Ingest a document

```bash
curl -X POST http://localhost:8000/api/v1/documents \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Introduction to RAG",
    "content": "Retrieval-Augmented Generation (RAG) is a technique that combines...",
    "source": "https://arxiv.org/abs/2005.11401"
  }'
```

### Search

```bash
# Hybrid search (default)
curl -X POST http://localhost:8000/api/v1/search \
  -H "Content-Type: application/json" \
  -d '{"query": "How does RAG reduce hallucinations?", "mode": "hybrid"}'

# Agent mode with reasoning trace
curl -X POST http://localhost:8000/api/v1/search \
  -H "Content-Type: application/json" \
  -d '{"query": "Compare RAG vs fine-tuning for domain adaptation", "mode": "agent"}'
```

---

## Project Structure

```
nexus-search/
├── backend/
│   ├── app/
│   │   ├── api/routes/        # FastAPI route handlers
│   │   ├── core/              # Config, logging
│   │   ├── models/            # Pydantic schemas
│   │   └── services/          # RAG, Agent, Embedding, VectorStore
│   ├── tests/                 # pytest test suite
│   ├── Dockerfile             # Multi-stage Docker build
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── hooks/             # useSearch custom hook
│   │   ├── pages/             # SearchPage, DocumentsPage
│   │   ├── services/          # Typed API client (axios)
│   │   └── types/             # TypeScript types (mirrors backend schemas)
│   ├── Dockerfile             # Nginx + SPA build
│   └── vite.config.ts
├── kubernetes/
│   ├── backend-deployment.yaml
│   ├── frontend-deployment.yaml
│   └── ingress.yaml
├── .github/workflows/
│   ├── ci.yml                 # Lint → test → Docker build
│   └── cd.yml                 # Push to GHCR on main
├── docker-compose.yml
└── .env.example
```

---

## Running Tests

```bash
cd backend
pytest tests/ -v
```

Tests cover:
- Embedding service: determinism, normalization, dimension
- RAG chunking: overlap, size constraints, edge cases
- RAG service: context chunk scoring, dev-mode answers
- Schema validation: Pydantic field constraints

---

## Key Design Decisions

**Context injection over fine-tuning** — RAG lets us update the knowledge base instantly (just re-index documents) without re-training the model. This is critical for enterprise environments where data changes frequently.

**Cosine similarity in ChromaDB** — normalised embeddings mean cosine distance equals 1 - dot product, making retrieval computationally efficient even at scale.

**ReAct agent pattern** — the agent loop (Thought → Action → Observation) makes reasoning transparent and auditable. Each step is returned in `reasoning_steps` so users can see *how* an answer was reached.

**Mock embeddings in dev mode** — no API key required to run locally. Deterministic hash-based vectors allow full end-to-end testing without external dependencies.

---

## Roadmap

- [ ] Hybrid BM25 + vector re-ranking (Reciprocal Rank Fusion)
- [ ] PDF / URL ingestion pipeline
- [ ] PostgreSQL document registry (replacing in-memory)
- [ ] Streaming SSE responses for agent mode
- [ ] Multi-tenancy with per-user collections

---

## License

MIT © Abhijeet Malik
