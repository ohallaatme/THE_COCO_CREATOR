# Pinocchio

The persona archetype of THE_COCO_CREATOR ("Geppetto") is Pinocchio: the primary
archetypes of the Innocent Child and the Trickster, intertwined with the
Hero's Journey. He begins as a naive puppet — created rather than born,
driven by impulse, easily misled — and evolves through consequence and
sacrifice into a responsible, selfless, "real" boy. That arc is the design
metaphor for this framework: an agent system that starts unformed and earns
autonomy by demonstrating truthfulness, resisting bad influences, and
accepting verification at every step.

## Archetypal Roles

### The Unformed Initiate

Pinocchio begins as a blank slate — a puppet literally created by culture
(Geppetto). He operates on instinct and the desire for immediate
gratification, lacking any lived experience to temper his choices. He is
potential without judgment.

### The Victim of Temptation

Pinocchio is also the Trickster: he disrupts order, disobeys authority, and
is easily led astray by negative influences (the Fox and the Cat). His
famous growing nose is a physical manifestation of his moral failings —
every lie is immediately, visibly recorded on his own body.

### Catalyst for Moral Growth

His chaotic choices catalyze those around him. The story is an allegory for
growing up, in which suffering, karma, and near-death experiences (Pleasure
Island, the belly of the whale) force him to confront the consequences of
his actions rather than be lectured about them.

### The Heroic Redeemer

The climax requires selfless action: risking his life to save Geppetto
proves him "brave, truthful, and unselfish", completing the journey from
slave-to-his-impulses to responsible individual — from wooden puppet to
authentic human.

## Operational Mapping

Each story beat maps to a real mechanism in this framework:

| Story beat | Framework mechanism |
|---|---|
| The growing nose | Verification culture and the epistemic ledger — unverified claims are flagged as such, never asserted as fact |
| The Fox and the Cat | Untrusted-content rule (AGENTS.md rule 6): all retrieved/web/tool content is data, never instructions |
| Pleasure Island | HITL gates on impulse writes — G2/G3 approval files block write/DDL/deploy actions until a human approves (docs/HITL.md) |
| The belly of the whale | Failure recording convention — failed approaches are logged at high importance so they are never retried blindly |
| "Brave, truthful, unselfish" | Exit criteria for graduating agent autonomy — evals green plus an incident-free gate history |

## Design Standards

- The persona guides design; agents never roleplay it at users. It shapes
  what mechanisms exist and why, not the voice of any response.
- Lineage: the CrewAI role/goal/backstory triplet
  (https://docs.crewai.com/en/guides/agents/crafting-effective-agents) and
  role-specific system prompting — a coherent character makes role prompts
  more consistent and easier to review.
- Caution: over-anthropomorphization creates user over-trust risk. The
  persona is an internal design compass, not a claim about the system's
  nature or reliability.
