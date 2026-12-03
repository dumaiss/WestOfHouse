"""Build and select the user-requested visible-scarab revision of room 126/1."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image
import jsonschema

ROOT = Path(__file__).resolve().parents[4]
SRC = Path(__file__).resolve().parents[1]
REV = ROOT / 'assets/review/sandy-scarab-20261201'
sys.path.insert(0, str(ROOT / 'tools/scene-hotspots'))
from codec import encode, decode


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def read(path):
    return json.loads((ROOT / path).read_text())


def write(path, data):
    (ROOT / path).write_text(json.dumps(data, indent=2) + '\n')


def rel(path):
    return str(path.relative_to(ROOT))


def main():
    if read(rel(SRC / 'manifest.json')).get('status') == 'superseded':
        raise SystemExit('Superseded by sandy-scarab-correction-20261201; do not reselect the undug-floor scarab.')
    REV.mkdir(parents=True, exist_ok=True)
    package_path = 'assets/source/artwork-completion-20261201/manifest.json'
    package = read(package_path)
    old = next(r for r in package['records'] if r['asset_key'] == 'room-126-state-1')
    saved = SRC / 'metadata/previous-package-record.json'
    if not saved.exists():
        write(rel(saved), old)
    else:
        old = read(rel(saved))
    original = SRC / 'originals/undug-scarab.png'
    with Image.open(original) as image:
        rgb = image.convert('RGB').crop(old['crop_box']).resize((256, 159), Image.Resampling.BOX)
        rgb.save(REV / 'room-126-state-1-rgb.png')
    encoder = ROOT.parent / 'ZephyrOS/tools/kimg.py'
    native = REV / 'room-126-state-1.img'
    decoded = REV / 'room-126-state-1-yae.png'
    subprocess.run([sys.executable, str(encoder), 'convert', str(REV / 'room-126-state-1-rgb.png'),
                    str(native), '--mode', 'yae', '--size', '256x159', '--resample', 'box',
                    '--yjk-quality', 'optimized'], check=True)
    subprocess.run([sys.executable, str(encoder), 'preview', str(native), str(decoded)], check=True)
    hot = read(old['hotspot_json'])
    hot['image'].update(path=rel(REV / 'room-126-state-1-rgb.png'),
                        sha256=sha(rel(REV / 'room-126-state-1-rgb.png')),
                        original_path=rel(original), original_sha256=sha(rel(original)))
    obs = {'schema': 'woh_visual_observations_v1',
           'method': 'Inspect the generated scarab revision at final RGB/YAE size. Preserve approved cave/exit/sand hotspot geometry. The visible scarab is a user artwork override; no unsupported hidden-object actions are added.',
           'scenes': {'room-126-state-1': {'image_sha256': hot['image']['sha256'],
                      'hotspots': hot['hotspots'], 'unresolved': [],
                      'noninteractive_features': [{'object_id': 'SCARAB', 'description': 'One carved jeweled scarab visible on top of undug sand.',
                                                   'rect': [150, 120, 29, 21], 'basis': 'Explicit user artwork direction; current game visibility/acquisition remains source-controlled.'}]}}}
    obs_path = rel(SRC / 'metadata/visual-observations.json')
    write(obs_path, obs)
    hot['localization'].update(method=obs['method'], observations=obs_path, observations_sha256=sha(obs_path))
    hot['provenance']['pilot_manifest'] = rel(SRC / 'manifest.json')
    jsonschema.validate(hot, read('schemas/scene-hotspots-v1.schema.json'))
    hot_path = rel(SRC / 'hotspots/room-126-state-1.json')
    write(hot_path, hot)
    binary = encode(hot)
    assert (decode(binary)['room'], decode(binary)['state']) == (126, 1)
    (SRC / 'hotspots/room-126-state-1.wht').write_bytes(binary)
    record = dict(old)
    record.update(source=rel(original), source_sha256=sha(rel(original)),
        hotspot_json=hot_path, hotspot_sha256=sha(hot_path),
        rgb_preview=hot['image']['path'], rgb_preview_sha256=hot['image']['sha256'],
        render_source=hot['image']['path'], render_source_sha256=hot['image']['sha256'],
        expected_native_source=rel(native), expected_native_sha256=sha(rel(native)),
        specification_sha256=sha(record['specification']), observations=obs_path, observations_sha256=sha(obs_path),
        origin_manifest=rel(SRC / 'manifest.json'), origin_hotspot=old['hotspot_json'],
        user_artwork_override='Visible jeweled scarab on undug sand, requested after full packaging and preload walk.')
    package['records'] = [record if r['asset_key'] == record['asset_key'] else r for r in package['records']]
    package['artwork_revision'] = rel(SRC / 'manifest.json')
    write(package_path, package)
    resources = read('assets/manifests/resources.json')
    for row in resources['resources']:
        if row['id'] == 'room-126-state-1.img':
            row.update(source=record['source'], crop_box=record['crop_box'], render_source=record['render_source'],
                       render_crop_box=record['render_crop_box'])
        elif row['id'] == 'room-126-state-1.wht':
            row['source'] = hot_path
    write('assets/manifests/resources.json', resources)
    m = read(rel(SRC / 'manifest.json'))
    m.update(status='approved_packaging_pending', records=[record],
             image_generation_call_id='exec-8ca91ee5-5899-4544-a63a-b758d8489233.png',
             prompt_sha256=sha('assets/source/sandy-scarab-20261201/prompts/undug-scarab.md'),
             original_sha256=record['source_sha256'],
             rgb_preview=record['rgb_preview'], yae_preview=rel(decoded), native_image=rel(native))
    m['scope']['image_generation_calls_used'] = 1
    write(rel(SRC / 'manifest.json'), m)
    write(rel(SRC / 'metadata/validation.json'), {'schema': 'woh_scarab_revision_validation_v1',
          'runtime_pair': [126, 1], 'image_generation_calls': 1,
          'preserved_original': old['source'], 'preserved_original_sha256': old['source_sha256'],
          'crop_box': old['crop_box'], 'rgb_size': list(rgb.size), 'native_sha256': sha(rel(native)),
          'hotspot_roundtrip': True, 'errors': []})
    (REV / 'review.md').write_text('# Undug Sandy Cave scarab revision\n\nRoom 126 state 1 now shows one carved jeweled scarab on top of undisturbed sand, per the user’s explicit direction. Cave, passage, floor, camera and light remain matched to the approved room. The original undug artwork is preserved. This is a visual override; existing object acquisition behavior is unchanged. Exact prompt, call ID, crop, hashes, RGB/YAE previews and bound WHT1 are in the source batch.\n')
    print('Selected scarab revision for room 126 state 1; original image preserved.')


if __name__ == '__main__':
    main()
