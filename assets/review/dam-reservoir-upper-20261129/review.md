# DAM-RESERVOIR upper scenes — review

Status: awaiting user artwork review; packaging was not performed.

## Selected scenes

- LOUD-ROOM (runtime 138): quiet and loud presentations share the same visible chamber; `VISIBILITY-DARK` is pure black.
- DEEP-CANYON (runtime 40): the three sound presentations retain one canyon layout; `VISIBILITY-DARK` is pure black.
- RESERVOIR-SOUTH (runtime 50): falling deep lake, deep lake, narrow stream, wide stream, and `VISIBILITY-DARK` pure black.

Nine built-in image-generation calls were used, with three additional deterministic black states. Twelve runtime pairs are complete. The wide and narrow stream depictions differ in channel width; sound-only variants retain the same visible layout.

## Review files

- Original art: `assets/source/dam-reservoir-upper-20261129/originals/`
- Exact requests and generation metadata: `assets/source/dam-reservoir-upper-20261129/prompts/` and `metadata/`
- RGB previews: `assets/review/dam-reservoir-upper-20261129/contact-sheet-rgb.png`
- YJK+YAE previews: `assets/review/dam-reservoir-upper-20261129/contact-sheet-yjk-yae.png`
- Hotspot overlays: `assets/review/dam-reservoir-upper-20261129/contact-sheet-hotspots.png`
- Full original contact sheet: `assets/review/dam-reservoir-upper-20261129/contact-sheet-originals.png`

## Checks and notes

- All 12 pairs match the current numeric room/state binding and source specifications. Story binding was refreshed against the batch-specific compiled story in `/tmp/woh-dam-reservoir-build/ZORK1.Z3` (`a2d9c861…`).
- All RGB previews are 256×159 RGB. YJK and YJK+YAE KIMGs decode at 256×159, modes 2 and 3. Dark previews are exact pure black.
- Hotspot generation produced 42 regions. Schema, provenance, bounds and WHT1 encode/decode checks reported 0 errors. The 50 warnings are recorded in `assets/source/dam-reservoir-upper-20261129/hotspots/validation.json`; they identify hidden targets in black states and visual direction assignments not spatially fixed by source text.
- LOUD-ROOM's two LOOK identities and Reservoir South's `LOOK-AB0139B0FEE6` have no proven equivalent legacy predicates. Their current runtime IDs and presentation text are verified; they were not blocked.
- Directional placement in Deep Canyon and Reservoir South is a reviewable camera interpretation.
- The user-approved DAM-BASE image was used only as a painterly water/stone color reference. No dam structure was copied into these three scenes.
