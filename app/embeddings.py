from __future__ import annotations
import hashlib
import os
import random
from functools import lru_cache
from typing import List

# 维度与 Milvus schema 对齐（你现在的 collection 是 384 维）
DIM = 384

def hash_embed(text: str, dim: int = DIM) -> List[float]:
    """确定性 embedding：不依赖外部模型，保证 demo 可跑。"""
    text = (text or "").strip()
    h = hashlib.sha256(text.encode("utf-8")).digest()
    seed = int.from_bytes(h[:8], "big", signed=False)
    rng = random.Random(seed)
    vec = [rng.uniform(-1.0, 1.0) for _ in range(dim)]
    norm = sum(x * x for x in vec) ** 0.5 or 1.0
    return [x / norm for x in vec]

# 可选：bge（如果没装 sentence-transformers/torch，会自动回退 hash）
@lru_cache(maxsize=1)
def _get_bge_model():
    from sentence_transformers import SentenceTransformer
    model_name = os.getenv("DEMO_BGE_MODEL", "BAAI/bge-small-zh-v1.5")
    return SentenceTransformer(model_name)

def bge_embed(text: str) -> List[float]:
    m = _get_bge_model()
    v = m.encode([text], normalize_embeddings=True)
    vec = v[0].tolist()
    if len(vec) != DIM:
        raise ValueError(f"bge dim mismatch: got {len(vec)} expected {DIM}")
    return vec

def embed(text: str) -> List[float]:
    """
    统一入口：DEMO_EMBEDDER=bge 则优先 bge；失败自动回退 hash。
    默认 DEMO_EMBEDDER=hash。
    """
    mode = os.getenv("DEMO_EMBEDDER", "hash").lower().strip()
    if mode == "bge":
        try:
            return bge_embed(text)
        except Exception:
            return hash_embed(text)
    return hash_embed(text)
