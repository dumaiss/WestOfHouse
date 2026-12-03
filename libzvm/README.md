# libzvm

A statically linked Z-machine V3 interpreter for KonaOS/SDCC Z80, with a
host-buildable C core. The original story supplies all game logic. The library
owns no filesystem, terminal, TUI, XMEM mapper or allocation policy.

## Start here

- [Embedding guide](docs/embedding.md): lifecycle, memory ownership, callbacks and execution.
- [Public API](include/zvm.h): types, limits and function contracts.
- [Architecture](docs/architecture.md): module responsibilities and execution flow.
- [Contributor guide](CONTRIBUTING.md): development conventions and verification commands.
- [Milestone status](docs/implementation-plan.md): completed work and remaining scope.

## Build

Run from this directory. The target library requires SDCC's `sdasz80` and
`sdar`, Python 3 and KonaOS SDK 0.2.0 ABI 1 for Mk2. A C99 compiler runs the
host fixtures. The default SDK path is
`../../ZephyrOS/build-mk2/sys/kos-sdk-0.2.0-mk2`; override `KOS_SDK_ROOT` for
another installation. The build checks the SDK version and Mk2 startup object
and rejects other `KOS_BOARD` values.

```sh
make
make library KOS_SDK_ROOT=/path/to/mk2-sdk
make help
```

The production archive is `build/lib/libzvm.lib`. Its four assembly members
are built under `build/target/libzvm/`. The target uses `src/z80/`; the C core
is the host oracle. Host binaries live under `build/host/`. Cache fixtures use
four dynamic and four static pages. The application uses its mapped-story
backend, with a 768-byte native stack and the placement declared in
[app/Makefile](../app/Makefile).

## Verification

Cache tests reuse the platform reader implementation from
`../../ZephyrOS/user/sdk/src/reader_full.c`; override `KOS_READER_FULL_SOURCE`
when that source is elsewhere.

```sh
make test-cache              # Host cache boundaries and backend failures
make test                    # Host VM fixtures and target archive
make test-compact            # Streaming/reference C comparison and Z80 fetch
make test-state-reporting    # Compiled-story state and regression tests
```

`test-compact` accepts `ZORK_STORY=/path/to/story.z3` for its story fixture.
`make clean` removes the entire library `build/` directory, including generated
stories and host executables. Target integration belongs to the
[application checks](../app/README.md#checks).

## Story state reporting

```sh
make story
make story-baseline
```

`story` builds `build/ZORK1.Z3`, its matching `build/ZORK1.WOH` global bindings,
`build/ZORK1.bindings.json` and `build/STATE-SHA256SUMS`. The story computes
room-local state IDs from the ready dictionary definitions; incomplete rooms
report zero. The application packages the story and uses compiler-generated
bindings with the public VM API. `story-baseline` builds a comparison story
under the repository's `build/state-reporting/baseline/`.
See the [pipeline documentation](../tools/state-reporting/README.md).

## Status and evidence

M1–M3 and M3.5 are implemented. Save/restore persistence and complete restart
remain future work. See [M3.5 acceptance](docs/m35-performance.md) for measured
resources and limitations, and [the cache assembly contract](docs/m35-cache-asm.md)
for its private ABI. Historical reports describe the versions measured; their
archived evidence is retained under [docs/m35-data](docs/m35-data/README.md).

The [streaming core](docs/compact-core.md) uses the existing
library API and supports resident execution with a host-managed story mapping.
