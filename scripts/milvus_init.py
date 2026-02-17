from __future__ import annotations
import sys
from pathlib import Path

# 把项目根目录加入 sys.path，避免 “No module named app”
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.vector_store import create_collection

if __name__ == "__main__":
    create_collection(drop_if_exists=True)
    print("milvus collection created (drop_if_exists=True)")
