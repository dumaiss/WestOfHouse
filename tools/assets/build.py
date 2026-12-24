#!/usr/bin/env python3
"""Validate/build explicitly declared WOH resources using the installed SDK.

No image generation. Runtime names are KRES opaque keys from the asset catalog.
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
sys.path.insert(0, str(ROOT / 'tools'))
from codec import encode, decode
import catalog
from sdk import sdk_root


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
    """Validate the resolved current catalog before generating anything."""
    return catalog.declaration(manifest)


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
    for row in manifest['resources']:
        source, output = local(row['source']), local(row['path'])
        kind = row['type']
        render_source = local(row.get('render_source', row['source']))
        dependencies = {'source': sha(source), 'render_source': sha(render_source), 'recipe': row}
        if kind == 'scene':
            dependencies.update(encoder=sha(encoder), pillow=Image.__version__)
        fingerprint = hashlib.sha256(json.dumps(dependencies, sort_keys=True).encode()).hexdigest()
        if kind == 'hotspots':
            scene = catalog.hotspot_scene(row)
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
        elif kind in ('music', 'ui'):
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
    text = ('/* Generated resource names; do not edit. */\n'
            '#ifndef WOH_RESOURCE_NAMES_H\n#define WOH_RESOURCE_NAMES_H\n'
            f'#define WOH_TITLE_RESOURCE "{title}"\n'
            f'#define WOH_STORY_RESOURCE "{story}"\n#define WOH_HOTSPOT_BYTES {bound}u\n'
            + (f'#define WOH_MUSIC_RESOURCE "{music[0]}"\n' if music else '') +
            f'#define WOH_SCENE_TABLE_RESOURCE "{SCENE_TABLE}"\n'
            '#endif\n')
    write_changed(path, text.encode())


SCENE_TABLE = 'scenes.tbl'
PRELOAD = ROOT / 'assets/catalog/preload.json'


def scene_table(pairs):
    """The game's scene table (WST1, little-endian), packed as SCENE_TABLE:
    game data only, no archive offsets, indices or sizes.  Header
    {"WST1", scenes u8, rooms u8, prefetch u16}; scene rows {room u8,
    state u8, image u8 (the first scene row with the same native image)},
    grouped by room in its asset_order; room rows by room number {room u8,
    first scene u8, states u8, prefetch count u8, prefetch offset u16};
    the prefetch lists (scene indices, endgame destinations last) from
    assets/catalog/preload.json.  The resource name of a row is
    room-R-state-S.img (and .wht)."""
    plan = read(PRELOAD)
    assets = {}
    for key, row in catalog.scene_rows(pairs).items():
        assets[key] = {'runtime_room': row['room'], 'runtime_state': row['state'],
                       'native_sha256': sha(local(row['path'])),
                       'defer_until_endgame': key in plan['defer_until_endgame']}
    catalog.validate_preload(plan, set(assets))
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
    p.add_argument('--sdk', type=Path, default=sdk_root())
    p.add_argument('--build', type=Path, default=ROOT/'build/assets')
    p.add_argument('--archive', type=Path, default=ROOT/'app/build/WestOfHouse/WOH.KPR')
    p.add_argument('--rebuild-images', action='store_true')
    args = p.parse_args()
    args.sdk = args.sdk.resolve(); args.build.mkdir(parents=True, exist_ok=True)
    manifest = catalog.load()
    pairs, changed = build_rows(manifest, args.sdk, args.build, args.rebuild_images)
    write_changed(args.build/'resources.json', (json.dumps(manifest, indent=2)+'\n').encode())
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
