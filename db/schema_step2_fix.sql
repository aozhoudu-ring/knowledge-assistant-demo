CREATE TABLE IF NOT EXISTS retrieval_hits (
  id bigserial PRIMARY KEY,
  tool_call_id uuid NOT NULL REFERENCES tool_calls(tool_call_id) ON DELETE CASCADE,
  message_id uuid NOT NULL REFERENCES messages(message_id) ON DELETE CASCADE,
  session_id uuid NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
  created_at timestamptz NOT NULL DEFAULT now(),

  category text NOT NULL,
  query text NOT NULL,

  rank integer NOT NULL,
  doc_id text NOT NULL,
  chunk_id text NOT NULL,
  source_file text NOT NULL,
  page integer NULL,
  score double precision NULL
);

CREATE INDEX IF NOT EXISTS idx_retrieval_hits_message_id ON retrieval_hits(message_id);
CREATE INDEX IF NOT EXISTS idx_retrieval_hits_category ON retrieval_hits(category);
CREATE INDEX IF NOT EXISTS idx_retrieval_hits_created_at ON retrieval_hits(created_at);
