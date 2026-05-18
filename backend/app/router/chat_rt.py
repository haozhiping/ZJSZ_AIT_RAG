from fastapi import APIRouter, Body, UploadFile, File, HTTPException, Query, Security, status, Depends, BackgroundTasks
import uuid
from schemas.chat import SessionResponse, ChatRequest
from fastapi.responses import StreamingResponse
import os
from dotenv import load_dotenv
from typing import List, Optional
from service.core.file_parse import execute_insert_process
from service.core.api.utils.file_utils import get_project_base_directory
from fastapi_jwt import JwtAuthorizationCredentials
from service.core.retrieval import retrieve_content, get_file_chunks
from service.core.chat import get_chat_completion
from service.auth import access_security
from utils import logger
from database.knowledgebase_operations import insert_knowledgebase, verify_user_knowledgebase, update_knowledgebase_status
from sqlalchemy.orm import Session
from sqlalchemy import select
from models.message import KnowledgeBase
from utils.database import get_db
from service.quick_parse_service import quick_parse_service
from service.document_upload_service import DocumentUploadService
from schemas.document_upload import DocumentUploadResponse, SessionDocumentsResponse, SessionDocumentSummary
import os

# 加载 .env 文件
load_dotenv()

# 配置日志
logger.info(f"ES_HOST: {os.getenv('ES_HOST')}")
logger.info(f"ELASTICSEARCH_URL: {os.getenv('ELASTICSEARCH_URL')}")

router = APIRouter()

##################################
# 创建一个新的对话 Session
##################################

