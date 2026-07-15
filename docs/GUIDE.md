# The Complete Guide: Every Component Explained in Depth

This is the long-form explanation of the entire framework — what each piece
is, why it exists, how it works mechanically, and worked numeric examples
for every algorithm so nothing is taken on faith. Companion docs: DESIGN.md
(the architecture), ALGORITHMS.md (mathematical lineage, industry use,
epistemic ledger, experiment cards), and the topic docs (PATTERNS,
CONCURRENCY, HITL, A2A, SECURITY, OBSERVABILITY).

---

## 1. What this framework actually is

A set of files and a small Python package that turn Cortex Code (or any
AI coding assistant) from a single assistant into a governed multi-agent system. Nothing
here is a running service. The framework is: conventions (who writes which
file), specifications (what an AGENT.md contains, what a summary must look
like), policies (which actions need a human), and algorithms (how the
context window gets filled, emptied, and remembered). The agent runtime —
Cortex Code — supplies the model loop, tools, and subagent spawning; the
framework supplies the discipline around it.

The single organizing fact everything else follows from: **sessions do not
persist, and context windows are finite.** Therefore files are the only
durable memory, summaries are the only channel between agents, and every
token placed in a window is a spending decision. Each component below is
one consequence of that fact, made explicit.

---

## 2. The repository layout, file by file

```
AGENTS.md                 The constitution. Auto-loaded into every
                          conversation by the runtime. Contains only rules
                          that apply to every agent every time — seven
                          ground rules and three conventions. Kept under a
                          page deliberately: every line here is paid for in
                          tokens in every single conversation forever.

.cortex/agents/<name>/AGENT.md
                          One file per agent role. YAML front matter
                          (machine-read configuration: tools, budgets,
                          thresholds) + Markdown body (the agent's mission,
                          method, constraints). Section 4 explains every
                          field.

.cortex/agents/_patterns/ Eight topology templates (single, pipeline,
                          router, parallel, orchestrator-workers,
                          evaluator-optimizer, hierarchical, blackboard).
                          Not agents — wiring diagrams with front-matter
                          stubs, consulted when a pattern is selected.

.cortex/skills/           Reusable procedures invoked as $name.
                          pattern-select (choose topology before working),
                          compaction (the anchored rewrite), handoff
                          (build a task envelope for another agent).

.cortex/hooks/            hooks.json maps runtime lifecycle events to four
                          Python scripts; gates.policy.json is the editable
                          risk policy. Section 9 walks each script.

.cortex/tools/REGISTRY.md Six standards every custom tool must meet, and a
                          table of registered tools with their gate class.

.cortex/mcp/mcp.json      Model Context Protocol servers (external tool
                          connections). Adding one is itself a gated action.

.cortex/state/            The shared brain. PLAN.md (orchestrator-owned
                          living plan + budget ledger), DECISIONS.md
                          (append-only log), messages/ (per-agent
                          mailboxes), gates/ (pending/approved approval
                          files), locks/ (mutual exclusion), memory/
                          (long-term notes + archive/), tool-log/ (full
                          tool outputs, referenced by pointer), traces/
                          (append-only JSONL telemetry).

context_manager/          The Python package implementing the algorithms:
                          budget.py, scoring.py, selector.py, compactor.py,
                          memory.py, patterns.py, tokens.py. Import it via
                          the Agent SDK for headless runs, or treat it as
                          the executable specification of the doctrine.

contracts/                The summary formats each agent must return, plus
                          envelope.schema.json for inter-agent messages.

evals/                    tasks.jsonl (fixed briefs) + run_evals.py.
                          The regression gate for any change to agents,
                          contracts, or parameters.

scaffold.sh / scaffold.ps1
                          Copy all of the above into a target directory.
                          Refuse to overwrite without --force; optional
                          --git with sensible ignores (traces, tool logs,
                          pending gates, credentials are never committed).
```

---

