# Icon Theme — THE_<NAME> "<Alias>"

<!-- Per-instance visual theme for the persona icon library. This file is
     the INPUT to the prompt templates in persona/ICONS.md: every
     {{theme.<key>}} variable there resolves to a field here.

     Fill in the title from your IDENTITY.md. Every field below is
     optional. Leave a field's value as `(blank)` and the Theme Derivation
     step in ICONS.md fills it: a thinking model researches this instance's
     persona/PERSONA.md, IDENTITY.md, and team colors, then PROPOSES
     values. Proposed values are a HITL gate — the owner approves them
     into this file before any image is generated.

     For a fully worked example, see persona/ICON_THEME.md in the
     framework repo (THE_COCO_CREATOR "Geppetto"). -->

## theme.world

(blank)

<!-- One short paragraph: the world and mood of this instance's persona
     archetype. Name the setting, materials, era, and emotional register
     (e.g. "dignified and a little whimsical"). -->

## theme.neutrals

(blank)

<!-- Up to ~4 shared non-persona hex colors for secondary details (wood,
     cloth, paper, metal). Must not collide with any persona accent. -->

## theme.outline

(blank)

<!-- Outline weight + hex, e.g. "2-pixel dark-brown #3A2A1E outline
     around the full silhouette." -->

## theme.badge

(blank)

<!-- The background treatment behind every icon, e.g. a flat solid
     circular badge in a named hex, plain surround, no drop shadow. -->

## theme.accents

Source of truth: `.cortex/team/TEAM.md` (create this instance's roster
and canonical color table there if it does not exist yet — one hue per
persona, never reused). Each character's dominant accent color is their
TEAM.md hex; read the values from TEAM.md at prompt-assembly time
rather than copying them here.

## theme.typography

(blank)

<!-- Icons themselves contain no text. This field exists for non-icon
     brand assets (title cards, docs headers). -->

## theme.motifs

(blank)

<!-- Small recurring visual details from the archetype's world that may
     appear as props or trim. -->

## theme.avoid

(blank)

<!-- Styles and materials that would break the theme (e.g. neon
     palettes, chrome, photorealism). Appended to the template's
     negative list. -->
