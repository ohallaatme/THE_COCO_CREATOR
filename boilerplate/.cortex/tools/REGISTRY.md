# Tool Standards and Registry
Standards (every custom tool):
1. Name states the action and the privilege: run_sql_readonly vs run_sql_write.
2. Idempotent writes (idempotency key param) — required for retry policy.
3. Timeout declared; default 60s. Long jobs return a handle, not a wait.
4. Output cap ~2k tokens: truncate + write full output to state/tool-log/ and
   return the pointer. Oversized tool results are the top context polluter.
5. No two tools with overlapping ambiguous purposes — near-duplicates burn
   turns on tool choice. Prefer one parameterized tool.
6. Every tool call is traced by the post-tool hook (args digest, not raw args).
Registry (fill in as you add):
| tool | privilege | gate class | owner |
|---|---|---|---|
| run_sql_readonly | read | G0 | platform |
| run_sql_write | write | G2 | platform |
