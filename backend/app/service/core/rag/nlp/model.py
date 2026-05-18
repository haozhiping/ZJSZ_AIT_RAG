from llama_index.core.data_structs import Node
from llama_index.core.schema import NodeWithScore
from llama_index.postprocessor.dashscope_rerank import DashScopeRerank
import numpy as np
from typing import List

from service.core.llm_provider import llm_manager
import os
from dotenv import load_dotenv
load_dotenv()

def get_chat_completion_block(session_id, question, references):
    """
    结合知识库内容生成回答，并在回答中标注引用来源。

    :param question: 用户问题
    :param references: 知识库内容，格式为 [{"id": 1, "content": "..."}, ...]
    :return: 模型的回答
    """
    try:
        
        # 通过统一管理类获取 LLM 客户端和模型
        client = llm_manager.get_client()
        model = llm_manager.model_name
        # 格式化参考内容
        formatted_references = "\n".join([f"[{ref['id']}] {ref['content']}" for ref in references])
    
        # 构造提示词
        
    
        # 调用模型生成回答
        completion = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            stream=False,
        )
    
        return completion.choices[0].message.content

    except Exception as e:
        return f"Error: {str(e)}"

def rerank_similarity(query, texts):
    """
    使用重排序模型对检索结果进行精排。
    """
    try:
        import dashscope
        # 优先使用专属 Key，否则回退到通用 LLM Key
        api_key = os.getenv("DASHSCOPE_API_KEY") or os.getenv("LLM_API_KEY")
        
        if not api_key:
            logger.warning("未检测到 DashScope API Key，跳过重排序环节。")
            return None, None

        # 显式设置 SDK 全局 Key，防止部分环境下 SDK 无法自动加载
        dashscope.api_key = api_key
        
        # 创建节点列表
        nodes = [NodeWithScore(node=Node(text=text), score=1.0) for text in texts]

        # 初始化 DashScopeRerank
        dashscope_rerank = DashScopeRerank(top_n=len(texts), api_key=api_key)

        # 执行重排序
        results = dashscope_rerank.postprocess_nodes(nodes, query_str=query)

        # 提取分数
        scores = [res.score for res in results]
        scores = np.array(scores)

        return scores, None
        
    except Exception as e:
        logger.error(f"重排序(Rerank)失败: {str(e)}。系统将降级使用基础检索分数。")
        return None, None




def generate_embedding(text: str | List[str], api_key: str = None, base_url: str = None, model_name: str = None, provider: str = None, dimensions: int = 1024, encoding_format: str = "float", max_batch_size: int = 10):
    """
    生成文本的向量嵌入
    
    Args:
        text: 单个文本或文本列表
        api_key: API密钥
        base_url: API基础URL
        model_name: 模型名称
        dimensions: 向量维度
        encoding_format: 编码格式
        max_batch_size: 最大批量大小，默认为10（阿里云DashScope限制）
    
    Returns:
        单个文本时返回向量，文本列表时返回向量列表
    """
    # 初始化客户端和模型
    if api_key or base_url or model_name or provider: # 只要传了其中之一，就尝试创建自定义客户端
        client = llm_manager.get_custom_client(
            llm_provider=provider, 
            llm_api_key=api_key,
            llm_base_url=base_url
        )
    else:
        client = llm_manager.get_embedding_client()
        
    target_model = model_name or llm_manager.embedding_model_name

    # 如果是单个文本，直接处理
    if isinstance(text, str):
        try:
            completion = client.embeddings.create(
                model=target_model,
                input=text,
                dimensions=dimensions,
                encoding_format=encoding_format
            )
            return completion.data[0].embedding
        except Exception as e:
            print(f"OpenAI API 请求失败: {e}")
            return None
    
    # 如果是文本列表，需要分批处理
    if isinstance(text, list):
        all_embeddings = []
        
        # 分批处理
        for i in range(0, len(text), max_batch_size):
            batch = text[i:i + max_batch_size]
            
            try:
                completion = client.embeddings.create(
                    model=target_model,
                    input=batch,
                    dimensions=dimensions,
                    encoding_format=encoding_format
                )
                
                # 收集这一批的向量
                batch_embeddings = [item.embedding for item in completion.data]
                all_embeddings.extend(batch_embeddings)
                
            except Exception as e:
                print(f"OpenAI API 批量请求失败 (batch {i//max_batch_size + 1}): {e}")
                # 如果批量失败，为这一批添加空向量
                all_embeddings.extend([None] * len(batch))
        
        return all_embeddings


# 示例调用
if __name__ == "__main__":
    # 示例调用
    question = "法国的首都是哪里？"
    references = [
        {"id": 1, "content": "法国的首都是巴黎。"},
        {"id": 2, "content": "巴黎是欧洲的文化中心之一。"},
    ]
    session_id = "sd"
    
    response = get_chat_completion_block(session_id, question, references)
    print(response)