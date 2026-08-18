# Personal RAG Knowledge Base

A full-stack Retrieval-Augmented Generation (RAG) application that lets you upload personal documents (PDF, DOCX, TXT) and ask natural-language questions about them, with grounded, cited answers.

**The defining feature of this project: the entire vector retrieval layer is implemented on top of MySQL — no ChromaDB, FAISS, Pinecone, Weaviate, Milvus, or any dedicated vector database.** Embeddings are stored as JSON arrays in a MySQL `TEXT` column, and similarity search (cosine similarity) is computed in the application layer against candidates fetched from MySQL. This demonstrates that RAG retrieval can be built from first principles using only a conventional relational database.

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [RAG Workflow](#rag-workflow)
- [MySQL Database Design](#mysql-database-design)
- [API Documentation](#api-documentation)
- [Setup Instructions](#setup-instructions)
- [Environment Variables](#environment-variables)
- [Running the Backend](#running-the-backend)
- [Running the Frontend](#running-the-frontend)
- [Example Usage](#example-usage)
- [Screenshots](#screenshots)
- [Future Improvements](#future-improvements)

---

## Overview

Users register and log in, upload documents into a personal, isolated knowledge base, and chat with an LLM that answers **only** from the content of their own uploaded documents — with inline source citations (filename + page number). If an answer isn't in the knowledge base, the assistant says so rather than inventing information.

## Features

- **Authentication** — registration, login, logout, JWT-based sessions, bcrypt password hashing, protected routes, per-user data isolation
- **Document upload** — PDF / DOCX / TXT, file-type and size validation, async processing pipeline with live status (`uploaded → processing → completed/failed`)
- **RAG pipeline** — text extraction → cleaning → chunking → embedding → MySQL storage → similarity retrieval → grounded LLM answer → cited sources
- **Retrieval without a vector database** — cosine similarity computed in Python against embeddings pulled from MySQL, ranked and top-K selected
- **Chat interface** — ChatGPT-style UI, multiple conversations, source citations per answer, delete conversations
- **Dashboard** — document/chunk counts by status, recent uploads
- **Document management** — list, view status/errors, delete (cascades to chunks)
- **Robust error handling** — validation errors, extraction/embedding/LLM/DB failures are caught, logged to an audit table, and never leak internal details to the client

## Architecture

```
┌──────────────────┐        REST/JWT        ┌──────────────────────┐
│   React + Vite    │ ─────────────────────▶ │      FastAPI          │
│   Tailwind CSS     │ ◀───────────────────── │   (Python backend)    │
└──────────────────┘                        └──────────┬───────────┘
                                                          │
                                    ┌─────────────────────┼─────────────────────┐
                                    │                      │                      │
                              RAG Pipeline           Auth (JWT)              LLM API
                          (chunk/embed/retrieve)    (bcrypt + jose)        (grounded answers)
                                    │
                                    ▼
                          ┌───────────────────┐
                          │       MySQL         │
                          │  users, documents,   │
                          │  document_chunks      │
                          │  (embeddings as JSON),│
                          │  conversations,        │
                          │  messages, audit_logs   │
                          └───────────────────┘
```

Backend layers are kept separate on purpose:
- `routers/` — HTTP layer only (request/response, status codes, auth checks)
- `services/` — business logic / orchestration (document processing, chat flow)
- `rag/` — the retrieval engine itself (chunking, embeddings, similarity, retrieval)
- `models/` — SQLAlchemy ORM models (the MySQL schema)
- `auth/` — password hashing + JWT issuing/verification + FastAPI dependency

## Tech Stack

**Frontend:** React.js, Vite, JavaScript, Tailwind CSS, React Router, Axios, Lucide icons
**Backend:** Python, FastAPI, SQLAlchemy, Pydantic, JWT (python-jose), Passlib (bcrypt)
**Database:** MySQL (only — used for relational data *and* embeddings/vector storage)
**RAG/AI:** Sentence Transformers (`all-MiniLM-L6-v2`) for embeddings, an OpenAI-compatible LLM API for grounded answer generation, hand-rolled cosine-similarity retrieval

## RAG Workflow

```
Document Upload
   │
   ▼
Text Extraction        (PyPDF2 for PDF, python-docx for DOCX, raw decode for TXT)
   │
   ▼
Text Cleaning          (whitespace/newline normalization)
   │
   ▼
Chunking               (sentence-aware splitting, ~800 chars, 150-char overlap)
   │
   ▼
Embedding Generation   (Sentence Transformers, 384-dim vectors)
   │
   ▼
Store in MySQL         (document_chunks.embedding = JSON-encoded float array)
   │
   ▼
[ ... user asks a question ... ]
   │
   ▼
Question Embedding     (same embedding model)
   │
   ▼
Candidate Fetch        (MySQL query: this user's COMPLETED documents' chunks)
   │
   ▼
Cosine Similarity      (batched numpy dot-product against fetched vectors)
   │
   ▼
Top-K Ranking          (default K=5, configurable via TOP_K_CHUNKS)
   │
   ▼
Context Construction   (concatenate top chunks with source labels)
   │
   ▼
LLM Call                (strict system prompt: answer ONLY from context)
   │
   ▼
Grounded Answer + Sources (filename + page number returned to the UI)
```

The retrieval logic lives in `backend/app/rag/retrieval.py` and is deliberately decoupled from the similarity math in `backend/app/rag/similarity.py`, so the scoring function (e.g. swapping cosine similarity for a different metric, or adding a keyword pre-filter) can be improved independently later.

## MySQL Database Design

| Table | Purpose |
|---|---|
| `users` | Account credentials (bcrypt-hashed passwords) |
| `documents` | Uploaded file metadata + processing status |
| `document_chunks` | Chunked text + JSON-encoded embedding + cached vector norm |
| `conversations` | Chat sessions, one per user thread |
| `messages` | Individual chat turns (`user`/`assistant`), assistant messages carry a JSON `sources` field |
| `audit_logs` | Action/error trail (logins, uploads, processing failures, chat queries) |

All child tables use `ON DELETE CASCADE` (or `SET NULL` for audit logs) so deleting a document removes its chunks, and deleting a user removes their documents/conversations. See `backend/schema.sql` for the full DDL (tables are also auto-created by SQLAlchemy on startup).

## API Documentation

Interactive Swagger docs are available at `http://localhost:8000/docs` once the backend is running. Summary:

**Authentication**
| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register` | Create an account, returns a JWT |
| POST | `/auth/login` | Authenticate, returns a JWT |
| POST | `/auth/logout` | Audit-logged logout (client discards token) |
| GET | `/auth/me` | Current authenticated user |

**Documents**
| Method | Endpoint | Description |
|---|---|---|
| POST | `/documents/upload` | Upload + process a document (multipart) |
| GET | `/documents` | List the current user's documents |
| GET | `/documents/{id}` | Get one document's details |
| DELETE | `/documents/{id}` | Delete a document and its chunks |

**Chat**
| Method | Endpoint | Description |
|---|---|---|
| POST | `/conversations` | Start a new conversation |
| GET | `/conversations` | List the current user's conversations |
| GET | `/conversations/{id}` | Get a conversation with its messages |
| POST | `/conversations/{id}/messages` | Ask a question, get a grounded answer |
| DELETE | `/conversations/{id}` | Delete a conversation |

**Dashboard**
| Method | Endpoint | Description |
|---|---|---|
| GET | `/dashboard/stats` | Document/chunk counts + recent uploads |

All routes except `/auth/register` and `/auth/login` require `Authorization: Bearer <token>`.

## Setup Instructions

### Prerequisites
- Python 3.10+
- Node.js 18+
- A running MySQL 8+ server
- An LLM API key (any OpenAI-compatible provider)

### 1. Clone and configure MySQL
```bash
mysql -u root -p -e "CREATE DATABASE rag_knowledge_base CHARACTER SET utf8mb4;"
mysql -u root -p -e "CREATE USER 'rag_user'@'localhost' IDENTIFIED BY 'change_me';"
mysql -u root -p -e "GRANT ALL PRIVILEGES ON rag_knowledge_base.* TO 'rag_user'@'localhost';"
```

### 2. Backend setup
```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # then edit .env with your real credentials
```

### 3. Frontend setup
```bash
cd frontend
npm install
cp .env.example .env
```

## Environment Variables

**backend/.env**
| Variable | Description |
|---|---|
| `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE` | MySQL connection |
| `JWT_SECRET_KEY` | Secret used to sign JWTs — set a long random value |
| `JWT_ALGORITHM`, `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | JWT config |
| `LLM_API_KEY`, `LLM_API_BASE_URL`, `LLM_MODEL_NAME` | LLM provider config |
| `EMBEDDING_MODEL_NAME`, `EMBEDDING_DIMENSION` | Sentence Transformers model |
| `MAX_UPLOAD_SIZE_MB`, `ALLOWED_FILE_TYPES` | Upload limits |
| `CHUNK_SIZE`, `CHUNK_OVERLAP`, `TOP_K_CHUNKS` | RAG pipeline tuning |
| `CORS_ORIGINS` | Allowed frontend origin(s) |

**frontend/.env**
| Variable | Description |
|---|---|
| `VITE_API_BASE_URL` | Base URL of the FastAPI backend |

Never commit a real `.env` file — only `.env.example` is checked in.

## Running the Backend

```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000
```
Tables are created automatically on startup. Visit `http://localhost:8000/docs` for the interactive API explorer.

## Running the Frontend

```bash
cd frontend
npm run dev
```
Visit `http://localhost:5173`.

## Example Usage

1. Register an account and log in.
2. From the Dashboard or Documents page, upload a resume or project report (PDF/DOCX/TXT).
3. Wait for the status to move from `Processing` → `Completed` (the Documents page polls automatically).
4. Open **Chat**, start a new conversation, and ask something like:
   > "What backend framework does this project use?"
5. The assistant answers using only the retrieved chunks and lists its sources:
   ```
   Answer:
   The project uses FastAPI for backend API development.

   Sources:
   - resume.pdf — Page 2
   - projects.pdf — Page 4
   ```
6. If you ask something not covered by your documents, the assistant explicitly says the information wasn't found rather than guessing.

## Screenshots

_Add screenshots here once the app is running locally:_
- `docs/screenshots/login.png`
- `docs/screenshots/dashboard.png`
- `docs/screenshots/documents.png`
- `docs/screenshots/chat.png`

## Future Improvements

- Add a MySQL full-text/keyword pre-filter before vector scoring to scale beyond a few thousand chunks per user
- Support incremental re-embedding when a document is re-uploaded/edited
- Streaming token-by-token LLM responses (SSE/WebSocket) instead of a single response payload
- OCR support for scanned/image-only PDFs
- Multi-document filtering in chat (scope a question to specific documents)
- Rate limiting and refresh-token rotation
- Automated test suite (pytest for backend, Vitest/RTL for frontend)
