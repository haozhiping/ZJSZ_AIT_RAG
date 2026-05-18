from sqlalchemy import Column, String, Text, TIMESTAMP, Integer, Float, JSON
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from models.base import Base

class Message(Base):
    __tablename__ = "messages"

    message_id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    session_id = Column(String(16), nullable=False)
    user_question = Column(Text, nullable=False)
    model_answer = Column(Text, nullable=False)
    
    # --- 实战级监控字段 ---
    latency_ms = Column(Integer, nullable=True) # 响应耗时
    tokens_used = Column(Integer, nullable=True) # Token 消耗数
    eval_score = Column(Float, nullable=True)   # 瞬时 RAGAS 评分 (如果有)
    
    # 结构化引用来源
    documents = Column(JSONB, nullable=True) 
    
    created_at = Column(TIMESTAMP, server_default=func.now())
    retrieval_content = Column(Text)
    think = Column(Text) # 模型思维链存储
    
    # 推理溯源字段
    llm_provider = Column(String(50), nullable=True)
    llm_model = Column(String(100), nullable=True)
    embed_provider = Column(String(50), nullable=True)
    embed_model = Column(String(100), nullable=True)

    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

class KnowledgeBase(Base):
    """
    保留原有模型逻辑，后续建议迁移至独立文件以满足规范
    """
    __tablename__ = 'knowledgebases'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(255), nullable=False)
    file_name = Column(String(255), nullable=False)
    folder_id = Column(Integer, nullable=True)
    slice_count = Column(Integer, default=0)
    status = Column(String(20), nullable=False, default='success')
    error_msg = Column(Text, nullable=True)
    # config = Column(JSONB, nullable=True, server_default='{}') # 用于存储用户/知识库个性化配置
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), onupdate=func.now())
