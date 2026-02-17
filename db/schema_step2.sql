-- 中文子串检索建议启用 pg_trgm（可选，但很有用）
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE IF NOT EXISTS docs (
  doc_id text PRIMARY KEY,
  source_file text NOT NULL,
  category text NOT NULL,
  format text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chunks (
  chunk_id text PRIMARY KEY,
  doc_id text NOT NULL REFERENCES docs(doc_id) ON DELETE CASCADE,
  chunk_index integer NOT NULL,
  locator_page integer NULL,
  content text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_chunks_doc_id ON chunks(doc_id);
CREATE INDEX IF NOT EXISTS idx_docs_category ON docs(category);

-- 子串检索加速（如果 pg_trgm 可用）
CREATE INDEX IF NOT EXISTS idx_chunks_content_trgm ON chunks USING GIN (content gin_trgm_ops);
