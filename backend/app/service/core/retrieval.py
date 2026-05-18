
from service.core.rag.nlp.search_v2 import Dealer
from service.core.rag.utils.es_conn import ESConnection

import json
# 创建 ElasticsearchConnection 实例
es_connection = ESConnection()

# 创建 Dealer 实例
dealer = Dealer(dataStore=es_connection)


from typing import List, Union

def retrieve_content(indexNames: Union[str, List[str]], question: str, embed_config: dict = None, boost_filename: bool = True):
    # 如果 indexNames 是列表，转换为逗号分隔的字符串
    if isinstance(indexNames, list):
        indexNames = ",".join(indexNames)

    # 执行搜索
    results = dealer.retrieval(question = question,
                               embd_mdl = None,
                               tenant_ids = indexNames,
                               kb_ids = None,
                               vector_similarity_weight=0.6,
                               page = 1,
                               page_size = 10,
                               embed_config = embed_config,
                               boost_filename = boost_filename
    )

    # 提取 chunks 中的信息
    extracted_data = []


    for i, chunk in enumerate(results['chunks'], start=1):
        content_with_weight = chunk.get('content_with_weight', 'N/A')
        # similarity = chunk.get('similarity', 'N/A')
        # vector_similarity = chunk.get('vector_similarity', 'N/A')
        # term_similarity = chunk.get('term_similarity', 'N/A')
        doc_id = chunk.get('doc_id', 'N/A')
        docnm = chunk.get('docnm_kwd', 'N/A')
        docnm = docnm.split("/")[-1]

        message = {
            "id": i,
            "document_id": doc_id,
            "document_name": docnm,
            'content_with_weight': content_with_weight,
            'score': chunk.get('similarity', 0)
        }
        
        extracted_data.append(message)

    return extracted_data


def get_file_chunks(indexName: str, file_name: str):
    """
    获取指定文件的所有切片内容，用于预览
    """
    try:
        # 构建查询条件：匹配 kb_id 和 docnm
        query = {
            "query": {
                "bool": {
                    "must": [
                        {"term": {"kb_id": indexName}},
                        {"term": {"docnm": file_name}}
                    ]
                }
            },
            "size": 10000,  # 获取所有切片
            "sort": [{"create_timestamp_flt": "asc"}]  # 按创建时间排序
        }
        
        res = es_connection.es.search(index=indexName, body=query)
        chunks = []
        for hit in res["hits"]["hits"]:
            source = hit["_source"]
            chunks.append({
                "id": source.get("id"),
                "content": source.get("content_with_weight", "N/A"),
                "docnm": source.get("docnm", "N/A")
            })
        return chunks
    except Exception as e:
        print(f"获取文件切片失败: {e}")
        return []


if __name__ == '__main__':
    res = retrieve_content(question="世运电路成长性如何", indexNames="test01")
    print(res)
    
    # 将提取的数据写入到文件
    # with open("output.txt", "w", encoding="utf-8") as file:
    #     for data in extracted_data:
    #         file.write(f"content_with_weight: {data['content_with_weight']}\n")
    #         file.write(f"similarity: {data['similarity']}\n")
    #         file.write(f"vector_similarity: {data['vector_similarity']}\n")
    #         file.write(f"term_similarity: {data['term_similarity']}\n")
    #         file.write("\n")
    
    # print("结果已写入到 output.txt 文件中")