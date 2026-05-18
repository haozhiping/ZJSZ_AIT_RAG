import logging
import asyncio
from typing import AsyncGenerator
import re

_log_queue = None
_main_loop = None

def get_queue():
    global _log_queue
    if _log_queue is None:
        _log_queue = asyncio.Queue(maxsize=100)
    return _log_queue

def set_main_loop(loop):
    global _main_loop
    _main_loop = loop

# 正则表达式用于匹配 ANSI 颜色代码
ANSI_ESCAPE = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

class QueueHandler(logging.Handler):
    """
    自定义日志处理器，将日志记录推送到 asyncio 队列中
    """
    def emit(self, record):
        try:
            # 格式化日志内容
            raw_msg = self.format(record)
            # 清除自带的 ANSI 颜色编码，保持前端干净展示
            msg = ANSI_ESCAPE.sub('', raw_msg)
            
            if _main_loop and _main_loop.is_running():
                def _push():
                    q = get_queue()
                    try:
                        if q.full():
                            q.get_nowait()
                        q.put_nowait(msg)
                    except asyncio.QueueEmpty:
                        pass
                    except asyncio.QueueFull:
                        pass
                
                # 安全地在主事件循环中推入日志
                _main_loop.call_soon_threadsafe(_push)
        except Exception:
            self.handleError(record)

async def log_generator() -> AsyncGenerator[str, None]:
    """
    生成器：从队列中读取日志并以 SSE 格式返回，包含心跳机制防止断连
    """
    q = get_queue()
    while True:
        try:
            # 等待 15 秒，如果没有新日志则发送心跳
            log_msg = await asyncio.wait_for(q.get(), timeout=15.0)
            yield f"data: {log_msg}\n\n"
        except asyncio.TimeoutError:
            # 发送 SSE 注释作为心跳包
            yield ": ping\n\n"
        except Exception:
            break
