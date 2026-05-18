from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from utils.log_handler import log_generator

router = APIRouter()

@router.get("/stream_logs")
async def stream_logs():
    """
    SSE 终点，用于实时推送后端日志到前端
    """
    return StreamingResponse(log_generator(), media_type="text/event-stream")