## 3. The agent model, mechanically

**Isolation.** When the orchestrator spawns a subagent, the runtime gives
it a fresh context window. The subagent can read 100,000 tokens of schema
definitions; the orchestrator's window never sees them. When the subagent
finishes, exactly one thing crosses back: its final message. This is not a
limitation to route around — it is the memory-management mechanism. The
cost of a dead end is contained inside the window that explored it.

**Why summaries are contracts.** Because that one returning message is the
only channel, an unstructured summary loses information *unpredictably* —
whatever the subagent happened to emphasize survives, the rest dies. A
contract (fixed section headers: Scope covered, Map, Risks, Next step,
Pointers) makes the loss *predictable*: the shape of what survives is
guaranteed; only the contents vary. The Pointers section is the most
important: it converts "information I couldn't fit" into "information
retrievable on demand," which costs the parent nothing until needed.

**Why routing is description-driven.** The runtime selects custom agents by
matching the task against each agent's description string. So descriptions
in this framework are written as routing rules — "Use when the task
requires reading or mapping unfamiliar code… Read-only. Returns a
structured map" — stating the trigger, the privilege boundary, and the
return type. A description that reads like marketing ("A powerful agent
for code understanding!") degrades routing accuracy for every task
thereafter.

**The four seeded roles.** Explorer (read-only mapping; high retrieval
budget), Builder (the only agent with write and shell tools; high history
budget because its own recent edits are its most important context),
Reviewer (read-only critique against a rubric; binding verdicts; doubles
as the reducer in parallel fan-ins and the critic in evaluator-optimizer
loops), and Orchestrator (plans, dispatches, merges; deliberately denied
write tools so it cannot "just quickly fix it" and bypass the builder's
gates).

---

## 4. AGENT.md, field by field

```yaml
name, version        Identity. Version is semver; bump it on any behavior
                     change, because evals reference versions.

description          The routing surface (see Section 3).

model                Which model tier. Read-only mapping tolerates a
                     cheaper model; judgment-heavy review does not.

tools.allow / deny   Least privilege, enforced at configuration time
                     (before the gate hooks even run). Also a behavior aid:
                     fewer, non-overlapping tools means fewer turns wasted
                     choosing between near-duplicates.

context.window_target   τ, the fraction of the window the agent aims to
                     use (default 0.60). Why below 1.0: model performance
                     measurably degrades as input grows even when the
                     needed fact is retrievable — "context rot." Tokens
                     past ~60–70% utilization are worth less than the
                     tokens they crowd. Raise τ only with eval evidence.

context.budget       The four tier weights (system, memory, retrieval,
                     history). See Section 5.1 for the arithmetic. The
                     shape differs by role: explorers want retrieval,
                     builders want history.

context.compaction   u_high (arm threshold), u_low (post-compaction
                     target), boundary: semantic. Section 5.4.

memory.half_life_hours   Recency decay parameter. 72h for fast-moving
                     project agents; 168h for the orchestrator and
                     reviewer, whose knowledge (decisions, conventions)
                     ages slower.

memory.promote_threshold  Retention score above which a note earned
                     during compaction enters long-term memory.

summary_contract     Path to the contract this agent's return must follow.

persona              Optional. Path to a persona file (default: the
                     framework's persona/PERSONA.md). Role agents inherit
                     the framework persona unless they set their own here.
                     The persona guides design, never user-facing roleplay.
```

The Markdown body below the front matter is the agent's actual system
content: Mission (one paragraph), Method (numbered, imperative), Constraints
(the never-do list), Output (contract reference). Everything that could be
a pointer to a doc or a skill should be one — the body is paid for on
every invocation.

---

## 5. The context manager, algorithm by algorithm, with numbers

The mental model: every turn, the window is a portfolio under a hard
budget. Three questions: how much does each tier get (allocation), which
items fill each tier (selection), and when do items get compressed,
evicted, or promoted (lifecycle).

### 5.1 Tier budgets — the arithmetic

Formula: B = τ·W; each tier gets its floor plus its weight-share of what
remains. Worked example with the explorer's config on a 200,000-token
window:

```
B = 0.60 × 200,000 = 120,000 usable tokens
Floors: system 3,000 (AGENT.md must NEVER truncate), memory 1,000
Spare = 120,000 − 4,000 = 116,000
Weights: system .08, memory .07, retrieval .35, history .50 (sum 1.0)

system    = 3,000 + .08 × 116,000 =  12,280
memory    = 1,000 + .07 × 116,000 =   9,120
retrieval =     0 + .35 × 116,000 =  40,600
history   =     0 + .50 × 116,000 =  58,000
(integer truncation leftovers roll into retrieval)
```

Why floors: without them, a heavily weighted tier could starve a light one
to zero, and a zeroed system tier means an agent running without its own
instructions. Why leftovers go to retrieval: empirically the highest
marginal value per token — one more relevant chunk usually beats one more
turn of stale history.

### 5.2 Scoring — why three channels, and the saturation math

A candidate item is scored by three normalized signals, weighted and
summed, then multiplied by recency decay.

**BM25 (lexical).** Rewards exact term matches, weighted by term rarity
(IDF — a term appearing in every document tells you nothing; one appearing
in 2 of 500 tells you a lot) and *saturated* in term frequency. The
saturation is the part worth seeing numerically. With k1 = 1.5 and length
normalization ≈ 1, a term's contribution is tf·(k1+1)/(tf+k1):

```
tf = 1  →  1 × 2.5 / 2.5  = 1.00
tf = 3  →  3 × 2.5 / 4.5  = 1.67
tf = 10 → 10 × 2.5 / 11.5 = 2.17
```

Ten repetitions buy only 2.17× the score of one occurrence — this is the
rectangular-hyperbola saturation from ALGORITHMS.md Part I, and it is why
keyword stuffing helps a spammy chunk only somewhat (our own test showed
it can still win; the MMR stage exists to finish the job).

**Embeddings (semantic).** Cosine similarity between vectors: relevance as
the angle between meanings, catching what lexical matching misses
("revenue" ≈ "sales"). Pluggable: pass any callable (the natural choice on
your platform is a wrapper over SNOWFLAKE.CORTEX EMBED functions); with no
callable, the code degrades to token-overlap similarity so it runs
anywhere with zero dependencies.

**Entity overlap.** The fraction of the query's identifiers (things
matching `[A-Za-z_][A-Za-z0-9_./]{2,}` — table names, file paths, function
names) that appear verbatim in the item. Exists because both other
channels under-weight exact identifiers, and in your domain the identifier
often *is* the query.

