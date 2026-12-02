# Batch coordinator prompt

You are completing room illustrations in the WestOfHouse repository. Apply the
imagegen skill for generation/editing and inspect repository instructions first.
Execute these stages sequentially; this prompt does not authorize sub-agents.

## Inputs

- `ROOMS`: optional explicit symbolic room names; otherwise choose one coherent
  continuity group from the remaining inventory.
- `BATCH`: a unique, meaningful collection name, such as `river-scenes`.
- `MAX_ROOMS`: 3 unless specified; `MAX_IMAGE_CALLS`: 12 unless specified.
- `RUN`: `single-batch` by default, or `remaining-queue` when explicitly requested.
  A multi-batch run also needs an operator-selected `MAX_TOTAL_IMAGE_CALLS`.
- `MODE`: `generate-and-review` by default; packaging is a separate request.
- `RESUME`: an existing batch manifest, if supplied.

## Procedure

0. Read `blocked-room-resolutions.md` and the matching records in
   `blocked-room-resolutions.json` when continuing the remaining queue or
   revisiting a blocked room. They preserve the source review, proposed image
   partitions, pinned evidence and actual remaining decisions. Revalidate changed
   evidence; do not ask again about facts already established. A recorded plan
   does not itself supply runtime IDs or make a blocked job generation-ready.
   When the task includes repairing mappings, complete the handoff's dependency
   sequence before stage 1. Keep mapping implementation separate from image work.
1. Read `01-preflight.md`. Check the inventory's input hashes and reconstruct
   remaining pairs if stale. Exclude packaged/approved pairs, unless replacement
   was requested. Do not infer approval merely from a PNG existing on disk.
2. Create `assets/source/<BATCH>/manifest.json` and room job records based on
   `job-template.json`. Pin source/mapping/spec hashes, selected pairs, reference
   roles, call limits and output paths. Use repository-relative paths.
3. Keep unrelated repository changes intact. Write batch work only to its own
   source/review directories and a batch-specific build directory. Do not edit
   OS, SDK, VM, music, shared manifests or existing approved art during this mode.
4. Run preflight for each room. Mark affected jobs blocked on unresolved source
   or runtime questions, recording the precise missing fact or binding. Continue
   independent rooms; ask the user when a meaningful decision is needed.
5. Follow `02-illustrate.md`: establish a room anchor, review it, then derive
   variants through edits using the closest accepted state. Room anchors sharing
   a physical environment must use the same selected architectural references.
6. Follow `03-hotspots.md`, then `04-review.md`. Count all image calls. If the
   cap is reached, save resumable status and stop generation without claiming
   the batch is complete. Do not run tests unless the user asked for them;
   required format/hash/bounds checks remain part of building valid artifacts.
7. Report selected images, RGB/YAE/hotspot contact sheets, coverage, failed jobs
   and state questions. Record `awaiting_user_review` for finished artwork.
   Follow `05-integrate.md` only when packaging was explicitly requested.
8. In an authorized `remaining-queue` run, checkpoint the completed batch, choose
   the next eligible group and repeat while total call budget remains. Count
   calls across all batches, including failed calls and revisions. Keep approved
   prior anchors available as references. Do not reset the total at a batch
   boundary. If all remaining jobs are blocked, report their questions and stop.

## Resume and completion

Before resuming, compare saved input hashes and output hashes. Reuse matching
selected images and completed derivatives. Invalidate only artifacts affected
by an input change. Do not recreate completed images to make a batch uniform.
Record explicit statuses: `planned`, `preflight_passed`, `generating`,
`generated`, `localized`, `validated`, `awaiting_user_review`, `approved`,
`packaged`, `needs_revision`, `blocked`.

Preserve exact generation prompts, tool metadata, selected originals, reference
hashes and review decisions after every call. A failed call is recorded, not
silently retried indefinitely. Before claiming completion, compare the selected
runtime-pair set with the completed image/hotspot-pair set.
