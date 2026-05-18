# AIT-RAG AI 助手核心技能指南 (CN)

> **角色定位**：工业级 RAG 全栈开发专家
> **项目背景**：AIT-RAG (企业级知识大脑 POC)
> **核心目标**：实现高精度、可审计、低延迟的文档智能问答系统。

---

## 🏗️ 1. 系统架构概览
### 🌐 前端 (React + TS + Vite)
- **设计风格**：Ant Design (高端/专业/简洁)。
- **状态管理**：Valtio (`src/store`)，响应式代理模式。
- **实时通信**：SSE (Server-Sent Events) 用于同步后端解析日志。
- **关键路径**：`D:\code\zjsz\AIT_RAG\frontend`

### ⚙️ 后端 (Python 3.11 + FastAPI)
- **框架选择**：FastAPI (原生异步，Uvicorn 驱动)。
- **解析引擎**：DeepDoc (基于视觉的布局分析 + TSR 表格还原)。
- **检索内核**：Elasticsearch 8 (混合搜索：高维向量 + BM25 关键词)。
- **关键路径**：`D:\code\zjsz\AIT_RAG\backend`

### 🗄️ 数据库与存储
- **PostgreSQL 14**：存储用户、会话、文件夹元数据、文档层级。
- **Elasticsearch 8.11**：核心检索枢纽。
- **Redis 7**：任务互斥锁、解析状态缓存、Session 控制。

---

## 🗺️ 2. 核心模块地图 (逻辑索引)

### 🛣️ 路由层 (`backend/app/router/`)
- `chat_rt.py`: RAG 问答核心、对话流控、上下文召回逻辑。
- `folder_rt.py`: 知识库文件夹多级管理。
- `log_rt.py`: 实时推送 SSE 日志流。
- `user_rt.py`: 用户鉴权与 JWT 管理。

### 🧠 服务层 (`backend/app/service/`)
- `document_upload_service.py`: 文件物理接收、数据库记录初始化。
- `quick_parse_service.py`: 核心 Pipeline (DeepDoc 解析 -> 语义切片 -> 向量入库)。
- `core/`: 封装不同 LLM 提供商 (阿里的 DashScope, DeepSeek, Ollama 等) 的接口。

---

## 🔄 3. RAG 核心处理链路
1.  **入库 (Ingestion)**：文件上传至 `data/` 目录 -> 后台触发异步解析逻辑。
2.  **解析 (Parsing)**：DeepDoc 识别标题、正文、表格 -> 剥离页眉页脚噪音。
3.  **切片 (Chunking)**：基于 Token 粒度切割（Tiktoken），保留 15-20% 重叠区以维持语义连续性。
4.  **召回 (Retrieval)**：
    *   **语义路**：HNSW 向量相似度匹配。
    *   **关键词路**：BM25 全文检索，确保专业名词/型号 100% 命中。
5.  **精排 (Rerank)**：调用 DashScope Reranker 交叉评分，优选 Top 5 切片。
6.  **生成 (Generation)**：构建 Prompt (系统指令 + 引用知识 + 用户提问) -> 流式输出答案。

---

## 🛠️ 4. AI 助手必备开发技能

### 🚀 启动与调试
- **一键启动**：`cd backend && docker compose up -d --build`
- **数据库迁移**：`docker compose exec zjsz_api alembic upgrade head`
- **日志监控**：使用前端“后台实时日志”抽屉，或 `docker compose logs -f zjsz_api`。

### 🛡️ 开发守则
- **数据隔离**：所有查询必须强制绑定 `user_id` 或 `kb_id`，杜绝越权访问。
- **异步原则**：涉及解析、嵌入、重排序的长任务必须放入 FastAPI `BackgroundTasks`。
- **可观测性**：关键逻辑处必须调用 `SSE_Logger`，让用户在前端感知进度。

---

## 🎨 5. 审美与代码标准
1.  **UI 审美**：拒绝简陋。使用渐变色、平滑动画、现代衬线字体 (Inter/Outfit)。保持 AntD 组件的专业统一性。
2.  **代码风格**：Python 强制类型标注 (Pydantic)，React 采用 Hooks + TypeScript 强类型。
3.  **注释要求**：所有 Service 层逻辑必须包含中文 Docstring，解释核心业务路径。

---
