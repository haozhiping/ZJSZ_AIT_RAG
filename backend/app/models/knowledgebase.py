from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from app.models.base import Base

class KnowledgeBase(Base):
    __tablename__ = "knowledgebase"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True)
    file_name = Column(String)
    slice_count = Column(Integer, default=0)
    status = Column(String(20), nullable=False, default='success')
    error_msg = Column(String, nullable=True)
    embed_provider = Column(String(50), nullable=True)
    embed_model = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now()) 