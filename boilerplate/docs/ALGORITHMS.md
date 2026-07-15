# The Algorithms: Mathematical Lineage, Master Patterns, Industry Use, and Fit

Companion to DESIGN.md sections 5–6. Part I maps the framework onto the
fundamental patterns of the universe — one master variational principle and
six functional signatures — with an industry-practice anchor and/or a
breakthrough theory for agentic design attached to each. Part II gives the
per-algorithm deep dives: branch of mathematics, historical origin,
industry users, pros/cons, and fit guidance. Two rollups coexist by design:
the universal taxonomy (Part I) answers "which law am I instantiating";
the engineering layers A–E (Part II) answer "which subsystem do I fix."
Part III is the epistemic ledger: every practice claim carries a
verification status, and every theory carries a falsifiable experiment
card with baselines, kill criteria, and its alignment or deliberate clash
with current industry direction.

---

## Part I — The universal taxonomy: one master principle, six signatures

Approved structure (HITL, 2026-07-10): one master pattern of the universe,
six functional signatures that fall out of it, one deliberate outsider, and
one adjacent opportunity. Each entry carries an **[PRACTICE]** anchor — an
industry best practice already proving the pattern works at scale — and/or a
**[THEORY]** — a concrete, falsifiable proposal for how the universal
pattern could produce a breakthrough (even a small one) in agentic design.
Theories are labeled honestly as proposals; none are claimed as established.

The engineering rollup used later in Part II (layers A–E: allocation,
fusion, temporal, control, policy) is retained as a secondary view — it
answers "which subsystem do I fix"; this taxonomy answers "which law of the
universe am I instantiating."

### The master pattern: optimization under constraint (the variational principle)

Nature does not compute curves; it minimizes quantities and curves appear.
The catenary is minimum potential energy for a hanging chain; light's path
is minimum time (Fermat); the brachistochrone is minimum descent time; a
soap film is minimum area. Euler and Lagrange turned this into the calculus
of variations (1740s–50s), and Feynman showed even quantum mechanics is a
least-action principle in disguise. Every algorithm in this framework is
the same move: extremize a value subject to a budget.

**[PRACTICE]** This is already the load-bearing wall of modern AI, twice
over. Model training: RLHF and DPO objectives maximize reward subject to a
KL-divergence constraint against the reference model — a Lagrangian, with
the KL coefficient as the multiplier. Infrastructure: the internet itself
runs on it — Kelly's Network Utility Maximization result (1998) and
subsequent work showed TCP congestion control is a distributed solution to
a global constrained-optimization problem, where packet loss and delay act
as *prices* that let millions of independent endpoints jointly optimize
without a coordinator.

**[THEORY — token shadow prices for multi-agent systems.]** Import the TCP
result directly: instead of the orchestrator assigning fixed token budgets
to subagents (central planning), publish a *shadow price of context* λ —
tokens' current marginal value, rising as the run's budget depletes — and
let each agent decide locally whether a retrieval, a tool call, or a spawn
is worth it at the current price. Dual decomposition guarantees that under
mild conditions the decentralized behavior converges to the globally
optimal allocation. Breakthrough size: small-to-medium; the machinery is
one number broadcast in each task envelope (`token_budget` becomes
`token_price`), and it would replace this framework's hardest-coded
component (§1's static weights) with a self-balancing market. Falsifiable
via the eval harness: total task success per token, priced vs. fixed.

---

### Signature 1: the rectangular hyperbola — saturation, x/(x+k)

**Framework instances:** BM25's term-frequency term (§2a); Amdahl's law
(§7). Same curve as Michaelis-Menten enzyme kinetics (1913) and the Hill
dose-response equation: value rises steeply, then each additional unit
buys less, approaching a ceiling.

**[PRACTICE]** Media-mix modeling at Google and Meta uses Hill saturation
functions to model advertising response — the published Bayesian MMM
methodology (Jin et al., Google, 2017) fits x/(x+k)-family curves to
billions of ad dollars precisely because spend, like evidence, saturates.

**[THEORY — saturating evidence aggregation.]** Current context packing
sums chunk scores; redundancy is handled only pairwise (MMR). Proposal:
aggregate the value of multiple chunks from the same source or topic
through a Hill function — the third chunk from the same file contributes
v·(3/(3+k)) − v·(2/(2+k)), a shrinking increment — and set each tool
result's truncation point where the saturating marginal value crosses the
token shadow price (dV/dc = λ). This gives principled, per-source caps
instead of the flat 2k-token rule in REGISTRY.md. Breakthrough size:
small, but it attacks the top context polluter (oversized, repetitive tool
output) with a formula instead of a constant.

---

### Signature 2: the exponential — memoryless decay, e^(−λt)

**Framework instances:** recency decay (§2c); hiding inside the greedy
(1−1/e) bound.

**[PRACTICE]** J.P. Morgan RiskMetrics EWMA; TCP RTT estimation; TTL-based
cache invalidation across every CDN and DNS resolver on earth — the
operational consensus that *freshness is a first-class property of data*.

**[THEORY — belief half-lives and staleness-aware agents.]** Cache theory's
TTL, applied to an agent's beliefs. Every memory note and in-context fact
gets a half-life set by its *volatility class*: mathematical facts (∞),
architecture decisions (months), RBAC grants (weeks), schema state (days),
CI status (minutes). Confidence decays as e^(−λt); when a fact's decayed
confidence drops below the stakes of the action relying on it, the agent
re-verifies before acting instead of trusting context. This converts the
most common silent agent failure — acting on stale state — into a
scheduled, priced re-verification. Breakthrough size: small and immediately
buildable (one front-matter field, one check in the selector); the deep
version is learning λ per fact-class from observed invalidation rates in
traces.

---

### Signature 3: the power law — scale-free heavy tails, t^(−d)

**Framework instances:** the recommended alternative decay for long-lived
memory (§2c fit guidance); implicitly, the distribution of everything the
agent touches.

**[PRACTICE]** Zipf's law governs word frequencies, and Breslau et al.
(1999) showed web requests are Zipf-like — CDN and cache capacity planning
has been sized against power-law popularity ever since. Google's "The Tail
at Scale" (Dean & Barroso, 2013) made tail-quantile thinking, not
mean-based thinking, the standard for latency engineering.

**[THEORY — tail-aware budgets and the pinned hot set.]** Two direct
transfers. (a) Agent task costs are heavy-tailed (most tasks cheap, rare
tasks enormous), so token budgets and the delegation threshold should be
set from trace *quantiles* (p95), never means — mean-based budgeting
guarantees chronic blowouts on exactly the tasks that matter. (b) Memory
access will be Zipfian: a handful of notes (the RBAC note) will receive
most retrievals. Measure the exponent from traces and *pin* the
analytically-sized hot set permanently into tier T2 — the L1 cache of the
agent — rather than re-scoring it every task. Breakthrough size: small,
essentially free (the traces already exist), with an honest caveat: the
Zipf claim about memory access is a prediction to verify, not a measured
fact yet.

---

### Signature 4: the logarithm — information and perception, log(x)

**Framework instances:** IDF weighting inside BM25; log(1+n) frequency
damping in the retention score (§5).

**[PRACTICE]** Shannon (1948) made the logarithm *the* measure of
information — surprisal is −log p. A century earlier, Weber-Fechner (1860)
established that perception scales logarithmically, which is why decibels,
pH, stellar magnitude, and earthquake scales are all logs. IDF is
literally the surprisal of a term.

**[THEORY — surprisal-gated context admission.]** The information a chunk
carries *for the model, right now* is approximately its perplexity given
the current context: −log p(chunk | context), measurable from logprobs.
Admit chunks by surprisal-per-token instead of similarity: a chunk the
model already predicts is redundant no matter how relevant it looks; a
high-surprisal, on-topic chunk is exactly the missing information.
VERIFICATION UPDATE (2026-07-10 session): this transfer is *already
underway* in the research literature and must not be claimed as novel.
Prior art found: LongLLMLingua (query-dependent contrastive-perplexity
context pruning), Provence (ICLR 2025, context pruning as sequence
labeling), ASAP (first-token surprisal pruning of reasoning chains), and
LongCodeZip (perplexity-scored block pruning combined with 0/1-knapsack
budget allocation — strikingly close to this framework's selector, with a
reported 5.6x compression at flat quality on code tasks). There is also a
documented failure mode: the "Perplexity Trap" line of work shows
PPL-based scoring is biased toward low-perplexity (often LLM-generated or
merely fluent) text, mistaking fluency for value. Revised claim: the
breakthrough available to *this framework* is adoption plus one novel
coupling — gating admission where surprisal-per-token crosses the token
shadow price (master principle) — with the Perplexity Trap as a named risk
requiring a fluency-bias control in the experiment. See the experiment
card in Part III.

---

### Signature 5: the circle and the harmonic — periodicity, cos θ

**Framework instances:** cosine similarity (§2b) — relevance as an angle
on the unit hypersphere.

**[PRACTICE]** Fourier analysis is the universal industrial tool for
finding rhythm in signals: vibration monitoring, seasonality in
forecasting, audio. And the newest one: "sleep-time compute" (Letta,
2025) — agents that consolidate memory during idle periods, an explicit
import of the brain's wake/sleep consolidation cycle into agent
architecture.

**[THEORY — spectral loop detection.]** An agent that is stuck rarely
repeats *exactly*; it oscillates — edit, test, fail, re-edit — which is
invisible to exact-match loop detectors but glaring in the frequency
domain. Run a periodogram over the tool-call sequence in traces (calls
encoded as symbols, autocorrelation over a sliding window); a sharp
spectral peak means the agent is going in circles → trigger escalation or
forced re-planning at the orchestrator. Complement: schedule the heavy
consolidation work (memory promotion, archive eviction, eval regression)
on the idle phase of the cycle, sleep-style, rather than inline.
Breakthrough size: small, cheap (traces exist, FFT is free), and it
detects the failure mode HITL gates cannot — the agent that is busy,
compliant, and getting nowhere.

---

### Signature 6: the line — proportion and superposition, ax+b

**Framework instances:** budget allocation (§1); linear score fusion
(§2d); the delegation inequality (§8). The humblest curve, and the one
doing the most work.

**[PRACTICE]** Beyond its role as the interpretability gold standard in
regulated industries (credit scoring must be explainable, so it is
linear), the striking modern anchor is inside the models themselves: the
*linear representation hypothesis* in interpretability research —
Anthropic's feature work and related academic results find that concepts
in LLMs are encoded, to a useful approximation, as linear directions in
activation space, and steering/probing via linear operations works.

**[THEORY — the linear probe as a learned scorer.]** If model-internal
semantics are approximately linear, then a *linear* map from chunk
features (embedding, BM25 score, age, source type, size) to observed
usefulness should capture most of the learnable signal in context
selection — no neural reranker needed. Train it from this framework's own
traces: label = "was this selected chunk cited/used in the successful
result," features already logged. You get a scorer that is learned yet
still auditable line-by-line — the property enterprise deployment actually
requires. Breakthrough size: small, high-confidence; this is the natural
v2 of `fused_scores` once a few hundred runs of trace data exist, and the
linear representation hypothesis is the theoretical reason to expect the
cheap version to work.

---

### The outsider: the hysteresis loop — a relation, not a function

**Framework instances:** the compaction governor (§4). Kept deliberately
outside the six signatures: a hysteresis loop fails the vertical line
test. Its output depends on *history*, which is precisely why it governs
rather than scores — memory is not a curve, it is path-dependence.

**[PRACTICE]** Thermostats, Kubernetes HPA stabilization, circuit
breakers — engineering's standard answer to flapping (§4's list).

