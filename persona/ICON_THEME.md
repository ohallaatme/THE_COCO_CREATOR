# Icon Theme — THE_COCO_CREATOR "Geppetto"

<!-- Per-instance visual theme for the persona icon library. This file is
     the INPUT to the prompt templates in persona/ICONS.md: every
     {{theme.<key>}} variable there resolves to a field here.

     Every field is optional. Leave a field's value as `(blank)` and the
     Theme Derivation step in ICONS.md fills it: a thinking model researches
     this instance's persona/PERSONA.md, IDENTITY.md, and team colors, then
     PROPOSES values. Proposed values are a HITL gate — the owner approves
     them into this file before any image is generated. -->

## theme.world

A warm storybook toymaker's workshop — the fairy-tale world of Geppetto's
toy shop. Hand-crafted, wooden, candle-lit. Dignified and a little
whimsical; friendly but never saccharine or cute-overload.

## theme.neutrals

Shared non-persona colors for wood, cloth, paper and metal details:
warm wood browns `#8B5E3C` and `#5C3A21`, parchment cream `#F2E3C6`,
brass `#C89B3C`.

## theme.outline

2-pixel dark-brown `#3A2A1E` outline around the full silhouette.

## theme.badge

Flat solid parchment-cream `#F2E3C6` circular badge, perfectly centered,
plain white surround. No scenery outside the badge, no drop shadow.

## theme.accents

Source of truth: `.cortex/team/TEAM.md`. One canonical hue per persona,
never reused across personas and never reused for semantic status colors.
Each character's dominant accent color is their TEAM.md hex; do not copy
the values here — read them from TEAM.md at prompt-assembly time.

## theme.typography

(blank)

<!-- Icons themselves contain no text. This field exists for non-icon brand
     assets (title cards, docs headers). Left blank deliberately — it is the
     worked example of the derivation path in ICONS.md. -->

## theme.motifs

Marionette strings, carved wood grain, brass gears and clock parts,
candlelight glints, workshop tools (chisel, mallet), storybook pages.

## theme.avoid

Modern flat-vector corporate style; neon or pastel palettes; sci-fi or
chrome materials; photorealism; anything saccharine-cute (oversized
sparkle eyes, blush stickers).
