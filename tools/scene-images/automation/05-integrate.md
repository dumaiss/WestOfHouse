# Approved-batch integration prompt

Execute only when the user explicitly requests integration/packaging of the
reviewed artwork. Read `assets/README.md` and inspect the repository's current
resource builder first. Preserve other agents' changes, especially music.

1. Confirm approval covers the selected pairs and verify selected image,
   observation, crop, source and mapping hashes. Prepare a concrete mapping
   from each pair to its source PNG, specification, conversion recipe, hotspot
   JSON and expected native-image/WHT1 hashes.
2. Inspect collection support in `tools/resources/build.py`. Its current
   completion adapter is specific to White House. For another collection, add
   proper parameterized source/observation validation under authorized scope,
   preserving existing collection contracts. Do not relabel another batch as
   White House, disable provenance checks or silently replace its source files.
3. Merge scene/hotspot entries into `assets/manifests/resources.json`. Keep
   `room-N-state-S.img` / `.wht` associations, all existing approved scenes,
   music resources, the title and the matching story. Do not replace the entire
   manifest with a stale batch snapshot. Compile reviewed JSON into runtime WHT1
   and encode the selected crops using the existing SDK tools.
4. Ensure story and compiled bindings match the authoritative runtime mapping.
   Rebuild story inputs deliberately if required; coordinate shared build
   directories with concurrent work. Rebuild the executable and resource archive
   together using the normal app build, since the embedded story binding and
   scene lookup must match the archive. Use SDK `kres`, not a custom container.
5. Inspect executable placement, resident/data/stack reservations, veneer count
   and resource-table bounds. More scene-name constants can exceed resident
   capacity. Resolve actual limits without reducing VM caches, removing music
   or introducing manual banking. Request a decision if a larger architectural
   change is needed. Do not modify the OS to accommodate artwork.
6. Require archive verification/unpack byte comparison and SDK executable pack
   validation. Compare packaged image/WHT1/story/music bytes against selected
   source identities. Run tests or target/emulator checks only if requested;
   accurately report which checks were performed.

Deliver the canonical `app/build/WestOfHouse/woh.exe`, `WOH.KPR` and checksums.
Update packaging evidence and selection status. Clearly tell the user to deploy
the matching executable and archive together; the application finds the archive
in the CWD. Keep source PNGs, prompts, observations and review artifacts outside
the runtime archive unless its contract explicitly requires them.
