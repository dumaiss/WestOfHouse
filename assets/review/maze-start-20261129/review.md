# Maze start batch review — 2026-11-29

Status: **awaiting user review**
Rooms: MAZE-1, MAZE-4, DEAD-END-1. Runtime pairs: 6. Image-generation calls: 7 total (one empty response, one generated response not persisted, one rejected skeleton-bearing candidate, one corrective style anchor, two related-room anchors, one final MAZE-1 anchor). Three selected lit originals; three exact-black states; no packaging.

## Room state

The shared DESCRIBE-ROOM branch returns “It is pitch black.” when LIT is zero. The selected room mappings use state 1 INITIAL for LIT != 0 and state 2 VISIBILITY-DARK for LIT == 0. The dark originals are all-black RGB and their hotspot tables are empty.

## Visual review

- MAZE-1: cramped gray-brown stone passages without room-specific props; no skeleton retained because the canonical room source does not place one.
- MAZE-4: similar stone block treatment and low viewpoint; its openings are visually confusable with the maze group.
- DEAD-END-1: approach terminates against a continuous rock wall; no false doorway or side passage.
- All lit anchors share the same broad stone material and warm dim fill; black states contain no visible geometry.

## Interaction review

- The maze source gives compass exits but no camera orientation or correspondence from visible openings to compass directions. Directional hotspot rectangles are therefore not authored for MAZE-1 or MAZE-4; DEAD-END-1’s south approach is behind the camera facing the dead wall. Keyboard movement remains available.
- All six WHT1 files encode/decode with the correct image identity, dimensions, and zero-region tables. JSON schema validation and pixel bounds are checked below.
- This records a deliberate interaction limitation, not an unresolved canonical room fact. No parser commands were tested in gameplay.

## Review sheets

- Originals: `assets/review/maze-start-20261129/contact-sheet-originals.png`
- RGB: `assets/review/maze-start-20261129/contact-sheet-rgb.png`
- YJK+YAE: `assets/review/maze-start-20261129/contact-sheet-yae.png`
- Hotspots: `assets/review/maze-start-20261129/contact-sheet-hotspots.png`

## Remaining questions

None for state identity or canonical room facts. Please review whether the art direction for the visually confusable maze passages is acceptable. Directional hotspot mapping remains absent until a source-backed camera orientation is available.


User review decision: approved on 2026-11-29. Artwork only; packaging was not authorized.