@router.post("/create_session", response_model=SessionResponse)
async def create_session(
    credentials: JwtAuthorizationCredentials = Security(access_security),
):
    try:
        user_id = credentials.subject.get("user_id")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")

        session_id = str(uuid.uuid4()).replace("-", "")[:16]

        return {
            "session_id": session_id,
            "status": "success",
            "message": "Session created successfully"
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

##################################
# 快速文档解析接口
##################################

@router.post("/quick_parse")
async def quick_parse_document(
    session_id: str = Query(..., description="会话ID"),
    file: UploadFile = File(..., description="要解析的文档"),
    credentials: JwtAuthorizationCredentials = Security(access_security),
    db: Session = Depends(get_db),
):
    """
    快速文档解析接口
    - 支持文档格式：docx, pdf, txt
    - 限制文档页数不超过4页
    - 每个session_id只能传递一个文档
    - 解析结果存储到Redis，保存时间为2小时
    """
    try:
        user_id = str(credentials.subject.get("user_id"))
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")

        # 读取文件内容
        file_content = await file.read()
        
        # 获取文件信息
        file_size = len(file_content)
        file_extension = os.path.splitext(file.filename)[1].lower() if file.filename else ""
        document_type = file_extension.replace(".", "") if file_extension else "unknown"
        
        # 调用服务层处理业务逻辑
        result = quick_parse_service.quick_parse_document(
            session_id=session_id,
            filename=file.filename,
            file_content=file_content
        )
        
        # 记录文档上传信息到数据库
        try:
            DocumentUploadService.create_upload_record(
                db=db,
                session_id=session_id,
                document_name=file.filename,
                document_type=document_type,
                file_size=file_size
            )
            logger.info(f"文档上传记录已保存: session_id={session_id}, document_name={file.filename}")
        except Exception as db_error:
            logger.error(f"保存文档上传记录失败: {str(db_error)}")
            # 数据库记录失败不影响主要功能，继续返回解析结果
        
        logger.info(f"用户 {user_id} 的文档解析完成，session_id: {session_id}")
        return result

    except HTTPException as e:
        logger.error(f"快速解析错误: {str(e)}")
        raise e
    except Exception as e:
        logger.exception(f"快速解析发生未知错误: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"内部服务器错误: {str(e)}"
        )

##################################
# 获取解析内容接口
##################################

@router.get("/get_parsed_content")
async def get_parsed_content(
    session_id: str = Query(..., description="会话ID"),
    credentials: JwtAuthorizationCredentials = Security(access_security),
):
    """
    获取已解析的文档内容
    """
    try:
        user_id = str(credentials.subject.get("user_id"))
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")

        # 调用服务层获取内容
        result = quick_parse_service.get_parsed_content(session_id)
        
        logger.info(f"用户 {user_id} 获取解析内容，session_id: {session_id}")
        return result

    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

##################################
# 基于ragflow知识库对话
##################################

@router.post("/chat_on_docs")
async def chat_on_docs(
    background_tasks: BackgroundTasks,
    session_id: str = Query(...),
    request: ChatRequest = Body(..., description="User message"),
    credentials: JwtAuthorizationCredentials = Security(access_security),
):
    try:
        user_id = str(credentials.subject.get("user_id"))
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
        
        logger.info(f"开始处理用户 {user_id} 的请求，session_id: {session_id}")
        question = request.message
        
        # --- 第一轨：知识库检索 (ES 智能探测) ---
        # 索引规范：user_id (根目录) | user_id/folder_id (特定文件夹)
        kb_indices = [user_id] # 默认总是包含根目录，确保全量检索
        
        if request.kb_ids:
            # 定向检索模式
            for kid in request.kb_ids:
                skid = str(kid)
                # 过滤掉表示根目录的占位符
                if skid.lower() in ["root", "none", "null", "undefined", "0"]:
                    continue
                # 拼接文件夹索引
                folder_index = skid if "/" in skid else f"{user_id}/{skid}"
                if folder_index not in kb_indices:
                    kb_indices.append(folder_index)
        else:
            # 自动模式：尝试探测并包含所有子文件夹索引
            try:
                from models.folder import Folder
                db = next(get_db())
                try:
                    stmt = select(Folder.id).where(Folder.user_id == user_id)
                    folder_ids = db.execute(stmt).scalars().all()
                    for fid in folder_ids:
                        f_idx = f"{user_id}/{fid}"
                        if f_idx not in kb_indices:
                            kb_indices.append(f_idx)
                finally:
                    db.close()
            except Exception as e:
                logger.error(f"探测子文件夹失败: {str(e)}")
        
        logger.info(f"最终检索目标索引集: {kb_indices}")

        # 执行 ES 检索
        references = []
        try:
            # 提取嵌入参数配置
            embed_config = None
            if request.config:
                embed_config = {
                    "embedProvider": request.config.embedProvider,
                    "embedModel": request.config.embedModel,
                    "embedApiKey": request.config.embedApiKey,
                    "embedBaseUrl": request.config.embedBaseUrl
                }
            # 提取文件名增强配置
            boost_filename = True
            if request.config and hasattr(request.config, 'boostFilename'):
                 boost_filename = request.config.boostFilename

            logger.info(f"检索使用的向量配置: {embed_config}")
            references = retrieve_content(kb_indices, question, embed_config=embed_config, boost_filename=boost_filename)
            logger.info(f"ES 轨道检索完成，获取到 {len(references)} 条片段，文件名增强={boost_filename}")
        except Exception as e:
            logger.warn(f"ES 轨道检索失败（索引可能尚未建立）: {str(e)}")

        # --- 第二轨：对话实时文档检索 (已收敛至 get_chat_completion 统一处理) ---
        # 移除了此处的重复注入逻辑，防止索引冲突

        # --- 汇总输出 ---
        logger.info(f"双轨检索完成，总计 {len(references)} 组参考基准，开始模型推理...")
        llm_config = request.config.dict() if request.config else None
        
        return StreamingResponse(
            get_chat_completion(session_id, question, references, user_id, llm_config, background_tasks),
            media_type="text/event-stream"
        )
    
    except HTTPException as e:
        logger.error(f"HTTP错误: {str(e)}")
        raise e
    except Exception as e:
        logger.exception(f"发生未知错误: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@router.post("/upload_files")
async def upload_files(
    background_tasks: BackgroundTasks,
    session_id: Optional[str] = Query(None),
    strategy: Optional[str] = Query(None, description="切分策略"),
    folder_id: Optional[int] = Query(None, description="文件夹 ID"),
    embed_provider: Optional[str] = Query(None),
    embed_model: Optional[str] = Query(None),
    embed_api_key: Optional[str] = Query(None),
    embed_base_url: Optional[str] = Query(None),
    files: List[UploadFile] = File(...),
    credentials: JwtAuthorizationCredentials = Security(access_security),
    db: Session = Depends(get_db)
):
    try:
        user_id = str(credentials.subject.get("user_id"))
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")

        logger.info(f"收到文件上传请求，用户: {user_id}, 会话: {session_id}, 策略: {strategy}, 文件夹: {folder_id}")

        # 如果没有 session_id，使用 user_id 作为基础 session_id
        base_session_id = session_id if session_id is not None else user_id
        
        # 确保 storage/file 文件夹存在
        storage_dir = os.path.join(get_project_base_directory(), "storage/file")
        
        # 如果有 folder_id，将其包含在路径中以避免重名冲突
        if folder_id:
            # 统一存储路径：storage/file/user_id/folder_id/filename
            session_dir = os.path.join(storage_dir, user_id, str(folder_id))
            es_index_name = f"{user_id}/{folder_id}"
        else:
            # 根目录存储：storage/file/user_id/filename
            session_dir = os.path.join(storage_dir, user_id)
            es_index_name = user_id
            
        if not os.path.exists(session_dir):
            os.makedirs(session_dir, exist_ok=True)
        
        # 检查文件名是否重复
        existing_files = []
        for file in files:
            file_name = file.filename
            # 查询数据库中该文件夹下是否已存在该文件名
            folder_id_val = folder_id if folder_id is not None else None
            stmt = select(KnowledgeBase).where(
                KnowledgeBase.user_id == user_id,
                KnowledgeBase.file_name == file_name,
                KnowledgeBase.folder_id == folder_id_val
            )
            existing_file = db.execute(stmt).scalar_one_or_none()
            if existing_file:
                existing_files.append(file_name)
        
        if existing_files:
            raise HTTPException(
                status_code=400,
                detail=f"以下文件已存在，请勿重复上传: {', '.join(existing_files)}"
            )

        # 处理文件上传
        successful_files = []
        failed_files = []
        
        for file in files:
            file_name = file.filename
            file_path = os.path.join(session_dir, file_name)
            
            try:
                # 读取文件内容
                file_content = await file.read()
                
                # 验证文件内容不为空
                if not file_content:
                    failed_files.append(f"{file_name}: 文件内容为空")
                    continue
                
                # 对于 Excel 文件，进行额外验证
                if file_name.lower().endswith(('.xlsx', '.xls')):
                    # 检查文件头，xlsx 文件应该是 ZIP 格式
                    if file_name.lower().endswith('.xlsx'):
                        # XLSX 文件应该以 PK 开头（ZIP 文件头）
                        if not file_content.startswith(b'PK'):
                            failed_files.append(f"{file_name}: 不是有效的 XLSX 文件格式，可能是 XLS 文件")
                            continue
                    elif file_name.lower().endswith('.xls'):
                        # XLS 文件有特定的文件头
                        if not (file_content.startswith(b'\xd0\xcf\x11\xe0') or 
                               file_content.startswith(b'\x09\x08')):
                            failed_files.append(f"{file_name}: 不是有效的 XLS 文件格式")
                            continue
                
                # 保存文件到本地
                with open(file_path, "wb") as buffer:
                    buffer.write(file_content)
                
                # 验证文件大小
                if os.path.getsize(file_path) != len(file_content):
                    failed_files.append(f"{file_name}: 文件保存失败，大小不匹配")
                    continue
                
                # 确认文件存储路径 (与 session_dir 保持一致)
                if folder_id:
                    file_url = os.path.join(storage_dir, user_id, str(folder_id), file_name)
                else:
                    file_url = os.path.join(storage_dir, user_id, file_name)
                
                # 先在数据库中插入一个 parsing 状态的记录，供前端展示进度
                insert_knowledgebase(
                    user_id, file_name, slice_count=0, folder_id=folder_id, 
                    status='processing',
                    embed_provider=embed_provider,
                    embed_model=embed_model
                )
                logger.info(f"File saved, added processing record and pushed to background: {file_url} with index: {es_index_name}")
                
                # 定义后台解析任务
                def _parse_task(f_url, f_name, es_idx, u_id, f_id, parser_config, embed_config):
                    try:
                        count = execute_insert_process(
                            f_url, f_name, es_idx, 
                            parser_config=parser_config,
                            embed_config=embed_config
                        )
                        logger.info(f"数据插入es成功: {f_name}, 切片数量: {count}")
                        
                        update_knowledgebase_status(
                            u_id, f_name, folder_id=f_id, status='success', slice_count=count,
                            embed_provider=embed_config.get("embedProvider"),
                            embed_model=embed_config.get("embedModel")
                        )
                        logger.info(f"后台数据插入pg且更新状态成功: {f_name}")
                    except Exception as parse_error:
                        logger.error(f"后台文件解析失败 {f_name}: {str(parse_error)}")
                        update_knowledgebase_status(u_id, f_name, folder_id=f_id, status='failed', error_msg=str(parse_error))
                        # 清理失败的文件
                        if os.path.exists(f_url):
                            try:
                                os.remove(f_url)
                            except:
                                pass

                # 映射解析配置
                strategy_val = strategy or "deepdoc"
                layout_rec = "DeepDOC" if strategy_val == "deepdoc" else "Plain Text"
                p_config = {
                    "chunk_token_num": 128,
                    "delimiter": "\n!?。；！？",
                    "layout_recognize": layout_rec,
                    "strategy": strategy_val
                }
                
                # 提取嵌入配置
                e_config = {
                    "embedProvider": embed_provider,
                    "embedModel": embed_model,
                    "embedApiKey": embed_api_key,
                    "embedBaseUrl": embed_base_url
                }

                # 提交给后台任务，不再阻塞主事件循环
                background_tasks.add_task(_parse_task, file_url, file_name, es_index_name, user_id, folder_id, p_config, e_config)
                successful_files.append(file_name)
                        
            except Exception as e:
                logger.error(f"处理文件失败 {file_name}: {str(e)}")
                failed_files.append(f"{file_name}: 处理失败 - {str(e)}")
                continue

        # 构建返回结果
        if successful_files and not failed_files:
            return {
                "status": "success",
                "message": "所有文件已推入后台解析队列",
                "successful_files": successful_files,
                "total_files": len(files)
            }
        elif successful_files and failed_files:
            return {
                "status": "partial_success",
                "message": f"部分文件已推入后台队列，{len(successful_files)} 个排队中，{len(failed_files)} 个失败",
                "successful_files": successful_files,
                "failed_files": failed_files,
                "total_files": len(files)
            }
        else:
            raise HTTPException(
                status_code=400,
                detail={
                    "status": "failed",
                    "message": "所有文件解析失败",
                    "failed_files": failed_files,
                    "total_files": len(files)
                }
            )
    
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.exception(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

##################################
# 查询会话文档上传信息接口
##################################

@router.get("/sessions/{session_id}/documents", response_model=SessionDocumentsResponse)
async def get_session_documents(
    session_id: str,
    credentials: JwtAuthorizationCredentials = Security(access_security),
    db: Session = Depends(get_db),
):
    """
    获取指定会话的所有文档上传记录
    """
    try:
        user_id = str(credentials.subject.get("user_id"))
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")

        # 获取会话的所有文档记录
        documents = DocumentUploadService.get_session_documents(db, session_id)
        has_documents = len(documents) > 0
        
        return SessionDocumentsResponse(
            session_id=session_id,
            has_documents=has_documents,
            documents=[DocumentUploadResponse.from_orm(doc) for doc in documents],
            total_count=len(documents)
        )
        
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.exception(f"获取会话文档信息失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/sessions/{session_id}/documents/summary", response_model=SessionDocumentSummary)
async def get_session_document_summary(
    session_id: str,
    credentials: JwtAuthorizationCredentials = Security(access_security),
    db: Session = Depends(get_db),
):
    """
    获取指定会话的文档上传摘要信息
    """
    try:
        user_id = str(credentials.subject.get("user_id"))
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")

        # 检查是否有上传的文档
        has_documents = DocumentUploadService.has_uploaded_documents(db, session_id)
        
        # 获取最新的文档信息
        latest_document = DocumentUploadService.get_latest_document(db, session_id)
        
        # 获取总文档数量
        all_documents = DocumentUploadService.get_session_documents(db, session_id)
        total_documents = len(all_documents)
        
        return SessionDocumentSummary(
            session_id=session_id,
            has_documents=has_documents,
            latest_document_name=latest_document.document_name if latest_document else None,
            latest_document_type=latest_document.document_type if latest_document else None,
            latest_upload_time=latest_document.upload_time if latest_document else None,
            total_documents=total_documents
        )
        
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.exception(f"获取会话文档摘要失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/get_chunks")
async def get_chunks(
    file_name: str = Query(..., description="文件名"),
    session_id: Optional[str] = Query(None, description="会话ID（ES索引名）"),
    credentials: JwtAuthorizationCredentials = Security(access_security),
):
    """
    根据文件名和会话ID从 ES 获取切片内容预览
    """
    try:
        user_id = str(credentials.subject.get("user_id"))
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")

        # fallback: 如果没有传 session_id，则默认使用 user_id (通常上传时默认是 user_id)
        target_session = session_id or user_id
        chunks = get_file_chunks(target_session, file_name)
        return {
            "status": "success",
            "chunks": chunks,
            "total": len(chunks)
        }
    except Exception as e:
        logger.exception(f"获取解析切片失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )