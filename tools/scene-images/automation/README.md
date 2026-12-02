# Room illustration automation prompt pack

Reusable agent instructions for completing Zork I artwork, final-size hotspot
observations, native images and review artifacts. This pack does not generate
images or change the game when read. The execution prompts use the imagegen
skill and its built-in image tool; generation requires that capability.

## Start a batch

Give an image-capable coding agent this request from the WestOfHouse repository:

```text
Read tools/scene-images/automation/00-orchestrator.md and follow its linked stages.
Plan and execute one batch of at most 3 rooms and 12 image-generation calls.
Use tools/scene-images/automation/queue.json as a starting inventory, checking
its input hashes first. Choose a coherent continuity group from the remaining
rooms. Produce originals, exact prompts, metadata, 256x159 RGB and YJK+YAE
previews, review sheets, hotspot JSON and WHT1 binaries.
Do not package the batch. Preserve existing artwork and concurrent code work.
Stop only affected jobs if a state mapping or canonical fact needs a decision;
continue independent jobs. Report the review paths and unresolved questions.
```

To choose rooms yourself, add `Rooms: NAME, NAME`. To resume, provide the existing
batch directory. Limits count actual image-tool calls, including revisions.
Increase them explicitly for large rooms with many states. The default budget
allows one initial call and one corrective call per image, within the batch cap.

For a longer run, replace the second sentence of the starter request with:

```text
Run the remaining queue in sequential batches of at most 3 rooms and 12 image
calls each, with a total limit of 40 image calls for this run. Checkpoint after
each batch. Continue independent eligible jobs past blocked rooms. When the total
budget is reached, report the remaining queue and the exact resume manifest.
```

The total is an operator-selected limit, not an estimate that 40 calls can finish
118 images. A runner can submit the same resume request later without redoing
selected images. This pack does not configure an external scheduler or API runner.

## Files

| File | Role |
| --- | --- |
| `00-orchestrator.md` | Batch scope, execution order and resumability |
| `01-preflight.md` | Source authority, visibility and reference selection |
| `02-illustrate.md` | Complete illustrations and reference-guided state edits |
| `03-hotspots.md` | Visual localization, parser actions and WHT1 output |
| `04-review.md` | Image/continuity/conversion review and validation evidence |
| `05-integrate.md` | Separate, explicitly requested packaging stage |
| `blocked-room-resolutions.md` | Source-reviewed plan and implementation checklist for the remaining blocked rooms |
| `blocked-room-resolutions.json` | Per-room observations, proposed presentations, evidence hashes and remaining dependencies |
| `job-template.json` | Worker handoff shape; null fields require planning |
| `queue.json` | Pinned inventory of remaining rooms and current state bindings |

The completed 2026-12-01 package contains **205 scene/state pairs across all
110 rooms**, including Sandy Cave room 126 and the source-gated unearthed-scarab
revision. No room remains extraction-blocked or awaiting a state binding.
`queue.json` is now the complete packaged inventory: coding agents should consume
its `/preload` section. It provides exact numeric pairs, resource names, image
hashes, room and state priorities, explicit possible-neighbor lists, a complete
seeded geographic walk, and deduplication groups. It requires no story parsing.
The walk excludes the impossible Kitchen-to-Studio descent and includes startup
rooms that the old artwork queue omitted. It is a prefetch planning route, not
an executable gameplay walkthrough. Runtime prefetching always gives the actual
story-reported pair precedence over speculative neighbors.

## Repository contracts and infrastructure limits

Phase 1 already supplies one full prompt per assigned room/state. Use it as the
starting brief. Do not create another competing art-direction generator.
The numeric `(room, state)` pair remains the sole image key; no inventory,
character-pose or hidden-content keys are introduced by this workflow.

Use named collections under `assets/source/` and `assets/review/`, following
`assets/source/white-house-completion/`. The shared style and continuity inputs
are in `tools/scene-art/direction.json`; the original game source is authoritative
for story facts. Existing approved originals are references, never disposable
intermediate files. Source metadata must distinguish reused and newly generated
images. Only selected outputs belong in the batch; replacement candidates need
not accumulate in the repository.

The current `build_white_house_completion.py` has fixed input/output paths.
The original hotspot pilot's automatic menus cover a limited vocabulary.
`tools/resources/build.py` currently recognizes the White House completion
collection specifically. They are examples and reusable components, **not a
general new-collection CLI**. A future executor must either implement an isolated
batch compiler using their reusable functions, or report the missing adapter.
Shared build/validator generalization belongs to an authorized implementation or
integration step. Do not retarget the existing White House collection to a new
batch or disable validation to get another collection through it.

This is a prompt pack and inventory, not an unattended image-service scheduler.
It does not create tasks, call paid APIs, regenerate art, run tests or rebuild
an archive by itself.

## Neighbour prefetch contract

Each room's `asset_order` lists its own states. Prioritize the actual current
state, then the room's remaining states within the available cache budget.
`prefetch_asset_order` is a separate list of **neighbouring rooms only**: one
initial presentation per destination, no current-room assets or neighbouring
alternate states, and endgame destinations last. Use the neighbour's recorded
`preferred_state`; an initial presentation does not necessarily have numeric
state ID 1. The actual story-reported state after arrival remains authoritative.
For room 180, neighbour prefetch is rooms **78, 81, 80, 178**; room 180's own
states remain in its separate `asset_order`.
