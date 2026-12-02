# Sandy Cave: unearthed scarab correction

The scarab is uncovered by digging; “undug” described the scarab being unearthed, not the initial room floor. The original scarab-free undug view (room 126/state 1) is restored. One built-in ImageGen edit adds the same carved gold/green treasure inside the approved deepest hole. All originals, exact prompt and reference hashes are preserved.

## Current views

| State | View |
| --- | --- |
| 1 | Undug floor, scarab concealed |
| 4 | Shallow hole, scarab concealed |
| 2 | Deeper hole, scarab concealed |
| 3 | Deepest hole before revelation or after pickup |
| 6 | Unearthed scarab, visible and still in the room |
| 5 | Pure black, empty hotspots |

State 6 requires BEACH-DIG = 3, SCARAB parent = SANDY-CAVE, INVISIBLE cleared and LIT nonzero. The source initializes the dig counter to -1, so revelation occurs on the fourth successful shovel dig. Source digging, acquisition, death and inventory behavior are unchanged; only the read-only presentation resolver gains the requested artwork distinction. Existing numeric states and other rooms are preserved.

## Review

- `originals-review-sheet.png`, `rgb-review-sheet.png`, `yae-review-sheet.png`: all six selected views, in digging order.
- `hotspot-review-sheet.png`: final-crop exit, sand and scarab click areas. The smaller scarab region wins over sand and offers `take scarab` using source TAKE syntax.
- `room-126-state-6-rgb.png` and `room-126-state-6-yae.png`: exact 256x159 previews. The small gold/green treasure remains visible after optimized YJK+YAE conversion; the cave, exit and hole retain continuity. It remains a small object at native resolution.
- JSON and WHT1 are in `assets/source/sandy-scarab-correction-20261201/hotspots/`. Bounds/schema and binary roundtrip passed. Parser commands and gameplay were not exercised in this revision; no tests were run.
- Packaging has 205 pairs / 413 resources. SDK archive verification/unpack byte comparison and executable/placement validation passed through the normal bundle build. `queue.json` now includes state 6 and current package hashes, with the existing seeded room walk preserved.

Deploy the matching `app/build/WestOfHouse/woh.exe` and `WOH.KPR` together. The superseded scarab-on-undug-floor image is retained for provenance and excluded from the runtime selection. No unresolved questions remain.
