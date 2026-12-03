"""Select the source-gated unearthed scarab and restore the concealed initial view."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

import jsonschema
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[4]
SRC = Path(__file__).resolve().parents[1]
REV = ROOT / 'assets/review/sandy-scarab-correction-20261201'
sys.path.insert(0, str(ROOT / 'tools/scene-hotspots'))
from codec import encode, decode


def read(path):
    return json.loads((ROOT / path).read_text())


def rel(path):
    return str(path.relative_to(ROOT))


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def write(path, value):
    (ROOT / path).write_text(json.dumps(value, indent=2) + '\n')


def main():
    package_path = 'assets/source/artwork-completion-20261201/manifest.json'
    package = read(package_path)
    restored = read('assets/source/sandy-scarab-20261201/metadata/previous-package-record.json')
    package['records'] = [restored if r['asset_key'] == restored['asset_key'] else r
                          for r in package['records'] if r['asset_key'] != 'room-126-state-6']
    base = next(r for r in package['records'] if r['asset_key'] == 'room-126-state-3')
    key = 'room-126-state-6'
    rgb = rel(REV / (key + '-rgb.png'))
    original = rel(SRC / 'originals' / (key + '.png'))
    hot = deepcopy(read(base['hotspot_json']))
    hot.update(state=6, asset_key=key)
    hot['image'].update(path=rgb, sha256=sha(rgb), original_path=original,
                        original_sha256=sha(original), crop_box=[0, 2, 1589, 988])
    hot['hotspots'].append({
        'id': 'h3', 'object_id': 'SCARAB', 'label': 'Jeweled scarab',
        'rect': [116, 128, 27, 18], 'confidence': 'high', 'background': False,
        'basis': 'Gold-and-green carved scarab visible on exposed sand at the bottom of the dug hole in the final RGB crop.',
        'actions': [{'label': 'TAKE', 'command': 'take scarab',
                     'source_refs': ['SRC-OBJECT-SCARAB'],
                     'parser_source': {'file': 'vendor/infocom-zork1/gsyntax.zil', 'line': 469},
                     'authority': 'SCARAB synonym and TAKEBIT in 1dungeon.zil:871; ordinary TAKE syntax. Not exercised through the parser in this revision.'}],
        'provenance': {'pointer': '/objects/SCARAB', 'source_refs': ['SRC-OBJECT-SCARAB']}})
    obs_path = rel(SRC / 'metadata/visual-observations.json')
    method = 'Inspect final 256x159 RGB crop: preserve cave exit/sand regions and localize the newly visible scarab; smaller scarab rectangle wins inside sand. Source-gated scene excludes hidden or removed scarab.'
    obs = {'schema': 'woh_visual_observations_v1', 'method': method,
           'scenes': {key: {'image_sha256': sha(rgb), 'hotspots': hot['hotspots'],
                             'unresolved': [], 'concealed': [],
                             'click_precedence': 'SCARAB 486 pixels is smaller than SAND 11952 pixels; TAKE remains reachable.'}}}
    write(obs_path, obs)
    hot['localization'].update(method=method, observations=obs_path, observations_sha256=sha(obs_path))
    hot['provenance'].update(phase1_specification='assets/source/art-direction/rooms/SANDY-CAVE/states/6.json',
                             pilot_manifest=rel(SRC / 'manifest.json'))
    hot['overlap_policy'] = 'Smaller target wins: scarab overrides containing sand; southwest passage remains separate.'
    jsonschema.validate(hot, read('schemas/scene-hotspots-v1.schema.json'))
    hot_path = rel(SRC / 'hotspots' / (key + '.json'))
    write(hot_path, hot)
    binary = encode(hot)
    parsed = decode(binary)
    assert (parsed['room'], parsed['state']) == (126, 6)
    assert len(parsed['hotspots']) == 3
    (SRC / 'hotspots' / (key + '.wht')).write_bytes(binary)
    record = deepcopy(base)
    record.update(asset_key=key, state=6, symbolic_state='VISIBLE-SCARAB', source=original,
                  source_sha256=sha(original), crop_box=[0, 2, 1589, 988],
                  specification=hot['provenance']['phase1_specification'],
                  rgb_preview=rgb, rgb_preview_sha256=sha(rgb), render_source=rgb,
                  render_source_sha256=sha(rgb), expected_native_source=rel(REV / (key + '.img')),
                  expected_native_sha256=sha(rel(REV / (key + '.img'))), hotspot_json=hot_path,
                  hotspot_sha256=sha(hot_path), observations=obs_path, observations_sha256=sha(obs_path),
                  origin_manifest=rel(SRC / 'manifest.json'), origin_hotspot=base['hotspot_json'])
    package['records'].append(record)
    for row in package['records']:
        if row['room'] == 126:
            row['specification_sha256'] = sha(row['specification'])
    package['records'].sort(key=lambda r: (r['room'], r['state']))
    package.update(story_sha256=sha('libzvm/build/ZORK1.Z3'), artwork_revision=rel(SRC / 'manifest.json'),
                   new_image_generation_calls=2)
    write(package_path, package)
    resources = read('assets/manifests/resources.json')
    resources['resources'] = [r for r in resources['resources'] if r['id'] not in (key + '.img', key + '.wht')]
    for row in resources['resources']:
        if row['id'] == 'room-126-state-1.img':
            row.update(source=restored['source'], crop_box=restored['crop_box'],
                       render_source=restored['render_source'], render_crop_box=restored['render_crop_box'])
        elif row['id'] == 'room-126-state-1.wht':
            row['source'] = restored['hotspot_json']
    resources['resources'] += [
        {'id': key + '.img', 'type': 'scene', 'path': 'assets/runtime/scenes/' + key + '.img',
         'room': 126, 'state': 6, 'hotspots': key + '.wht', 'source': original,
         'specification': record['specification'], 'crop_box': record['crop_box'],
         'render_source': rgb, 'render_crop_box': [0, 0, 256, 159], 'size': [256, 159],
         'mode': 'yae', 'resample': 'box', 'yjk_quality': 'optimized'},
        {'id': key + '.wht', 'type': 'hotspots', 'path': 'assets/runtime/hotspots/' + key + '.wht',
         'room': 126, 'state': 6, 'image': key + '.img', 'source': hot_path}]
    write('assets/manifests/resources.json', resources)
    # Runtime files must exist before the resource provenance/build pass.
    (ROOT / 'assets/runtime/scenes' / (key + '.img')).write_bytes((ROOT / record['expected_native_source']).read_bytes())
    (ROOT / 'assets/runtime/hotspots' / (key + '.wht')).write_bytes(binary)
    m = read(rel(SRC / 'manifest.json'))
    m.update(status='approved_packaging_pending', records=[record], restored_initial=restored['source'],
             rgb_preview=rgb, yae_preview=rel(REV / (key + '-yae.png')), hotspot_json=hot_path,
             hotspot_binary=rel(SRC / 'hotspots' / (key + '.wht')))
    write(rel(SRC / 'manifest.json'), m)
    old = read('assets/source/sandy-scarab-20261201/manifest.json')
    old.update(status='superseded', superseded_by=rel(SRC / 'manifest.json'),
               correction='User clarified that the scarab is unearthed, not the cave state undug. This image is preserved as a rejected revision, not selected for runtime.')
    write('assets/source/sandy-scarab-20261201/manifest.json', old)
    # Review sheets use the restored initial, empty deepest, and revealed view.
    sheet = Image.new('RGB', (3 * 276, 210), '#202020')
    draw = ImageDraw.Draw(sheet)
    for i, (label, path) in enumerate([('Undug - hidden', restored['rgb_preview']),
                                      ('Deep hole - no scarab', base['rgb_preview']),
                                      ('Unearthed scarab', rgb)]):
        sheet.paste(Image.open(ROOT / path).convert('RGB'), (i * 276 + 10, 30))
        draw.text((i * 276 + 10, 10), label, fill='white')
    sheet.save(REV / 'rgb-review-sheet.png')
    overlay = Image.open(ROOT / rgb).convert('RGB').resize((768, 477), Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(overlay)
    for i, region in enumerate(hot['hotspots'], 1):
        x, y, w, h = region['rect']
        draw.rectangle((x * 3, y * 3, (x + w) * 3 - 1, (y + h) * 3 - 1), outline='#00ff80', width=2)
        draw.text((x * 3 + 2, y * 3 + 2), str(i), fill='white')
    overlay.save(REV / 'hotspot-review-sheet.png')
    write(rel(SRC / 'metadata/conversion.json'), {
        'encoder': '../ZephyrOS/tools/kimg.py',
        'encoder_sha256': hashlib.sha256((ROOT.parent / 'ZephyrOS/tools/kimg.py').read_bytes()).hexdigest(),
        'mode': 'yae', 'yjk_quality': 'optimized', 'resample': 'box', 'size': [256, 159],
        'crop_box': record['crop_box'], 'original_sha256': sha(original), 'rgb_sha256': sha(rgb),
        'native_sha256': record['expected_native_sha256'], 'hotspot_roundtrip': True,
        'wht_bytes': len(binary), 'errors': []})
    print('Selected source-gated scarab state 126/6; restored concealed undug state 126/1.')


if __name__ == '__main__':
    main()
