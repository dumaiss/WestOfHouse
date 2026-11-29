# CAVES batch review — 2026-11-29

Batch: `caves-studio-chasm-20261129`  
Status: **approved by user**  
Selected rooms: STUDIO, EAST-OF-CHASM, TROLL-ROOM (3 rooms). Runtime pairs: 6. Image-generation calls: 4 total, including one Studio response that was not saved; three selected lit anchors. Black states were created as exact RGB black fills without image-generation calls. No packaging was done.

## Resolved room state

The shared `DESCRIBE-ROOM` branch outputs “It is pitch black.” when the source-computed `LIT` global is zero. For STUDIO (94), EAST-OF-CHASM (71), and TROLL-ROOM (102), the runtime mapping is now state 1 `INITIAL` for `LIT != 0` and state 2 `VISIBILITY-DARK` for `LIT == 0`. Each dark source is a full RGB black image, with no visible details and no hotspots. This uses the same cached `LIT` observation rule as ATTIC; the resolver does not inspect inventory or call `LIT?`. GALLERY is unchanged because it has `ONBIT`.

## Visual review

- STUDIO lit: paint-marked rock walls and floor, open painted south door, narrow chimney/fireplace, and the source-listed paper. The black variant is exactly black.
- EAST-OF-CHASM lit: unseen-depth cleft, north passage and eastward path; no bridge or visible bottom. The black variant is exactly black.
- TROLL-ROOM lit: west hole, east and south passages, wall stains/scratches, and the source-described troll with bloody axe. The black variant is exactly black.
- The CAVES scenes share broad cool gray/brown rock, low non-diegetic fill, and restrained detail. There were no approved CAVES art references available.
- YJK+YAE previews retain black, passage silhouettes and the troll at 256×159; they soften fine brush detail and shift some muted rock hues.

## Interaction and checks

- Lit hotspots were estimated from final RGB crops and include source-backed object/exit commands. All three dark tables are empty.
- All six hotspot JSON files pass the scene hotspot JSON schema. All six WHT1 files encode/decode with the expected room/state/image identity, valid bounds, and hotspot counts.
- All RGB and YJK+YAE previews are 256×159. All dark source images were checked for exact all-black pixels. The six selected pairs match Phase 1 and generated runtime IDs. Queue input hashes passed before the state-resolution change and have been refreshed to the new authoritative mapping/spec hashes.
- The resolver story was compiled in an isolated `/tmp` directory to validate the new state IDs. The app bundle and shared application build were not updated. No tests or emulator checks were run. Parser commands are suggestions; no live gameplay execution was performed.

## Review sheets

- Originals: `assets/review/caves-studio-chasm-20261129/contact-sheet-originals.png`
- RGB: `assets/review/caves-studio-chasm-20261129/contact-sheet-rgb.png`
- YJK+YAE: `assets/review/caves-studio-chasm-20261129/contact-sheet-yae.png`
- Hotspots: `assets/review/caves-studio-chasm-20261129/contact-sheet-hotspots.png`
- Per-pair hotspot JSON/WHT1 and overlays: `assets/review/caves-studio-chasm-20261129/hotspots/`

## Unresolved questions

None for the three selected runtime state mappings or canonical room facts. The completed illustrations and hotspot layouts remain awaiting your art review. The preceding GALLERY artwork remains in its separate batch and is still awaiting image review; your direction assignment approval is recorded there.

## Approval

Artwork approved by the user before the next batch was started.
