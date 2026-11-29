# Hotspot localization and menu prompt

Inspect the actual final **256x159 RGB crop** of every selected image. Localize
visible game objects and exits using source facts and ZIL vocabulary. A source
PNG or earlier state is not an adequate coordinate reference. Reuse rectangles
only after checking their targets in the destination crop.

Write saved visual observations containing the preview SHA-256, known object
or exit ID, label, `[x,y,width,height]`, confidence, rationale, background flag,
and explicit unresolved/concealed/unseen items. Estimates must come from visual
inspection, not object-name coordinate templates. Do not assign hotspots to
hidden contents, invented architectural features or objects outside the view.
Pitch-black states have an empty hotspot list; ordinary keyboard commands remain
available. A portable object painted as coarse dressing does not add image keys.

Use half-open coordinates with `0 <= x < x+width <= 256` and
`0 <= y < y+height <= 159`. Prefer useful click areas. Small objects/exits must
win over containing regions; the consumer selects the smallest rectangle, then
authored order for equal areas. Inspect the effective winner, not just outlines.
Avoid a room-sized background region that makes smaller targets inaccessible.

For each target, review its source synonyms/adjectives, parser syntax and action
handlers. Offer one to three complete ordinary commands, with labels of at most
8 ASCII characters and commands of at most 80. Avoid incomplete two-object
commands or commands requiring an unspecified inventory item. Menu suggestions
do not bypass parser checks: a source-defined refusal is a valid game outcome.
Choose open/close or navigation suggestions from the destination state's facts.

Produce `scene_hotspots_v1` JSON following the existing schema, preserving
image/original hashes, exact crop, observation hash, source pointers/references,
parser provenance and the runtime pair. Reuse `tools/scene-hotspots/codec.py`
to create independent WHT1 `.wht` binaries, then decode them to check identity,
geometry, strings and bounded size. Current format limits are 12 regions,
3 actions per region, 31-character object labels and 4096 bytes per table;
re-read the codec/consumer rather than assuming these limits never change.

Save JSON, binaries, numbered overlays and a contact sheet in the batch's review
directory. Review on-image bounds and ambiguous overlaps again after compilation.
The original pilot's `actions_for` does not cover arbitrary new room nouns;
use reviewed, source-grounded observations or report a missing menu adapter.
Do not fabricate a successful validation result or change the consumer format.
