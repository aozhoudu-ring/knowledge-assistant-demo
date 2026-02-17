from __future__ import annotations
import hashlib
import random
from typing import List

DIM = 384

def hash_embed(text: str, dim: int = DIM) -> List[float]:
    """
    确定性 embedding：不依赖外部模型，保证 Demo 可跑通。
    3B 会替换为 bge-small-zh-v1.5。
    """
    text = (text or "").strip()
    h = hashlib.sha256(text.encode("utf-8")).digest()
    seed = int.from_bytes(h[:8], "big", signed=False)
    rng = random.Random(seed)
    vec = [rng.uniform(-1.0, 1.0) for _ in range(dim)]
    # L2 normalize
    norm = sum(x * x for x in vec) ** 0.5 or 1.0
    return [x / norm for x in vec]
