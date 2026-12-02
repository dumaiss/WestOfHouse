# Remaining room resolutions and worker handoff

Recorded 2026-12-01 from the story analysis in this conversation, at the user's
request. The machine-readable companion is
[blocked-room-resolutions.json](blocked-room-resolutions.json). It records all
11 rooms, proposed presentations, observations, implementation steps, source
locations, source hashes, dependencies, and the resolved representation
choices. Read the matching room record before asking the user again.

All 11 handoff rooms have now been implemented, compiled, bound to approved
artwork, and packaged. The complete archive covers all 110 rooms and 205 image
states. There are no extraction or runtime-binding blocks. The machine-readable
room records contain their actual state/resource bindings; `queue.json` exposes
the complete `/preload` contract. Historical implementation steps below preserve
the source reasoning, rather than identifying outstanding work.

The user clarified that “undug scarab” meant **unearthed**, not the undug
room state. Sandy Cave state 1 now uses the original concealed-scarab image.
State 6 shows the scarab at the bottom of the excavation only when BEACH-DIG
is 3, the scarab remains in the room, its INVISIBLE flag is cleared and LIT is
nonzero. Taking it restores the empty deepest-hole state 3. The mistaken
undug-floor revision is preserved as superseded, outside the runtime selection.

## Agreed policies and source findings

- Story context determines the visible environment. Portable inventory, hidden
  contents, action replies, and roaming actors usually do not add backgrounds.
  Keep the source evidence as supporting context when projecting these effects
  out of the image partition; do not silently discard unresolved candidates.
- A fixed mechanism, changed architecture, flooding, or an explicit LOOK branch
  can justify variants. Cyclops poses below come from complete LOOK descriptions.
- Darkness is already resolved: pure black, no silhouettes, eyes, furniture, or
  hotspots. Use the source-computed `LIT` result. Do not ask again whether black
  is acceptable, infer light from lamp ownership, or call side-effectful `LIT?`
  from the read-only state resolver.
- Tree, Dam Lobby, and South Temple have their own `ONBIT`. They need one
  environment presentation each. This conclusion is room-specific.
- The underground rooms listed here have a source-backed lighting dependency.
  Do not apply this review retroactively to other completed rooms.
- No illustration gets state 0 or an invented positive number. Derive IDs from
  validated generated mappings and the matching compiled story.
- Existing approved images stay approved. Keep completed assets and their source
  hashes; only rebuild derivatives genuinely affected by a mapping/spec change.

## Room plan

| Order | Room | Source-backed image model | Required fix |
| --- | --- | --- | --- |
| 1 | UP-A-TREE | One lit tree environment | Merge LOOK paths whose only difference is the inventory list on PATH below. |
| 2 | DAM-LOBBY | One lit waiting room | Classify matchbook replies as portable-object context; resolve unconditional environment INITIAL. |
| 3 | SOUTH-TEMPLE | One lit altar room | Classify candle handling and coffin passage restrictions as object/exit context. Reference approved NORTH-TEMPLE architecture. |
| 4 | ROUND-ROOM | Lit circular cave, black | Classify roaming thief/random combat/inventory effects as actor context; add the shared lighting gate. |
| 5 | GRATING-ROOM | Open, closed unlocked, closed locked, black | Reconcile action transitions with the three LOOK states; keep actual lighting. Leaves do not add a state. |
| 6 | MACHINE-ROOM | Lid open, lid closed, black | Reconcile OPEN/CLOSE replies with LOOK; exclude dynamic contents and the momentary operating display. |
| 7–8 | SHAFT-ROOM and LOWER-SHAFT | Two basket-position variants and black for each | Completed: compiled states 1 = lit/top, 2 = lit/lowered, 3 = black; six approved images and WHT1 bound. |
| 9 | CYCLOPS-ROOM | Five lit LOOK variants and black | Implement the missing zero predicate; preserve ordered LOOK branches. |
| 10 | SANDY-CAVE | Undug, shallow, deeper, deepest, revealed scarab, black | Implement a source-proven counter invariant/domain contract. State 6 shows the source-revealed scarab; parent/visibility prevent showing it after pickup. |
| 11 | MAINTENANCE-ROOM | Dry anchor, source water-height variants, stopped leak, black | Model persistent water/lighting observations and event timing; settle stopped-leak water representation. |

