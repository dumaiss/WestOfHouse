# LAND-OF-LIVING-DEAD batch review

Status: awaiting user artwork review. Packaging was not requested or performed.

## Source interpretation

The sole runtime pair is room 230, state 1 (`INITIAL`). The story says that the room is lit, describes a north passage and a corner pile of previous adventurers' remains, and notes that thousands of lost souls are heard. The crystal skull's own source description places it in one corner. The image shows the passage, remains and skull; it does not depict the heard souls as visible figures. The approved Hades image informed stone surface and muted colors only; this scene uses its own chamber composition.

## Selected pair

- `room-230-state-1`: original, RGB 256x159, YJK+YAE preview, KIMG mode 3/optimized, hotspot JSON and WHT1 binary are saved in this batch.
- High-resolution original: 1591x989 RGB. Crop `[0,0,1591,988]`; resized with BOX, no distortion.
- Hotspots identify the north passage, remains, and crystal skull. Rectangles use final RGB coordinates and the smaller skull target wins inside the remains rectangle.

## Review notes and checks

- At 256x159 the skull is visible as a distinct pale skull at the base of the remains; its crystal material is subdued at native size.
- YJK+YAE preview was generated and decoded with the installed SDK encoder. Color grouping remains readable, with expected reduction in fine surface detail.
- WHT1 encoded and decoded with matching room, state, RGB preview hash, and three bounded regions. Binary size is within the codec limit.
- Command suggestions are source-grounded, but parser commands were not exercised in the game. No emulator display test was performed.
- No packaging or tests were run.

## Review files

- `contact/contact-sheet-originals.png`
- `contact/contact-sheet-rgb.png`
- `contact/contact-sheet-yjk-yae.png`
- `contact/contact-sheet-hotspots.png`