**[THEORY — decision hysteresis for plan stability.]** Apply the loop to
*decisions*, not just token counts: reversing a recorded decision should
require strictly more evidence than making it did (a wider threshold on
the way back). This is the multi-agent analog of route-flap damping in BGP
— the protocol change that stopped internet routes from oscillating.
Concretely: DECISIONS.md entries carry an evidence score at write time;
the orchestrator's re-planning rubric demands new evidence exceed it by a
margin before reopening. Kills plan-flapping — the orchestrator-workers
failure mode where each new summary re-litigates the architecture.
Breakthrough size: small, and it costs one field and one rule.

---

### The adjacent opportunity: the catenary and cosh — minimal energy, hyperbolic geometry

Your original instinct, honored honestly: cosh does not appear in the
framework today. Two principled ways in.

**[PRACTICE]** Poincaré embeddings (Nickel & Kiela, Meta AI, 2017) embed
trees and taxonomies in hyperbolic space — where the catenary's cosh lives
in the distance metric (arcosh) — with far lower distortion than Euclidean
space can achieve, because hyperbolic volume grows exponentially, exactly
matching how tree node-counts grow. Production uses: knowledge-graph and
taxonomy embedding.

**[THEORY — hyperbolic retrieval for hierarchical artifacts.]** The
Painter's world is trees: workbook → dashboard → worksheet → field;
database → schema → table → column; repo → module → symbol. Embedding the
IR hierarchy hyperbolically makes "retrieve the parent context of this
node" and "how structurally far apart are these two artifacts" *geometric*
operations, and ancestor chains cost O(depth) tokens instead of flattened
subtrees. Breakthrough size: medium if it works, genuinely speculative —
the honest framing is that this is the one entry on this list justified by
mathematical fit rather than demonstrated agent practice. It is also,
fittingly, the minimum-energy answer: the catenary is what a chain does
when it stops fighting its constraints — which is a fair description of
what good context management should feel like.

---

### Mapping table: algorithm → universal signature → engineering layer

| Algorithm | Universal signature | Engineering layer (Part II) |
|---|---|---|
| Tier budgets (§1) | Line (master: constrained optimization) | A allocation |
| BM25 (§2a) | Hyperbolic saturation + logarithm (IDF) | B fusion |
| Cosine embeddings (§2b) | Circle | B fusion |
| Recency decay (§2c) | Exponential (alt: power law) | C temporal |
| Linear fusion (§2d) | Line | B fusion |
| Greedy MMR knapsack (§3) | Master principle directly; e via (1−1/e) | A allocation |
| Hysteresis governor (§4) | The loop (non-function) | D control |
| Retention score (§5) | Exponential + logarithm on a line | C temporal |
| Pattern tree (§6) | Piecewise threshold (policy) | E policy |
| Amdahl payoff (§7) | Hyperbolic saturation | E policy |
| Delegation gate (§8) | Line (an inequality) | E policy |

