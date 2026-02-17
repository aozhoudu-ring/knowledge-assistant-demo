CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS sessions (
  session_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  created_at timestamptz NOT NULL DEFAULT now(),
  client_tag text NULL
);

CREATE TABLE IF NOT EXISTS messages (
  message_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id uuid NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
  created_at timestamptz NOT NULL DEFAULT now(),
  user_query text NOT NULL,
  category text NOT NULL DEFAULT 'all',
  response_json jsonb NULL,
  json_valid boolean NOT NULL DEFAULT false,
  citations_count integer NOT NULL DEFAULT 0,
  strict_citations_count integer NOT NULL DEFAULT 0,
  uncertainty boolean NOT NULL DEFAULT false,
  retrieval_rounds integer NOT NULL DEFAULT 0,
  retrieval_total_hits integer NOT NULL DEFAULT 0,
  latency_ms integer NULL
);
CREATE INDEX IF NOT EXISTS idx_messages_created_at ON messages(created_at);
CREATE INDEX IF NOT EXISTS idx_messages_category ON messages(category);

CREATE TABLE IF NOT EXISTS tool_calls (
  tool_call_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  message_id uuid NOT NULL REFERENCES messages(message_id) ON DELETE CASCADE,
  session_id uuid NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
  created_at timestamptz NOT NULL DEFAULT now(),
  tool_name text NOT NULL,
  status text NOT NULL CHECK (status IN ('ok','error')),
  latency_ms integer NULL,
  error_code text NULL,
  category text NULL,
  result_count integer NULL,
  params_json jsonb NULL
);
CREATE INDEX IF NOT EXISTS idx_tool_calls_created_at ON tool_calls(created_at);
CREATE INDEX IF NOT EXISTS idx_tool_calls_tool_name ON tool_calls(tool_name);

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

CREATE TABLE IF NOT EXISTS feedback (
  id bigserial PRIMARY KEY,
  message_id uuid NOT NULL REFERENCES messages(message_id) ON DELETE CASCADE,
  session_id uuid NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
  created_at timestamptz NOT NULL DEFAULT now(),
  thumbs integer NOT NULL CHECK (thumbs IN (1,-1)),
  reason text NULL,
  comment text NULL
);
CREATE INDEX IF NOT EXISTS idx_feedback_created_at ON feedback(created_at);