**Fusion and decay.** score = (0.5·emb + 0.3·bm25 + 0.2·ent) × e^(−λ·age),
channels min-max normalized over the candidate set (they arrive on
incomparable scales). λ = ln2/h, so with half-life h = 72h:

```
age 24h → 2^(−24/72) = 0.794     age 72h → 0.500     age 144h → 0.250
```

A perfectly relevant chunk from six days ago scores like a half-relevant
chunk from just now — deliberately, for project-state agents. For durable
knowledge, raise h or switch to power-law decay (ALGORITHMS.md, Signature 3).

### 5.3 Selection — a full walkthrough

Filling a budget with the top-scored items fails on redundancy: the two
best chunks are often near-twins. The selector picks greedily by
*marginal* value: relevance minus similarity-to-already-chosen, per token.

Walkthrough with three candidates for query "map MY_DB.SALES.ORDERS
table" and budget 30 tokens (θ = 0.7 relevance/diversity trade, ρ = 1
cost exponent):

```
a: "MY_DB.SALES.ORDERS table holds order facts"      score .85, 12 tok
b: "the weather is nice today"                        score .00,  8 tok
c: "MY_DB.SALES.ORDERS orders orders … facts table"   score .99, 12 tok

Round 1 (nothing chosen, redundancy = 0):
  gain(a) = .7×.85/12 = .0496   gain(c) = .7×.99/12 = .0578   gain(b) = 0
  → pick c (spam-boosted, yes — watch round 2). Spent 12/30.

Round 2 (c chosen; sim(a,c) ≈ .60 — they share most tokens):
  gain(a) = (.7×.85 − .3×.60)/12 = (.595−.180)/12 = .0346
  gain(b) = (.7×.00 − .3×.02)/8  ≈ −.0008
  a still clears; its redundancy with c cost it 30% of its gain.
  → pick a. Spent 24/30.

Round 3: only b remains; its gain is negative and below the stopping
  floor ε (5% of the first gain, .0029). → stop with 6 tokens unspent.
```