---

## Part II — Per-algorithm deep dives

## 1. Tier budget allocation — floors plus proportional fill

**Where it lives:** `context_manager/budget.py` (design doc §5.1)
**Rolls up to:** A — constrained allocation & packing.

**Branch of mathematics.** Resource allocation and fair division, a subfield
of operations research; the continuous version belongs to convex optimization.

**Historical origin.** Proportional apportionment is one of the oldest applied
math problems in politics: Alexander Hamilton's and Thomas Jefferson's
competing methods for allocating US House seats (1790s) are exactly
"floors plus proportional shares of the remainder." The continuous analogue,
water-filling, comes from mid-20th-century information theory, where power is
allocated across communication channels to maximize total capacity (treated
rigorously in Gallager's 1968 information theory text).

**Who uses it, and for what.**
- **Google (Kubernetes lineage):** resource requests (floors) and limits with
  proportional sharing of slack — the requests/limits model is this algorithm
  applied to CPU and memory instead of tokens; ResourceQuota does it per tenant.
- **Telecom vendors (Qualcomm, Ericsson, Nokia):** water-filling power
  allocation across OFDM subcarriers in 4G/5G — the canonical production
  deployment of the continuous version.
- **Cloud providers (AWS, Azure, Snowflake):** tenant and warehouse quota
  systems; Snowflake resource monitors are floors-and-caps over credits.
- **AI labs (Anthropic, OpenAI):** context assembly in chat products is a
  priority-tiered budget — system prompt guaranteed (floor), tools next,
  history fills the remainder; Claude Code's context window management
  behaves observably this way.

**Pros.** O(n) and branch-free; floors make starvation impossible; the output
is fully explainable from the config (a debugging superpower — "why did
retrieval get 41k tokens?" has a one-line answer); weights live in AGENT.md
so allocation is versioned with the agent.

**Cons.** Static weights ignore *marginal utility*: on some turns one more
retrieval token is worth ten history tokens, and this scheme cannot notice.
It also cannot rebalance mid-run without an explicit re-allocation call.

**Fit guidance.**
- *Better suited to this scheme:* fixed-role agents with stable workloads —
  a builder always wants roughly the same shape of context. The Painter's
  conversion agents are the textbook case.
- *Better suited to an alternative:* research/analyst agents whose tier value
  swings wildly per task → true water-filling (maximize Σ u_k(B_k) with
  concave per-tier utilities, solved by a Lagrange-multiplier "water level").
  Large fleets with rich telemetry → learn the weights from traces
  (a small regression from task features to observed value per tier).

---

## 2. Fused relevance scoring

**Where it lives:** `context_manager/scoring.py` (design doc §5.2)
**Rolls up to:** B — evidence fusion & ranking (with §2c belonging to C).

Four components with distinct lineages; treated separately, then the fusion.

### 2a. BM25 (Best Match 25)

**Rolls up to:** B — evidence fusion & ranking (the lexical evidence channel).

**Branch.** Probabilistic information retrieval — applied probability and
statistics over term occurrence.

**Origin.** The probabilistic relevance framework of Stephen Robertson and
Karen Spärck Jones (1976, building on her 1972 IDF insight that rare terms
carry more information). BM25 itself is the 25th scoring variant from the
Okapi retrieval system at City University London, validated in the TREC
evaluations of the mid-1990s.

**Who uses it, and for what.**
- **Elastic (Elasticsearch) and Amazon (OpenSearch):** BM25 has been the
  default relevance function since Elasticsearch 5 — meaning it silently
  ranks results inside thousands of products built on them, from Wikipedia's
  search (CirrusSearch runs on Elasticsearch) to log search in observability
  suites.
- **Snowflake:** the keyword-search leg of Cortex Search — Snowflake's
  documentation describes each query running lexical retrieval alongside
  vector retrieval precisely because exact matches catch what embeddings miss.
- **GitHub and Sourcegraph:** code search leans lexical-first (GitHub's
  Blackbird engine is built around exact/sparse matching) because identifiers
  are the query.
- **Every serious RAG stack:** Azure AI Search, Vespa, Weaviate, and Pinecone
  all ship a BM25/sparse leg in hybrid mode; it remains the baseline every
  neural retriever is benchmarked against.

**Pros.** No training, no model calls, microsecond-cheap; excels at exact
and rare tokens — which is precisely what identifiers, table names, and
error codes are; saturating term-frequency (the k1 term) resists mild
keyword stuffing; fifty years of empirical robustness.

**Cons.** Zero semantics: "revenue" and "sales" never match; vocabulary
mismatch is fatal for paraphrased queries; still gameable by heavy
repetition (our own test run showed a keyword-stuffed chunk outranking a
cleaner one — the MMR stage exists partly to catch that); document-length
normalization needs a reasonably homogeneous candidate pool.

**Fit guidance.** *Weight it up* (β↑) for code, SQL, schema, and log
retrieval — identifier-dense domains like The Painter. *Weight it down* for
conversational memory, meeting notes, and prose knowledge bases.

### 2b. Cosine similarity over embeddings

**Rolls up to:** B — evidence fusion & ranking (the semantic evidence channel).

**Branch.** Linear algebra (inner-product geometry) applied on top of
representation learning.

**Origin.** The vector space model of Gerard Salton's SMART system at
Cornell (1960s–70s) — documents as vectors, relevance as angle. The modern
form arrived when learned dense vectors replaced sparse term vectors:
word2vec (Mikolov et al., 2013) for words, then transformer sentence
embeddings and dense passage retrieval (2019–2020) for chunks.

**Who uses it, and for what.**
- **Snowflake:** Arctic Embed powers the vector leg of Cortex Search; the
  EMBED_TEXT functions expose the same models to your own SQL — the natural
  `embed` callable to plug into this framework's scorer.
- **OpenAI, Google, Cohere, Voyage AI:** embedding models as products
  (text-embedding-3, Gemini embeddings, Cohere Embed, Voyage) — the supply
  side of the entire vector-search economy.
- **Meta:** FAISS, the open-source similarity-search library that made
  billion-scale nearest-neighbor practical; used internally for content
  understanding and dedup.
- **Spotify:** an early large-scale production user — its Annoy library and
  embedding-based track/user similarity underpin music recommendations.
- **Pinecone, Weaviate, Qdrant, Chroma:** entire companies whose product is
  this operation as a managed service.
- **Cursor and code-AI tools:** codebase indexing for retrieval into the
  model's context — embeddings over code chunks, the same job as this
  framework's T3 tier.

**Pros.** Captures synonymy and paraphrase; robust to wording; language-
and format-tolerant; one similarity function covers prose, code comments,
and docs.

**Cons.** Requires a model call per text (cost + latency); notoriously
weak on exact identifiers, numbers, and negation; suffers domain shift
(an embedding model that never saw your IR schema's vocabulary blurs it);
scores are uncalibrated across models, hence the min-max normalization.

**Fit guidance.** *Essential* for long-lived memory notes and documentation.
*Skippable* (fall back to the lexical channel, as the code does) for pure
code/object lookup where BM25 + entity match already dominate — do not pay
embedding latency for a channel contributing little.

### 2c. Exponential recency decay

**Rolls up to:** C — temporal weighting & memory economics.

**Branch.** Elementary differential equations (dN/dt = −λN) and its
statistical cousin, exponential smoothing; with roots in psychophysics.

**Origin.** Hermann Ebbinghaus measured the forgetting curve on himself with
nonsense syllables (1885) — the first quantitative memory model. The same
functional form was found in radioactive decay (Rutherford and Soddy, 1902),
and entered forecasting as exponential smoothing (Robert G. Brown, 1956,
originally for US Navy inventory; Charles Holt, 1957).

**Who uses it, and for what.**
- **J.P. Morgan:** the RiskMetrics methodology (published 1994, λ = 0.94)
  made EWMA volatility estimation a de facto standard across finance —
  arguably the single most economically consequential deployment of this
  formula.
- **Every operating system:** Van Jacobson's TCP round-trip-time estimator
  is an EWMA; it has run on effectively every networked device since 1988.
- **Datadog, Prometheus users, Grafana:** smoothed baselines and
  anomaly-detection bands are EWMAs over metrics.
- **Snowflake:** Cortex Search exposes time-decay boosts as a first-class
  scoring customization — recency weighting applied at the search layer,
  same role as here.
- **Agent-memory products (Mem0, Zep, Letta/MemGPT lineage):** recency terms
  in retrieval scoring, directly descended from the generative-agents recipe.
- **Reddit and Hacker News:** feed ranking decays score with age (HN's
  "gravity" is the power-law cousin — see the con below).

**Pros.** One interpretable parameter (half-life); memoryless, so it can be
applied lazily at read time from a timestamp — no background decay process;
monotone and bounded; multiplication composes cleanly with relevance.

**Cons.** Memorylessness is also the weakness: it cannot model spaced
repetition (items re-encountered at intervals should decay *slower*).
Human long-term retention empirically follows a *power law* better than an
exponential (Wixted's work; ACT-R's base-level activation is a power law
for exactly this reason). Unchecked, it buries stable, important facts —
which is why the retention score (§5) adds an importance counterweight.

**Fit guidance.** *Exponential* is right for fast-moving project state
(current sprint, active migration) — half-life 24–168h. *Power-law decay*
(score ∝ t^−d) is better for durable knowledge bases meant to live for
months, where old-but-canonical notes must stay findable.

### 2d. The linear fusion itself

**Rolls up to:** B — evidence fusion & ranking (the combiner).

**Branch.** Multi-criteria decision analysis and ensemble methods.

**Origin.** Linear opinion pools for combining expert judgments (Stone,
1961); in retrieval specifically, the CombSUM/CombMNZ fusion experiments of
Fox and Shaw (1994), which established that summing normalized scores from
different retrieval systems beats any single system.

**Who uses it, and for what.**
- **Snowflake:** Cortex Search is the on-platform proof — hybrid retrieval
  whose component weights are user-adjustable, topped with a semantic
  reranker; Snowflake's engineering blog reports the hybrid ensemble beating
  vector-only retrieval by double-digit percentages on Q&A benchmarks.
- **Microsoft (Azure AI Search):** hybrid mode fuses keyword and vector
  results with Reciprocal Rank Fusion — the rank-based sibling of this
  score-based fusion.
- **Elastic:** shipped RRF as the built-in hybrid combiner (Elasticsearch
  8.8+); Weaviate and Pinecone expose an "alpha" blend that is literally a
  two-term version of this formula.
- **Vespa (ex-Yahoo):** rank profiles are hand-tunable linear (and beyond)
  combinations of signals — the industrialized version of the same idea,
  serving Yahoo-scale search for two decades.

**Pros.** Three numbers to tune; each channel's contribution is inspectable;
degrades gracefully when a channel is absent (embeddings off → renormalize).

**Cons.** Sensitive to score normalization — min-max over the candidate set
means one outlier can compress everyone else; fixed weights per agent, not
per query.

**Fit guidance.** *Linear fusion* when you have an eval harness to tune
weights (this framework ships one). *Reciprocal Rank Fusion* (RRF, Cormack
et al. 2009: score = Σ 1/(k + rank_channel)) when channels' score scales are
incomparable and there is no tuning budget — nearly parameter-free, and what
most vector databases default to. Swapping it in is a ten-line change to
`fused_scores`.

---

## 3. Budgeted greedy selection with MMR redundancy penalty

**Where it lives:** `context_manager/selector.py` (design doc §5.3)
**Rolls up to:** A — constrained allocation & packing (with a diversity
term borrowed from B).

**Branch.** Combinatorial optimization — specifically the theory of
submodular set functions (diminishing returns), intersecting the knapsack
problem from operations research.

**Origin.** Three streams converge here. The knapsack problem was named and
popularized in operations research in the 1950s (Dantzig's 1957 greedy
analysis) and proven NP-hard in Karp's landmark 1972 list of 21 problems.
Submodular maximization got its foundational result from Nemhauser, Wolsey,
and Fisher (1978): greedy selection achieves at least (1 − 1/e) ≈ 63% of
optimal for monotone submodular functions — one of the most-used
approximation guarantees in computer science. Maximal Marginal Relevance is
from Carbonell and Goldstein (SIGIR 1998), invented to de-duplicate search
results and extractive summaries. The cost-normalized ("benefit per token")
variant for knapsack constraints comes from Khuller, Moss, and Naor (1999)
and was matured by Krause and Guestrin's sensor-placement work (2000s).

**Who uses it, and for what.**
- **LangChain and LlamaIndex:** MMR is a built-in retriever mode
  (`max_marginal_relevance_search`), which means a large fraction of
  production RAG systems run Carbonell & Goldstein's 1998 formula verbatim
  when packing retrieved chunks — the exact job it does here.
- **YouTube (Google):** published a CIKM 2018 paper on serving diversified
  homepage recommendations with determinantal point processes — the
  heavyweight cousin of MMR — reporting measurable watch-time gains from
  de-duplicating the feed.
- **LinkedIn, Amazon, Netflix:** feed and carousel re-rankers apply
  diversity penalties of this family so ten near-identical items don't fill
  the screen; Netflix has published on row/slate diversification.
- **Sensor and monitoring placement:** Krause's submodular greedy won the
  "Battle of the Water Sensor Networks" benchmark for placing contamination
  sensors in municipal water systems — the same math deciding which chunks
  enter your context window once decided where Pittsburgh put its sensors.
- **ML data curation:** subset selection for training-data pruning at labs
  and data-curation startups uses submodular objectives (facility location,
  coverage) for the same budget-under-redundancy reason.

**Pros.** Near-optimality with a proof, not a hope; O(n·|S|) — fast enough
to run every turn; *anytime* (stop whenever the budget fills and the prefix
is still good); the diversity term directly counters the BM25 stuffing
failure mode; the ε stopping floor encodes "an unfilled budget beats weak
context," which pure top-k cannot express.

**Cons.** The clean (1−1/e) bound holds for *monotone* submodular functions;
the MMR objective with subtraction is non-monotone, so the guarantee is
heuristic comfort rather than theorem here (honest fine print). Greedy is
myopic — it cannot see that two mediocre chunks jointly answer the query.
Pairwise similarity is quadratic-ish; fine for hundreds of candidates, not
millions (pre-filter with the scorer first, as the pipeline does).

**Fit guidance.**
- *Better suited to greedy MMR:* per-turn context packing (this framework),
  summarization, dedup — anything online and latency-bound.
- *Better suited to exact ILP (integer linear programming):* small n
  (< ~50), high stakes, offline — e.g., choosing which 10 exhibits go in a
  regulatory filing. Solvers give the true optimum.
- *Better suited to DPPs (determinantal point processes):* when diversity is
  the primary objective and you want principled probabilistic sampling
  (recommendation carousels, à la YouTube). Elegant, but heavier math and
  cubic kernels.

---

## 4. Compaction governor — hysteresis trigger

**Where it lives:** `context_manager/compactor.py` (design doc §5.4)
**Rolls up to:** D — feedback control.

**Branch.** Control theory — specifically relay/bang-bang control with a
deadband; the state machine is a one-bit dynamical system.

**Origin.** Hysteresis was first characterized in physics — James Alfred
Ewing coined the term (1880s) for magnetic materials whose state depends on
history. The engineered version is the Schmitt trigger, invented by Otto
Schmitt in 1938 while modeling squid nerve fibers: a comparator with two
thresholds so noise near a single threshold cannot cause rapid oscillation.
Every home thermostat is the same mathematics.

**Who uses it, and for what.**
- **Google (Kubernetes):** the Horizontal Pod Autoscaler's stabilization
  window and tolerance band exist to stop scale-up/scale-down flapping —
  hysteresis for replica counts instead of tokens.
- **AWS:** Auto Scaling cooldowns and CloudWatch alarm evaluation periods
  are deadbands; so are Azure's autoscale "flapping" protections,
  documented under exactly that name.
- **Netflix and the resilience ecosystem:** circuit breakers (Hystrix, now
  Resilience4j) are two-threshold state machines — trip open on failure
  rate, probe half-open, close on success — hysteresis around service health.
- **Language runtimes:** garbage-collection triggers (JVM heap occupancy
  thresholds, Go's GOGC target) fire on watermarks with slack for the same
  anti-thrash reason.
- **AI coding agents (Anthropic's Claude Code, Cortex Code):** auto-compact
  firing as the window approaches capacity is this governor's numeric half;
  this framework adds the semantic-boundary condition on top, which is where
  the 2026 compaction literature landed.

**Pros.** Two parameters with obvious meanings; provably eliminates
threshold thrash (the failure mode where u hovers at 0.749↔0.751 and the
agent compacts every turn); composes with the *semantic* condition into
event-driven control.

**Cons.** Purely reactive: it cannot anticipate that the next tool call will
return 30k tokens and blow through the ceiling mid-derivation (mitigation:
tool output caps in REGISTRY.md rule 4). Fixed thresholds ignore task phase;
an agent deep in debugging might rationally tolerate u = 0.85.

**Fit guidance.** *Hysteresis + semantic boundary* is right for interactive
and open-ended agent runs — the default here. *Model-predictive control*
(plan compaction against a forecast of upcoming load) suits fixed pipelines
where stage costs are known: schedule compaction between stages,
deterministically, and delete the governor.

---

## 5. Memory retention score — weighted recency + importance + frequency

**Where it lives:** `context_manager/memory.py` (design doc §6.1)
**Rolls up to:** C — temporal weighting & memory economics (built as an
E-style additive utility).

**Branch.** Multi-attribute utility theory (decision theory) — a linear
additive utility function — with attributes borrowed from cognitive
architectures and cache theory.

**Origin.** Additive multi-attribute utility was formalized by Keeney and
Raiffa (1976). The attributes have three ancestries: recency and frequency
come from OS page replacement — LRU and LFU, studied since Belady's IBM
work in the 1960s (including his OPT algorithm and famous anomaly) — and,
independently, from direct marketing's RFM (Recency, Frequency, Monetary)
customer scoring of the 1990s. The *combination* of recency, importance,
and relevance for AI memory was popularized by the "Generative Agents"
paper (Park et al., Stanford/Google Research, 2023), which nearly every
agent memory system since has imitated. John Anderson's ACT-R cognitive
architecture (1990s) is the rigorous precedent: its base-level activation
combines frequency and power-law recency to predict human recall latency.

**Who uses it, and for what.**
- **Redis:** production eviction policies are approximated LRU and LFU —
  recency and frequency as first-class, battle-tested eviction signals in
  the world's most deployed cache.
- **The Java ecosystem (Caffeine):** the TinyLFU admission policy —
  frequency-informed "is this worth caching at all?" — ships inside
  Cassandra and countless services; it is the admission-side twin of this
  eviction score.
- **IBM:** the ARC algorithm (Megiddo & Modha, 2003) balances recency vs.
  frequency adaptively; it shipped in ZFS and enterprise storage arrays.
- **Cloudflare, Akamai, Netflix Open Connect:** CDN eviction is this
  problem at exabyte scale — which object survives in edge cache is
  recency × frequency × (size-adjusted) value.
- **OpenAI and Anthropic:** ChatGPT's memory and Claude's memory features
  both curate persistent user facts — selection and pruning of what
  survives is this scoring problem, whatever the internal weights.
- **Agent-memory startups (Mem0, Zep, Letta):** publish scoring recipes
  descending directly from the generative-agents triple; Letta is the
  commercialization of MemGPT, whose whole thesis is memory-tier paging.
- **Anki and spaced-repetition apps:** the SM-2 scheduler is retention
  math run in reverse — predicting decay to schedule the next review.

**Pros.** Interpretable — read a note's front matter and predict its score;
cheap enough to score the whole store on every eviction pass; the
importance term protects durable facts from decay (the RBAC note keeps
winning months later); log-dampened frequency prevents a much-used trivium
from becoming immortal.

**Cons.** Weights are arbitrary until eval-tuned. Importance is
*self-assessed by the model at write time* — a calibration risk (a model
that rates everything 0.9 destroys the signal; the AGENT.md rubric is the
mitigation, an eval check the verification). Linear additivity ignores
interactions. Dedup-by-similarity can merge notes that are lexically close
but factually different (threshold 0.92 is conservative for this reason).

**Fit guidance.** *This scheme* fits stores up to a few thousand notes —
any single project, including The Painter. *Learned eviction* (train a
small model on "was this note ever useful again?" from traces) fits
high-volume multi-tenant memory platforms. *ACT-R-style power-law
activation* fits knowledge bases meant to last years, per §2c.

---

## 6. Pattern selection — deterministic decision tree

**Where it lives:** `context_manager/patterns.py`, docs/PATTERNS.md
**Rolls up to:** E — threshold decision policies.

**Branch.** Decision theory and rule-based classification. Note the
distinction: this is an *expert-authored* decision tree (production rules),
not a *learned* one.

**Origin.** Decision trees as management-science tools date to the 1960s
(Magee's 1964 Harvard Business Review classic). Learned trees came with
Quinlan's ID3 (1986) and C4.5 (1993), and Breiman's CART (1984). The
expert-authored form is older still — it is the architecture of 1970s
expert systems like MYCIN (Stanford, medical diagnosis), which encoded
specialist judgment as auditable if-then rules.

**Who uses it, and for what.**
- **FICO and every major lender:** underwriting policy rules — auditable
  threshold trees layered over (and legally constraining) the ML scores,
  because regulators require explainable decisions.
- **National health systems:** the Manchester Triage System and similar
  protocols route emergency patients by expert-authored trees — chosen over
  learned models precisely for auditability and 3 a.m. consistency, the
  same argument made here for topology routing.
- **Stripe, Adyen, fraud platforms:** a rules layer (merchant-authored
  thresholds) always runs alongside the ML risk score — rules for policy
  and explainability, ML for pattern discovery.
- **LLM-routing companies (Martian, NotDiamond, OpenRouter):** the
  *learned* alternative as a product — routing prompts across models by
  predicted quality/cost. Their existence is the market saying: start with
  rules, graduate to learned routing at volume.
- **Cortex Code / Claude Code themselves:** subagent selection by matching
  task against agent descriptions is a soft router; this framework's tree
  makes the routing criteria explicit and versioned.

**Pros.** Every routing decision is auditable and reproducible — the notes
list in `PatternChoice` is a built-in explanation; zero training data
needed on day one; thresholds are visible policy, arguable in code review;
deterministic, so evals are stable.

**Cons.** Hard thresholds cliff (D = 0.29 vs 0.31 flips the topology); no
uncertainty representation; the six feature scores are themselves
LLM-estimated, so the tree's determinism sits on a stochastic foundation —
the tree launders judgment, it does not eliminate it.

**Fit guidance.** *Decision tree* for early lifecycle, low task volume, and
anywhere auditability matters (enterprise, governed data platforms — your
setting). *Contextual bandits or a learned router* once you have thousands
of routed tasks with measurable outcomes. Migration path: log tree
decisions + outcomes now (traces already capture this), train the router
later against the tree as baseline.

---

## 7. Parallelization payoff test — Amdahl's argument

**Where it lives:** docs/CONCURRENCY.md §5
**Rolls up to:** E — threshold decision policies (a go/no-go on pattern A's
fan-out).

**Branch.** Performance modeling in parallel computing; a first-order
algebraic model (with queueing theory as the richer neighbor).

**Origin.** Gene Amdahl's 1967 AFIPS conference paper, written to argue
*against* the parallel-computing enthusiasm of the era: if fraction (1−f)
of a job is serial, speedup is capped at 1/(1−f) no matter how many
processors you add. John Gustafson's 1988 rebuttal (scale the problem, not
the clock) and Neil Gunther's Universal Scalability Law (adding a
coherence penalty ∝ K²) complete the classical trio.

**Who uses it, and for what.**
- **Intel, AMD, NVIDIA, Apple silicon teams:** core-count and
  heterogeneous-core decisions are argued in Amdahl terms — it is the
  reason "more cores" stopped being a free lunch and big.LITTLE designs
  exist.
- **National HPC labs (LLNL, Oak Ridge, etc.):** scaling studies for
  supercomputer procurement are institutionalized Amdahl/Gustafson analysis.
- **Database performance industry:** Gunther's USL was operationalized by
  Percona and VividCortex for MySQL capacity planning — fitting the
  coherence coefficient from measurements to predict where adding replicas
  stops helping.
- **AI labs:** distributed-training efficiency curves (data-parallel
  scaling, communication overhead) are the same analysis with gradients
  instead of subtasks; every published "scaling efficiency" chart is
  Amdahl's ghost.
- **Multi-agent AI systems:** Anthropic's published multi-agent research
  work reports parallel subagents cutting research time massively while
  multiplying token spend — the exact wall-clock-vs-cost trade this test
  forces you to price before fanning out.

**Pros.** A one-line sanity check that kills reflexive fan-out — the most
common multi-agent design error is parallelizing for vibes; forces explicit
estimates of f, C_merge, and C_spawn, which is half the value even when
rough; the 0.7 margin absorbs estimate error honestly.

**Cons.** First-order only: it assumes merge cost is constant in K, but in
agent systems the reducer's context grows with every worker summary, so
C_merge is really C_merge(K), increasing — Gunther's coherence term models
exactly this. Token cost and wall-clock cost can disagree (parallel is
often faster and *more expensive*; the doc applies the test to both).

**Fit guidance.** *Amdahl-with-margin* for coarse go/no-go at K ≤ 4 (the
default cap). *USL-style modeling* (fit the K² coefficient from traces) if
you routinely fan out to 8+ workers and merges start dominating — at that
point measure, don't estimate.

---

## 8. Delegation threshold — expected-value gate

**Where it lives:** design doc §5.5; orchestrator AGENT.md
**Rolls up to:** E — threshold decision policies.

**Branch.** Elementary decision analysis: compare expected cost of two
actions, act on the sign of the difference, inflate one side by a safety
factor. The lineage is Raiffa's decision analysis (1968) and, structurally,
the sequential decision thresholds of Wald's sequential analysis (1947 —
developed for WWII munitions inspection, where every extra sample cost real
money).

**Who uses it, and for what.**
- **CPU designers (everyone):** hardware prefetchers fire only when
  predicted-hit value exceeds bus-bandwidth cost — an EV gate executed
  billions of times per second.
- **Caffeine / TinyLFU users (Cassandra and much of the JVM world):** cache
  *admission* — "is this item worth evicting another for?" — is the same
  gate on the way in rather than out.
- **CDNs (Cloudflare, Akamai):** edge-cache admission policies for large
  objects weigh expected re-request value against slot cost.
- **Anthropic:** Claude Code's design guidance around subagents — delegate
  exploration to a subagent when the exploration is large and the summary
  small — is this threshold stated qualitatively; the framework merely puts
  numbers and a κ on it.
- **Cognition (Devin) and other agent companies:** published context-
  management write-ups converge on the same rule: isolate expensive
  exploration, return compressed findings.

**Pros.** Prevents the two symmetric failure modes: spawning a subagent for
a single grep (overhead dominates) and reading 40k tokens inline to answer
one question (isolation was free money). κ = 2 encodes humility about the
E[T_explore] estimate.

**Cons.** The exploration-cost estimate is crude (files × average size);
it values only tokens, not the *qualitative* benefit of isolation (a clean
window reasons better even at equal token cost — an argument for lowering
κ over time, not raising it, as long-context degradation data accumulates).

**Fit guidance.** Fine as-is for interactive work. For headless high-volume
pipelines, replace the estimate with *measured* per-task-type exploration
cost from traces — the ledger already collects it.

---

## Summary table

| Algorithm | Master pattern | Branch | Origin (year) | Marquee industry users | Reach for the alternative when… |
|---|---|---|---|---|---|
| Floors + proportional fill | A allocation | Resource allocation / OR | Apportionment (1790s); water-filling (1960s) | Kubernetes, Qualcomm/5G, cloud quotas | Tier value swings per task → water-filling; fleets → learned weights |
| BM25 | B fusion & ranking | Probabilistic IR | Robertson & Spärck Jones (1976); Okapi (1994) | Elastic, OpenSearch, GitHub, Snowflake Cortex Search | Paraphrase-heavy corpora → embeddings-dominant |
| Cosine embeddings | B fusion & ranking | Linear algebra + repr. learning | Salton's VSM (1960s); dense retrieval (2020) | Snowflake Arctic Embed, OpenAI, Meta FAISS, Spotify, vector DBs | Identifier-exact lookups → skip it, save latency |
| Exponential decay | C temporal | ODEs / exp. smoothing | Ebbinghaus (1885); Brown (1956) | J.P. Morgan RiskMetrics, TCP everywhere, Datadog, Cortex Search time decay | Years-long knowledge bases → power-law (ACT-R) |
| Linear fusion | B fusion & ranking | Multi-criteria decision | Opinion pools (1961); Fox & Shaw (1994) | Cortex Search, Azure AI Search (RRF), Elastic, Vespa | No tuning budget / incomparable scales → RRF |
| Greedy MMR knapsack | A allocation | Submodular optimization | Nemhauser et al. (1978); MMR (1998) | LangChain/LlamaIndex RAG, YouTube (DPP), LinkedIn feed | Small-n high-stakes → exact ILP; diversity-first → DPP |
| Hysteresis governor | D feedback control | Control theory | Ewing (1880s); Schmitt (1938) | Kubernetes HPA, AWS autoscaling, Netflix circuit breakers, Claude Code auto-compact | Fixed known pipelines → scheduled/predictive compaction |
| Retention score | C temporal | Multi-attribute utility | LRU/Belady (1960s); RFM (1990s); Park et al. (2023) | Redis, Caffeine/TinyLFU, CDNs, ChatGPT/Claude memory, Mem0/Zep/Letta | High-volume stores → learned eviction |
| Pattern decision tree | E threshold policy | Decision theory / expert rules | Magee (1964); MYCIN-era rules (1970s) | FICO, hospital triage, Stripe rules layer; Martian/NotDiamond as the learned alternative | Thousands of routed tasks with outcomes → bandits |
| Amdahl payoff | E threshold policy | Parallel perf. modeling | Amdahl (1967) | Chip vendors, HPC labs, Percona (USL), AI-lab scaling curves | K ≥ 8 with growing merges → USL with fitted coherence |
| Delegation threshold | E threshold policy | Decision analysis | Wald (1947); Raiffa (1968) | CPU prefetchers, cache admission, Anthropic/Cognition agent guidance | Headless volume → measured costs from traces |

A closing note on the pattern across all eleven: none of this mathematics is
new, and that is the point. Agent context management in 2026 is largely the
rediscovery of operations research, information retrieval, control theory,
and cache theory under token constraints instead of memory constraints —
and the master-pattern rollup makes the corollary concrete: your own
platform already runs pattern B at scale (Cortex Search is hybrid
lexical + vector + reranking with tunable weights and time decays), so the
framework's scorer is deliberately shaped to match the retrieval philosophy
of the house it lives in. When one of these algorithms misbehaves, decades
of literature on its failure modes already exist — search the original
field, not just the agent literature.

---

# Part III — Epistemic ledger and experiment protocol

## Status legend

- **[V]** VERIFIED-SESSION — checked against primary or authoritative sources
  by web search during the 2026-07-10 working session.
- **[E]** ESTABLISHED — canonical, textbook-level literature with full
  citation given; not re-verified this session. Risk of error: low, but
  re-verify before external publication.
- **[U]** UNVERIFIED — plausible, widely reported, or observed product
  behavior without an authoritative source in hand. Do not repeat
  externally without checking.

## Practice-claim ledger

| Claim | Citation | Status |
|---|---|---|
| Cortex Search = hybrid vector + keyword + semantic rerank, tunable weights, time decays | Snowflake documentation, Cortex Search overview | [V] |
| Cortex Search hybrid beat vector-only by >12% on Q&A benchmarks; Arctic Embed powers vector leg | Snowflake engineering blog | [V] |
| Azure AI Search hybrid combines keyword+vector via Reciprocal Rank Fusion | referenced in Snowflake comparative engineering blog; Microsoft docs | [V] |
| Sleep-time compute: idle-time memory consolidation; ~5x fewer test-time tokens at equal accuracy (Stateful GSM-Symbolic), up to 18% accuracy gain, ~2.5x cost/query reduction | Letta / UC Berkeley Sky Lab, paper + blog, April 2025 (Packer, Wooders et al., with Stoica) | [V] |
| Perplexity/surprisal-based context pruning prior art | LongLLMLingua (Jiang et al. 2024); Provence (ICLR 2025); ASAP (arXiv 2508.05988); LongCodeZip (arXiv 2510.00446) | [V] |
| Perplexity-scoring fluency bias ("Perplexity Trap": retrievers overrate low-PPL text) | arXiv 2503.08684 | [V] |
| Catenary equation derived 1691 (Leibniz, Huygens, Joh. Bernoulli); cosh form; catenoid minimal surface (Euler 1744) | Britannica; Wikipedia; mathcurve | [V] |
| BM25 lineage: probabilistic relevance framework 1976; Okapi TREC-3 1994; Lucene/Elasticsearch default | Robertson & Spärck Jones (1976); Robertson et al., TREC-3 (1994) | [E] |
| Vector space model; word2vec; dense retrieval | Salton, SMART (1960s–70s); Mikolov et al. (2013); Karpukhin et al., DPR (2020) | [E] |
| EWMA volatility standard | J.P. Morgan RiskMetrics Technical Document (1994), λ=0.94 | [E] |
| TCP RTT estimation is EWMA | Jacobson, SIGCOMM (1988) | [E] |
| Score fusion: opinion pools; CombSUM/CombMNZ; RRF | Stone (1961); Fox & Shaw, TREC-2 (1994); Cormack, Clarke & Buettcher, SIGIR (2009) | [E] |
| Greedy submodular (1−1/e); MMR; budgeted variant | Nemhauser, Wolsey & Fisher (1978); Carbonell & Goldstein, SIGIR (1998); Khuller, Moss & Naor (1999); Krause & Guestrin (2005+) | [E] |
| YouTube feed diversification with DPPs, measured gains | Wilhelm et al., CIKM (2018) | [E] |
| Hysteresis: Ewing (1880s); Schmitt trigger (1938); route-flap damping | Schmitt, J. Sci. Instruments (1938); RFC 2439 (Villamizar et al., 1998) | [E] |
| Cache theory: Belady OPT/anomaly; ARC; TinyLFU | Belady, IBM Systems J. (1966); Megiddo & Modha, FAST (2003); Einziger, Friedman & Manes (2017) | [E] |
| Recency+importance+relevance agent memory | Park et al., "Generative Agents," UIST (2023) | [E] |
| ACT-R base-level activation (power-law recency + frequency) | Anderson & Schooler (1991); Anderson, ACT-R | [E] |
| Multi-attribute utility | Keeney & Raiffa (1976) | [E] |
| Expert-rule systems; learned trees | MYCIN, Shortliffe (1970s); Magee, HBR (1964); Quinlan ID3/C4.5 (1986/1993); Breiman et al., CART (1984) | [E] |
| Amdahl; Gustafson; USL | Amdahl, AFIPS (1967); Gustafson, CACM (1988); Gunther, USL | [E] |
| Tail-quantile engineering doctrine | Dean & Barroso, "The Tail at Scale," CACM (2013) | [E] |
| Zipf-like web request popularity → cache sizing | Breslau et al., INFOCOM (1999) | [E] |
| NUM: TCP as distributed constrained optimization via prices | Kelly, Maulloo & Tan, J. Op. Res. Soc. (1998); Low & Lapsley (1999) | [E] |
| RLHF/DPO KL-constrained objectives | Ouyang et al. (2022); Rafailov et al., DPO (2023) | [E] |
| Hill-saturation media mix modeling at Google | Jin et al., "Bayesian Methods for MMM with Carryover and Shape Effects," Google (2017) | [E] |
| Shannon information = −log p; Weber-Fechner log perception | Shannon, BSTJ (1948); Fechner (1860) | [E] |
| Poincaré embeddings for hierarchies | Nickel & Kiela, NeurIPS (2017) | [E] |
| Linear representation hypothesis; features as directions | Park, Choe & Veitch (2023); Anthropic interpretability reports (2023–24) | [E] |
| Sequential thresholds; decision analysis | Wald (1947); Raiffa (1968) | [E] |
| Wald's sequential analysis developed for WWII munitions inspection | historical accounts of SRG/Columbia | [E] |
| Claude Code auto-compacts near window capacity | observed/reported product behavior | [U] |
| Cursor uses embedding-based codebase indexing | reported product behavior/docs | [U] |
| ChatGPT / Claude memory internals involve retention-style curation | inference from product behavior; internals unpublished | [U] |
| GitHub code search (Blackbird) is lexical-first | GitHub engineering blog (from training memory) | [U] |
| Netflix published on slate/row diversification | recollection of RecSys literature | [U] |
| Anthropic multi-agent research: parallel subagents cut time, multiply tokens | Anthropic engineering blog (from training memory) | [U] |

Why the standards are standards, in one sentence each: BM25 and RRF won
decades of adversarial benchmarking (TREC) and shipped as defaults in the
dominant open-source engines; EWMA and hysteresis survived because they are
the minimum-parameter solutions to noise that regulators, operators, and
physics all accept; greedy-submodular is standard because it carries a
proof where competitors carry anecdotes; tail-quantile budgeting became SRE
doctrine because Google published the receipts; and hybrid retrieval is now
the enterprise default because vendors (Snowflake included) published
benchmark gaps too large to ignore.

## Experiment cards (one per theory)

Common protocol: run on the evals/ harness with fixed task briefs; ≥20
tasks per arm; primary metrics = task success rate, total tokens, turns;
one variable per experiment; record in DECISIONS.md; a theory that misses
its success criterion twice is archived, not tweaked indefinitely.

**T1 — Token shadow prices.**
Hypothesis: price-based decentralized budgeting ≥ fixed budgets on success/token.
Method: broadcast λ (rising with budget depletion) in task envelopes; agents
apply a value-per-token test before retrieval/spawn. Baseline: current fixed
`token_budget`. Success: ≥10% improvement in success-per-token at equal
success rate. Kill: price oscillation or starvation of any agent class.
Trend: aligns with market-based multi-agent research and per-token cost
awareness; deliberately clashes with the central-planner orchestration of
current agent platforms (fixed subagent budgets).

**T2 — Saturating evidence aggregation.**
Hypothesis: Hill-function per-source value caps beat flat truncation caps.
Method: replace REGISTRY.md's flat 2k cap with truncation at dV/dc = λ;
aggregate same-source chunks via x/(x+k). Baseline: flat caps + MMR.
Success: equal task success at ≥15% fewer context tokens. Kill: success
drops on tasks needing deep single-source reading. Trend: aligns with
context-rot findings and compression research (LongCodeZip's knapsack);
clashes with "bigger windows make curation unnecessary."

**T3 — Belief half-lives (staleness-aware re-verification).**
Hypothesis: volatility-classed TTLs on facts reduce stale-state failures.
Method: add volatility_class to memory front matter; selector flags
sub-threshold-confidence facts; agent re-verifies before G2+ actions.
Baseline: current always-trust-context. Success: measurable drop in
failures attributable to stale state (labeled from traces) at <5% token
overhead. Kill: re-verification loops dominating runs. Trend: aligns with
freshness-aware RAG and cache-invalidation discipline; clashes with
"long context is memory" and store-everything vector-store practice.

**T4 — Tail-aware budgets and the pinned hot set.**
Hypothesis: (a) task token costs are heavy-tailed → p95 budgeting cuts
blowouts; (b) memory access is Zipfian → a pinned hot set captures most
retrieval value at fixed cost.
Method: fit distributions from traces/run.jsonl; set budgets at p95; pin
top-k notes by measured access. Baseline: mean-based budgets, per-task
scoring of all notes. Success: (a) ≥50% fewer budget overruns; (b) ≥80% of
retrieval hits served by a hot set ≤10 notes. Kill: fitted exponent shows
access is NOT heavy-tailed (then this theory dies honestly). Trend:
aligns with Dean & Barroso tail doctrine and agent observability; clashes
with mean-based cost mental models in agent pricing/budgeting.

**T5 — Surprisal-gated admission (revised after prior-art verification).**
Hypothesis: admission by surprisal-per-token > λ improves packing over
similarity-only, WITHOUT inheriting the fluency bias.
Method: score candidate chunks by −log p(chunk|context)/tokens via a small
reference model (per LongLLMLingua/LongCodeZip practice); admit above the
shadow price; include a fluency-bias control arm (Perplexity Trap check:
verify human-written vs LLM-paraphrased chunks admit at equal rates for
equal information). Baseline: fused_scores + MMR as shipped. Success: ≥10%
success-per-context-token gain on retrieval-heavy tasks. Kill: bias
control fails, or forward-pass overhead exceeds the token savings. Trend:
joins an active research line (LongLLMLingua, Provence, ASAP, LongCodeZip)
rather than founding one; still clashes with embedding-similarity
orthodoxy in production RAG.

**T6 — Spectral loop detection.**
Hypothesis: periodicity in tool-call traces predicts unproductive loops
earlier and cheaper than turn caps or LLM judges.
Method: symbolize tool calls; sliding autocorrelation/periodogram; alert
orchestrator on sharp peaks. Baseline: fixed re-plan cap (5 cycles).
Success: detects ≥70% of human-labeled stuck episodes ≥2 turns earlier
than the cap, false-positive rate <10%. Kill: agent work proves too
aperiodic for spectral signal. Trend: aligns with trace-based agent
observability (OpenTelemetry-for-agents); deliberately contrasts with
LLM-as-judge loop detection (stochastic, costly) — this detector is
deterministic and free.

**T7 — Decision hysteresis.**
Hypothesis: asymmetric evidence thresholds for reversing recorded
decisions reduce plan-flapping without entrenching errors.
Method: evidence score at decision write; reopening requires exceedance by
margin m; sweep m. Baseline: symmetric re-planning. Success: ≥50% fewer
decision reversals with no drop in final task success; error-entrenchment
check: seeded-wrong-decision tasks must still get corrected. Kill:
entrenchment check fails at any m that also reduces flapping. Trend:
imports BGP route-flap damping (RFC 2439) into planning; clashes with
"always re-plan with fresh eyes" agent folklore — deliberately
conservative.

**T8 — Hyperbolic retrieval for hierarchical artifacts.**
Hypothesis: Poincaré-embedding The Painter's IR trees improves
parent/ancestor retrieval vs Euclidean embeddings at equal budget.
Method: embed workbook→dashboard→worksheet→field hierarchy per Nickel &
Kiela; compare ancestor-retrieval precision and tokens per resolved
reference. Baseline: flat Euclidean embeddings + path-string entity match.
Success: ≥15% precision gain on structure-dependent queries. Kill: the
cheap baseline (path-string matching) proves sufficient — flagged in
advance as the likely outcome; this is the list's highest-risk entry.
Trend: aligns with graph/structure-aware RAG; clashes with flat
vector-store orthodoxy.
