# CAVES passages batch — review required

Status: artwork and derivatives are technically validated and await your visual approval.

## Rooms and interpretations

- **EW-PASSAGE (room 41):** narrow east-west corridor with a distinct narrow stair descending at the north end. The stair is one visible source-backed feature with both `down` and `north` commands.
- **DAMP-CAVE (room 39):** damp earth, distinct east/west passages and a narrow fissure toward the south. The fissure is exposed as the source-defined CRACK; `climb through crack` is a parser-backed suggestion, and the game may refuse it.
- **NS-PASSAGE (room 38):** high north-south passage with a separate northeast branch.
- Each room has state 2 `VISIBILITY-DARK`, rendered as exact black with no visible hotspots.

The approved EAST-OF-CHASM original was used for material and palette continuity only; no chasm layout was copied.

## Review files

- Originals: `contact-sheet-originals.png`
- RGB crops: `contact-sheet-rgb.png`
- YJK+YAE decoded previews: `contact-sheet-yae.png`
- Hotspot overlays: `hotspot-contact-sheet.png`
- Individual files and exact prompts are listed in `assets/source/caves-passages-20261129/manifest.json`.

## Checks and notes

- Six assigned room/state pairs; three image-generation calls (one lit anchor each); three dark images are deterministic black fills.
- All RGB and decoded YJK+YAE previews are 256x159. KIMG mode 3/YAE, optimized YJK, BOX resampling.
- WHT1 binaries were emitted from the scene JSON through the existing codec; schema, image hash, crop, source references and bounds checks passed.
- Hotspot validation: 6 scenes, 9 visible regions, 0 errors. Nine warnings record that source-backed exits are intentionally invisible in pitch-black state 2.
- The NE branch in NS-PASSAGE and the crack in DAMP-CAVE were localized from the actual final RGB crops.
- No maze-direction issue blocks this batch.
- No package was built.

Unresolved canonical questions: none. Human visual approval is pending.
