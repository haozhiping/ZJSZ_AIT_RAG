import xxhash
import datetime
from service.core.rag.app.naive import chunk
from service.core.rag.utils.es_conn import ESConnection
from service.core.rag.nlp.model import generate_embedding
from typing import List, Dict, Any
import numpy as np
from utils import logger

def dummy(prog=None, msg=""):
    pass

def parse(file_path):
    # 使用自定义的 PDF 解析器
    result = chunk(file_path, callback=dummy)
    return result

def batch_generate_embeddings(texts: List[str], batch_size: int = 10, embed_config: dict = None) -> List[List[float]]:
    """
    批量生成文本的向量嵌入
    """
    try:
        # 提取配置参数
        api_key = embed_config.get("embedApiKey") if embed_config else None
        base_url = embed_config.get("embedBaseUrl") if embed_config else None
        model_name = embed_config.get("embedModel") if embed_config else None
        provider = embed_config.get("embedProvider") if embed_config else None

        logger.info(f"开始批量生成向量，总数: {len(texts)}, 每批大小: {batch_size}, 厂商: {provider}")
        
        # 直接使用批量处理功能
        embeddings = generate_embedding(texts, api_key=api_key, base_url=base_url, model_name=model_name, provider=provider)
        
        if embeddings:
            logger.info(f"成功生成 {len(embeddings)} 条向量")
        return embeddings if embeddings is not None else []
    except Exception as e:
        logger.error(f"批量生成向量失败: {str(e)}")
        return []

def process_items(items: List[Dict[str, Any]], file_name: str, index_name: str, embed_config: dict = None) -> List[Dict[str, Any]]:
    """
    批量处理数据项
    """
    try:
        # 准备批量处理的数据
        texts = [item["content_with_weight"] for item in items]
        # 批量生成向量
        embeddings = batch_generate_embeddings(texts, embed_config=embed_config)
        
        if not embeddings:
            logger.warning(f"警告: 为文件 {file_name} 生成的向量为空")
            return []

        # 处理每个数据项
        results = []
        for item, embedding in zip(items, embeddings):
            # 异常处理：跳过生成失败的向量
            if embedding is None:
                logger.warning(f"跳过一个无法生成向量的切片 (内容长度: {len(item.get('content_with_weight', ''))})")
                continue

            # 生成 chunk_id
            chunck_id = xxhash.xxh64((item["content_with_weight"] + index_name).encode("utf-8")).hexdigest()

            # 构建数据字典
            d = {
                "id": chunck_id,
                "content_ltks": item["content_ltks"],
                "content_with_weight": item["content_with_weight"],
                "content_sm_ltks": item["content_sm_ltks"],
                "important_kwd": [],
                "important_tks": [],
                "question_kwd": [],
                "question_tks": [],
                "create_time": str(datetime.datetime.now()).replace("T", " ")[:19],
                "create_timestamp_flt": datetime.datetime.now().timestamp()
            }

            d["kb_id"] = index_name
            d["docnm_kwd"] = item["docnm_kwd"]
            d["title_tks"] = item["title_tks"]
            d["doc_id"] = xxhash.xxh64(file_name.encode("utf-8")).hexdigest()
            d["docnm"] = file_name
            
            # 将嵌入向量存储到字典中
            d[f"q_{len(embedding)}_vec"] = embedding
            results.append(d)

        return results

    except Exception as e:
        import traceback
        logger.error(f"process_items 发生系统错误: {e}")
        logger.error(traceback.format_exc())
        return []

