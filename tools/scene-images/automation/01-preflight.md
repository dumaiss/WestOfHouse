# Source and visibility preflight prompt

For each selected room, read:

- `blocked-room-resolutions.md` and the room's record in
  `blocked-room-resolutions.json`, if present. Check the evidence hashes and use
  its source interpretation and recorded user decisions. `generation_ready:
  false` means runtime/spec dependencies still need implementation, not that the
  source questions should be asked again. Proposed presentation names/counts are
  not numeric runtime bindings.
- `assets/source/art-direction/manifest.json` and its room/state specifications
  and prompts; these establish the existing positive image pairs.
- `generated-zil/woh-state-ids.json`, `generated-room-states/room-states.yaml`
  and the corresponding diagnostic report.
- `tools/scene-art/runtime-room-ids.json`, its story hash and the matching story.
- `assets/source/scene-facts/<room>.scene.json`, its cited ZIL, and the relevant
  entries in `tools/scene-art/direction.json`.
- Current resource selection and approved source collections, for existing work
  and references. Do not regenerate a deployed pair by accident.

Room numbers, symbolic state IDs and local numeric state values are distinct.
Copy their relationships from authority. Never assign new state numbers or use
state 0 for an illustration. A missing compiled input is an explicit dependency;
do not rebuild shared outputs over another agent's work without coordination.

## Check shared presentation logic

Read the shared `DESCRIBE-ROOM` visibility gate and any relevant room entry,
description or event handlers. In particular, determine whether `LIT` can be
false in this room. A room's `ONBIT` and actual source mutations matter; lantern
ownership alone does not determine light. The extractor models the shared
darkness gate for an explicit reviewed room set; inspect its current
`REVIEWED_DARKNESS_ROOMS` rather than assuming it covers all underground rooms.

If the game can hide the room in darkness but the assigned states cannot
distinguish it, mark the room `blocked` for a focused extraction review. Do not
invent an image state, draw visible furniture in pitch black, or make the
renderer inspect inventory. Check other shared changes that materially replace
the room presentation, without adding micro-detail states for portable props,
hidden contents or character poses.

## Establish the creative handoff

Produce a short brief for each room containing canonical facts, source
uncertainties, selected continuity references, allowable artistic choices and
the visible differences among its existing states. Follow source precedence:
canonical story facts govern subject matter; current runtime mappings govern
identity; art direction governs unspecified appearance. Report real conflicts.

Choose an anchor state by its visible completeness and usefulness as a reference,
not by assuming numeric state 1 is always the initial game condition. If a
state is pitch black, establish geometry from an existing lit state first.
Record which approved reference establishes geology, architecture, watercourse,
lighting vocabulary or material identity. Never use a contact sheet as the edit
target. Do not force coordinates or invented floor plans into the creative brief.

Output: a source-verified job manifest, a room invariants/differences brief,
reference selections with SHA-256 hashes, and blocking questions if necessary.
