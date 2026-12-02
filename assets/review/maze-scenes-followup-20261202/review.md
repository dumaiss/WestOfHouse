# Maze / Cyclops / Round Room image review — 2026-12-02

## Status

All 12 presentations have approved artwork under the standing instruction to treat generated art in this goal as approved. Runtime state IDs remain unavailable for the blocked rooms, so every scene and WHT1 table is **unbound** (`state: null`). No packaging or shared mapping changes were made. The selected room numbers (57, 185, 107) came from the current queue/runtime room inventory.

## Coverage

- GRATING-ROOM: open, closed/unlocked, closed/locked, and pure black.
- CYCLOPS-ROOM: sleeping, gone/east opening, blocking, hungry, gasping, and pure black. Every depicted Cyclops has exactly one centered eye. Sleeping, hungry, and gasping were derived from the corrected one-eye blocking anchor.
- ROUND-ROOM: lit circular cave with cave-ins and passages, and pure black. Direction-to-aperture mapping was intentionally omitted per the user's maze direction instruction.

The batch contains 9 lit illustrations and 3 procedural black images. Five ImageGen calls were made in this batch; earlier selected Grating and gone-state originals were reused. Call limit: 12. The native KIMG YAE files are mode 3, 256x159, with host-decoded previews.

## Interactions

Final-preview click regions are recorded for visible Grating, Cyclops, stairs, and Cyclops Room passages/opening. Commands cite story/parser source; they were not executed through the game parser. Round Room directions remain unassigned by user direction. Dark scenes have empty hotspot lists. Each JSON passes the scene hotspot schema and each WHT1 decodes to the matching room with null state; no state number is invented.

## Visual review

The selected originals preserve a consistent slate-brown cave treatment across Grating, Cyclops, and Round Room. The Grating states retain a clear change between overhead open aperture, closed grate, and locked grate. Cyclops variants retain the same chamber/passage/stair geometry; the centered eye remains the only eye. The Round Room depicts multiple distinct passage mouths and multiple rubble cave-ins. The YAE conversion preserves major room and actor silhouettes; fine textures and face detail soften at 256x159 as expected. Preview comparison metrics are in `assets/source/maze-scenes-followup-20261202/metadata/conversion.json`.

## Outstanding dependencies

- The authoritative runtime state mappings for the three rooms are still blocked in the queue. These files must remain unbound until the code agent provides IDs.
- Round Room exit directions are intentionally not localized.
- The queue's pinned `assets/manifests/resources.json` hash is stale because the other agent changed that file. This batch did not modify it or the queue.
