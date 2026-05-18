import os
from openai import OpenAI
from utils import logger
from dotenv import load_dotenv

load_dotenv()

class LLMProvider:
    """
    LLM 提供商管理类，支持多种模型接入（Ollama, DashScope, OpenAI 等）
    实现对对话模型 (Chat) 和向量化模型 (Embedding) 的独立配置与客户端缓存。
    """
    _instance = None
    _chat_client = None
    _embedding_client = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(LLMProvider, cls).__new__(cls)
        return cls._instance

    def get_client(self) -> OpenAI:
        """获取默认对话客户端 (Chat)"""
        return self.get_chat_client()

    def get_chat_client(self) -> OpenAI:
        """
        获取或初始化对话客户端
        """
        if self._chat_client:
            return self._chat_client

        provider = os.getenv("LLM_PROVIDER", "DASHSCOPE")
        api_key = os.getenv("LLM_API_KEY")
        base_url = os.getenv("LLM_BASE_URL")

        if provider.upper() == "OLLAMA":
            base_url = base_url or "http://host.docker.internal:11434/v1"
            api_key = api_key or "ollama"
        elif provider.upper() == "DASHSCOPE":
            base_url = base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1"
        
        logger.info(f"初始化 Chat 客户端: Provider={provider}, BaseURL={base_url}")

        try:
            self._chat_client = OpenAI(api_key=api_key, base_url=base_url)
            return self._chat_client
        except Exception as e:
            logger.error(f"创建 Chat 客户端失败: {str(e)}")
            raise e

    def get_embedding_client(self) -> OpenAI:
        """
        获取或初始化向量化客户端
        优先使用 EMBEDDING_* 环境变量，若缺失则回退到 LLM_* 变量
        """
        if self._embedding_client:
            return self._embedding_client

        # 尝试获取专门的 Embedding 配置，否则回退到通用 LLM 配置
        provider = os.getenv("EMBEDDING_PROVIDER") or os.getenv("LLM_PROVIDER", "DASHSCOPE")
        api_key = os.getenv("EMBEDDING_API_KEY") or os.getenv("LLM_API_KEY")
        base_url = os.getenv("EMBEDDING_BASE_URL") or os.getenv("LLM_BASE_URL")

        if provider.upper() == "OLLAMA":
            base_url = base_url or "http://host.docker.internal:11434/v1"
            api_key = api_key or "ollama"
        elif provider.upper() == "DASHSCOPE":
            base_url = base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1"
        
        logger.info(f"初始化 Embedding 客户端: Provider={provider}, BaseURL={base_url}")

        try:
            self._embedding_client = OpenAI(api_key=api_key, base_url=base_url)
            return self._embedding_client
        except Exception as e:
            logger.error(f"创建 Embedding 客户端失败: {str(e)}")
            raise e

    def get_custom_client(self, llm_provider: str = None, llm_api_key: str = None, llm_base_url: str = None) -> OpenAI:
        """
        创建临时自定义客户端（常用于 UI 实时配置覆盖）
        """
        if not llm_api_key and not llm_base_url:
            return self.get_chat_client()

        provider = llm_provider or os.getenv("LLM_PROVIDER", "DASHSCOPE")
        api_key = llm_api_key or os.getenv("LLM_API_KEY")
        base_url = llm_base_url or os.getenv("LLM_BASE_URL")

        if provider.upper() == "OLLAMA":
            base_url = base_url or "http://host.docker.internal:11434/v1"
            api_key = api_key or "ollama"
        elif provider.upper() == "DASHSCOPE":
            base_url = base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1"

        logger.info(f"创建自定义客户端: Provider={provider}, BaseURL={base_url}")
        return OpenAI(api_key=api_key, base_url=base_url)

    @property
    def model_name(self) -> str:
        return os.getenv("LLM_MODEL", "qwen2.5-7b-instruct")

    @property
    def embedding_model_name(self) -> str:
        # 优先使用专用变量
        return os.getenv("EMBEDDING_MODEL") or os.getenv("LLM_EMBEDDING_MODEL", "text-embedding-v3")

# 全局单例
llm_manager = LLMProvider()
