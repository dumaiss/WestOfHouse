# Preflight: Stream View and Dam Room

## Canonical facts

- **Stream View**: a gently flowing stream runs west to east beside a path that follows it. The west stream opening is too small for the player; the east route leads to Reservoir South. No waterfall or major river is stated.
- **Dam Room**: standing on Flood Control Dam #3; north/south/west paths and a scramble down. The scene has a control panel, large metal bolt and green plastic bubble. Runtime room 215 has eight existing visual states driven by gate position, water level and bubble glow.
- **Visibility**: Stream View is outside. Dam Room has `ONBIT`; no dark variant is needed.
- **Runtime**: current compiled story SHA-256 `9458b9c88333f54f3439abb551d5630a209bb8c53b28e1cc579c0c2aabf1f853`; Stream View is 49 and Dam Room 215.

## Continuity references

- Approved Dam Base original: `assets/source/frigid-river-dam-boat-20261129/originals/room-140-state-1.png` (`e5c0cca21458d8bcaa687550a829678b440473fc8e2a725ac49864f77a224f06`), for concrete and rock material/palette only.
- Approved Reservoir South original: `assets/source/dam-reservoir-upper-20261129/originals/room-50-state-1.png` (`1e094d216859eb4a319e8e7a7d70b41215bc08a6bf26b28ccfa8922c9f3ec38a`), for water and wet-rock palette only.

## Interpretation notes

- Exact appearance of the west stream aperture is unspecified; show a narrow, non-enterable opening.
- Dam Room has an unresolved `IN` route with no destination; do not invent a major visible opening for it. The no-destination route is omitted from exit hotspot actions.
- Several older extracted state specs flag legacy-state equivalence as unproven. The current state IDs and textual presentations are mapped; use those presentations as-is.

## Planned work

Nine generation calls: Dam Room state 8 anchor and seven targeted edits for states 1–7, plus Stream View anchor.
