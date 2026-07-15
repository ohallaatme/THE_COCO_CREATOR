# Skill: knowledge-representation
## Description
Decide how to represent a data context on Snowflake: a Cortex Analyst
semantic view, a knowledge graph on relational tables, or a full ontology.
Invoke as $knowledge-representation <data-context need>: score the rubric,
print the colored rollup (score.py here), record the outcome in
.cortex/state/DECISIONS.md. No pre-existing skill or Snowflake doc covers
this decision as a unified framework (CONFIRMED — Coco registry + docs
check, 2026-07-12). Works verbatim in any agent-runtime session;
the checklist below needs no executable code.

## Tiers
| Tier | Chip | Hex / ANSI-256 | Reach for it when |
|---|---|---|---|
| 1 semantic view | builder green | `#4C9A6A` / 71 | NL-to-SQL metrics over star/snowflake joins |
| 2 knowledge graph on relational tables | explorer sky | `#4F86C6` / 68 | multi-hop traversal, typed M:N edges |
| 3 full ontology | reviewer violet | `#7C5CBF` / 97 | formal inference, vocabulary standards |
| mixed / escalate | amber | `#E8A33D` / 214 | ties or wide spreads → HITL |

Tier hues deliberately reuse the TEAM.md role hue of the agent that
typically implements that tier (builder authors views, explorer traverses
graphs, reviewer validates formal models); amber is the orchestrator's escalation
hue. Canonical palette: `.cortex/team/TEAM.md` — never invent variants.

### Tier 1 — semantic view (CONFIRMED — Snowflake docs)
Schema-level object in DB.SCHEMA: `CREATE SEMANTIC VIEW` DDL or YAML via
`SYSTEM$CREATE_SEMANTIC_VIEW_FROM_YAML`. Constructs: logical tables,
dimensions, facts, metrics, relationships (FK joins incl. ASOF/range),
verified queries, custom AI instructions, Cortex Search integration.
Limits: declared joins only, no arbitrary-depth traversal, star/snowflake
shape; consumed by Cortex Analyst for NL-to-SQL; Marketplace-shareable.
Implement via the existing `semantic-view` skill and
`cortex semantic-views discover|list|describe|search|ddl` — reference,
never duplicate.

### Tier 2 — knowledge graph on relational tables (UNCERTAIN — community/industry practice, no official Snowflake KG docs)
`NODES(node_id PK, node_type, label, properties VARIANT)` +
`EDGES(edge_id, source_id/target_id FK→NODES, edge_type, properties
VARIANT, weight)`. Traverse with recursive CTEs or CONNECT BY (CONFIRMED
supported — Snowflake "Querying Hierarchical Data"). Caveats: no built-in
cycle detection (track paths or cap depth); performance degrades beyond
~10–15 hops; algorithm-heavy work → graph Native Apps run in place on
Snowflake tables: Neo4j Graph Analytics (Marketplace `GZTDZH40CN`),
PometryDB temporal graph (`GZTDZI51PB`). Confirm listings with
`cortex search marketplace`.

### Tier 3 — full ontology (UNCERTAIN — inferred from Marketplace + integration patterns)
Closest Snowflake-native option: Prometheux ontology + graph analytics
Native App (Marketplace `GZTDZOPXBB`). External pattern: model in
Protégé/OWL, store TTL/OWL/JSON-LD staged or in VARIANT, reason via
UDF/External Access to an OWL reasoner on SPCS. The formalism pays for:
regulatory/compliance subsumption + constraint proofs, cross-enterprise
vocabulary reconciliation, inference rules beyond metrics, deep taxonomic
hierarchies (life sciences, manufacturing BOMs). Cost: high expertise and
latency — most contexts never need this tier.

## Rubric
Score every dimension 0.0–1.0 toward exactly ONE tier with a one-line
justification (same discipline as $pattern-select). Tier codes:
sv = semantic-view, kg = knowledge-graph, onto = ontology.

| Dimension | Signals | Tier pull |
|---|---|---|
| relationship_richness | FK count vs arbitrary M:N edges; self-referential structures; typed/weighted/temporal relationship properties; `cortex lineage` density | plain FKs → sv; rich/typed edges → kg |
| traversal_depth | recursive CTEs or >2-level self-joins in existing queries; path-finding / reachability questions | 0–1 hops → sv; 2–5 → kg; 5+/algorithm-heavy → kg via graph Native App |
| query_ambiguity | ad-hoc NL query frequency; metric-definition variance; synonym count | high → sv (Cortex Analyst) |
| inference_requirements | class subsumption; constraint validation; rule reasoning; formal vocabulary standards (FHIR, DCAT, schema.org) | any → onto |
| cross_domain_reuse | schemas needing unified querying; shared identifier columns; cross-database views/shares | shared metrics → sv; shared entities/vocabulary → kg or onto |
| data_volatility | relationship churn rate | high churn → kg (temporal/versioned edges) |
| consumer_profile | who consumes the layer | business analysts via Cortex Analyst → sv; data scientists running algorithms → kg; integration architects → onto |
| build_maintain_cost | team size; SQL-only vs specialized graph/OWL skills; schema-change frequency | low budget / SQL-only → sv |

governance_needs is a MODIFIER, never a scored axis (it overlaps
cross_domain_reuse and inference_requirements): single-source-of-truth
metric governance nudges sv; formal provenance/compliance chains nudge
onto. State it alongside the rollup; on amber it is the first thing the
human weighs.

## Rollup
1. Per-tier total = sum of the scores voting for that tier; recommend the
   argmax, chip colored in the tier hue.
2. AMBER → HITL (docs/HITL.md) if EITHER: margin (top − second) < 1.0, OR
   the winner holds < 50% of the grand total. Amber is never self-broken —
   a human decides, informed by the governance modifier.
