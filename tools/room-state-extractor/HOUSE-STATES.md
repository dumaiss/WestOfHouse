# House-room state extraction

Attic and Living Room now have complete runtime recognition. All eight house-area
rooms checked by the acceptance fixture are ready: West, North, South and East
of House, Kitchen, Attic, Living Room and Cellar. Other room definitions and all
previously assigned numeric state IDs are unchanged.

## What was fixed

- Resolve simple local scalar aliases in description paths. Living Room's
  `.RUG?` reads the value copied from `RUG-MOVED`; it is not a new observation.
  Bindings are per path and invalidated by writes or unknown calls.
- Keep the existing ordered `COND` semantics when expanding the description.
  The three boolean observations produce eight exclusive, exhaustive conditions.
- Use statically proven room guards when walking shared object handlers.
  Attic's rope handler immediately selects its non-Dome branch, so later
  Dome-only tying/untying branches cannot establish Attic states.
- Reconcile supported action replies with an already validated LOOK partition
  for the same fixtures. Rug/trapdoor replies describe transitions within the
  Living Room partition. Handlers with unresolved candidate paths are retained
  conservatively, rather than silently discarded.

## Current runtime bindings

The authoritative IDs are generated in `generated-zil/woh-state-ids.json`.
Attic is **room 201**: state **1** is lit and state **2** is pitch black.
Cellar is **room 72** with the same lit/dark state numbering. Both observe the
source-computed `LIT` VM global: nonzero selects state 1, zero selects state 2.
This uses any available game light source; carrying an unlit lantern is still
dark. Moving the portable rope does not create another room image.

The shared `DESCRIBE-ROOM` darkness branch runs before a room-specific
description. The earlier extraction missed that gate. The extractor includes
it for explicitly reviewed rooms: Attic, Cellar, Studio, East of Chasm and
Troll Room. Studio is room 94, East of Chasm is room 71, and Troll Room is
room 102. Their state 1 remains `INITIAL` when `LIT` is nonzero, and state 2
is `VISIBILITY-DARK` when `LIT` is zero. Other underground rooms still need a
separate visibility review. The native resolver only reads the cached global and never calls
`LIT?`, which has parser side effects.

Living Room is **room 193**, observing only `MAGIC-FLAG`, `RUG-MOVED` and
`TRAP-DOOR.OPENBIT`:

| State | West door | Rug moved | Trapdoor |
| --- | --- | --- | --- |
| 1 | Nailed shut | No | Covered, closed |
| 2 | Nailed shut | Yes | Open |
| 3 | Cyclops-shaped opening | No | Covered, closed |
| 4 | Cyclops-shaped opening | No | Open |
| 5 | Cyclops-shaped opening | Yes | Open |
| 6 | Cyclops-shaped opening | Yes | Exposed, closed |
| 7 | Nailed shut | Yes | Exposed, closed |
| 8 | Nailed shut | No | Open |

Gothic lettering remains in both door conditions. States 4 and 8 preserve an
explicit description branch for an open trapdoor without the rug-moved flag;
full-domain validation does not claim every combination is reachable in play.
State 1 is the initial Living Room presentation. Future changes to the source
definitions can change these generated IDs; always deploy matching resources.

## Outputs and verification

`generated-room-states/room-states.yaml` is the recognition dictionary;
`generated-zil/woh-state-ids.json` records local state values. The compiled story
and sidecar are in `libzvm/build/`. The resource pipeline validates every scene
against these values and the compiled ZIL object symbols. See the
[asset guide](../../assets/README.md) for the complete scene catalog.

Run the room-state and state-reporting unittest suites to verify recognition,
controlled boolean partitions and normal-play house walkthroughs. The application
bundle is `app/build/WestOfHouse/`; deploy its executable and archive together.
