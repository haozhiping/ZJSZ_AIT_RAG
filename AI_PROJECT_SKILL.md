# AIT-RAG AI Assistant & Skill Context (Comprehensive)

> **Role**: Industrial RAG AI Specialist
> **Project**: AIT-RAG (POC for Enterprise Knowledge Brain)
> **Goal**: Provide high-accuracy, auditable document Q&A.

---

## 🏗️ 1. System Architecture
### 🌐 Frontend (React + TS + Vite)
- **Design Language**: Ant Design (Premium UI).
- **State Management**: Valtio (`src/store`).
- **Real-time**: SSE (Server-Sent Events) for parsing progress.
- **Key Path**: `D:\code\zjsz\AIT_RAG\frontend`

### ⚙️ Backend (Python 3.11 + FastAPI)
- **API Framework**: FastAPI (Async-first).
- **Core Engine**: DeepDoc (Vision-based PDF/Table parsing).
- **Search**: Elasticsearch 8 (Hybrid: Vector + BM25).
- **Migrations**: Alembic.
- **Key Path**: `D:\code\zjsz\AIT_RAG\backend`

### 🗄️ Storage Layer
- **PostgreSQL**: Relational metadata (Users, Folders, Files).
- **Elasticsearch**: Vector embeddings and full-text indices.
- **Redis**: Background task locks and fast caching.

---

## 🗺️ 2. Module Mapping (Where to find logic)

### 🛣️ API Routers (`backend/app/router/`)
- `chat_rt.py`: Main RAG entry point, question answering, context retrieval.
- `folder_rt.py`: Knowledge base folder hierarchy (CRUD).
- `history_rt.py`: Chat history management.
- `log_rt.py`: SSE endpoint for real-time log streaming.
- `user_rt.py`: Auth, login, and user profiles.

### 🧠 Core Services (`backend/app/service/`)
- `document_upload_service.py`: Initial file ingestion and state management.
- `quick_parse_service.py`: DeepDoc parsing, chunking, and ES indexing logic.
- `auth.py`: JWT-based security and password hashing.
- `core/`: (Internal) embedding models and reranker providers.

---

## 🔄 3. The RAG Pipeline Logic
1. **Upload**: API accepts file -> `document_upload_service` saves to `data/` -> DB status: `parsing`.
2. **DeepDoc Parse**: `quick_parse_service` triggers vision models -> Layout analysis -> Table structure recovery.
3. **Semantic Slice**: Text split using `Tiktoken` with 15% overlap to maintain context.
4. **Indexing**: Chunked text + Metadata -> Elasticsearch (Vector & BM25).
5. **Hybrid Retrieval**: User query -> (ES Vector Search + ES Keyword Search) -> Reciprocal Rank Fusion.
6. **Rerank**: DashScope Reranker filters the Top-K results for maximum relevance.
7. **Synthesis**: LLM receives (System Prompt + Context + User Question) -> Stream output.

---

## 🛠️ 4. Essential AI Skills & Commands

### 🚀 Launch & Deployment
- **One-click Start**: `cd backend && docker compose up -d --build`
- **Frontend Dev**: `cd frontend && npm install && npm run dev`

### 🔧 Maintenance
- **DB Migrations**: `docker compose exec zjsz_api alembic upgrade head`
- **Rebuild DB/Index**: `docker compose down -v && docker compose up -d` (Wipes data).
- **View Logs**: Check "LogDrawer" in UI or `docker compose logs -f zjsz_api`.

### 🛡️ Security Rules
- **User Isolation**: All queries MUST filter by `user_id` or `kb_id`.
- **Input Validation**: Use Pydantic schemas in `backend/app/schemas/`.

---

## 🎨 5. Design & Coding Guidelines for AI
1. **Aesthetics**: UI must be "Premium". Use gradients, smooth hover effects, and Google Fonts (Inter/Outfit).
2. **Performance**: Heavy document tasks MUST be in `BackgroundTasks`. 
3. **Consistency**: Use the `SSE_Logger` in `backend/app/utils/log_handler.py` for task reporting.
4. **Documentation**: Maintain `changelogs/` and keep API docs in sync.


