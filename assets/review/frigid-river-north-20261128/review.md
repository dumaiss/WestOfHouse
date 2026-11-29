# Frigid River north batch review

Batch: `frigid-river-north-20261128`

## Selected pairs

- `room-25-state-1` — Canyon View, mapped to `INITIAL`. The original and final RGB/YJK+YAE previews were reviewed. The rim path, river channel, cavern, cliffs, falls and forest are present. The rainbow is tiny and low contrast at native size; its hotspot remains low confidence.
- `room-26-state-1` — Rocky Ledge, mapped to `INITIAL`. The ledge, main channel, canyon below and climbable wall above are legible in both previews.
- `room-27-state-1` — Canyon Bottom, mapped to `INITIAL` per the user's instruction. The enclosed canyon walls, small runoff channel and north path are represented.

All three images use the same FRIGID-RIVER material direction: pale warm horizontally layered cliffs, dark teal water, white foam and restrained blue-gray mist. The prompts share the same text art-direction and continuity references; no approved image assets existed to use as image references.

## Checks

- All six queue input hashes matched at initial planning and again before resuming Canyon Bottom. All three positive runtime room/state mappings were checked. `ONBIT` plus source `LIT?` behavior confirms the rooms remain visible without a carried light.
- Exact prompts, originals, prompt/source hashes, reference roles, crop boxes and output hashes are recorded. Image tool model/seed metadata is not exposed.
- Each original is 1448x1086. All three RGB crops are 256x159, using the centered crop `[0,93,1448,992]` and BOX resizing.
- YJK+YAE KIMGs used the existing SDK encoder in `yae` mode at optimized YJK quality; decoded previews and contact sheets were inspected.
- Hotspot JSON passed the repository schema. WHT1 binaries decode with matching room/state/image hash, regions and actions; all rectangles are in bounds and tables are under 4096 bytes.
- Parser menus are source-backed suggestions; no in-game parser execution was performed.

## Review status and visual notes

All three completed pairs were approved by the user on 2026-11-28. Artwork approval is recorded in the batch manifest and room job files. The batch is not packaged. Canyon View's rainbow hotspot has low confidence. Canyon View's east/west routes are not visually separable and have no hotspots.

Canyon Bottom's source extraction still marks the legacy state relationship unresolved. This batch records the user's decision to proceed with the current verified runtime `INITIAL` mapping. The generation job is no longer blocked.
