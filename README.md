# 工业级 RAG 全栈项目 - AIT-RAG (POC)

这是一个基于 RAG（检索增强生成）技术的现代化智能文档问答系统。它不仅包含了基础的 PDF 解析与向量检索，还集成了工业级的多模型切换、文件夹管理、实时日志监控等高级特性。

## 📌 项目核心亮点

-   **全格式解析**：支持 PDF, Word (.docx), Excel (.xlsx), TXT, Markdown, JSON 等多种办公与工程文档。
-   **工业级垂直优化**：内置语义切分、向量 + BM25 混合检索、Re-rank 重排序等 RAG 优化技术。
-   **多模型自由切换**：支持 OpenAI, 阿里 DashScope, Ollama (本地), DeepSeek, vLLM 等多种推理后端，可在 UI 界面秒级切换。
-   **文件夹管理**：支持多级文件夹隔离文档，方便构建垂直行业知识库。
-   **全链路可观测性**：前端集成后台实时日志查看器，无需登录服务器即可监控解析进度。

---

## 🛠️ 技术栈与架构 (云原生)

-   **前端交互**：React 18 + TypeScript + Vite + Ant Design + Valtio 状态管理。
-   **后端引擎**：Python 3.11 + FastAPI + Alembic (数据库迁移) + NLTK (文本分析)。
-   **高性能存储**：
    -   **PostgreSQL**：结构化数据（用户、会话、文档元数据、文件夹映射）。
    -   **Elasticsearch (8.11.3)**：核心 RAG 枢纽，支持全文搜索与高维向量相似度检索。
    -   **Redis**：高性能缓存控制。

---

## 🚀 快速启动 (Docker Compose 一键部署)

### 1. 环境准备
-   Docker & Docker Compose (建议内存 8GB+, 磁盘空间 10GB+)。
-   确保 `8001` (API) 和 `5181` (Vite 预览/生产) 端口未被占用。

### 2. 获取 nltk_data (文本切片关键依赖)
确保项目根目录下存在 `nltk_data` 文件夹，包含 `punkt`, `averaged_perceptron_tagger` 等必要包。

### 3. 配置环境变量
项目采用 **“默认值 + 界面动态覆盖”** 的双轨配置逻辑：
- **`.env` (系统默认)**：用于后台文档上传时的切片索引，以及作为对话任务的兜底方案。
- **UI 界面 (动态覆盖)**：在对话页面的“高级设置”中可实时切换推理模型和 API Key，无需重启服务。

**后端 (`backend/.env`) 关键配置:**
```env
# --- 对话推理 (LLM Chat) ---
LLM_PROVIDER=DASHSCOPE
LLM_MODEL=deepseek-r1
LLM_API_KEY=您的_sk_xxx
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1

# --- 向量化 (Embedding) ---
EMBEDDING_PROVIDER=DASHSCOPE
EMBEDDING_MODEL=text-embedding-v3
EMBEDDING_API_KEY=您的_sk_xxx
EMBEDDING_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
```

**前端 (`frontend/.env`):**
```env
VITE_API_BASE = http://localhost:8001
VITE_MAX_FILE_SIZE = 50   # 上传上限 (MB)
```

### 4. 启动服务
```bash
# 进入后端目录启动全部容器
cd backend
docker compose up -d --build

# 启动前端开发环境
cd ../frontend
npm install
npm run dev
```


```

### 访问地址
-   **前端 UI**: [http://localhost:5181/](http://localhost:5181/)
-   **API 文档 (Swagger)**: [http://localhost:8001/docs](http://localhost:8001/docs)

---

## 🎯 常见问题 (FAQ)

1.  **Elasticsearch 启动失败**：ES 对内存较敏感，请确保 Docker 分配了足够的内存。如果机器内存有限，可调低 `.env` 中的 `MEM_LIMIT` 或 `ES_JAVA_OPTS`。
2.  **文件解析失败**：目前不支持扫描件 PDF 的 OCR。上传纯图片 PDF 会提示解析失败。
3.  **连接 OLLAMA (本地模型)**：在前端设置中将 Base URL 设置为 `http://host.docker.internal:11434/v1` (Windows/Mac) 即可访问宿主机运行的 Ollama 服务。
4.  **我改了代码，加了字段，为啥页面上没反应？**
    由于 Docker 不会自动更新已存在的数据库持久数据。请务必按顺序执行以下三条指令。

    彻底停止并清理旧数据卷：
    ```bash
    cd backend
    docker compose down -v
    ```
    重新构建镜像并启动（带上 -d 参数后台运行）：
    ```bash
    docker compose up -d --build
    ```
    验证数据库结构（可选）：
    ```bash
    docker compose exec zjsz_api alembic upgrade head
    ```
5.  **我只优化了部分后台代码，没有改配置及数据库，如何更新 及查看 日志？**
    ```bash
    docker compose restart zjsz_api
    docker compose logs -f zjsz_api
6.  **遇到字段丢失报错（如 `folder_id` 或 `slice_count` 缺失）**
    ```bash
    docker compose exec zjsz_api alembic upgrade head
    ```

    

