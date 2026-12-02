# Entrance to Hades — review

## Selected states

- Room 232, state 1 `LOOK-12DF34E64BFB`: open gateway, desolate hall, distant pile of overlapping clothed bodies; spirits absent.
- Room 232, state 2 `LOOK-C4CBA21BEBA2`: same architecture and body pile with diffuse spirits barring the threshold.

The bodies pile was not recognizable in the first anchor, so a targeted correction was made. The original candidates remain preserved beside the selected `-v2` originals. The two selected prompts are saved exactly in `assets/source/dome-gateway-20261130/prompts/room-232-state-{1,2}-v2.md`. Six image-generation calls were consumed: two initial calls, two discarded revision experiments, and two selected revisions. No more than the 12-call batch cap was used.

## Review files

- Original contact sheet: `contact/contact-sheet-originals.png`
- 256×159 RGB contact sheet: `contact/contact-sheet-rgb.png`
- Decoded YJK+YAE contact sheet: `contact/contact-sheet-yjk-yae.png`
- Hotspot overlay contact sheet: `contact/contact-sheet-hotspots.png`
- Per-state JSON, WHT1 binaries, observations, and overlays are linked in the room job manifest.

## Canonical and conversion checks

Both states retain the open stone gateway and inscription carrier without readable lettering. The source-described body pile is discernible in the final RGB crops; the spirits are visible only in state 2. The audible voices have no visual representation. No dark variant is needed because the room has ONBIT.

RGB previews and decoded YJK+YAE previews are 256×159. The image conversion used the existing SDK KIMG encoder in `yae` mode with BOX resampling and optimized YJK quality. The reduced palette makes the distant body forms and ghost details softer, but the main doorway silhouette and state difference remain readable. The selected originals were not altered after cropping.

Hotspot coverage includes the visible south gateway and body pile in both states, plus spirits in state 2. The UP route and alternate IN synonym are behind-camera/shared-route cases and have no separate hotspot. WHT1 payloads were schema-checked, encoded and decoded with bounds/identity checks. JSON Schema validation passed. Suggestions are source-backed; live parser actions were not exercised. Hit areas overlap deliberately, with the smallest region winning.

## Questions and blocked work

- `WINDING-PASSAGE`: should the runtime mapping add a `VISIBILITY-DARK` pair, or should INITIAL be treated as the complete lit presentation?
- `TINY-CAVE`: should the runtime mapping add a `VISIBILITY-DARK` pair for the candle-extinguished state? The game text explicitly describes complete darkness.

These unrelated CAVES jobs remain blocked pending their state mappings. This batch is awaiting artwork review and is not packaged.
