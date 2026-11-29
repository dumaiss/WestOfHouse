# Forest Outskirts — batch review

Batch: `forest-outskirts-20261128`  
Status: awaiting user review; not packaged.  
Generation calls: 3 of 12.

## Selected scenes

| Scene | Runtime pair | State | Original | RGB | YJK+YAE | Hotspot JSON | WHT1 |
|---|---:|---|---|---|---|---|---|
| FOREST-1 | 78/1 | INITIAL | `assets/source/forest-outskirts-20261128/originals/room-78-state-1.png` | `assets/review/forest-outskirts-20261128/rgb/room-78-state-1.png` | `assets/review/forest-outskirts-20261128/yae/room-78-state-1.png` | `assets/review/forest-outskirts-20261128/hotspots/scenes/room-78-state-1.json` | `assets/review/forest-outskirts-20261128/hotspots/binary/room-78-state-1.wht` |
| FOREST-2 | 77/1 | INITIAL | `assets/source/forest-outskirts-20261128/originals/room-77-state-1.png` | `assets/review/forest-outskirts-20261128/rgb/room-77-state-1.png` | `assets/review/forest-outskirts-20261128/yae/room-77-state-1.png` | `assets/review/forest-outskirts-20261128/hotspots/scenes/room-77-state-1.json` | `assets/review/forest-outskirts-20261128/hotspots/binary/room-77-state-1.wht` |
| FOREST-3 | 76/1 | INITIAL | `assets/source/forest-outskirts-20261128/originals/room-76-state-1.png` | `assets/review/forest-outskirts-20261128/rgb/room-76-state-1.png` | `assets/review/forest-outskirts-20261128/yae/room-76-state-1.png` | `assets/review/forest-outskirts-20261128/hotspots/scenes/room-76-state-1.json` | `assets/review/forest-outskirts-20261128/hotspots/binary/room-76-state-1.wht` |

## Review sheets

- Originals: `assets/review/forest-outskirts-20261128/contact-sheet-originals.png`
- RGB: `assets/review/forest-outskirts-20261128/contact-sheet-rgb.png`
- YJK+YAE: `assets/review/forest-outskirts-20261128/contact-sheet-yae.png`
- Hotspot overlays: `assets/review/forest-outskirts-20261128/hotspots/contact-sheet.png`

## Review findings and checks

The three views maintain a shared dense woodland palette and large-trunk language. FOREST-1 retains the brighter eastward light; FOREST-2 stays dim beneath a thicker canopy; FOREST-3 includes the source-described storm-tossed fallen timber and dense growth. No house, bird, UI, text or unsupported portable prop was added.

Each hotspot JSON has one background `FOREST` target. Visible corridors are not assigned compass-specific exits because the images do not establish their bearings. Those exits are individually recorded as uncertain in the observations. The nearby songbird and white house are recorded as not visible. This is a hotspot interpretation caveat, not a canonical state or generation blocker.

All source/state/runtime bindings were pinned and rechecked against the batch input hashes. RGB previews are 256x159. YJK+YAE outputs use the unchanged current encoder; decoded previews were inspected at native/contact-sheet scale. Hotspot generation and validation report 3 scenes, 3 hotspots, zero errors; all three WHT1 binaries decode byte-identically to their JSON encodings and are 85 bytes each. The full warning list is in `assets/review/forest-outskirts-20261128/hotspots/validation.json`.

Human art approval remains pending. No packaging or runtime integration was performed.
