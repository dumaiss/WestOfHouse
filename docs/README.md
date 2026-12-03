# Developer documentation

- [Source-facts extraction](SCENE-EXTRACTOR.md): read-only ZIL analysis, schema and
  command-line usage. Generated facts live in `build/assets/facts`.
- [Asset maintenance](../assets/README.md): explicit selection, scene ownership,
  image/hotspot review, native media and the verified resource build.
- [Room/state recognition](../tools/room-state-extractor/README.md): static
  recognition dictionary and source validation.
- [State reporting](../tools/state-reporting/README.md): compiled story globals,
  sidecar bindings and generated local state IDs.
- [Application build and deployment](../app/README.md): Mk2 executable and KRES
  bundle, mapped story, host checks and target runner.
- [Interpreter](../libzvm/README.md): target assembly core and live host C oracle.

The story owns game rules and parser decisions. Assets describe complete room
presentations and suggest ordinary parser commands. Runtime scene selection uses
only the compiled room and local state, not another copy of world logic.

Source scene images are RGB 256x159 and compile to optimized YJK+YAE. The title
uses full-screen YJK. KRES holds flat opaque keys; source directory structure is
for developers and agents and does not define a runtime filesystem hierarchy.
