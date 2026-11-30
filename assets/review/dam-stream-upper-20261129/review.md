# Stream View and Dam Room — review

Status: batch awaiting user review. Nine selected image pairs were produced for Stream View and Dam Room. Twelve image-generation calls were used, within the 12-call cap; calls 1, 2 and 6 were superseded/rejected. The Dam Room anchor is state 8 (closed gates, high reservoir, glowing bubble); other states were edited from that anchor.

## Files and checks

- Originals, exact selected prompts, metadata and generated call log are in `assets/source/dam-stream-upper-20261129/`.
- RGB crops and decoded YJK/YJK+YAE previews are 256×159. Dam states share one crop box; Stream View has its own crop. KIMG used the existing SDK encoder with optimized YJK and BOX resampling.
- Contact sheets show originals, RGB, YJK, YJK+YAE and hotspot overlays.
- Nine `scene_hotspots_v1` JSON scenes and WHT1 binaries were written. Encode/decode checks matched each runtime room/state and image hash; bounds and size checks passed. No game/parser execution was performed.

## Source facts and art choices

- Stream View shows a gentle west-to-east stream beside a following path. The west source opening is too small to enter and is not offered as a clickable exit. East leads to Reservoir South.
- Dam Room is runtime room 215 with eight states. The dam, panel, bolt and bubble remain in the same positions. Gate position, reservoir level and bubble glow change by state. Dam Base and Reservoir South supplied material/palette continuity only.
- Dam Room exit directions are source-backed, but their screen positions are interpretive in this oblique image. They are marked low confidence in the hotspot observations. `EXIT-IN` has no destination and is omitted.

## Resolved review item

The user directed that low-reservoir states show no visible overflow. Versioned corrected images for states 3, 4, 5 and 7 were generated and approved in `assets/source/dam-low-crest-fix-20261129/`; review files are in `assets/review/dam-low-crest-fix-20261129/`. The original images in this batch remain preserved. The 12-call limit is exhausted; a correction will need an explicitly resumed/revision batch.

Other Dam states and Stream View are awaiting review. No packaging was performed.
