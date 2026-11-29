# Frigid River dam and boat batch review

Status: **awaiting user review**. Rooms: DAM-BASE, RIVER-1 and RIVER-5. The batch uses four built-in image generation calls: three anchors and one targeted RIVER-1 edit. No packaging was performed.

## Review

All selected originals use the approved White Cliffs image for material, water palette, daylight and brushwork only. DAM-BASE shows the dam, Frigid River, white cliffs and the folded plastic pile. RIVER-1 has a quiet current and a west landing on the right side of the downstream-facing image after one targeted edit. RIVER-5 has a forceful river beside a large east landing and no invented waterfall.

Each selected original was center-cropped consistently to 256x159 RGB with BOX filtering. The RGB and optimized YJK+YAE previews were reviewed at native size. YAE retains the broad cliff, river and landing forms with some color simplification. The existing KIMG encoder was left unchanged; mode `yae`, 256x159, BOX, optimized YJK was used.

## Hotspots and coverage

Three mapped pairs have originals, RGB/YAE previews, hotspot JSON and WHT1 binaries. Localized exits are RIVER-1 west landing and downstream channel, and RIVER-5 east landing. DAM-BASE has an empty WHT1 table: the source maps north/up to DAM-ROOM, but the image has no source-established entry path in the dam face. The folded boat is visible but omitted from WHT1 because the current reviewed menu adapter has no preferred noun mapping for `INFLATABLE-BOAT`; its unresolved note is in the hotspot JSON.

Validation: hotspot JSON has zero errors and five warnings (two unresolved DAM-BASE targets, two visual-uncertainty notes for river exits, and one expected missing-object localization warning). WHT1 binaries decoded with matching room/state/image hashes and bounded hotspot coordinates/actions. No game parser actions were exercised.

## Blocked next MAZE jobs

DEAD-END-3, MAZE-14 and MAZE-15 remain blocked. Their current runtime mappings contain only `INITIAL`, while the shared `DESCRIBE-ROOM` darkness gate can replace all room description with pitch black when `LIT` is zero. The visual rule is settled (pure black), but these three jobs still lack an assigned `VISIBILITY-DARK` runtime state identity.

## Review files

- `contact-sheet-originals.png`
- `contact-sheet-rgb.png`
- `contact-sheet-yae.png`
- `contact-sheet-hotspots.png`
- Individual original, RGB, YAE and hotspot-overlay files are listed in the batch manifest.
- Hotspot validation and WHT1 decode report: `assets/source/frigid-river-dam-boat-20261129/wht1-decode-validation.json`.
