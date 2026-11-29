# Maze 9–11 batch review

## Ready for artwork review

- MAZE-9 (room 60): lit passage and exact-black unlit state.
- MAZE-10 (room 59): lit passage and exact-black unlit state.
- MAZE-11 (room 58): lit passage and exact-black unlit state.
- The three lit rooms follow the approved MAZE-14 gray-brown block masonry, tight scale and low eye-level camera. Initial renders introduced skeletons absent from these rooms; they are preserved under `revisions/` and excluded. The selected versions are precise edits that remove the skeletons.
- All three maze descriptions say the passages are twisty and all alike. Source directions do not establish camera-facing locations, so no exit hotspot is assigned.

Originals, exact generation and edit prompts, metadata, 256×159 RGB and YJK+YAE previews, KIMG images, hotspot JSON and WHT1 files are listed in the batch manifest. Dark states are fully black.

## Checks and interpretation

- State extraction maps LIT nonzero to INITIAL and LIT zero to VISIBILITY-DARK for all three rooms. Current-source instrumented story and matching ZAP refreshed the binding proof; room numbers remained 60, 59 and 58.
- Scene-art generation validation passed for 110 rooms and 156 states.
- Hotspot generation produced six tables, zero hotspots, 12 localization warnings and zero errors. WHT1 files were decoded and pair identities verified.
- RGB/YJK+YAE previews are 256×159 RGB, center-cropped with BOX resizing. Native KIMG uses mode `yae` and optimized YJK quality.
- No packaging performed.
