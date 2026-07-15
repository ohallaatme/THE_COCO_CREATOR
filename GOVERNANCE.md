# Governance

## Maintainer

This project has a solo maintainer, [ohallaatme](https://github.com/ohallaatme),
acting as BDFL (Benevolent Dictator For Life). All final decisions rest with
the maintainer.

## Change control

The HITL gate policy (docs/HITL.md) is the change-control mechanism: any
write/DDL/deploy action passes a gate class, and blocked gates wait for an
explicit approval file from the maintainer. No agent or contributor bypasses
a blocked gate.

## Contributions

Pull requests are welcome and are reviewed by the owner before merge.
Decisions of record are logged, one line each, in `.cortex/state/DECISIONS.md`
(date, decision, rationale).

## Open source alignment

The repo is licensed under Apache-2.0 (see `LICENSE`). Together with this
documented governance, the project aims to meet the entry bars —
OSI-approved license plus documented governance — of the
[LF AI & Data Sandbox](https://lfaidata.foundation/services/).
