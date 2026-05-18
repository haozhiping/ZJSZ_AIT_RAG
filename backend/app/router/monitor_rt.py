import logging
import os
import time
from fastapi import APIRouter, Depends, HTTPException
from database.knowledgebase_operations import get_task_stats
from service.core.rag.utils.es_conn import ESConnection
from utils.database import get_db
from sqlalchemy import text

logger = logging.getLogger('ragflow.monitor')

router = APIRouter(prefix="/monitor", tags=["Monitor"])

@router.get("/stats")
async def get_system_stats():
    """
    获取系统实时运行状态指标。
    优化点：全量查询仅使用一个数据库连接，降低连接池压力。
    """
    # 统一获取一个数据库会话
    db_session = next(get_db())
    try:
        # 1. 数据库状态 (PostgreSQL)
        db_status = "healthy"
        try:
            db_session.execute(text("SELECT 1"))
        except Exception as e:
            logger.error(f"Monitor: DB Health Check Failed: {e}")
            db_status = "unhealthy"

        # 2. Elasticsearch 状态
        es_status = "unhealthy"
        es_info = {}
        try:
            es_client = ESConnection().es
            if es_client.ping():
                es_status = "healthy"
                cluster_info = es_client.info()
                es_info = {
                    "cluster_name": cluster_info.get("cluster_name"),
                    "version": cluster_info.get("version", {}).get("number")
                }
        except Exception as e:
            logger.error(f"Monitor: ES Health Check Failed: {e}")

        # 3. 任务队列统计 (复用当前 session)
        task_stats = {
            "success": 0, "processing": 0, "failed": 0, "total_slices": 0
        }
        try:
            task_stats = get_task_stats(db=db_session) or task_stats
        except Exception as e:
            logger.error(f"Monitor: Task Stats Failed: {e}")

        # 4. 评估指标 (统计最近消息的平均相似度)
        evaluation_stats = {
            "avg_similarity": 0, "max_similarity": 0, "trace_count": 0
        }
        try:
            # 统计最近消息
            query = text("SELECT documents FROM messages ORDER BY created_at DESC LIMIT 50")
            msg_docs = db_session.execute(query).fetchall()
            
            import json
            scores = []
            for (doc_val,) in msg_docs:
                if doc_val:
                    try:
                        if isinstance(doc_val, (list, dict)):
                            docs = doc_val
                        else:
                            docs = json.loads(doc_val)
                            
                        if isinstance(docs, list):
                            for d in docs:
                                score = d.get("score") or d.get("_score") or d.get("weight") or 0
                                if score > 0:
                                    scores.append(float(score))
                    except:
                        continue
            
            evaluation_stats["trace_count"] = len(msg_docs)
            if scores:
                evaluation_stats["avg_similarity"] = round(sum(scores) / len(scores), 4)
                evaluation_stats["max_similarity"] = round(max(scores), 4)
        except Exception as e:
            logger.error(f"Monitor: Evaluation Stats Failed: {e}")

        # 5. 模型配置摘要 (优先从线上对话历史中获取真实运行的模型)
        model_config = {
            "llm_provider": os.getenv("LLM_PROVIDER", "Unknown"),
            "embedding_provider": os.getenv("EMBEDDING_PROVIDER") or os.getenv("LLM_PROVIDER", "Unknown"),
            "embedding_model": os.getenv("EMBEDDING_MODEL") or os.getenv("LLM_EMBEDDING_MODEL", "Unknown")
        }
        try:
            # 1. 查找最新对话的模型
            last_msg_query = text("SELECT llm_provider, llm_model, embed_provider, embed_model, updated_at FROM messages WHERE llm_provider IS NOT NULL ORDER BY updated_at DESC LIMIT 1")
            last_msg = db_session.execute(last_msg_query).fetchone()
            
            # 2. 查找最新解析任务的模型
            last_kb_query = text("SELECT embed_provider, embed_model, updated_at FROM knowledgebases WHERE embed_provider IS NOT NULL ORDER BY updated_at DESC LIMIT 1")
            last_kb = db_session.execute(last_kb_query).fetchone()
            
            # 3. 智能合并判定
            winner = None
            if last_msg and last_kb:
                winner = last_msg if last_msg.updated_at > last_kb.updated_at else last_kb
            elif last_msg:
                winner = last_msg
            elif last_kb:
                winner = last_kb
            
            if winner:
                if hasattr(winner, 'llm_provider') and winner.llm_provider:
                    model_config["llm_provider"] = winner.llm_provider
                if hasattr(winner, 'llm_model') and winner.llm_model:
                    model_config["llm_model"] = winner.llm_model
                if winner.embed_provider:
                    model_config["embedding_provider"] = winner.embed_provider
                if winner.embed_model:
                    model_config["embedding_model"] = winner.embed_model
        except Exception as e:
            logger.error(f"Monitor: Model Config Info Failed: {e}")

        return {
            "status": "success",
            "data": {
                "services": {
                    "database": db_status,
                    "elasticsearch": es_status,
                    "es_info": es_info
                },
                "tasks": task_stats,
                "evaluation": evaluation_stats,
                "config": model_config,
                "timestamp": time.time()
            }
        }
    except Exception as e:
        logger.exception(f"Critical error in monitor stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Monitor internal error: {str(e)}")
    finally:
        db_session.close()
