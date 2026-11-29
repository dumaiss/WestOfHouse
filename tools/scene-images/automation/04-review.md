# Visual and artifact review prompt

Inspect each original, native-size RGB image, YJK+YAE preview and hotspot overlay.
Review whole rooms and continuity groups together, not just isolated attractive
images. Apply these gates before marking a pair `validated`:

1. **Identity:** positive existing room/state, current mapping/spec/source hashes,
   one selected independent image per pair, no duplicates or missing variants.
2. **Canonical facts:** openings, geography, fixtures and visibility match the
   source; hidden contents are not exposed. Unspecified details are clearly art
   choices. Any extraction gap is reported rather than patched through artwork.
3. **Continuity:** architecture/geology/materials agree across related rooms.
   Same-room variants preserve camera, geometry and unchanged objects. The
   intended state change is visible; unrelated changes require correction.
4. **Composition:** final crop retains important features. No text, UI, borders,
   collages, invented props or artificial pixel enlargement. Important forms
   remain legible at 256x159 without relying on fine textures.
5. **Conversion:** use the current existing KIMG encoder in `yae` mode with
   optimized YJK quality; keep it unchanged. Inspect decoded previews for hue
   shifts, color bleed, lost contrast and texture noise. Record encoder hash,
   settings, crop and input/output hashes. Current native scene format is KIMG
   mode 3, 256x159. Preserve the title's separate format.
6. **Interaction:** final-image hashes and crop match observations; JSON meets
   schema; WHT1 decodes and preserves the pair/actions. Review click precedence
   and empty dark tables. Distinguish source-backed syntax from commands actually
   exercised through the game. Do not claim parser/target checks not performed.

If correction is needed, write one targeted edit request describing the failed
fact and invariants. Invalidate/rebuild derivatives and hotspot observations when
the crop or image changes. Respect the call budget; unresolved work is
`needs_revision` or `blocked`, not silently accepted.

Deliver original/RGB/YAE/hotspot contact sheets, individual files, selected-image
manifest, exact requests, metadata/reference graph, and a short review recording
canonical ambiguities, continuity issues, interpretation choices, conversion
losses and checks actually performed. Keep technical validation and human art
approval separate. Mark finished artwork `awaiting_user_review`; approval of one
state or anchor does not imply approval of every descendant or packaging.
