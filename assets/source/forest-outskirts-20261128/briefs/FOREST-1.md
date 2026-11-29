# FOREST-1 preflight brief

- Runtime identity: room 78, state 1 (`INITIAL`), asset `room-78-state-1`.
- Canonical presentation: This is a forest, with trees in all directions. To the east,
there appears to be sunlight.
- Source exits: in → blocked / no room destination, up → blocked / no room destination, north → GRATING-CLEARING, east → PATH, south → FOREST-3, west → blocked / no room destination
- Visible source objects: none required as discrete objects. `TREE`, `FOREST`, `SONGBIRD` and `WHITE-HOUSE` are local-global parser vocabulary; do not depict a bird, house or portable object.
- Visibility: ONBIT is set; shared `DESCRIBE-ROOM` emits pitch black only when LIT is false; `LIT?` returns lit for ONBIT. No darkness state is assigned.
- Unresolved canonical/state questions: none in room/state specs or diagnostics.
- Continuity: FOREST group; deep green pine/hemlock masses and warm muted soil. Do not imply direct sightlines between adjacent rooms.
- Reference roles: world painterly style and technical limits (`tools/scene-art/direction.json`), FOREST geography and material continuity (`assets/source/art-direction/world/continuity.json`), resource selection; selected runtime pairs not deployed (`assets/manifests/resources.json`), positive runtime state and invariants (`assets/source/art-direction/rooms/FOREST-1/states/1.json`), canonical descriptions, exits and object vocabulary (`assets/source/scene-facts/forest-1.scene.json`)
- Reference image: none; no approved image belongs to FOREST.
- Artistic choices: camera and tree spacing follow the Phase 1 prompt; visual passage cues remain subtle and do not reveal neighboring locations.
