# NORTH-TEMPLE — review

## Selected image

Runtime room 220, state 1 `INITIAL`. The final crop shows the north pillar passage, solid west granite wall, east-wall prayer carrier with shallow, non-readable ancient marks, descending stair, and a takeable brass bell resting on the stair, slightly enlarged so its small bell silhouette remains discernible after YAE conversion. The first generation mounted the bell on an invented hook; that candidate is preserved but unselected. A focused edit removed the hook and placed the bell by the stair. The exact selected prompt is saved at `assets/source/north-temple-20261130/prompts/room-220-state-1.md`; superseded prompt/output pairs are preserved as `candidate1` and `candidate2`.

Approved Entrance-to-Hades art was used only for stone material, inscription-carrier treatment, palette, and painterly style. No gateway geometry was copied. The room is `ONBIT` lit; `INITIAL` is the only runtime state.

## Review files

- Original: `assets/source/north-temple-20261130/originals/room-220-state-1.png`
- Original contact sheet: `contact/contact-sheet-originals.png`
- RGB preview contact sheet: `contact/contact-sheet-rgb.png`
- Decoded YJK+YAE contact sheet: `contact/contact-sheet-yjk-yae.png`
- Hotspot overlay contact sheet: `contact/contact-sheet-hotspots.png`
- Hotspot JSON, observations and WHT1 binary are under `assets/source/north-temple-20261130/hotspots/`.

## Checks

The preview and decoded YJK+YAE image are 256×159. Conversion used the existing KIMG encoder in `yae` mode, BOX resampling, optimized YJK quality. Schema validation and WHT1 encode/decode, identity, and bounds checks passed. Menus link the bell, prayer, stairs and visible north passage to source vocabulary and source room exits. NORTH, UP, and OUT share the pillar opening; DOWN and EAST share the staircase route. South and IN are not separately visible. Live parser interaction was not performed.

This single-room batch used 4 of 12 image-generation calls. It is awaiting artwork review and is not packaged.

## Queue blockers

Twenty-seven earlier rooms in the saved route lack `ONBIT` and have no mapped `VISIBILITY-DARK` state. The shared `LIT?` routine can return false without carried light, causing the normal room illustration to be replaced with pitch black. Those 34 state pairs remain blocked pending a runtime mapping decision. NORTH-TEMPLE was independent and remained eligible.

Egypt Room, immediately after NORTH-TEMPLE in the route, has the same no-ONBIT/missing-visibility-mapping issue and is blocked separately. In total, 28 newly reached rooms (35 pairs) now await a `VISIBILITY-DARK` mapping decision; Winding Passage and Tiny Cave were already blocked earlier.