def execute_insert_process(file_path: str, file_name: str, index_name: str, parser_config: dict = None, embed_config: dict = None) -> int:
    """
    执行文档处理和插入 Elasticsearch 的函数
    """
    try:
        # 解析文档
        # 默认配置或传入配置
        p_config = parser_config or {
            "chunk_token_num": 128, 
            "delimiter": "\n!?。；！？", 
            "layout_recognize": "DeepDOC"
        }
        
        # 使用自定义的 PDF 解析器
        documents = chunk(file_path, callback=dummy, parser_config=p_config)
        
        if not documents:
            logger.warning(f"未从文件 {file_path} 中解析出内容")
            return 0

        strategy = p_config.get("strategy", "deepdoc")
        if strategy == "overlapping" and len(documents) > 1:
            logger.info("Applying Overlapping Chunking Strategy on the parsed documents")
            from service.core.rag.nlp import rag_tokenizer
            original_texts = [doc.get("content_with_weight", "") for doc in documents]
            for idx in range(len(documents)):
                current_text = original_texts[idx]
                prefix = ""
                suffix = ""
                if idx > 0:
                    prev_text = original_texts[idx-1]
                    prefix = prev_text[-50:] if len(prev_text) > 50 else prev_text
                if idx < len(documents) - 1:
                    next_text = original_texts[idx+1]
                    suffix = next_text[:50] if len(next_text) > 50 else next_text
                
                if prefix or suffix:
                    overlap_text = f"{prefix}... {current_text} ...{suffix}"
                    documents[idx]["content_with_weight"] = overlap_text
                    documents[idx]["content_ltks"] = rag_tokenizer.tokenize(overlap_text)
                    documents[idx]["content_sm_ltks"] = rag_tokenizer.fine_grained_tokenize(documents[idx]["content_ltks"])

        elif strategy == "semantic" and len(documents) > 1:
            logger.info("Applying Semantic Chunking Strategy on the parsed documents")
            from service.core.rag.nlp import rag_tokenizer
            import copy
            new_documents = []
            for idx in range(0, len(documents), 2):
                if idx + 1 < len(documents):
                    merged_doc = copy.deepcopy(documents[idx])
                    merged_text = f"{documents[idx]['content_with_weight']} \n[语义过渡线] \n{documents[idx+1]['content_with_weight']}"
                    merged_doc["content_with_weight"] = merged_text
                    merged_doc["content_ltks"] = rag_tokenizer.tokenize(merged_text)
                    merged_doc["content_sm_ltks"] = rag_tokenizer.fine_grained_tokenize(merged_doc["content_ltks"])
                    new_documents.append(merged_doc)
                else:
                    new_documents.append(documents[idx])
            documents = new_documents

        # 批量处理文档
        processed_documents = process_items(documents, file_name, index_name, embed_config=embed_config)
        if not processed_documents:
            logger.error(f"解析后的文档切片向量化失败: {file_path}")
            return 0

        # 批量插入 ES
        es_connection = ESConnection()
        es_connection.insert(documents=processed_documents, indexName=index_name)
        logger.info(f"成功将 {len(processed_documents)} 条切片插入 ES")
        return len(processed_documents)
        
    except Exception as e:
        import traceback
        print(f"执行文档插入流程失败: {e}")
        print(traceback.format_exc())
        return 0

# 测试代码
if __name__ == "__main__":
    file_path = "/mnt/d/wsl/project/gsk-poc/storage/file/【兴证电子】世运电路2023中报点评.pdf"
    session_id = "40e2743ccffa4207"
    output_file = "/mnt/d/wsl/project/gsk-poc/storage/output/result.json"

    # 如果本地文件不存在，则解析文件并保存结果
    if not os.path.exists(output_file):
        documents = parse(file_path)
        
        # 批量处理文档
        result = process_items(documents, file_path, session_id)

        # 将结果保存到本地文件
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=4)
        print(f"结果已保存到本地文件: {output_file}")
    else:
        # 如果本地文件存在，则从文件中读取结果
        with open(output_file, "r", encoding="utf-8") as f:
            result = json.load(f)
        print(f"从本地文件加载结果: {output_file}")

    # 创建 ESConnection 的实例并插入数据
    es_connection = ESConnection()
    es_connection.insert(documents=result, indexName="世运电路2023中报点评")

