# West of House

Build the story with `make -C libzvm story`, then build for Zephyr-80 with `make -C app` from the repository root. The deployment directory is:

```
app/build/WestOfHouse/
  woh.exe
  WOH.KPR
  SHA256SUMS
```

Put `woh.exe` in `/bin` and `WOH.KPR` in the game's document directory.
From `/games/kona`, run `woh`; it opens `WOH.KPR` in the inherited CWD.
Or run `woh /games/kona/WOH.KPR`. No loose story/images/hotspot files are needed.
The SDK's copies under `build/target/` are build intermediates.

WOH displays the archived full-screen YJK title until any key is pressed.
It then starts the archived `.z3` story and selects complete 256×159 YJK+YAE scenes
and WHT1 hotspot/menu payloads by the exact numeric `(room,state)` pair.
The pack contains 205 reviewed scene/state pairs across 110 rooms. Dark scenes
have no visible-object hotspots. Title, story and background music are packaged
with the scenes. Missing pairs retain keyboard play with a blank scene.
The text panel has five rows, eight pages of history, and the existing editor.
Mouse menus contain one to three authored actions; the normal Zork parser
receives the selected full command. Ctrl-Q exits the application.

See [asset organization and maintenance](../assets/README.md) for catalog ownership,
conversion, hotspot editing and KRES inspection.
The build uses the KonaOS dev kit release pinned in [sdk.mk](../sdk.mk). The
dev container provides it; `python3 tools/sdk.py` downloads it elsewhere. Set
`KOS_SDK_ROOT` for another installation of the same version. The build checks
the SDK version and startup object. The VM archive is `libzvm/build/lib/libzvm.lib`, with
assembly objects under `libzvm/build/target/libzvm/`; host fixtures live under
`libzvm/build/host/`. The application
preloads the complete story into 8 KiB mappable RAM objects. Its streaming VM
execution path and output callbacks stay resident while story RAM is mapped;
valid page views use direct Z80 pointer accesses without copying story blocks.
The mapping is restored on each return to the application. See
[mapped story memory](../libzvm/docs/mapped-story.md) and
[streaming interpreter](../libzvm/docs/compact-core.md).

## Checks

```sh
make -C app test
python3 -m unittest discover -s tools/assets -p 'test_*.py'
python3 -m unittest discover -s tools/scene-hotspots -p 'test_*.py'
python3 tools/assets/asset.py validate
python3 app/tools/run_target.py --mode all
```

The emulator run opens a window and supplies ordinary USB input for the title,
editor, menus, movement and state changes. Acceptance telemetry reads SRAM;
it does not change VM globals. Target captures stay under `app/build/`.
