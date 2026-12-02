# Complete artwork package and preload handoff

All 110 rooms and 205 image states are bound and packaged, with no blocked rooms. Existing artwork and unrelated resource declarations are preserved. The completion collection now selects 43 pairs beyond the earlier 162-pair package.

Sandy Cave state 1 is restored to the original concealed-scarab image. State 6 shows the scarab unearthed inside the deepest hole only after discovery while it is visible and still in the room. See `../sandy-scarab-correction-20261201/review.md` and its six-view RGB/YAE/original review sheets. The earlier scarab-on-undug-floor revision is superseded and excluded.

Deploy `app/build/WestOfHouse/woh.exe` and `WOH.KPR` together with `SHA256SUMS`. The SDK verified and unpacked all 413 payloads byte-for-byte and validated the executable and placement. No tests or gameplay were run during this correction; the earlier 30 extractor / 19 story results predate the added scarab state. Current structural checks prove a complete, disjoint source-domain partition and consistent mappings, resource hashes and WHT1 identity.

`tools/scene-images/automation/queue.json` exposes `/preload` with all 110 room ranks, 205 exact assets, state priorities, possible-neighbor lists and the existing seeded geographic walk. The current story-reported pair always takes precedence. Consumers need no story interpretation.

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
