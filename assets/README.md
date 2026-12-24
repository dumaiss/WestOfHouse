# Assets

The game selects 205 scene/state pairs across 110 rooms. Each pair has an image
and a hotspot table; story, title and background music complete the 413-resource
selection. The archive also contains the generated `scenes.tbl` lookup table.

## Ownership

```
assets/
  catalog/
    game.json                 Explicit scene IDs and title/music/story records
    recipes.json              Shared image encoding and native-copy recipes
    preload.json              Room/state order, prefetch and endgame policy
  source/
    scenes/room-R/
      room.json               Shared room description and artistic context
      state-S/
        asset.json            Identity, inputs, recipe and reviewed input hashes
        image.png             Exact RGB 256x159 conversion input
        original.png          Selected original illustration
        reference.png         Annotated PNG, only when distinct from image.png
        hotspots.json         Editable rectangles, labels and parser commands
        specification.json    State presentation and artistic constraints
        brief.md              Editable illustration brief
        provenance.json       Origin, source grounding and localization rationale
    shared/                   Inputs explicitly shared by scene records
    style/                    World style guide and continuity constraints
    ui/title/                 Original PNG and authoritative native title IMG
    music/background/         Authoritative playback PCM and 16 kHz master
    story/asset.json           References to the existing story build
```

`asset.json` paths are relative to its folder and must stay inside
`assets/source`. Shared inputs use explicit relative paths. Shared images never
merge scene identities or hotspot tables. KRES keys remain flat and
case-sensitive: `room-R-state-S.img` and `.wht`.

The story owns room/state IDs. `generated-room-states/room-states.yaml`, its
state-reporting generator and the compiled ZIL object symbols establish those
identities; asset metadata cannot invent another state or assign state zero.

`game.json` owns selection only. Scene records own input paths and review;
`hotspots.json` owns geometry and menus; the specification and brief describe
the intended appearance; provenance explains origin and source grounding.
Preload policy owns order and deferred scenes. Native hashes, sizes, aliases,
archive declarations and validation reports are generated under `build/assets`.

## Build and inspect

Use the dev container, which has everything these commands need. Elsewhere, use
Python 3.12+ and first install the Python packages and the pinned SDK:

```sh
python3 -m pip install -r tools/assets/requirements.txt
python3 tools/sdk.py
```

```sh
make -C libzvm story
python3 tools/assets/asset.py list --json
python3 tools/assets/asset.py inspect room-180-state-1
python3 tools/assets/asset.py validate
make -C app
python3 tools/assets/asset.py review room-180-state-1
```

`build/assets/runtime` contains generated native scenes, hotspots, story, title
and music. Previews, resource declarations, fingerprints and validation reports
are beside it. Application binding headers stay in `app/build/assets`. The
complete deployment is `app/build/WestOfHouse/{woh.exe,WOH.KPR,SHA256SUMS}`.

Normal builds never generate illustrations, regenerate annotations or overwrite
authored inputs. They compile the reviewed RGB pixels using the shared BOX /
optimized YJK+YAE recipe, serialize annotations and verify every extracted KRES
payload. A second unchanged build preserves output bytes and modification times.

The title's `title.img` and music's `playback-11025.pcm` are authoritative native
inputs. Their exact original conversion recipes are not established. Preserve
both the title PNG and music master; changing those alone does not rebuild the
native input. Native replacement requires conversion, playback review and
updated approval hashes. The master is not an orphan playback resource.

## Add an asset

1. Establish the room/state in the story's existing recognition dictionary and
   rebuild the story. Use its compiled room number and assigned local state.
2. Create the corresponding `source/scenes/room-R/state-S` folder, following the
   scene and hotspot schemas under `schemas/`. Supply the selected original,
   final RGB 256x159 input, current brief/specification and provenance. Record
   uncertainty explicitly; do not fabricate invisible objects or rectangles.
3. Author hotspots against the final pixels. Add the scene ID to `game.json`
   and the room/state and prefetch references to `preload.json`. The validator
   requires complete coverage of the story's assigned states.
4. Inspect the image and annotated review preview, confirm parser commands in
   normal play, and record review with `approve` as described below. Build and
   test the complete archive before deployment.

## Modify an asset

Edit the local image, original, brief, specification or annotations. A change to
any reviewed input makes validation fail until reviewed again. If pixels change,
review every rectangle and action against the new image. Set `reference` to the
new coordinate PNG in the scene record; normally both `image` and `reference`
name `image.png`. A separate reference preserves the exact annotated PNG hash
embedded in WHT1 when image conversion and reviewed PNG files differ.

```sh
python3 tools/assets/asset.py review room-180-state-1
python3 tools/assets/asset.py approve room-180-state-1 --reviewer 'Name' --note 'Image, rectangles and commands inspected'
python3 tools/assets/asset.py validate
make -C app
```

`approve` records supplied human/agent review; it does not perform visual review.
Do not use it merely to suppress a hash failure. All authored input hashes belong
in the record's approval, rather than in a second immutable collection manifest.
Use the aliases `title` and `music` with `inspect`, `review` and `approve` for
native inputs; approval records the same explicit review and input hashes. The
`story` alias is inspected through its build references. Style and shared room guidance are authored context, not generated data.

Rectangles are `[x,y,width,height]`, half-open, in final 256x159 coordinates.
The smallest region wins; authored order breaks equal-area ties. Multiple
rectangles may refer to the same parser object. Labels/actions obey WHT1 bounds:
at most 12 regions, 1–3 actions, 8-byte action labels, 80-byte lowercase commands.
Commands are ordinary parser input; the asset pipeline does not implement game
logic. Dark scenes can have empty hotspot arrays.

## Remove an asset

```sh
python3 tools/assets/asset.py remove room-180-state-1 --dry-run
```

The report identifies story/state, catalog, preload and shared-input dependencies.
Resolve those first; remove the scene folder only when the story no longer
assigns that state. Remove incoming prefetch references and selection together.
Do not delete shared inputs while another record uses them. Run `make -C app
clean` before rebuilding a reduced selection so stale generated files cannot
mask omissions. No command automatically changes story logic or deletes sources.

## Checks and cleaning

```sh
make -C app test test-mapped-story
python3 -m unittest discover -s tools/assets -v
python3 -m unittest discover -s tools/scene-hotspots -v
python3 tools/scene-hotspots/check_parser.py
python3 -m unittest discover -s tools/state-reporting -v
make -C app clean
```

`app clean` removes app output and `build/assets`; `asset.py clean` removes only
`build/assets`. `libzvm clean` removes library/story delivery output. Rebuild the
story before a fresh application build. Source-facts analysis is optional:
`python3 tools/scene-extractor/extract_scenes.py --output-dir build/assets/facts`.
It never overwrites the authored asset records.

For archived origin paths in provenance, `git:TAG:path` denotes source history,
not a live filesystem dependency. The complete pre-maintenance source and asset
snapshot is `woh-pre-asset-cleanup`; use `git show TAG:path` to recover any origin
record or selected/rejected illustration. Current builds use only this tree's
catalog and source inputs.
