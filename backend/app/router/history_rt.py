from fastapi import APIRouter, Depends, HTTPException, Query, Security
from sqlalchemy.orm import Session
from utils.database import get_db
from models.message import KnowledgeBase  
from schemas.message import FilestResponse , SessionListResponse, SessionResponse
from fastapi_jwt import JwtAuthorizationCredentials
from service.auth import access_security
from typing import List, Optional
from sqlalchemy import text ,select 
import traceback
from datetime import timedelta, datetime
from urllib.parse import unquote
from service.document_operations import delete_document

router = APIRouter()

############################
#   获取文档列表
############################

@router.get("/get_files", response_model=List[FilestResponse])
async def get_documents_by_user_id(
    folder_id: Optional[int] = Query(None, description="文件夹 ID，可选"),
    credentials: JwtAuthorizationCredentials = Security(access_security),
    db: Session = Depends(get_db)
):
    """
    获取用户上传的文档列表，需要用户认证
    """
    try:
        # 从 token 中获取用户 ID
        user_id = str(credentials.subject.get("user_id"))
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")

        # 构建查询语句
        stmt = select(KnowledgeBase).where(KnowledgeBase.user_id == user_id)
        if folder_id is not None:
            stmt = stmt.where(KnowledgeBase.folder_id == folder_id)
        
        # 执行查询
        result = db.execute(stmt).scalars().all()

        # 如果没有找到文档，返回空列表
        if not result:
            return []

        # 将查询结果转换为 Pydantic 模型
        documents = []
        for row in result:
            try:
                # 安全日期格式化函数
                def safe_strftime(dt):
                    if not dt: return ""
                    if isinstance(dt, datetime):
                        return dt.strftime("%Y-%m-%d %H:%M:%S")
                    return str(dt)

                documents.append(
                    FilestResponse(
                        user_id=str(getattr(row, 'user_id', '')),
                        file_name=str(getattr(row, 'file_name', '')),
                        folder_id=getattr(row, 'folder_id', None),
                        slice_count=int(getattr(row, 'slice_count', 0) or 0),
                        status=str(getattr(row, 'status', 'success') or 'success'),
                        error_msg=getattr(row, 'error_msg', None),
                        config=getattr(row, 'config', {}),
                        created_at=safe_strftime(getattr(row, 'created_at', None)),
                        updated_at=safe_strftime(getattr(row, 'updated_at', None))
                    )
                )
            except Exception as row_err:
                print(f"Error mapping specific row: {str(row_err)}")
                traceback.print_exc()
                continue

        return documents

    except HTTPException as e:
        raise e
    except Exception as e:
        print(f"CRITICAL: Failed to retrieve documents: {str(e)}")
        traceback.print_exc() # 这行会将报错打印到 Docker 控制台
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve documents: {str(e)}"
        )

############################
#   删除文档
############################

@router.delete("/delete_file/{file_name}")
async def delete_document_endpoint(
    file_name: str,
    credentials: JwtAuthorizationCredentials = Security(access_security),
    db: Session = Depends(get_db)
):
    try:
        # URL 解码文件名
        decoded_file_name = unquote(file_name)
        
        user_id = str(credentials.subject.get("user_id"))
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")

        # 调用 service 层的删除方法
        result = delete_document(user_id, decoded_file_name, db)
        
        if result["status"] == "error":
            raise HTTPException(status_code=404, detail=result["message"])
            
        return {"message": result["message"]}

    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/get_messages")
async def get_messages_by_session_id(
    session_id: str,
    credentials: JwtAuthorizationCredentials = Security(access_security),
    db: Session = Depends(get_db)
):
    try:
        user_id = str(credentials.subject.get("user_id"))
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")

        # 查询 messages 表中对应 session_id 的消息
        messages_data = db.execute(
            text("SELECT message_id, session_id, user_question, model_answer, documents, recommended_questions, think, created_at FROM messages WHERE session_id = :session_id"),
            {"session_id": session_id}
        ).fetchall()

        # 构造返回数据
        messages = []
        for message in messages_data:
            messages.append(
                {
                    "message_id": message.message_id,
                    "session_id": message.session_id,
                    "user_question": message.user_question,
                    "model_answer":message.model_answer,
                    "documents" : message.documents,
                    "recommended_questions" : message.recommended_questions,
                    "think" : message.think,
                    "created_at": message.created_at.strftime("%Y-%m-%d %H:%M:%S") if message.created_at else ""
                }
            )

        return messages

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve messages: {str(e)}"
        )
    
@router.get("/get_sessions", response_model=SessionListResponse)
async def get_sessions_by_user_id(
    credentials: JwtAuthorizationCredentials = Security(access_security),
    db: Session = Depends(get_db)
):
    try:
        user_id = str(credentials.subject.get("user_id"))
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")


        # 查询 sessions 表中对应 user_id 的所有会话
        sessions_data = db.execute(
            text("SELECT * FROM sessions WHERE user_id = :user_id"),
            {"user_id": user_id}
        ).fetchall()

        # 构造返回数据
        sessions = []
        for session in sessions_data:
            sessions.append(
                SessionResponse(
                    session_id=session.session_id,
                    session_name=session.session_name,
                    user_id=session.user_id,
                    created_at=session.created_at.strftime("%Y-%m-%d %H:%M:%S") if session.created_at else "",
                    updated_at=session.updated_at.strftime("%Y-%m-%d %H:%M:%S") if session.updated_at else ""
                )
            )

        return {"user_id": user_id, "sessions": sessions}

    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@router.delete("/delete_session/{session_id}")
async def delete_session(
    session_id: str,
    credentials: JwtAuthorizationCredentials = Security(access_security),
    db: Session = Depends(get_db)
):
    """
    删除指定的会话及其关联的所有聊天消息
    """
    try:
        user_id = str(credentials.subject.get("user_id"))
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")

        # 1. 删除关联的消息记录 (物理删除以节省存储)
        db.execute(
            text("DELETE FROM messages WHERE session_id = :session_id"),
            {"session_id": session_id}
        )
        
        # 2. 删除会话记录 (增加 user_id 校验，防止越权操作)
        result = db.execute(
            text("DELETE FROM sessions WHERE session_id = :session_id AND user_id = :user_id"),
            {"session_id": session_id, "user_id": user_id}
        )
        
        db.commit()

        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Session not found or permission denied")

        return {"status": "success", "message": "Session deleted successfully"}

    except HTTPException as e:
        db.rollback()
        raise e
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete session: {str(e)}"
        )