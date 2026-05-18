# AIT-RAG Project Context (AI Assistant & Skill Reference)

> [!NOTE]
> This document is designed to be loaded by an AI assistant at the start of a session. It provides the essential architecture, logic, and operational context for the AIT-RAG project.

---

## 1. Project Identity & Objective
**AIT-RAG** is an industrial-grade Retrieval-Augmented Generation (RAG) system designed for enterprise-level document intelligence.
- **Core Goal**: Transform unstructured "dormant" data (PDF, Word, Excel, etc.) into a "cognitive asset" with high accuracy, low latency, and full auditability.
- **Differentiator**: Focuses on high-precision parsing (DeepDoc), hybrid search (Vector + BM25), and extreme observability (SSE real-time logs).

---

## 2. Technical Stack (Cloud-Native)
### Backend (Python 3.11 + FastAPI)
- **Framework**: FastAPI (Async/Non-blocking).
- **Relational DB**: PostgreSQL (User, Sessions, Folders, Doc Metadata).
- **Search Engine**: Elasticsearch 8.x (Vector Similarity & BM25 Keywords).
- **Task Management**: FastAPI BackgroundTasks + Redis (Locks/Cache).
- **Migrations**: Alembic.
- **Parsing**: DeepDoc (Vision-based layout analysis + TSR for tables).

### Frontend (React 18 + TypeScript)
- **Build Tool**: Vite.
- **UI Framework**: Ant Design (Premium, Clean Aesthetics).
- **State Management**: Valtio (Proxy-based, reactive).
- **Communication**: HTTP REST API + SSE (Server-Sent Events) for logs.

---

## 3. Directory Structure Walkthrough
```text
D:\code\zjsz\AIT_RAG
├── backend/
│   ├── app/
│   │   ├── router/          # Endpoint definitions (Chat, Knowledge, Users)
│   │   ├── service/         # Business logic (RAG pipeline, Parsing, Search)
│   │   ├── models/          # SQLAlchemy Database models
│   │   ├── schemas/         # Pydantic data validation schemas
│   │   ├── database/        # DB connection and session management
│   │   ├── utils/           # SSE logger, Task queue, Shared helpers
│   │   ├── alembic/         # Database migration scripts
│   │   └── app_main.py      # Entry point
│   ├── .env                 # Environment secrets & AI model config
│   └── docker-compose.yml   # Multi-container orchestration (ES, PG, Redis, API)
├── frontend/
│   ├── src/
│   │   ├── components/      # UI components (ChatWindow, Sidebar, LogDrawer)
│   │   ├── store/           # Valtio global state
│   │   ├── api/             # Frontend-Backend bridge
│   │   └── pages/           # View layouts
│   └── .env                 # Frontend base URL config
├── changelogs/              # History & Product/Technical Requirements
└── data/                    # Local storage for uploaded files
```

---

## 4. The RAG Pipeline (Core Logic Flow)
1. **Ingestion**: User uploads a file -> API returns "Success" -> Background Task starts.
2. **Parsing (DeepDoc)**: Visual analysis identifies layout (Title, Text, Table, Image) -> Filters out noise (Footer/Header).
3. **Chunking**: Natural language splitting with Token-level precision (Tiktoken) + Overlap (15-20%).
4. **Indexing**: 
   - **Vector**: HNSW in Elasticsearch (Semantic match).
   - **BM25**: Full-text inverted index (Keyword/Model ID match).
5. **Retrieval**: Hybrid Search (60% Vector + 40% Keyword) -> Reciprocal Rank Fusion (RRF).
6. **Reranking**: (Optional) DashScope Reranker cross-validates Top-K candidates.
7. **Generation**: Final Top-K context prepended to User query -> Prompt sent to LLM (Streamify).

---

## 5. Critical Development Guidelines
- **Database Changes**: Never modify models without running `alembic revision --autogenerate` and `alembic upgrade head`.
- **Async First**: Use `async/await` for IO-bound work. Use `BackgroundTasks` for long-running document processing.
- **Logging**: Use the internal `SSE_Logger` to ensure users see progress in the frontend drawer.
- **Environment Variables**: Always update `.env.example` if a new variable is introduced.
- **Docker First**: Ensure `docker-compose logs -f zjsz_api` is used for debugging backend failures.

---

## 6. Common Operations & Troubleshooting
### Start Project
- **Backend Containers**: `cd backend && docker compose up -d --build`
- **Frontend Dev**: `cd frontend && npm install && npm run dev`

### Maintenance
- **Migrate DB**: `docker compose exec zjsz_api alembic upgrade head`
- **Flush Data**: `docker compose down -v` (CAUTION: wipes all DB/Indices)
- **Check Logs**: Click the "Real-time Logs" drawer in UI or `docker logs`.

---

## 7. AI Skill/Context Instruction
When helping with this project:
- **Style**: Code should be modern, clean, and follow the existing module patterns.
- **Aesthetics**: Frontend changes MUST look premium (Gradients, smooth transitions, AntD best practices).
- **Scalability**: Always consider how a change impacts multi-user concurrency and ES memory limits.
- **Safety**: Ensure `user_id` isolation is maintained in every DB query.