3. Print with score.py (ANSI conventions mirror `.cortex/tools/report.py`;
   exit 0 = decided, 4 = amber/escalate, 2 = usage error):
   `python3 .cortex/skills/knowledge-representation/score.py \
      --dim traversal_depth=0.8:kg:"4-level BOM recursion" ... \
      [--json dims.json] [--modifier sv:"one net_revenue definition"]`
4. Append the outcome (date, tier, why) to .cortex/state/DECISIONS.md.

## Worked example
PHARMA_OPS account: SALES and SUPPLY_CHAIN schemas share CUSTOMER_ID and
PART_ID; finance analysts ask ad-hoc NL revenue questions and three
competing definitions of net_revenue circulate; BILL_OF_MATERIALS nests
components four levels deep and data engineers trace recalls through it;
the team is SQL-strong with no graph or OWL experience.

| Dimension | Score | Tier | Justification |
|---|---|---|---|
| relationship_richness | 0.6 | kg | BOM is self-referential PART→PART with qty/effectivity properties |
| traversal_depth | 0.8 | kg | recall trace = 4-level recursion; recursive CTEs already in QUERY_HISTORY |
| query_ambiguity | 0.8 | sv | ad-hoc NL revenue questions; 3 competing net_revenue definitions |
| inference_requirements | 0.2 | onto | no subsumption/constraint proofs; recall logic is procedural SQL |
| cross_domain_reuse | 0.5 | sv | SALES+SUPPLY_CHAIN share CUSTOMER_ID/PART_ID; unified metrics wanted |
| data_volatility | 0.3 | kg | BOM revisions quarterly — low churn |
| consumer_profile | 0.6 | sv | majority consumers are finance analysts on Cortex Analyst |
| build_maintain_cost | 0.7 | sv | SQL-strong team, no graph/OWL skills |

Totals: sv 2.6 (58%) · kg 1.7 · onto 0.2 → margin 0.9 < 1.0 → **AMBER**.
Reproduce it (`example.json` in this dir holds the rows above):

```
$ python3 .cortex/skills/knowledge-representation/score.py \
    --json .cortex/skills/knowledge-representation/example.json \
    --modifier sv:"single source of truth for net_revenue"
Knowledge-representation rollup — 8 dimensions
  ■ relationship_richness    0.6 → knowledge-graph  BOM is self-referential ...
  ■ traversal_depth          0.8 → knowledge-graph  recall trace = 4-level ...
  ■ query_ambiguity          0.8 → semantic-view    ad-hoc NL revenue ...
  ...
Totals: semantic-view 2.6 (58%) | knowledge-graph 1.7 | ontology 0.2
Modifier (governance, not scored): nudges semantic-view — single source of truth for net_revenue
Recommendation: ESCALATE (amber) — margin 0.9 < 1.0; HITL per docs/HITL.md
$ echo $?
4
```
Chips render in the tier hues (`\x1b[38;5;71m`■ green, 68 sky, 97 violet);
the ESCALATE line renders amber (214). Human resolution recorded for this
example: split the need — tier-1 semantic view over SALES for the analyst
metric layer (governance modifier favored one net_revenue), tier-2
recursive CTEs over BILL_OF_MATERIALS for recall traceability.

## Appendix — diagnostic SQL signals
Run each via `.cortex/tools/run_sql_readonly` (G0, one statement per
call); queries touching SNOWFLAKE.ACCOUNT_USAGE follow docs/HITL.md.
Replace `<DB>` with a fully qualified database name.

- Existing semantic layer (tier 1 already started?):
  `SHOW SEMANTIC VIEWS IN ACCOUNT`
- FK density (relationship_richness):
  `SELECT COUNT(*) AS fk_count FROM <DB>.INFORMATION_SCHEMA.REFERENTIAL_CONSTRAINTS`
  (cross-check <DB>.INFORMATION_SCHEMA.TABLE_CONSTRAINTS by CONSTRAINT_TYPE)
- Traversal already in the wild (traversal_depth):
  `SELECT COUNT(*) AS recursive_queries FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY WHERE (QUERY_TEXT ILIKE '%WITH RECURSIVE%' OR QUERY_TEXT ILIKE '%CONNECT BY%') AND START_TIME > DATEADD('day', -90, CURRENT_TIMESTAMP())`
- Shared identifiers (cross_domain_reuse; e.g. CUSTOMER_ID in >3 schemas):
  `SELECT COLUMN_NAME, COUNT(DISTINCT TABLE_SCHEMA) AS schema_count FROM <DB>.INFORMATION_SCHEMA.COLUMNS WHERE COLUMN_NAME ILIKE '%_ID' GROUP BY COLUMN_NAME HAVING COUNT(DISTINCT TABLE_SCHEMA) > 3 ORDER BY schema_count DESC`
- Installed graph tooling already paid for (build_maintain_cost):
  `SHOW APPLICATIONS` (look for the Marketplace listings in Tiers 2–3)
- Cortex Analyst demand (query_ambiguity, consumer_profile):
  `SELECT COUNT(*) AS analyst_calls FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY WHERE QUERY_TEXT ILIKE '%SEMANTIC_VIEW%' AND START_TIME > DATEADD('day', -30, CURRENT_TIMESTAMP())`
  (cross-check SNOWFLAKE.ACCOUNT_USAGE.ACCESS_HISTORY for semantic-view objects)

## Provenance
A2A consult with "Coco" (Cortex Code), envelope
`result-task-358aa30444a14495bfbdb96e7e5d9788`, 2026-07-12. CONFIRMED /
UNCERTAIN markers are preserved verbatim per the growing-nose rule:
UNCERTAIN guidance is community or inferred practice — verify against the
live account before any G2+ build on it.