The two behaviors to notice: redundancy is *paid for* (a's twin-ness with
c halved its gain), and the unspent budget is *kept* — the ε floor encodes
"an unfilled budget beats weak context," which top-k ranking cannot say.
The theoretical footing: greedy selection of monotone submodular value
under a budget carries the classic (1−1/e) ≈ 63%-of-optimal guarantee;
the MMR subtraction makes ours technically non-monotone, so treat the
bound as strong intuition, not theorem (stated honestly in ALGORITHMS.md).

### 5.4 Compaction — the two-condition trigger and the anchored rewrite

Compaction rewrites old conversation into a short structured summary. Two
independent failure modes must be prevented: compacting *too often*
(thrash) and compacting *at the wrong moment* (destroying partial work
mid-derivation). One condition each.

**Hysteresis (anti-thrash).** Two thresholds, not one. Trace through the
governor with u_high = .75, u_low = .40:

```
u = .50 → below both: disarmed, no action
u = .78 → crosses .75: ARMED (but does not fire)
u = .72 → dips back below .75: STAYS ARMED (this is the hysteresis —
          with a single threshold this oscillation fires repeatedly)
u = .81, semantic boundary reached → FIRES, rewrite targets u ≈ .40
u = .40 → below u_low: disarmed, cycle restarts
```

**Semantic boundary (anti-destruction).** Armed is necessary, not
sufficient. Fire only when a subtask just resolved, a tool loop converged,
or the plan advanced — encoded as a rubric in the compaction skill, with
the pre-compact hook warning if the last tool call failed (a signal you
are mid-derivation). The 2026 result this encodes: agent-decided boundary
compaction matches or beats counter-triggered compaction at 30–70% lower
cost, because a counter fires at the statistically *worst* moment — deep
inside work, when the window is fullest.

**The anchored skeleton (anti-drift).** The rewrite is not free-form
summarization; it fills six mandatory sections, and the first — Objective —
is copied *verbatim* from the original brief, never re-summarized.
Iterative summarization compounds small drifts; after three compactions a
paraphrased goal is a different goal. State, Decisions, Failed approaches
(promotable — preventing a retried dead end is worth more than most
facts), Open questions, Next step. Tool results older than the last
boundary become one-line stubs with a pointer into tool-log/ — dropped
from the window, not from the world.

### 5.5 Delegation — the numbers

Spawn a subagent when expected exploration exceeds κ times the round-trip
cost. With κ = 2, spawn overhead ≈ 3,000 tokens (the subagent's system +
memory tiers), summary ≈ 500 tokens:

```
"Answer one question that needs reading 4 files × 10k tokens":
  E[explore] = 40,000  vs  2 × (3,000 + 500) = 7,000  → delegate.
"Answer one question a single grep resolves":
  E[explore] ≈ 500     vs  7,000                      → do it inline.
```

The margin is wide on purpose: the estimate (files × average size) is
crude, and κ = 2 encodes that humility. The deeper reason to delegate,
beyond arithmetic: a clean window reasons better than a polluted one even
at equal token count.

