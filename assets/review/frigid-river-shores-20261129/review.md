# Frigid River Shores — review

Status: awaiting human art approval. Image generation used 2 of 12 calls for 2 rooms. Nothing is packaged.

## Selected scenes

- **SHORE (30, INITIAL):** East riverbank path beside fast, treacherous water, turning sharply around the south bend. The visible trail was localized as the south exit; the distinct north route is outside this view.
- **SANDY-BEACH (120, INITIAL):** Sandy east bank, north-east partially buried passage, south river path and visible shovel.

## Art and continuity review

Both scenes use the approved FRIGID-RIVER reference for cliff geology, dark teal water, foam, daylight and painterly treatment. Each keeps a distinct room camera and composition. The 256x159 RGB crops retain each identified feature. The Sandy Beach passage reads as a dark rock recess partly interrupted by the sand slope; its degree of burial is an artistic interpretation. The shovel is visible at native size, though small in the YJK+YAE preview.

## Mapping and unresolved items

Both room/state pairs are mapped to runtime state 1, symbolic state INITIAL. Per the user's direction, use INITIAL for now. The source extractor still notes an unresolved legacy relationship for SANDY-BEACH INITIAL; the runtime ID and presentation text are verified, so this did not block the illustration. SHORE's north exit is not separately visible in the current crop; the visible path is assigned to the explicitly described southern bend based on the camera brief. No new state mapping was invented.

## Hotspots and format checks

Hotspot rectangles were estimated from the final RGB previews. SHORE includes the visible south path. SANDY-BEACH includes the northeast recess, shovel and southern trail. Suggestions use source-defined room exits and parser syntax. JSON and WHT1 are saved per pair. Both WHT1 tables decoded successfully and preserve room/state identity and bounded geometry. The KIMG converter was the current `yae` mode with optimized YJK quality at 256x159. No game parser execution was performed.

## Files

See `contact-sheet-originals.png`, `contact-sheet-rgb.png`, `contact-sheet-yae.png`, and `hotspots/contact-sheet.png`. Individual RGB, YAE, hotspot overlays/JSON and binaries are beside the sheets. Selected originals, exact prompts, metadata, references and source/input hashes are in `assets/source/frigid-river-shores-20261129/`.
