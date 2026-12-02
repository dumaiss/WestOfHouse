# CAVES: Cyclops Route — image review

Status: **awaiting user artwork review**. Packaging was not requested or performed.

## Canonical story descriptions

- **STRANGE-PASSAGE** — “This is a long passage. To the west is one entrance. On the east there is an old wooden door, with a large opening in it (about cyclops sized).” Story source: `vendor/infocom-zork1/1dungeon.zil`, lines 1740–1750. The source also maps west and in to the Cyclops Room and east to the Living Room.
- **TREASURE-ROOM** — “This is a large room, whose east wall is solid granite. A number of discarded bags, which crumble at your touch, are scattered about on the floor. There is an exit down a staircase.” Story source: `vendor/infocom-zork1/1dungeon.zil`, lines 1752–1763. The silver chalice is placed in the room as a source-defined object (`1dungeon.zil`, lines 355–366). It is represented as coarse room dressing in this static image.
- **NARROW-PASSAGE** — “This is a long and narrow corridor where a long north-south passageway briefly narrows even further.” Story source: `vendor/infocom-zork1/1dungeon.zil`, lines 1893–1901. The story maps exits north to Round Room and south to Mirror Room 2.

The user resolved visibility for all three: the existing `INITIAL` presentation is the complete illustrated state, and the rooms are treated as lit. No additional dark variants were introduced. Portable clues and inventory changes do not add room-art states here.

## Visual review and interpretation

All three images share the approved CAVES slate/brown stone palette and painterly treatment without copying its chasm layout. The Strange Passage retains the old wooden door and oversized opening. The Treasure Room has a solid granite back wall, scattered discarded bags, silver chalice, and descending steps in the foreground. The Narrow Passage shows an unobstructed corridor with a visible constriction; the lighting is dim but the room geometry remains readable. RGB and YJK+YAE previews were inspected at 256×159.

Hotspots were localized from the final RGB crops. Strange Passage has an east doorway hotspot. Its west/in entry lies behind the chosen viewpoint, so it is explicitly recorded as not visible and has no click region. Treasure Room hotspots target the down staircase and chalice. Narrow Passage hotspots target the far and near passage continuations. The camera is treated as looking north, so far = north and near = south; this orientation is an artistic localization choice, not text supplied by the story.

## Technical checks

- Source/mapping/state inputs were hash-checked before selection; all pinned queue inputs matched.
- Each selected source original is 1448×1086 RGB; the shared crop `[0, 93, 1448, 992]` is BOX-resized to 256×159.
- KIMG conversion used mode `yae`, size 256×159, BOX resampling and optimized YJK quality; decoded YAE previews were inspected.
- Hotspot rectangles use half-open coordinates and remain within 256×159. Observations reference each final RGB preview hash.
- WHT1 tables were encoded then decoded; room/state/image hash, hotspot count and geometry were checked. Binary tables are saved independently.
- The repository's `tools/scene-hotspots/validate.py` refers to `tools/scene-hotspots/schemas/scene-hotspots-v1.schema.json`, which is absent in this checkout. I therefore ran equivalent bounded structural, coordinate, action-length, WHT1 and round-trip checks locally; I did not claim the repository validator passed.
- No packaging or game/parser execution was performed.

## Review files

- Contact sheets: originals, RGB, YJK+YAE and hotspot overlays in this directory.
- Exact prompts, selected originals, generation metadata, crops, observations, JSON hotspots and WHT1 binaries: `assets/source/caves-cyclops-20261129/`.

User approval: artwork approved 2026-11-30. Packaging remains unauthorized.
