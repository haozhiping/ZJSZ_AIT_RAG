from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from utils.database import get_db
from fastapi import HTTPException

def insert_knowledgebase(user_id: str, file_name: str, slice_count: int = 0, folder_id: int = None, status: str = 'success', error_msg: str = None, embed_provider: str = None, embed_model: str = None):
    """
    将知识库信息插入到 knowledgebases 表中。
    """
    db = next(get_db())  # 获取数据库会话
    try:
        db.execute(
            text(
                """
                INSERT INTO knowledgebases (user_id, file_name, slice_count, folder_id, status, error_msg, embed_provider, embed_model)
                VALUES (:user_id, :file_name, :slice_count, :folder_id, :status, :error_msg, :embed_provider, :embed_model)
                """
            ),
            {
                "user_id": user_id,
                "file_name": file_name,
                "slice_count": slice_count,
                "folder_id": folder_id,
                "status": status,
                "error_msg": error_msg,
                "embed_provider": embed_provider,
                "embed_model": embed_model
            }
        )
        db.commit()
    except SQLAlchemyError as e:
        db.rollback()
        raise RuntimeError(f"Failed to insert into knowledgebases: {str(e)}")
    finally:
        db.close()

def update_knowledgebase_status(user_id: str, file_name: str, folder_id: int = None, status: str = 'success', slice_count: int = 0, error_msg: str = None, embed_provider: str = None, embed_model: str = None):
    """
    更新知识库表中的状态和切片数量
    """
    db = next(get_db())
    try:
        # 准备更新字段
        update_fields = ["status = :status", "slice_count = :slice_count", "error_msg = :error_msg", "updated_at = NOW()"]
        params = {
            "status": status,
            "slice_count": slice_count,
            "error_msg": error_msg,
            "user_id": user_id,
            "file_name": file_name,
            "folder_id": folder_id
        }
        
        if embed_provider:
            update_fields.append("embed_provider = :embed_provider")
            params["embed_provider"] = embed_provider
        if embed_model:
            update_fields.append("embed_model = :embed_model")
            params["embed_model"] = embed_model
            
        where_clause = "WHERE user_id = :user_id AND file_name = :file_name AND folder_id "
        if folder_id is None:
            where_clause += "IS NULL"
        else:
            where_clause += "= :folder_id"
            
        sql = f"UPDATE knowledgebases SET {', '.join(update_fields)} {where_clause}"
        db.execute(text(sql), params)
        db.commit()
    except SQLAlchemyError as e:
        db.rollback()
        raise RuntimeError(f"Failed to update knowledgebase status: {str(e)}")
    finally:
        db.close()
def verify_user_knowledgebase(user_id: str):
    """
    验证用户是否有自己的知识库。
    """
    db = next(get_db())
    try:
        query_result = db.execute(
            text("SELECT id FROM knowledgebases WHERE user_id = :user_id LIMIT 1"),
            {"user_id": user_id}
        ).fetchone()

        if not query_result:
            raise HTTPException(status_code=461,detail="You do not have your own knowledge base yet.")
    except SQLAlchemyError as e:
        raise HTTPException(
            status_code=500,
            detail=f"Database operation failed: {str(e)}"
        )
    finally:
        db.close()

def get_task_stats(db: Session = None):
    """
    获取全局任务统计指标
    """
    is_internal_db = False
    if db is None:
        db = next(get_db())
        is_internal_db = True
    try:
        # 统计不同状态的任务数量
        query = text("""
            SELECT 
                status, 
                COUNT(*) as count,
                SUM(slice_count) as total_slices
            FROM knowledgebases 
            GROUP BY status
        """)
        results = db.execute(query).fetchall()
        
        stats = {
            "success": 0,
            "processing": 0,
            "failed": 0,
            "total_slices": 0
        }
        
        for row in results:
            status = row[0]
            count = row[1]
            slices = row[2] or 0
            if status in stats:
                stats[status] = count
            stats["total_slices"] += int(slices)
            
        return stats
    except SQLAlchemyError as e:
        print(f"Failed to get task stats: {str(e)}")
        return None
    finally:
        if is_internal_db:
            db.close()