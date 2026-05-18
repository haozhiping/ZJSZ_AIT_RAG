from fastapi import APIRouter, Depends, HTTPException, Security, status
from sqlalchemy.orm import Session
from sqlalchemy import select, delete
from typing import List
from database.knowledgebase_operations import get_db
from models.folder import Folder
from schemas.folder import FolderCreate, FolderResponse, FolderListResponse, FolderUpdate
from service.auth import access_security
from fastapi_jwt import JwtAuthorizationCredentials
from utils import logger

router = APIRouter()

@router.post("/folders", response_model=FolderResponse)
async def create_folder(
    folder: FolderCreate,
    credentials: JwtAuthorizationCredentials = Security(access_security),
    db: Session = Depends(get_db)
):
    try:
        user_id = str(credentials.subject.get("user_id"))
        new_folder = Folder(name=folder.name, user_id=user_id)
        db.add(new_folder)
        db.commit()
        db.refresh(new_folder)
        return new_folder
    except Exception as e:
        db.rollback()
        logger.error(f"创建文件夹失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/folders", response_model=FolderListResponse)
async def list_folders(
    credentials: JwtAuthorizationCredentials = Security(access_security),
    db: Session = Depends(get_db)
):
    user_id = str(credentials.subject.get("user_id"))
    stmt = select(Folder).where(Folder.user_id == user_id).order_by(Folder.created_at.desc())
    folders = db.execute(stmt).scalars().all()
    return {"folders": folders}

@router.put("/folders/{folder_id}", response_model=FolderResponse)
async def update_folder(
    folder_id: int,
    folder_update: FolderUpdate,
    credentials: JwtAuthorizationCredentials = Security(access_security),
    db: Session = Depends(get_db)
):
    user_id = str(credentials.subject.get("user_id"))
    stmt = select(Folder).where(Folder.id == folder_id, Folder.user_id == user_id)
    folder = db.execute(stmt).scalar_one_or_none()
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")
    
    folder.name = folder_update.name
    db.commit()
    db.refresh(folder)
    return folder

@router.delete("/folders/{folder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_folder(
    folder_id: int,
    credentials: JwtAuthorizationCredentials = Security(access_security),
    db: Session = Depends(get_db)
):
    user_id = str(credentials.subject.get("user_id"))
    
    # 1. 先删除该文件夹下的所有知识库文档记录 (级联删除)
    from models.message import KnowledgeBase
    kb_stmt = delete(KnowledgeBase).where(KnowledgeBase.folder_id == folder_id, KnowledgeBase.user_id == user_id)
    db.execute(kb_stmt)

    # 2. 删除文件夹本身
    stmt = delete(Folder).where(Folder.id == folder_id, Folder.user_id == user_id)
    result = db.execute(stmt)
    db.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Folder not found")
    return None
