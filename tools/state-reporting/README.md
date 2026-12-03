# ZIL state reporting

The story computes its own `(HERE, WOH-STATE)` pair before normal command input.
The application reads the two globals with the public `zvm_global()` API
and selects the matching scene. The VM core has no dictionary, symbol lookup or reporting hook.

## Build and play

From the repository root, using Python 3 with PyYAML, the installed `tools/zilf`
and `tools/zapf`, and the existing exported KonaOS SDK:

```sh
make -C libzvm story
make -C app
```

The delivery bundle is:

| File under `libzvm/build/` | Purpose |
| --- | --- |
| `ZORK1.Z3` | V3 story with room/state reporting |
| `ZORK1.WOH` | Matching compiled global bindings |
| `ZORK1.bindings.json` | Build-time indices and SHA256 identities |
| `STATE-SHA256SUMS` | Checksums for the story and sidecar |

The application packages the story in `app/build/WestOfHouse/WOH.KPR`;
`app/tools/prepare.py` validates the sidecar and generates binding headers.
The deployment executable is `app/build/WestOfHouse/woh.exe`.

`build_story.py` stages source copies under `build/state-reporting/`, runs the
existing ZILf/ZAPF tools, and fixes the assembler serial for reproducibility.
It leaves `vendor/infocom-zork1/COMPILED/zork1.z3` untouched. Compiler logs,
emitted assembly and source/tool hashes remain beside each built story.

```sh
python3 tools/state-reporting/build_story.py
python3 tools/state-reporting/build_story.py --baseline
```

The baseline removes only this package's global/include and input-call changes
from staged copies, then uses the same compiler. It is the regression and cost
comparison story; the original historical binary is preserved separately.

## Generation and input boundary

`generate_states.py` consumes `generated-room-states/room-states.yaml`. It emits
`generated-zil/woh-states.zil` and `woh-state-ids.json`. IDs are room-local:
zero means unknown/incomplete; ready states receive 1..N, with INITIAL first,
then symbolic state ID order. Ordering the input YAML differently does not
change the result. IDs may change when the room's definitions change; deploy
future presentation assets with their matching generated mapping.

The resolver supports all 110 rooms with 205 image states. It resets `WOH-STATE` to
zero on every invocation and uses native ZIL conditions. Sandy Cave and Maintenance Room have explicit source-proven input domains; values outside those domains return state 0. Ready predicates are validated for coverage,
overlap and supported observations before code generation. No YAML is loaded
by the target application.

`WOH-READ` calls `WOH-UPDATE-STATE`, then the original `READ`. Both PARSER's
normal command read in `gparser.zil` and Loud Room's separate command loop in
`1actions.zil` call this shared routine. The latter change was explicitly
approved. Ordinary turns finish gameplay and scheduled events before reaching
the next parser read. Clarification reads that return through PARSER use the
same path. Separate yes/no and end-of-game reads use the cached pair; no resolver runs
at those confirmation reads.

`WOH-STATE` is appended after the game's globals, preserving the first three
V3 status globals. The generated resolver writes only `WOH-STATE`, produces
no text and invokes no gameplay actions.

## Compiled bindings

`bindings.py` reads ZILf's actual `zork1_data.zap` `.GVAR` declaration order.
ZAP allocates machine variables from 16; the public VM API takes their zero-based
global-table indices. Neither index is guessed or embedded in application source.
Recompiling regenerates bindings, including when global allocation changes.

The 70-byte sidecar contains `WOH1`, one byte for each index, and the exact
64-byte immutable story header. `app/tools/prepare.py` rejects missing,
invalid or mismatched metadata before generating the application's bindings.
The JSON/SHA256 manifests identify the complete generated files.

## Verification

```sh
make -C libzvm test-state-reporting
make -C libzvm test
python3 app/tools/run_target.py --mode all
```

The application's target runner uses the SDK/MAME executable and plugin to
exercise the packaged game. Its paths and prerequisites are documented in the
[application guide](../../app/README.md#checks).

The host tests compile real stories and run the unchanged C VM. Global-dependent
and Dam combinations use controlled fixtures via public memory writes, including
consistent object links; these are not a complete winning walkthrough. See
[acceptance results](ACCEPTANCE.md) for measured evidence and limits.
