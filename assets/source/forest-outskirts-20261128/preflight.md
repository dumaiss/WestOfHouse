# Forest outskirts batch preflight

Batch: `forest-outskirts-20261128`

Selected from the remaining queue as the first coherent continuity group: `FOREST-1` (78/1), `FOREST-2` (77/1), and `FOREST-3` (76/1). Three rooms, one `INITIAL` state each; budget 12 calls.

## Identity and visibility

All three queue entries, room/state specifications, `generated-zil/woh-state-ids.json`, `generated-room-states/room-states.yaml`, and `generated-room-states/room-states.report.json` agree on positive runtime room IDs and `INITIAL` state 1. Diagnostics report all three ready with resolved states, no contradictions, observation issues, coverage gaps or uncertainty. All have `ONBIT`; the shared `DESCRIBE-ROOM` darkness gate emits pitch black only when `LIT` is false, and `LIT?` returns true for a room with `ONBIT`. Their descriptions may say “dimly lit” but none is pitch black.

## Canonical visual handoff

- `FOREST-1`: trees in all directions; filtered sunlight to the east. Exits north to Grating Clearing, east to Path, south to Forest-3. West and up are blocked.
- `FOREST-2`: dimly lit, large trees all around. Exits east to Mountains, south to Clearing, west to Path. North and up are blocked.
- `FOREST-3`: dimly lit, large trees all around. Exits north to Clearing, west to Forest-1, northwest to South of House. Dense undergrowth blocks east; storm-tossed trees block south.
- `TREE`, `FOREST`, `SONGBIRD`, and `WHITE-HOUSE` are global parser vocabulary; the songbird is a periodic sound, not a visible bird. No visible object is required as a discrete prop. Do not depict the house or neighboring-room vistas.

## Continuity and references

The same FOREST text references apply to all three: `tools/scene-art/direction.json` and `assets/source/art-direction/world/continuity.json`. Use deep green pine/hemlock masses, warm muted soil and room-appropriate filtered daylight. Preserve forest material identity without repeating a unique landmark that implies an unrecorded sightline. The resource manifest contains no existing art for these runtime pairs. There is no approved image in the FOREST continuity group. The approved FRIGID-RIVER artwork is not selected as an image reference because it establishes different geology and palette.

Room-specific briefs and exact saved generation prompts are in `assets/source/forest-outskirts-20261128/briefs/` and `prompts/`. No source or runtime questions remain.
