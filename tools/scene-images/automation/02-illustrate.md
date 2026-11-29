# Illustration worker prompt

Read the room's preflight-approved job, Phase 1 state brief and selected images.
Use the built-in image-generation tool through the imagegen skill. Inspect local
references before editing. If unavailable, report the blocker; do not silently
switch to an API/CLI, another model, or a procedural placeholder.

## Anchor request template

```text
Use case: illustration-story
Asset: one complete independent Zork I room illustration.
Creative brief:
<insert the existing Phase 1 state prompt>

Reference roles:
<identify each image and the architecture/material/style it establishes>

Preserve canonical facts and the selected world's visual identity. Treat this
as an artistic brief: compose a natural scene, without diagrams, coordinates,
labels, comparison panels or invented significant openings/props/characters.
Painterly adventure illustration; broad tonal regions and readable silhouettes,
roughly 256 visually significant colors, restrained fine texture. Landscape
near 4:3 with room for sensible cropping to 256x159. No UI, captions, borders,
readable lettering, photographic noise or enlarged-pixel effect.
```

Remove contradictions before calling the tool; do not append competing
instructions. Keep runtime IDs in saved metadata rather than asking the image
model to paint them. Review the anchor before creating descendants.

## State edit request template

```text
Use case: precise-object-edit
Image 1 is the edit target: <selected closest state>.
Other images, if supplied: <explicit supporting reference roles>.
Change only: <source-backed visible differences for the destination state>.
Preserve: viewpoint, crop compatibility, room proportions, underlying terrain
or structure, unchanged openings, fixture positions, materials, palette and
lighting, except where the destination state explicitly changes them.
<insert destination Phase 1 facts and relevant creative brief>
Return one complete independent illustration, never a collage or comparison.
```

Preserve the same window/door/chimney/landmark across states. An open-window
edit must leave the closed state closed and open the same window on the same
wall. Prefer the nearest accepted variant to repeating unrelated edits from
scratch. Record the reference graph; reject accidental changes to other features.

Pitch black means no visible geometry, eyes, highlights or object silhouettes.
Do not add a grue or a lamp to explain darkness. Never invent a dark state that
the runtime mapping does not contain.

Save selected high-resolution PNGs as `originals/room-N-state-S.png`, exact tool
requests as `prompts/room-N-state-S.md`, and metadata under the same key. Copy
project outputs from the tool's generated-image location into the collection.
Record original tool path/output metadata, dimensions, prompt/source hashes,
reference roles/hashes, source specs and revision reason. Do not overwrite an
approved image without replacement authorization. Keep only selected revisions
in the deliverable; preserve earlier approved references still in use.

Create an explicit crop box and a 256x159 RGB preview using BOX resizing. Use the
same crop across a room's variants where compatible. If it clips an essential
state change, fix the illustration or review the complete variant set's crop;
do not silently distort one variant or reuse stale hotspot coordinates.
