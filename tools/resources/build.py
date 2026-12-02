#!/usr/bin/env python3
"""Validate/build explicitly declared WOH resources using the installed SDK.

No image generation. Runtime names are KRES opaque keys from resources.json.
Conversions are content-addressed by their inputs, settings and SDK encoder.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/scene-hotspots'))
from codec import encode, decode
from validate import validate_scene
from generate import arguments as hotspot_arguments


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_changed(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)


def local(path, category=None):
    result = (ROOT / path).resolve()
    base = ROOT / category if category else ROOT
    if not result.is_relative_to(base.resolve()):
        raise ValueError('Path outside ' + str(base) + ': ' + path)
    return result


def kimg_header(path):
    data = path.read_bytes()
    if len(data) < 16:
        raise ValueError('Truncated KIMG: ' + str(path))
    magic, version, mode, flags, palette, w, h, n = struct.unpack_from('<4sBBBBHHI', data)
    if (magic != b'KIMG' or version != 1 or mode not in (0, 1, 2, 3) or flags or
            palette > 16 or not w or not h or (mode not in (0, 3) and palette) or
            (mode == 0 and w % 2) or (mode in (2, 3) and w % 4) or
            n != w * h // (2 if mode == 0 else 1) or len(data) != 16 + 3 * palette + n):
        raise ValueError('Invalid KIMG: ' + str(path))
    return mode, w, h


def pcm_header(path):
    """The KPCM v1 header libsnd's player accepts: mono 8-bit, codec u8 or
    dpcm4, 4-24 kHz, the payload inside the file."""
    data = path.read_bytes()
    if len(data) < 512:
        raise ValueError('Truncated PCM: ' + str(path))
    (magic, version, codec, channels, bits, rate, samples, payload,
     offset, size) = struct.unpack_from('<4sBBBBIIIIH', data)
    if (magic != b'KPCM' or version != 1 or codec not in (0, 1) or
            channels != 1 or bits != 8 or not 4000 <= rate <= 24000 or
            offset != 512 or size != 512 or (codec == 0 and payload != samples) or
            len(data) < 512 + payload or b'\0' not in data[32:96]):
        raise ValueError('Invalid PCM: ' + str(path))
    return codec, rate, samples


def declaration(manifest):
    """Validate selection before generating or staging anything."""
    if manifest.get('schema') != 'woh_resources_v1':
        raise ValueError('Unsupported resource manifest')
    names, paths, pairs = set(), set(), {'scene': {}, 'hotspots': {}}
    for row in manifest['resources']:
        name, kind = row['id'], row['type']
        if (not name or len(name.encode('ascii')) > 48 or '/' in name or '\\' in name or
                name in ('.', '..') or name in names):
            raise ValueError('Invalid/duplicate KRES name: ' + name)
        names.add(name)
        if kind not in ('story', 'scene', 'hotspots', 'ui', 'music'):
            raise ValueError('Unsupported resource type: ' + kind)
        path = local(row['path'], 'assets/runtime')
        suffix = {'story': '.z3', 'hotspots': '.wht', 'music': '.pcm'}.get(kind, '.img')
        if path.suffix.lower() != suffix or path in paths:
            raise ValueError('Duplicate/unexpected runtime file: ' + row['path'])
        paths.add(path)
        local(row['source'], 'assets/source' if kind not in ('story', 'music') else None)
        if not local(row['source']).is_file():
            raise ValueError('Missing source: ' + row['source'])
        if kind in pairs:
            pair = row['room'], row['state']
            if (not all(isinstance(n, int) and 0 < n < 65535 for n in pair) or pair in pairs[kind]):
                raise ValueError('Invalid/duplicate room-state mapping: ' + str(pair))
            pairs[kind][pair] = row
    if len([r for r in manifest['resources'] if r['type']=='ui' and r.get('role')=='title']) != 1:
        raise ValueError('Exactly one title resource is required')
    if len([r for r in manifest['resources'] if r['type'] == 'story']) != 1:
        raise ValueError('Exactly one story resource is required')
    if len([r for r in manifest['resources'] if r['type'] == 'music']) > 1:
        raise ValueError('At most one music resource is allowed')
    if pairs['scene'].keys() != pairs['hotspots'].keys():
        raise ValueError('Scene/hotspot pair sets differ')
    authority = read(ROOT / 'assets/source/art-direction/manifest.json')
    known = {(r['runtime_room'], s['runtime_state']) for r in authority['rooms'] for s in r['states']}
    for pair, scene in pairs['scene'].items():
        hot = pairs['hotspots'][pair]
        key = 'room-%d-state-%d' % pair
        if (pair not in known or scene['id'] != key + '.img' or hot['id'] != key + '.wht' or
                scene['hotspots'] != hot['id'] or hot['image'] != scene['id']):
            raise ValueError('Scene/hotspot lookup association differs: ' + key)
        spec = read(local(scene['specification'], 'assets/source/art-direction'))
        if (spec['runtime_room'], spec['runtime_state']) != pair:
            raise ValueError('State specification differs: ' + key)
    collection = manifest.get('scene_collection')
    pilot = read(local(collection, 'assets/source') if collection else ROOT / 'assets/source/white-house/manifest.json')
    completed = pilot.get('schema') == 'woh_white_house_completion_v1'
    expected = {(r['runtime_room'], r['runtime_state']) for r in pilot['records']
                if completed or r['binding'] == 'mapped'}
    selected = {r['asset_key']: (r, 'white-house') for r in pilot['records']}
    package_records = {}
    for collection_path in manifest.get('additional_scene_collections', []):
        collection_data = read(local(collection_path, 'assets/source'))
        if collection_data.get('schema') != 'woh_approved_scene_package_v1':
            raise ValueError('Unsupported additional scene collection: ' + collection_path)
        for record in collection_data['records']:
            key = record['asset_key']
            pair = (record['room'], record['state'])
            if (record.get('approval') != 'approved' or key in selected or
                    key != 'room-%d-state-%d' % pair):
                raise ValueError('Invalid or duplicate approved package selection: ' + key)
            expected.add(pair)
            package_records[key] = record
            selected[key] = (record, 'approved-package')
    for row in pairs['scene'].values():
        pair = (row['room'], row['state'])
        selected_record=selected.get(row['id'][:-4])
        record, collection_kind = selected_record if selected_record else (None, None)
        if row.get('size') != [256,159] or row.get('mode') != 'yae' or row.get('yjk_quality') != 'optimized' or row.get('resample') != 'box':
            raise ValueError('Unsupported scene conversion recipe: '+row['id'])
        if record and collection_kind == 'white-house':
            approved=(ROOT/record['original'] if completed else ROOT/'assets/source/white-house'/record['original']).resolve()
            if local(row['source'])!=approved or row['crop_box']!=record['crop_box']:
                raise ValueError('Scene crop/source differs from hotspot coordinate reference: '+row['id'])
            if completed and sha(approved) != record['original_sha256']:
                raise ValueError('Approved scene source changed: ' + row['id'])
        elif record and collection_kind == 'approved-package':
            approved = local(record['source'], 'assets/source')
            mismatches = []
            if local(row['source']) != approved: mismatches.append('source path')
            if row['crop_box'] != record['crop_box']: mismatches.append('crop')
            if row['specification'] != record['specification']: mismatches.append('specification')
            if sha(approved) != record['source_sha256']: mismatches.append('source hash')
            if pairs['hotspots'][pair]['source'] != record['hotspot_json']: mismatches.append('hotspot path (' + repr(pairs['hotspots'][pair]['source']) + ' != ' + repr(record['hotspot_json']) + ')')
            if sha(local(record['hotspot_json'], 'assets/source')) != record['hotspot_sha256']: mismatches.append('hotspot hash')
            if mismatches:
                raise ValueError('Approved package provenance differs (' + ', '.join(mismatches) + '): ' + row['id'])
            if (record['specification_sha256'] != sha(local(record['specification'], 'assets/source/art-direction')) or
                    record['rgb_preview_sha256'] != sha(local(record['rgb_preview'], 'assets'))):
                raise ValueError('Approved package specification/preview changed: ' + row['id'])
            if record.get('render_source'):
                render_source = local(record['render_source'], 'assets')
                if (row.get('render_source') != record['render_source'] or
                        row.get('render_crop_box') != record.get('render_crop_box') or
                        sha(render_source) != record.get('render_source_sha256')):
                    raise ValueError('Approved preview render input changed: ' + row['id'])
                from PIL import Image
                with Image.open(render_source) as preview:
                    if preview.size != (256, 159) or preview.mode not in ('RGB', 'RGBA') or record['render_crop_box'] != [0, 0, 256, 159]:
                        raise ValueError('Invalid approved preview render input: ' + row['id'])
            if record.get('observations'):
                if sha(local(record['observations'], 'assets/source')) != record['observations_sha256']:
                    raise ValueError('Approved package observations changed: ' + row['id'])
        elif completed:
            raise ValueError('Scene absent from approved collection: ' + row['id'])
    if package_records and {(r['room'], r['state']) for r in package_records.values()} - pairs['scene'].keys():
        raise ValueError('An approved additional collection pair is not declared in resources')
    if not expected <= pairs['scene'].keys():
        raise ValueError('Missing mapped pilot scene')
    for p in manifest['unbound_concepts']:
        if read(local(p))['state'] is not None:
            raise ValueError('Concept unexpectedly acquired a runtime state')
    extras = {p.resolve() for p in (ROOT / 'assets/runtime').rglob('*') if p.is_file()} - paths
    # The music's 16 kHz master (<id>-16k.pcm) stays beside the packed stream.
    extras -= {(ROOT / r['path']).with_name(Path(r['path']).stem + '-16k.pcm').resolve()
               for r in manifest['resources'] if r['type'] == 'music'}
    if extras:
        raise ValueError('Orphan/unexpected runtime files: ' + ', '.join(str(p.relative_to(ROOT)) for p in extras))
    return pairs


def completion_validator(manifest):
    """Reuse the reviewed collection's source/vision grounding for new rooms.

    The original pilot validator has a deliberately narrower room/menu policy.
    Completion tables use their own saved observations and the same WHT1 format.
    Both paths reject changes to reviewed geometry, commands and provenance.
    """
    if not manifest.get('scene_collection') and not manifest.get('additional_scene_collections'):
        return None
    import jsonschema
    schema = read(ROOT/'schemas/scene-hotspots-v1.schema.json')
    checks = {}
    if manifest.get('scene_collection'):
        collection = read(local(manifest['scene_collection'], 'assets/source'))
        if collection.get('schema') != 'woh_white_house_completion_v1':
            raise ValueError('Unsupported selected scene collection')
        path = ROOT/'tools/scene-images/build_white_house_completion.py'
        spec = importlib.util.spec_from_file_location('woh_completion', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        observations_path = local(manifest['scene_collection']).parent/'observations.json'
        observations = read(observations_path)
        records = {r['asset_key']: r for r in collection['records']}
        source = module.Source(ROOT/'vendor/infocom-zork1')
        for key, record in records.items():
            def check_white_house(scene, key=key, record=record):
                if scene.get('asset_key') != key:
                    return
                jsonschema.validate(scene, schema)
                expected = module.hotspot_scene(record, observations['scenes'][key], source, observations_path)
                if scene != expected:
                    raise ValueError('Hotspots differ from reviewed source/vision observations: ' + key)
            checks[key] = check_white_house
    for collection_path in manifest.get('additional_scene_collections', []):
        collection = read(local(collection_path, 'assets/source'))
        if collection.get('schema') != 'woh_approved_scene_package_v1':
            raise ValueError('Unsupported additional scene collection: ' + collection_path)
        for record in collection['records']:
            key = record['asset_key']
            source_path = local(record['hotspot_json'], 'assets/source')
            if sha(source_path) != record['hotspot_sha256']:
                raise ValueError('Approved hotspot source changed: ' + key)
            reviewed = read(source_path)
            def check_approved(scene, key=key, record=record, reviewed=reviewed):
                if scene.get('asset_key') != key:
                    return
                # Older reviewed batches contain additive provenance keys that
                # predate the current JSON Schema's closed provenance object.
                # WHT1 encoding and the strict package identity checks below
                # validate every runtime-consumed field without discarding them.
                encode(scene)
                if scene != reviewed:
                    raise ValueError('Hotspots differ from approved package source: ' + key)
                image = scene.get('image', {})
                if (scene.get('binding') != 'mapped' or
                        (scene.get('room'), scene.get('state')) != (record['room'], record['state']) or
                        image.get('original_path') != record['source'] or
                        image.get('original_sha256') != record['source_sha256'] or
                        image.get('crop_box') != record['crop_box'] or
                        image.get('path') != record['rgb_preview'] or
                        image.get('sha256') != record['rgb_preview_sha256']):
                    raise ValueError('Approved hotspot source/image association differs: ' + key)
                localization = scene.get('localization', {})
                if record.get('observations'):
                    if (localization.get('observations') != record['observations'] or
                            (localization.get('observations_sha256') and
                             localization['observations_sha256'] != record['observations_sha256'])):
                        raise ValueError('Approved hotspot observation link differs: ' + key)
            checks[key] = check_approved

    def check(scene):
        key = scene.get('asset_key')
        if key not in checks:
            raise ValueError('Hotspots absent from an approved collection: ' + str(key))
        checks[key](scene)
    return check


def build_rows(manifest, sdk, build, rebuild):
    pairs = declaration(manifest)
    fingerprint_file = build / 'resource-inputs.json'
    previous = read(fingerprint_file) if fingerprint_file.exists() else {}
    fingerprints, changed = {}, []
    encoder = sdk / 'tools/kimg.py'
    spec = importlib.util.spec_from_file_location('woh_kimg', encoder)
    kimg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(kimg)
    from PIL import Image
    args = hotspot_arguments([])
    check_completion = completion_validator(manifest)
    for row in manifest['resources']:
        source, output = local(row['source']), local(row['path'])
        kind = row['type']
        render_source = local(row.get('render_source', row['source']))
        dependencies = {'source': sha(source), 'render_source': sha(render_source), 'recipe': row}
        if kind == 'scene':
            dependencies.update(encoder=sha(encoder), pillow=Image.__version__)
        fingerprint = hashlib.sha256(json.dumps(dependencies, sort_keys=True).encode()).hexdigest()
        if kind == 'hotspots':
            scene = read(source)
            if check_completion:
                check_completion(scene)
            else:
                errors, _ = validate_scene(scene, args)
                if errors:
                    raise ValueError(row['id'] + ': ' + '; '.join(errors))
            if (scene['room'], scene['state']) != (row['room'], row['state']):
                raise ValueError('Hotspot binding differs')
            data = encode(scene)
            if not output.exists() or output.read_bytes() != data:
                write_changed(output, data); changed.append(row['id'])
        elif kind == 'story':
            binding = local(row['bindings']).read_bytes()
            data = source.read_bytes()
            if len(binding) != 70 or binding[:4] != b'WOH1' or binding[6:] != data[:64] or data[0] != 3:
                raise ValueError('Story/bindings mismatch')
            if not output.exists() or output.read_bytes() != data:
                write_changed(output, data); changed.append(row['id'])
        elif kind == 'scene' and (rebuild or not output.exists() or previous.get(row['id']) != {'input': fingerprint, 'output': sha(output)}):
            # Use the recorded approved crop, never the converter's default crop.
            with Image.open(render_source) as image:
                box = row.get('render_crop_box', row['crop_box']) if row.get('render_source') else row['crop_box']
                if not (0 <= box[0] < box[2] <= image.width and 0 <= box[1] < box[3] <= image.height):
                    raise ValueError('Invalid approved crop')
                image = image.convert('RGB').crop(box).resize((256, 159), Image.Resampling.BOX)
                with tempfile.TemporaryDirectory() as temp:
                    png, result = Path(temp)/'crop.png', Path(temp)/'scene.img'
                    image.save(png)
                    kimg.convert(png, result, 'yae', (256, 159), resample='box', yjk_quality='optimized')
                    write_changed(output, result.read_bytes())
            changed.append(row['id'])
        elif kind == 'music':
            # A KonaOS PCM stream (libsnd snd_pcm_*), stored as converted by
            # the SDK's tools/pcmconv.py: the bytes are packed unchanged.
            data = source.read_bytes()
            if source != output and (not output.exists() or output.read_bytes() != data):
                write_changed(output, data); changed.append(row['id'])
        if not output.is_file():
            raise ValueError('Missing runtime resource: ' + row['path'])
        if kind == 'music':
            pcm_header(output)
        if kind in ('scene', 'ui'):
            mode, w, h = kimg_header(output)
            if kind == 'ui' and row.get('role')=='title' and (mode,w,h)!=(2,256,212):
                raise ValueError('Title must retain full-screen YJK format')
            if kind == 'scene' and (mode, w, h) != (3, 256, 159):
                raise ValueError('Scene must be YJK+YAE 256x159: ' + row['id'])
        if kind == 'hotspots':
            decode(output.read_bytes())
        fingerprints[row['id']] = {'input': fingerprint, 'output': sha(output)}
    write_changed(fingerprint_file, (json.dumps(fingerprints, indent=2) + '\n').encode())
    return pairs, changed


def generated_header(manifest, pairs, path):
    story = next(r['id'] for r in manifest['resources'] if r['type'] == 'story')
    title = next(r['id'] for r in manifest['resources'] if r.get('role') == 'title')
    bound = max(local(r['path']).stat().st_size for r in pairs['hotspots'].values())
    music = [r['id'] for r in manifest['resources'] if r['type'] == 'music']
    text = ('/* Generated from assets/manifests/resources.json; do not edit. */\n'
            '#ifndef WOH_RESOURCE_NAMES_H\n#define WOH_RESOURCE_NAMES_H\n'
            f'#define WOH_TITLE_RESOURCE "{title}"\n'
            f'#define WOH_STORY_RESOURCE "{story}"\n#define WOH_HOTSPOT_BYTES {bound}u\n'
            + (f'#define WOH_MUSIC_RESOURCE "{music[0]}"\n' if music else '') +
            f'#define WOH_SCENE_TABLE_RESOURCE "{SCENE_TABLE}"\n'
            '#endif\n')
    write_changed(path, text.encode())


SCENE_TABLE = 'scenes.tbl'
PRELOAD = ROOT / 'tools/scene-images/automation/queue.json'


def scene_table(pairs):
    """The game's scene table (WST1, little-endian), packed as SCENE_TABLE:
    game data only, no archive offsets, indices or sizes.  Header
    {"WST1", scenes u8, rooms u8, prefetch u16}; scene rows {room u8,
    state u8, image u8 (the first scene row with the same native image)},
    grouped by room in its asset_order; room rows by room number {room u8,
    first scene u8, states u8, prefetch count u8, prefetch offset u16};
    the prefetch lists (scene indices, endgame destinations last) from
    /preload of queue.json.  The resource name of a row is
    room-R-state-S.img (and .wht)."""
    plan = read(PRELOAD)['preload']
    assets = {a['asset_key']: a for a in plan['assets']}
    rooms = sorted(plan['rooms'], key=lambda r: r['runtime_room'])
    scenes, index, first_image = [], {}, {}
    for room in rooms:
        for key in room['asset_order']:
            a = assets[key]
            pair = (a['runtime_room'], a['runtime_state'])
            if pair not in pairs['scene'] or key != 'room-%d-state-%d' % pair:
                raise ValueError('Preload plan names an undeclared scene: ' + key)
            index[key] = len(scenes)
            image = first_image.setdefault(a['native_sha256'], len(scenes))
            scenes.append((pair[0], pair[1], image))
    if len(scenes) != len(pairs['scene']) or len(scenes) > 255 or len(rooms) > 255:
        raise ValueError('Preload plan and declared scenes differ')
    prefetch = b''
    rows = b''
    for room in rooms:
        order = [index[k] for k in room.get('prefetch_asset_order', [])]
        endgame = [assets[k]['defer_until_endgame'] for k in room.get('prefetch_asset_order', [])]
        if endgame != sorted(endgame):
            raise ValueError('Endgame prefetch not last: room %d' % room['runtime_room'])
        first = index[room['asset_order'][0]]
        if room['runtime_room'] > 255 or len(order) > 255:
            raise ValueError('Scene table field overflow: room %d' % room['runtime_room'])
        rows += struct.pack('<BBBBH', room['runtime_room'], first, len(room['asset_order']),
                            len(order), len(prefetch))
        prefetch += bytes(order)
    body = b''.join(struct.pack('<BBB', *s) for s in scenes)
    data = struct.pack('<4sBBH', b'WST1', len(scenes), len(rooms), len(prefetch)) + body + rows + prefetch
    if len(data) > 8192 - 1024:
        raise ValueError('Scene table exceeds its cache page')
    return data, scenes


def check_scene_table(data, scenes, names):
    """Every row of the packed table names a packed image and hotspot table."""
    magic, count, _, _ = struct.unpack_from('<4sBBH', data)
    if magic != b'WST1' or count != len(scenes):
        raise ValueError('Packed scene table differs')
    for room, state, image in scenes:
        key = 'room-%d-state-%d' % (room, state)
        if key + '.img' not in names or key + '.wht' not in names or scenes[image][2] != image:
            raise ValueError('Scene table row not in the archive: ' + key)


def pack(manifest, sdk, archive, build, table):
    tool = sdk / 'tools/kres'
    if not tool.is_file():
        raise ValueError('SDK tools/kres is missing; install the current SDK')
    # The packer walks its directory. This isolated staging dir contains only
    # the explicit manifest selection, with flat opaque names as filenames.
    with tempfile.TemporaryDirectory(dir=build) as temp:
        stage = Path(temp)/'stage'; stage.mkdir()
        for row in sorted(manifest['resources'], key=lambda r: r['id'].encode('ascii')):
            shutil.copyfile(local(row['path']), stage/row['id'])
        (stage/SCENE_TABLE).write_bytes(table[0])
        result = Path(temp)/'WOH.KPR'
        subprocess.run([str(tool), 'pack', str(stage), str(result)], check=True)
        subprocess.run([str(tool), 'verify', str(result)], check=True)
        listing = subprocess.check_output([str(tool), 'list', str(result)], text=True)
        # Check catalog selection and exact extracted payloads using the SDK.
        extracted = Path(temp)/'unpacked'
        subprocess.run([str(tool), 'unpack', str(result), str(extracted)], check=True)
        actual = {p.name for p in extracted.iterdir()}
        if actual != {r['id'] for r in manifest['resources']} | {SCENE_TABLE}:
            raise ValueError('KRES catalog differs from explicit selection')
        if (extracted/SCENE_TABLE).read_bytes() != table[0]:
            raise ValueError('KRES payload differs: ' + SCENE_TABLE)
        check_scene_table(table[0], table[1], actual)
        for row in manifest['resources']:
            if sha(extracted/row['id']) != sha(local(row['path'])):
                raise ValueError('KRES payload differs: ' + row['id'])
        write_changed(archive, result.read_bytes())
        write_changed(build/'resource-index.txt', listing.encode())
    return listing


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sdk', type=Path, default=ROOT.parent/'ZephyrOS/build-mk2/sys/kos-sdk-0.2.0-mk2')
    p.add_argument('--manifest', type=Path, default=ROOT/'assets/manifests/resources.json')
    p.add_argument('--build', type=Path, default=ROOT/'app/build/assets')
    p.add_argument('--archive', type=Path, default=ROOT/'app/build/WestOfHouse/WOH.KPR')
    p.add_argument('--rebuild-images', action='store_true')
    args = p.parse_args()
    args.sdk = args.sdk.resolve(); args.build.mkdir(parents=True, exist_ok=True)
    manifest = read(args.manifest)
    pairs, changed = build_rows(manifest, args.sdk, args.build, args.rebuild_images)
    generated_header(manifest, pairs, args.build/'resource_names.h')
    pack(manifest, args.sdk, args.archive, args.build, scene_table(pairs))
    report = {'schema': 'woh_resource_build_v1', 'resources': len(manifest['resources']),
              'mapped_scenes': len(pairs['scene']), 'unbound_packaged': 0,
              'archive_sha256': sha(args.archive), 'archive_bytes': args.archive.stat().st_size,
              'rebuilt': changed, 'verified_payloads': [r['id'] for r in manifest['resources']]}
    write_changed(args.build/'resource-validation.json', (json.dumps(report, indent=2)+'\n').encode())
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError) as error:
        raise SystemExit('resources: ' + str(error)) from None
