# Maze corridor batch review

Status: **approved by user**. Selected rooms: MAZE-6, MAZE-7, MAZE-8; each has lit INITIAL (state 1) and exact-black VISIBILITY-DARK (state 2). Three built-in image-generation calls were used. No packaging was performed.

The lit scenes share accepted maze stone, palette, subdued warm lighting and painterly rendering. They show winding, connected passages with no unique navigation clues and remain visually confusable as requested by the source text. Exact dark states contain no visible geometry or hotspots.

All pairs use a consistent center crop to 256x159 (see per-image crop boxes); RGB and optimized YJK+YAE previews use the existing KIMG encoder. WHT1 JSON tables are empty because no source-proven camera orientation maps passages to compass directions. No parser or game action was exercised.

## Review files

- `contact-sheet-originals.png`
- `contact-sheet-rgb.png`
- `contact-sheet-yae.png`
- `contact-sheet-hotspots.png`
- Individual files under `rgb/`, `yae/`, and `hotspots/`

## Checks

Recorded checks cover source/output hashes, exact prompts and references, RGB/YAE dimensions, exact-black states, hotspot JSON schema, and WHT1 encode/decode identity and bounds.

## Unresolved

- Compass-direction assignment for maze openings has no source-proven camera orientation; directional hotspots are intentionally absent.


Approval: user approved this batch in conversation on 2026-11-29.
