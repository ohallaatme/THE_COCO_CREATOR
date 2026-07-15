# Identity — naming standard

Every instance of this framework carries a two-part identity:

1. **Formal name** — `THE_<NAME>` in SCREAMING_SNAKE_CASE. This is the
   README title (H1), the name used in docs, and the prefix for any
   instance-scoped resources.
2. **Common-name alias** — exactly one single-word name, always written in
   double quotes in prose (e.g. "Geppetto"). This is the **repository name**
   (unquoted there, since Git hosting disallows quotes) and the name used in
   conversation where the formal name would be heavy.

## This instance

| Field | Value |
|---|---|
| Formal name (README title) | THE_COCO_CREATOR |
| Alias (framework name) | "Geppetto" — repo github.com/ohallaatme/THE_COCO_CREATOR |
| Persona archetype | `persona/PERSONA.md` |

## Spawned frameworks

Any framework scaffolded from this one (via `scaffold.sh` / `scaffold.ps1`)
must adopt the same pair convention: a `THE_<NAME>` formal name as its README
title plus exactly one quoted single-word alias as its repository name,
recorded in its own root `IDENTITY.md`.

The persona archetype (the design-guiding character for the instance) does
not live here — it lives in `persona/PERSONA.md`. See that file for the
standards on how personas are used (design guide, never user-facing roleplay).