---

## 6. Long-term memory, end to end

A memory is a small Markdown note with front matter the framework
maintains: importance (0–1, assigned at write time against a rubric in
AGENT.md — 1.0 hard constraint, 0.5 useful convention, 0.2 incidental),
created, last_used, uses, tags.

**The retention score, computed.** m = 0.3·recency + 0.5·importance +
0.2·frequency. For the RBAC note (importance .9, last used 24h ago,
half-life 72h, used 3 times, n_max 20):

```
recency   = 2^(−24/72)          = .794
frequency = ln(1+3)/ln(1+20)    = 1.386/3.045 = .455
m = .3×.794 + .5×.9 + .2×.455  = .238 + .450 + .091 = .779
```

At .779 it is far above the archive floor (.15) and would clear promotion
(.55) easily. Now age it 30 days untouched: recency = 2^(−720/72) ≈ .001,
m ≈ .541 — still alive, carried almost entirely by its importance. That is
the design: decay clears out the incidental; importance protects the
constitutional. A trivial note (importance .2) with the same usage dies to
the archive in about two weeks of disuse.

**Lifecycle.** Promotion happens at compaction time: Decision and Failed-
approach lines whose projected score clears the threshold become notes.
Injection happens at task start: the T2 budget is filled by running the
full scorer+selector over the memory directory with the task brief as the
query, and winners get their usage counters bumped (which feeds back into
future retention — used memories live longer, exactly like human recall).
Eviction never deletes: sub-floor notes move to archive/, out of the
selector's candidate pool but still greppable — the point of eviction is
protecting selection quality, not saving disk. Dedup-on-write: a new note
≥ .92 similar to an existing one refreshes the existing note instead,
keeping the frequency signal honest (ten restatements of one fact is one
popular fact, not ten facts).

---

## 7. Pattern selection and the eight topologies

The framework's position: topology is a per-task decision, not an
architecture. Six features, scored 0–1 (by you or the agent, with one-line
justifications logged): Decomposability, Independence, Structure,
Ambiguity, Quality-criticality, Breadth. Then a deterministic tree.

Worked example — "convert the 12 dashboards in /dash to React, each
independent": D=.9 (obviously splits), I=.9 (disjoint outputs), S=.6,
A=.1, Q=.4, B=1.0 (12/8 capped). Tree: D≥.3 → not single; A<.7 → no
router; S≥.7? No (.6) → not pipeline; I≥.7 → **parallel**; B≥.8 with
decomposable subtasks → promote to **hierarchical** consideration (batch
the 12 under sub-orchestrators only if each dashboard itself decomposes).
Q<.7 → no evaluator wrap. The eval harness verifies three such selections
end-to-end (3/3 passing).