The order is a technical priority, not a reason to combine unrelated rooms in
one visual batch. Continue using continuity groups and the saved walk order.

## Conditions that must survive implementation

**Grating:** black when `LIT == 0`. When lit: open if `GRATE.OPENBIT`;
otherwise closed/unlocked if `GRUNLOCK`; otherwise closed/locked. Opening the
grate sets `GRATING-ROOM.ONBIT`; closing clears it. Final `LIT` still controls
actual visibility, including carried lights.

**Machine:** black when `LIT == 0`; otherwise choose lid open/closed from
`MACHINE.OPENBIT`. Coal, diamond, gunk, and `PRINT-CONTENTS` do not multiply room
backgrounds. The machine stops its colored-light display within the action.

**Cyclops:** black first. When lit, preserve the source's ordered branches:

1. `CYCLOPS-FLAG && !MAGIC-FLAG`: sleeping.
2. Otherwise `MAGIC-FLAG`: Cyclops gone, east wall opening.
3. Otherwise `CYCLOWRATH == 0`: blocking the stairs.
4. Otherwise `CYCLOWRATH > 0`: hungry in the corner.
5. Otherwise `CYCLOWRATH < 0`: gasping after the hot-pepper sandwich.

The missing `<0? ,CYCLOWRATH>` normalization creates the current artificial
coverage gap and empty fallback branch. Keep source order, not arbitrary
first-match precedence between overlapping predicates.

**Shafts:** the story interpretation and all six artwork presentations are resolved.
Both rooms use the same three disjoint predicates:

| Symbolic candidate | Predicate | Presentation |
| --- | --- | --- |
| `INITIAL` | `LIT != 0 && CAGE-TOP == true` | Lit; basket at upper endpoint |
| `BASKET-LOWERED` | `LIT != 0 && CAGE-TOP == false` | Lit; basket at lower endpoint |
| `VISIBILITY-DARK` | `LIT == 0` | Pure black; no hotspots |

`CAGE-TOP` starts true. `BASKET-F` moves the actual container (`RAISED-BASKET`)
and the inaccessible opposite-end proxy (`LOWERED-BASKET`) and updates this flag.
These are two parser objects representing one physical basket. Contents add no
background variants. A light in the lowered basket can illuminate LOWER-SHAFT;
a match extinguishes immediately there. Read final cached `LIT` at the prompt,
after the source parser computes it. Do not call `LIT?` in the state resolver.
`EMPTY-HANDED` changes passage access and `LIGHT-SHAFT` awards points; neither
adds a background.

The candidate dictionary is
`assets/source/shaft-endpoints-20261202/metadata/shaft-state-candidate.yaml`.
Its current source-symbol, full-domain coverage, exclusivity, resolver-generation
checks and the six existing artwork links are recorded in
`assets/source/shaft-endpoints-20261202/metadata/shaft-state-resolution.json`.
The artwork hashes match; no regeneration was required. The extractor now
implements this partition and the rebuilt Z3 story reports state 1 for `INITIAL`,
2 for `BASKET-LOWERED`, and 3 for `VISIBILITY-DARK` in both rooms. Compiled
command, basket-light and draft fixtures pass. Numeric room IDs and the other
108 room definitions are unchanged. Matching Phase 1 specs, six artwork records,
hotspot JSON and WHT1 are bound; see `metadata/runtime-binding.json` in that
batch. The shared queue marks these two rooms approved. No archive was packaged.
No further shaft story, artwork, or mapping decision is open.

**Sandy Cave:** all writes prove a prompt-time range `-1 <= BEACH-DIG <= 3`:
initial -1; digging increments; an increment past 3 resets to -1 and kills the
player. The current diagnostic witness of -32768 does not demonstrate a reachable
game condition. Counter 3 reveals the scarab, while counter 2 already describes
walls of sand; these can share room art under the object policy. No permanent
scarab should be painted into that shared background.

The existing validator and resolver generator demand coverage of the entire
declared scalar domain. A bounded-range solution must update their contract
consistently and retain source proof. Do not mark ready merely because the
normalizer understands the five values, silently narrow the validator, or invent
a fallback picture for impossible/corrupt values. Out-of-invariant input remains
unknown state 0. If separate runtime IDs are retained for counters 2 and 3,
record explicit image reuse and retain separate per-pair metadata and WHT1.

