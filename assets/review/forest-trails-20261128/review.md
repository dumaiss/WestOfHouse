# Forest Trails — batch review

Batch: `forest-trails-20261128`  
Status: awaiting user review; not packaged.  
Generation calls: 5 of 12.

## Selected states

- GRATING-CLEARING 143/1 — securely closed, exposed grate (`room-143-state-1`).
- GRATING-CLEARING 143/2 — leaf-covered ground; grate concealed (`room-143-state-2`).
- GRATING-CLEARING 143/3 — grate open to darkness (`room-143-state-3`).
- CLEARING 74/1 — small clearing with the east-west forest track (`room-74-state-1`).
- PATH 75/1 — north-south forest path with a large low-branched tree (`room-75-state-1`).

## Review sheets

- Originals: `assets/review/forest-trails-20261128/contact-sheet-originals.png`
- RGB: `assets/review/forest-trails-20261128/contact-sheet-rgb.png`
- YJK+YAE: `assets/review/forest-trails-20261128/contact-sheet-yae.png`
- Hotspot overlays: `assets/review/forest-trails-20261128/hotspots/contact-sheet.png`

Individual originals, RGB previews, YJK+YAE previews, prompts, generation metadata, hotspot JSON and WHT1 binaries are listed in `assets/source/forest-trails-20261128/manifest.json` and the corresponding job/state records.

## Review findings

GRATING-CLEARING keeps one camera, forest ring, trail and grate position across all three states. The exposed, concealed and open conditions read distinctly in both RGB and YJK+YAE. No ladder, tunnel contents, house or creature is shown below the open grate. Leaves remain beside the exposed/open grate and conceal its site in the hidden state.

CLEARING shows the east-west track and surrounding trees without borrowing the grate. PATH establishes a dominant standing tree and low bough shape for future branch-level continuity. The scenes share the approved forest palette and painterly treatment. Natural rocks and ground variation are artistic surface details; no extra significant object or destination is introduced.

## Hotspot interpretation and validation

There are 12 localized targets in total. The three grating views include the southbound path, the visible leaves, and the grating where it is visible; the hidden state offers `look under leaves` and does not expose a grate target. PATH's tree offers `examine`/`climb`, with the visible low branch also mapped to the source up exit. CLEARING's two visible path mouths are left unresolved as east versus west because the image does not specify which side is which. Other unidentifiable routes and absent songbird/house figures are recorded in the observations.

Hotspot validation reports five scenes, zero errors, with uncertainty/not-visible warnings recorded in `assets/review/forest-trails-20261128/hotspots/validation.json`. All five decoded YJK+YAE previews were inspected. RGB/YAE dimensions are 256x159 RGB. The unmodified current KIMG encoder produced mode 3, 40,720-byte images. WHT1 scene validation confirms source pointers, actions and output round trips; binaries remain within format bounds. Parser/game execution was not performed.

All pinned source inputs matched at finalization. The hotspot generator's shared `actions_for` menu adapter was extended with source-backed commands for LEAVES, GRATE and PATH TREE because this batch introduced those visible targets. This code change is recorded in `manifest.json` tool hashes. No packaging or runtime integration was performed.
