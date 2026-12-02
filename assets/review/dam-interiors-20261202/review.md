# Dam interiors artwork review — 2026-12-02

Three presentations are approved under the standing user instruction to treat generated artwork in this goal as approved. No package or shared mapping was changed. The room-state bindings remain null until the code agent supplies authoritative state IDs.

## Coverage

- DAM-LOBBY: one fixed, own-ONBIT lit waiting room. It shows north/east private doorway plaques without readable lettering and the south opening over the top of the dam. The accepted image has benches and a simple lobby table; portable matchbook/guidebook props do not add image states.
- MAINTENANCE-ROOM: independent dry INITIAL plus pure black when final LIT is false. The dry view shows exactly four colored buttons (blue, yellow, brown, red), west and south doors, and no water.

The first lobby generation included windows, lamps and planters. A targeted edit removed them; only the edited image is selected. Both rooms share the dam facility's concrete/stone palette. The lobby's left/right doorway mapping and maintenance door placement are artistic camera choices since the source states destinations without fixing a viewing orientation.

## Interactions and conversion

The Lobby JSON has separate north, east and south targets. The dry Maintenance JSON has four button targets and two doors; button commands cite the source PUSH syntax and BUTTON-F handler. Dark JSON/WHT1 is empty. JSON passes schema validation and WHT1 decodes for rooms 154/199 with null state. Host-decoded YJK+YAE mode 3 previews are 256x159; hashes, crops, encoder version and conversion metrics are in the source metadata.

## Deliberately pending

Maintenance active-leak water-height variants and plugged-leak retained-water art are not included. The code agent still needs to derive prompt-time water bands; the user decision between generalized retained water and precise prior-depth history remains open. No dry image is used to represent a flooded condition. The queue's resources hash remains stale because of concurrent code changes; this batch did not touch that file or queue.