**Maintenance:** red changes room `ONBIT`; blue starts the east-wall leak.
`I-MAINT-ROOM` prints a water height, increments the counter, and then can kill
the player or make the room inaccessible. Derive prompt-time water bands from
that ordering rather than copying a pre-increment table into image predicates.
Actual `LIT` controls black; room lights off with another light present is lit.

Plugging sets `WATER-LEVEL` to -1 and stops the event. It does **not** drain the
room or retain the previous height. The user resolved the remaining choice: use a generalized retained-water/stopped-leak
illustration, with no claim about the exact prior height. Do not assume the room
drains. The selected water-band and stopped-leak artwork is in
`assets/review/maintenance-water-bands-20261202/review.md`; numeric runtime
bindings remain pending because the event reports the height before incrementing
`WATER-LEVEL`. A fatal/inaccessible full room does not require an invented
explorable underwater scene.

The proposed Cyclops, Grating, Machine, and two Shaft partitions passed the
existing symbolic validator in memory during analysis. That check was **not** an
extractor implementation, compiled-story check, gameplay walkthrough, or artwork
approval. Revalidate the actual implementation.

## Execution sequence for the next worker

1. Read `queue.json`, this guide, and the relevant JSON room records. Compare
   pinned evidence hashes. If changed, review only affected facts. Queue input
   hashes may still reference the pre-package resource selection: reconcile
   inventory with current mappings, resource manifest, and approved selections.
2. Inspect current working changes before editing. The working tree includes
   unrelated app/VM work; do not overwrite it or rebuild its shared outputs
   casually. Inspect the current scripts rather than assuming their old behavior.
3. Implement source-backed extraction/image-projection fixes for the easiest
   independent rooms first. Keep explanations of omitted action candidates in
   diagnostics. Scope exceptions to these reviewed rooms or source-proven rules.
4. Generate candidate dictionaries/reports into a named build directory, validate
   exclusivity and coverage, and compare every unaffected room/state identity
   with the saved mapping. A `--room` subset extraction is not a replacement for
   the full shared dictionary. Merge deliberately or regenerate the full corpus.
5. Generate the resolver and authoritative IDs, compile the matching story and
   bindings, and refresh room-number proof from actual `.OBJECT` declarations.
   **Caution:** `tools/state-reporting/build_story.py` currently writes shared
   `generated-zil/` outputs even with `--output-dir`. An alternate output directory
   alone does not isolate that script; inspect/coordinate or stage it properly.
6. Regenerate the affected Phase 1 specs/prompts and presentation guidance.
   `tools/scene-art/mapping.py` re-runs discovery and requires matching
   predicates/text. Update this bridge if the image projection needs it; do not
   bypass its checks or merely hand-edit generated YAML to force readiness.
7. Only after positive IDs, predicates, compiled bindings, specs, prompts, and
   provenance agree, move the affected queue entry to pending generation. Give it
   actual state records and refreshed hashes, then recalculate summary counts.
   Keep unresolved rooms blocked, with implementation dependencies distinguished
   from genuine unanswered decisions.
8. Resume `00-orchestrator.md` stages 01–04 for a coherent batch of at most three
   rooms and 12 image calls. Use approved anchors; save selected originals, exact
   prompts, metadata, 256x159 RGB/YJK+YAE previews, review sheets, hotspot JSON and
   WHT1. A six-image Cyclops set may warrant a single-room batch. Checkpoint at
   the budget. Packaging remains a separate explicit action.

Ready-to-use continuation request:

```text
Read tools/scene-images/automation/blocked-room-resolutions.md and its JSON
companion, then tools/scene-images/automation/00-orchestrator.md.
Continue the remaining queue using the recorded source-reviewed resolutions.
First implement and validate any required room-state/runtime/Phase 1 mapping
dependencies for the next independent coherent group; do not repeat resolved
source or black-room questions. Preserve completed art and unrelated code work.
Then execute one batch of at most 3 rooms and 12 image-generation calls.
Leave only genuinely unresolved jobs blocked and continue independent rooms.
Produce the complete stage 01–04 artifact set and report the review paths.
Do not package this batch.
```

### Sandy Cave artwork correction

The earlier portable-object projection below is superseded for SCARAB only by the explicit user request. The six-state partition and compiled numeric bindings in the JSON companion are current. No story acquisition behavior was changed.
