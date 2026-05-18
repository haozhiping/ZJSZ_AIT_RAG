from sqlalchemy import Column, String, Text, TIMESTAMP, Float, JSON, UUID, func
from models.base import Base

class EvalTask(Base):
    """
    RAG 评估任务表
    用于存储对知识库或历史对话进行 RAGAS 审计的任务记录
    """
    __tablename__ = "eval_tasks"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    name = Column(String(255), nullable=False)
    
    # RAGAS 核心维度的均分 (0-1)
    faithfulness = Column(Float, nullable=True) # 忠实度
    answer_relevancy = Column(Float, nullable=True) # 答案相关性
    context_precision = Column(Float, nullable=True) # 上下文精准度
    
    status = Column(String(50), default="pending") # pending, running, success, failed
    report_json = Column(JSON, nullable=True) # 存储详细的评估报告明细

    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
