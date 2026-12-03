# Asset tools

Run `python3 tools/assets/asset.py --help` from the repository root.
The [asset guide](../../assets/README.md) defines ownership and editing workflows.

- `catalog.py` validates explicit selection, source review, story identities,
  paths, recipes and preload references. Schemas are under `schemas/`.
- `build.py` uses the installed SDK KIMG and KRES tools and the independent WHT1
  codec. It writes generated files to `build/assets` and the application archive
  to `app/build/WestOfHouse`. It contains no illustration-generation service.
- `asset.py` provides list, inspect, validate, review, explicit approval, build,
  dependency-aware removal dry-run and generated-output cleanup.

Tests exercise malformed declarations, complete selection, review invalidation,
geometry, preload order, native formats, archive extraction and deterministic
incremental builds. Run `python3 -m unittest discover -s tools/assets -v` after
building the story and application.