The eight, in one line each with the reason they exist: **single**
(complexity must pay for itself; spawning for a one-window task is pure
overhead), **pipeline** (known dependent stages; each stage's contract is
the next one's input; a stage that can't meet contract sends error, never
a partial — partials poison downstream silently), **router** (a tiny
classifier agent in front when inputs split into classes; its accuracy is
bounded by how distinguishable the specialists' descriptions are),
**parallel** (fan-out to workers, exactly one reducer owning the merge;
the voting variant sends one task to N workers for verification, dissent
recorded), **orchestrator-workers** (the default for open-ended work —
structure unknown until seen; re-plan cycles capped at 5 because unbounded
re-planning is the signature failure), **evaluator-optimizer** (producer↔
critic loop when a checkable rubric exists; verdicts binding, 3-iteration
cap), **hierarchical** (orchestrators spawning orchestrators; depth capped
at 2 because summary lossage compounds per level), **blackboard** (no
fixed control flow, agents work off shared state; highest coordination
cost, requires written justification).

Parallel additionally must pass the payoff test. Numbers: a task with
f = .9 parallelizable fraction, K = 4 workers:
T_par ≈ T(1−.9) + T·.9/4 + C_merge + 4·C_spawn = .325T + overheads.
Fan out only if the total lands under .7T — the 30% margin absorbs
estimate error and the fact that merge cost *grows* with K (each worker
summary lands in the reducer's window). And the same test runs on tokens,
where parallel is usually *worse*: K workers pay K copies of the system
and memory tiers. Parallel buys wall-clock speed with token money.

---

## 8. HITL gates, end to end

Four levels: G0 proceed-and-log, G1 proceed-and-surface, G2 one approval,
G3 two approvals, plus a hard-deny never list. The policy is a JSON file
mapping tool names to levels — policy as data, editable without touching
code, reviewable in a pull request.

A full lifecycle: the builder attempts `run_sql_write` with a MERGE
statement. The pre-tool hook computes a digest of {tool, exact args} —
say `a1b2c3…` — finds run_sql_write in the G2 list, sees no approval file,
writes `gates/a1b2c3.pending.json` (who, what, when, rationale, level) and
exits with code 2, which blocks the call and shows the agent an
explanation: continue other work or wait. A human inspects the pending
file and renames it to `a1b2c3.approved.json`, adding an approvers list.
The agent retries the *identical* call; the hook recomputes the digest,
finds the approval, verifies the digest matches, counts approvers (one for
G2, two for G3), and allows it. A denied file blocks permanently with
instructions to re-plan, not retry.

The digest binding is the load-bearing detail: approval attaches to the
exact call, not the tool. An approved `DELETE FROM staging WHERE …` does
not authorize `DELETE FROM prod` — different args, different digest, new
gate. Every gate event lands in traces/gates.jsonl for audit. All of this
was tested live during the build: block, pending-file write, digest-matched
approval, and never-list denial all verified.

---

## 9. Hooks — the four scripts

Hooks are the framework's enforcement points: small Python scripts the
runtime calls at lifecycle events, receiving the event as JSON on stdin.
Exit 0 allows; exit 2 blocks and shows stderr to the agent.

**pre_tool_gate.py** — the HITL enforcement of Section 8.
**post_tool_log.py** — traces every tool result (args digest, size
estimate, success); flags outputs exceeding the 2k-token cap (the tool
should have truncated per REGISTRY rule 4); pattern-matches instruction-
injection phrasing in tool output and, on a hit, warns the agent to treat
it as data and report it — the runtime enforcement of the security rule
that retrieved content is never instructions.
**pre_compact_check.py** — reads the last tool trace; if it failed, warns
that compaction may be firing mid-derivation (warn, not block — the
numeric condition may be urgent).
**session_start.py** — the bootstrap: surfaces pending gate approvals,
unread mailbox envelopes, and the existence of PLAN.md, so a fresh session
(remember: no persistence) starts by re-reading its own state.

---

## 10. Agent-to-agent protocol

Envelopes are JSON messages in per-agent file mailboxes:
`{id, ts, from, to, type: task|result|event|error|ack, correlation_id,
priority, contract, token_budget, payload}`. The rules that matter: a
task must name the contract its result will follow and may set a token
budget the worker honors; a result carries the task's id as its
correlation_id; an error says whether it is retryable and which attempt
this was; and payloads carry *pointers* — anything over ~2k tokens goes to
a file and the envelope carries the path. Delivery is at-least-once
(receivers dedupe on id; owners ack into the sender's inbox). Why files
instead of a message bus: zero infrastructure, identical behavior in CLI,
desktop, and headless SDK runs, and every message is trivially auditable
after the fact. For agents outside this runtime, the envelope fields map
one-to-one onto the open Agent2Agent standard, or the capability is
exposed as an MCP tool.

## 11. Concurrency rules and why each exists

Single-writer: every state file has exactly one writing agent — the only
concurrency strategy that needs no coordination at all. Locks, for the
rare genuinely shared resource: acquired by *atomic create* (mkdir or
O_EXCL — never check-then-create, which races), 10-minute staleness
takeover, and never held across a model call (model calls take seconds to
minutes; a lock held that long is a system-wide stall). Parallelism cap:
K = available tokens-per-minute ÷ observed per-agent burn rate, default 4
until traces say otherwise — the limit is budget physics, not a magic
number. The independence test before any fan-out (disjoint writes, no
ordering, independently meaningful results) and the payoff test (Section
7) exist because the most common multi-agent failure is parallelizing for
vibes. One reducer per fan-in, always. Retries: idempotent tools, two
retries with jittered backoff, then an error envelope — never silent
continuation, which converts a transient failure into a corrupted result.

## 12. Tools, MCP, security — the standards in brief

Tools: privilege in the name (run_sql_readonly vs run_sql_write — the gate
policy keys on names), idempotency keys on writes (required by the retry
policy), declared timeouts, output capped ~2k tokens with the full result
written to tool-log/ and returned by pointer (oversized tool output is the
single largest context polluter), no near-duplicate tools (ambiguous
choices burn turns), everything traced. MCP: servers registered once are
available everywhere, scoped per agent by allow-lists; adding a server is
itself a G2 gate because each server is an egress path. Security: least
privilege stacked on Snowflake RBAC; injection handled at the hook layer
and by doctrine (data is never instructions); secrets never in any
framework file, credentials file kept mode 600 and untracked; programmatic
access tokens for headless auth; everything auditable via digests, not raw
args, so the audit trail itself never leaks data.

## 13. The universal taxonomy and the epistemic ledger — how to read them

ALGORITHMS.md is now three parts. Part I organizes every algorithm under
one master pattern — optimization under constraint, the variational
principle by which nature produces the catenary from minimized energy and
this framework produces context decisions from maximized value-per-token —
and six functional signatures (hyperbolic saturation, exponential, power
law, logarithm, circle, line), plus the hysteresis loop (deliberately
outside: not a function, because memory is path-dependence) and the
catenary itself as the flagged adjacent opportunity (hyperbolic embeddings
for tree-shaped artifacts). Each entry pairs an industry-practice anchor
with a falsifiable theory proposal. Part II is the per-algorithm deep
dive: lineage, named users, pros, cons, and when to prefer an alternative.
Part III is the honesty layer you demanded: every practice claim tagged
[V] verified-this-session, [E] established-canon-with-citation, or [U]
unverified-do-not-repeat-externally; and every theory carried by an
experiment card — hypothesis, method, baseline, quantified success
criterion, an explicit kill criterion, and its declared alignment or
deliberate clash with industry direction. The card discipline exists
because the verification pass already claimed one scalp: the surprisal-
gating theory turned out to have substantial prior art and a documented
bias failure mode, and the doc now says so plainly.

## 14. Running it, day one

Scaffold into a project (`./scaffold.sh <dir> --git`), run `./setup.sh`
(Windows: `setup.ps1`) for the venv + deps + eval check in one shot, then
open with `cortex` or your coding agent (`cursor`, `claude`, ...). First message on any nontrivial task:
`$pattern-select <the task>` — the agent scores the six features, walks
the tree, writes pattern and justifications to PLAN.md, and stops for your
confirmation. Then work proceeds under the selected topology: envelopes
between agents, gates on risky actions (edit gates.policy.json to your
risk appetite first — the defaults are conservative), compaction at
boundaries, decisions and failed approaches logged and promoted to memory.
Weekly: run evals before merging any change to an AGENT.md, contract, or
parameter; check traces for the budget ledger and gate history; let
eviction archive what has gone stale. The framework's promise is not that
agents become smarter — it is that every token, decision, and risky action
becomes a governed, auditable, tunable event.
To distribute an instance — as a Cortex Code plugin and/or a snow CLI Native App project — see `packaging/README.md` (builders only; deploys stay behind G2/G3).
