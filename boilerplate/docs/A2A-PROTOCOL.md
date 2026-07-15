# Agent-to-Agent (A2A) Protocol

Two layers:
1. **In-run**: file mailboxes + JSON envelopes (below). Zero infrastructure;
   identical in Cortex Code CLI, Desktop, and SDK headless runs.
2. **Cross-runtime**: to talk to agents outside this repo/runtime, map the
   same envelope onto the open Agent2Agent (A2A) standard, or expose the
   capability as an MCP tool. Envelope fields were chosen to translate 1:1.

## Envelope (schema: contracts/envelope.schema.json)
{ id, ts, from, to, type: task|result|event|error|ack,
  correlation_id, priority: 0-2, contract, payload, token_budget }

Rules:
- `task` MUST name the `contract` the result must conform to, and MAY set
  `token_budget` the worker must respect.
- `result` sets correlation_id = task id and conforms to the contract.
- `error` payload includes {retryable: bool, attempt} — CONCURRENCY.md §7.
- Payloads carry POINTERS (paths, object names), not bulk content. Anything
  over ~2k tokens goes to a file; the envelope carries the path.

## Mailboxes
`.cortex/state/messages/<agent>/inbox/<id>.json` — writer: any; owner acks.
Ack: owner writes an ack envelope to the sender's inbox, then processes.
Delivery is at-least-once; receivers dedupe on id.

## Summary contracts
`contracts/*.md` define the structured summaries agents return. The contract
is the ONLY channel through which a subagent's work survives, so contracts
are versioned; changes go through DECISIONS.md.
