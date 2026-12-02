# Sandy Cave artwork review — 2026-12-02

All five presentations are approved under the user's standing instruction to treat generated artwork in this goal as approved. The runtime state bindings remain unbound until the code agent supplies authoritative IDs and domain-invariant support. This collection is not packaged.

## Coverage

- `UNDUG`: BEACH-DIG -1, continuous unbroken sand floor.
- `SHALLOW-HOLE`: BEACH-DIG 0.
- `DEEPER-HOLE`: BEACH-DIG 1.
- `DEEPEST-HOLE-WALLS-OF-SAND`: shared background for BEACH-DIG 2 and 3.
- `VISIBILITY-DARK`: exact solid black, empty hotspot list.

The approved Frigid River shore image was used only for sand and palette continuity. Every lit version keeps the same cave walls, ceiling, camera and southwest passage. No shovel, digger or permanent scarab appears. At counter 3, the game text reveals the scarab as portable content; the room image remains the same deepest hole as counter 2. Fatal collapse is excluded from the playable art.

## Hotspots and conversion

Every lit crop has visual rectangles for the southwest exit and sand floor. The menu includes only source-backed navigation and looking commands; shovel-dependent digging is omitted. Dark WHT1 data is empty. Each JSON matches the scene hotspot schema, and WHT1 decodes to room 126 with a null state. RGB and host-decoded YJK+YAE previews are 256x159 KIMG mode 3. Conversion MSE, encoder hash, crop and artifact hashes are in `assets/source/frigid-sandy-cave-20261202/metadata/conversion.json`.

## Remaining technical dependency

The code agent still needs to implement the source-proven BEACH-DIG prompt range and map the authoritative runtime state IDs. No numeric state ID has been guessed. The queue's resource-manifest hash remains stale because of concurrent code changes; this art batch did not modify the queue, code or shared resource manifest.
