from __future__ import annotations
import hashlib
import os
from pathlib import Path
from typing import Iterable

import psycopg
from psycopg.rows import dict_row

DB_DSN = os.getenv("DEMO_DB_DSN", "postgresql://demo:demo_pwd@127.0.0.1:5432/demo_ka")

RAW_ROOT = Path("data/raw")
CHUNK_SIZE = 520
OVERLAP = 100

def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = OVERLAP) -> list[str]:
    text = text.replace("\r\n", "\n").strip()
    if not text:
        return []
    step = max(1, chunk_size - overlap)
    chunks = []
    i = 0
    n = len(text)
    while i < n:
        j = min(n, i + chunk_size)
        chunks.append(text[i:j])
        if j == n:
            break
        i += step
    return chunks

def doc_id_for(rel_path: str) -> str:
    # 稳定：相对路径 hash
    h = hashlib.sha1(rel_path.encode("utf-8")).hexdigest()[:16]
    return f"doc_{h}"

def iter_md_files(root: Path) -> Iterable[Path]:
    yield from root.rglob("*.md")

def category_for(path: Path) -> str:
    # data/raw/<category>/xxx.md
    try:
        return path.relative_to(RAW_ROOT).parts[0]
    except Exception:
        return "unknown"

def main() -> None:
    if not RAW_ROOT.exists():
        raise SystemExit(f"missing {RAW_ROOT}")

    files = list(iter_md_files(RAW_ROOT))
    if not files:
        print("no md files under data/raw")
        return

    with psycopg.connect(DB_DSN, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            for fp in files:
                rel = str(fp.relative_to(RAW_ROOT))
                cat = category_for(fp)
                text = fp.read_text(encoding="utf-8", errors="ignore")
                chunks = chunk_text(text)
                if not chunks:
                    continue

                doc_id = doc_id_for(rel)
                cur.execute(
                    """
                    INSERT INTO docs(doc_id, source_file, category, format)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (doc_id) DO UPDATE
                    SET source_file = EXCLUDED.source_file,
                        category = EXCLUDED.category,
                        format = EXCLUDED.format
                    """,
                    (doc_id, rel, cat, "md"),
                )

                # 清掉旧 chunks（简单起见）
                cur.execute("DELETE FROM chunks WHERE doc_id = %s", (doc_id,))

                for idx, content in enumerate(chunks, start=1):
                    chunk_id = f"{doc_id}_c{idx}"
                    page = idx  # MD 伪页码：chunk 序号
                    cur.execute(
                        """
                        INSERT INTO chunks(chunk_id, doc_id, chunk_index, locator_page, content)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (chunk_id, doc_id, idx, page, content),
                    )

            conn.commit()

    print(f"ingested md files: {len(files)}")

if __name__ == "__main__":
    main()
