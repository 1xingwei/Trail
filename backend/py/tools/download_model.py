"""预下载 embedding 模型（通过 hf-mirror.com）"""
import os
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

from sentence_transformers import SentenceTransformer

print("正在下载 BAAI/bge-small-zh-v1.5 ...")
m = SentenceTransformer("BAAI/bge-small-zh-v1.5")
print(f"下载完成！向量维度: {m.get_sentence_embedding_dimension()}")
