# Review — mountains-20261129

## Selected pair

- `MOUNTAINS`, runtime room 239, state 1 (`INITIAL`), asset `room-239-state-1`.
- Original: 1448×1086 RGB. Crop box `[0,93,1448,992]`; final RGB and YJK+YAE are 256×159.
- Two image calls used (1 anchor, 1 corrective edit); 10 calls remain under the per-batch cap.

## Review gates

- **Identity and source:** state 1 maps to INITIAL and the fixed MOUNTAIN-RANGE fixture; MOUNTAINS is ONBIT, and `LIT?` returns true from ONBIT, so the shared darkness branch does not apply.
- **Canonical facts:** visible mountain wall is continuous and impassable. The initial image's prominent trail was removed in the selected edit. No white house, traversable mountain gap or other invented fixture is visible. The individual TREE global is not separately localized; recorded as not visible as a distinct target.
- **Continuity:** approved FOREST art was used as textual palette/material reference; generated scene uses deep evergreen framing and muted warm forest floor with blue-gray stone.
- **Composition:** center crop preserves mountains and forest frame. RGB preview is legible at native size.
- **Conversion:** existing KIMG encoder used in YAE mode with optimized YJK quality. Decoded preview preserves the barrier and broad forms; visible conversion softening/blue color bleed on fine mountain texture is minor at 256×159. Encoder is unchanged.
- **Interaction:** one visible mountain-range target; source-backed suggestions `examine mountain` and `climb up mountain`. The latter is expected to get the source-defined refusal that the mountains are impassable. No exits are localized because the image establishes no distinct visible route. Hotspot JSON passes with one warning (`TREE` not visible as a distinct target); WHT1 decodes and preserves the JSON. Parser actions are source-checked, not exercised through the game.

Artwork status: awaiting user review. Packaging is not authorized.
