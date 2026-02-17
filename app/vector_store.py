from __future__ import annotations
import os
from functools import lru_cache
from typing import List, Tuple

from pymilvus import (
    connections, utility, FieldSchema, CollectionSchema, DataType, Collection
)

from .embeddings import DIM

COLLECTION_NAME = os.getenv("DEMO_MILVUS_COLLECTION", "demo_chunks")
MILVUS_HOST = os.getenv("DEMO_MILVUS_HOST", "127.0.0.1")
MILVUS_PORT = os.getenv("DEMO_MILVUS_PORT", "19530")

def connect() -> None:
    connections.connect(alias="default", host=MILVUS_HOST, port=MILVUS_PORT)

@lru_cache(maxsize=1)
def get_collection() -> Collection:
    connect()
    if not utility.has_collection(COLLECTION_NAME):
        raise RuntimeError(f"milvus collection not found: {COLLECTION_NAME} (run scripts/milvus_init.py)")
    col = Collection(COLLECTION_NAME)
    col.load()
    return col

def create_collection(drop_if_exists: bool = False) -> None:
    connect()
    if utility.has_collection(COLLECTION_NAME):
        if drop_if_exists:
            utility.drop_collection(COLLECTION_NAME)
        else:
            return

    fields = [
        FieldSchema(name="chunk_id", dtype=DataType.VARCHAR, is_primary=True, auto_id=False, max_length=64),
        FieldSchema(name="doc_id", dtype=DataType.VARCHAR, max_length=32),
        FieldSchema(name="category", dtype=DataType.VARCHAR, max_length=32),
        FieldSchema(name="source_file", dtype=DataType.VARCHAR, max_length=256),
        FieldSchema(name="page", dtype=DataType.INT64),
        FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=DIM),
    ]
    schema = CollectionSchema(fields=fields, description="demo chunks vectors")
    col = Collection(COLLECTION_NAME, schema=schema)

    # small demo：IVF_FLAT 足够
    index_params = {"index_type": "IVF_FLAT", "metric_type": "IP", "params": {"nlist": 64}}
    col.create_index(field_name="embedding", index_params=index_params)
    col.load()

def search(query_vec: List[float], expr: str, top_k: int) -> List[Tuple[str, float]]:
    col = get_collection()
    params = {"metric_type": "IP", "params": {"nprobe": 10}}
    res = col.search(
        data=[query_vec],
        anns_field="embedding",
        param=params,
        limit=top_k,
        expr=expr,
        output_fields=["chunk_id"],
    )
    hits = []
    for h in res[0]:
        # primary key 是 chunk_id（VARCHAR）
        hits.append((str(h.id), float(h.score)))
    return hits
