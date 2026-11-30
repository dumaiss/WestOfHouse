# White Cliffs — review

Status: awaiting user review. Two runtime pairs are covered: WHITE-CLIFFS-NORTH (room 33/state 1/INITIAL) and WHITE-CLIFFS-SOUTH (room 32/state 1/INITIAL). Four image-generation calls were used; two rejected alternatives are documented in `generation-decisions.md`.

The selected North image shows the narrow beach-side south route and a separate tight westward passage. The selected South image shows a rocky narrow beach continuing north along the cliff without adding a cave mouth. Both use the approved Frigid River shore palette/material reference; shapes and camera layouts are independent. The YJK/YAE previews retain the large cliffs, route silhouettes and water contrast at 256×159.

Hotspots cover the visible source-backed route directions only. The North source scene also contains `(IN ROOMS)` with no explicit destination in the current scene facts; it is not depicted as a third opening. This is a non-blocking source ambiguity. Direction-to-screen placement is a visual interpretation recorded with each hotspot.

Checks completed: original and preview hashes recorded; RGB and YJK/YAE images are 256×159; hotspot generator and validator reported 2 scenes, 3 hotspots, 0 errors and 1 visual-uncertainty warning (the South northward path); WHT1 binaries decode to the expected room/state and RGB image hashes and are under 4096 bytes. No parser execution or game testing was performed.
