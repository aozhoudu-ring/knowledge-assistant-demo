METRICS: dict[str, str] = {
  "latency_p50_p95": """
    SELECT
      percentile_cont(0.50) WITHIN GROUP (ORDER BY latency_ms) AS p50_ms,
      percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms) AS p95_ms,
      COUNT(*) AS n
    FROM messages
    WHERE created_at >= now() - make_interval(days => %(days)s)
      AND response_json IS NOT NULL
      AND latency_ms IS NOT NULL
  """,

  "json_compliance_rate": """
    SELECT
      (COUNT(*) FILTER (WHERE json_valid) * 1.0 / NULLIF(COUNT(*), 0)) AS rate,
      COUNT(*) FILTER (WHERE json_valid) AS ok,
      COUNT(*) AS total
    FROM messages
    WHERE created_at >= now() - make_interval(days => %(days)s)
      AND response_json IS NOT NULL
  """,

  "citation_hit_rate": """
    SELECT
      (COUNT(*) FILTER (WHERE citations_count > 0) * 1.0 / NULLIF(COUNT(*), 0)) AS rate,
      COUNT(*) FILTER (WHERE citations_count > 0) AS hit,
      COUNT(*) AS total
    FROM messages
    WHERE created_at >= now() - make_interval(days => %(days)s)
      AND response_json IS NOT NULL
  """,

  "citation_hit_rate_strict": """
    SELECT
      (COUNT(*) FILTER (WHERE strict_citations_count > 0) * 1.0 / NULLIF(COUNT(*), 0)) AS rate,
      COUNT(*) FILTER (WHERE strict_citations_count > 0) AS hit,
      COUNT(*) AS total
    FROM messages
    WHERE created_at >= now() - make_interval(days => %(days)s)
      AND response_json IS NOT NULL
  """,

  "tool_usage_by_tool": """
    SELECT
      tool_name,
      COUNT(*) AS calls,
      COUNT(*) FILTER (WHERE status = 'error') AS errors,
      percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms) AS p95_ms
    FROM tool_calls
    WHERE created_at >= now() - make_interval(days => %(days)s)
    GROUP BY tool_name
    ORDER BY calls DESC
  """,

  "empty_retrieval_rate_overall": """
    SELECT
      (COUNT(*) FILTER (WHERE result_count = 0) * 1.0 / NULLIF(COUNT(*), 0)) AS rate,
      COUNT(*) FILTER (WHERE result_count = 0) AS empty,
      COUNT(*) AS total
    FROM tool_calls
    WHERE created_at >= now() - make_interval(days => %(days)s)
      AND tool_name = 'rag_search'
      AND status = 'ok'
      AND result_count IS NOT NULL
  """,
}
