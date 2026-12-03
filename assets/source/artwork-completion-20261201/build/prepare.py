"""Bind approved remaining artwork and declare the complete 204-pair package."""
import hashlib
import json
from pathlib import Path
import sys

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parents[4]
SRC = Path(__file__).resolve().parents[1]
REV = ROOT / 'assets/review/artwork-completion-20261201'
sys.path.insert(0, str(ROOT / 'tools/room-state-extractor'))
sys.path.insert(0, str(ROOT / 'tools/scene-hotspots'))
from conditions import evaluate
from codec import encode, decode


def read(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def write(path, data):
    path = ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + '\n')


def rel(path):
    return str(path.relative_to(ROOT))


def main():
    for p in [SRC / 'hotspots/scenes', REV]:
        p.mkdir(parents=True, exist_ok=True)
    dictionary = {r['id']: r for r in yaml.safe_load((ROOT / 'generated-room-states/room-states.yaml').read_text())['rooms']}
    mapping = {r['room']: {s['id']: s['value'] for s in r['states']}
               for r in read('generated-zil/woh-state-ids.json')['rooms']}
    room_ids = read('tools/scene-art/runtime-room-ids.json')['rooms']
    resources = read('assets/manifests/resources.json')
    existing = {(r['room'], r['state']) for r in resources['resources'] if r['type'] == 'scene'}
    complete = {(room_ids[name], n) for name, states in mapping.items() for n in states.values()}
    if existing == complete:
        print('Complete package already selected; retain subsequent approved revisions. Run the normal app bundle build to verify/repack it.')
        return
    selected = []

    def choose(room, env):
        matches = [s['id'] for s in dictionary[room]['states'] if evaluate(s['match'], dict(env, LIT=1))]
        assert len(matches) == 1, (room, env, matches)
        return matches[0]

    recipes = {
        'grating-open': choose('GRATING-ROOM', {'GRATE.OPENBIT': True, 'GRUNLOCK': True}),
        'grating-closed-unlocked': choose('GRATING-ROOM', {'GRATE.OPENBIT': False, 'GRUNLOCK': True}),
        'grating-closed-locked': choose('GRATING-ROOM', {'GRATE.OPENBIT': False, 'GRUNLOCK': False}),
        'machine-closed': choose('MACHINE-ROOM', {'MACHINE.OPENBIT': False}),
        'machine-open': choose('MACHINE-ROOM', {'MACHINE.OPENBIT': True}),
        'undug': 'INITIAL', 'shallow-hole': 'DIG-SHALLOW', 'deeper-hole': 'DIG-DEEPER',
        'deepest-hole': 'DIG-DEEPEST', 'visibility-dark': 'VISIBILITY-DARK',
        'maintenance-dry': 'INITIAL', 'maintenance-water-plugged-retained': 'LEAK-STOPPED',
        'dam-lobby-initial': 'INITIAL', 'south-temple-initial': 'INITIAL', 'round-room-lit': 'INITIAL',
    }
    for slug, env in {
        'cyclops-blocking': {'CYCLOPS-FLAG': False, 'MAGIC-FLAG': False, 'CYCLOWRATH': 0},
        'cyclops-hungry': {'CYCLOPS-FLAG': False, 'MAGIC-FLAG': False, 'CYCLOWRATH': 1},
        'cyclops-gasping': {'CYCLOPS-FLAG': False, 'MAGIC-FLAG': False, 'CYCLOWRATH': -1},
        'cyclops-sleeping': {'CYCLOPS-FLAG': True, 'MAGIC-FLAG': False, 'CYCLOWRATH': 0},
        'cyclops-gone-opening': {'CYCLOPS-FLAG': False, 'MAGIC-FLAG': True, 'CYCLOWRATH': 0},
    }.items():
        recipes[slug] = choose('CYCLOPS-ROOM', env)

    batches = ['dam-interiors-20261202', 'maze-scenes-followup-20261202',
               'frigid-sandy-cave-20261202', 'machine-room-20261202',
               'south-temple-20261202', 'maintenance-water-bands-20261202', 'shaft-endpoints-20261202']
    for batch in batches:
        manifest = f'assets/source/{batch}/manifest.json'
        for r in read(manifest)['records']:
            r = dict(r)
            slug = r['slug']
            symbolic = r.get('symbolic_state') if r.get('runtime_state') else None
            if symbolic is None:
                symbolic = ('VISIBILITY-DARK' if slug.endswith('-dark') else
                            'WATER-' + slug.removeprefix('maintenance-water-').upper()
                            if slug.startswith('maintenance-water-') and 'plugged' not in slug
                            else recipes[slug])
            r.update(symbolic_state=symbolic, origin_manifest=manifest,
                     origin_hotspot=f'assets/review/{batch}/hotspots/{slug}.json')
            selected.append(r)
    r = read('assets/source/blocked-rooms-art-20261201/metadata/up-a-tree-initial.json')
    selected.append({'room': 'UP-A-TREE', 'slug': 'up-a-tree-initial', 'symbolic_state': 'INITIAL',
                     'original': r['selected_original'], 'original_sha256': r['original_sha256'],
                     'rgb_preview': r['rgb_preview'], 'rgb_sha256': r['rgb_sha256'],
                     'kimg': r['kimg'], 'kimg_sha256': r['kimg_sha256'],
                     'origin_manifest': 'assets/source/blocked-rooms-art-20261201/manifest.json',
                     'origin_hotspot': r['hotspot_json']})
    for room in ['CANYON-VIEW', 'CLIFF-MIDDLE', 'CANYON-BOTTOM']:
        num = room_ids[room]
        key = f'room-{num}-state-1'
        hot = f'assets/source/frigid-river-north-20261128/hotspots/{key}.json'
        image = read(hot)['image']
        selected.append({'room': room, 'slug': key, 'symbolic_state': next(iter(mapping[room])),
                         'original': image['original_path'], 'original_sha256': image['original_sha256'],
                         'rgb_preview': image['path'], 'rgb_sha256': image['sha256'],
                         'kimg': f'assets/review/frigid-river-north-20261128/kimg/{key}.img',
                         'origin_manifest': 'assets/source/frigid-river-north-20261128/manifest.json',
                         'origin_hotspot': hot})
    assert len(selected) == 42
    observations = {'schema': 'woh_visual_observations_v1',
                    'method': 'Reuse the approved final-crop geometry and saved observations; bind positive compiled IDs. The only command correction is PUTTY -> supported GUNK.',
                    'scenes': {}}
    scenes, records = {}, []
    for r in selected:
        room, symbolic = r['room'], r['symbolic_state']
        number, state = room_ids[room], mapping[room][symbolic]
        assert (number, state) not in existing
        key = f'room-{number}-state-{state}'
        assert key not in scenes
        for field, hashfield in [('original', 'original_sha256'), ('rgb_preview', 'rgb_sha256'), ('kimg', 'kimg_sha256')]:
            if r.get(hashfield):
                assert sha(r[field]) == r[hashfield], (key, field)
        hot = read(r['origin_hotspot'])
        assert hot['image']['original_path'] == r['original']
        hot.update(room=number, state=state, binding='mapped', asset_key=key)
        for hotspot in hot['hotspots']:
            for action in hotspot.get('actions', []):
                if action['command'] == 'plug leak with putty':
                    action['command'] = 'plug leak with gunk'
                    action['authority'] += ' PUTTY is the internal object name; GUNK is its supported parser noun.'
        if symbolic == 'VISIBILITY-DARK':
            assert not hot['hotspots']
        spec = f'assets/source/art-direction/rooms/{room}/states/{state}.json'
        hot['provenance']['phase1_specification'] = spec
        hot['provenance']['pilot_manifest'] = rel(SRC / 'manifest.json')
        observations['scenes'][key] = {'image_sha256': r['rgb_sha256'], 'hotspots': hot['hotspots'],
                                       'unresolved': [], 'reused_from': r['origin_hotspot'],
                                       'reused_source_sha256': sha(r['origin_hotspot'])}
        hot['localization'].update(method=observations['method'], observations=rel(SRC / 'observations.json'))
        scenes[key] = hot
        record = {'asset_key': key, 'room': number, 'room_name': room, 'state': state,
                  'symbolic_state': symbolic, 'approval': 'approved',
                  'source': r['original'], 'source_sha256': sha(r['original']),
                  'crop_box': hot['image']['crop_box'], 'specification': spec, 'specification_sha256': sha(spec),
                  'rgb_preview': r['rgb_preview'], 'rgb_preview_sha256': r['rgb_sha256'],
                  'render_source': r['rgb_preview'], 'render_source_sha256': r['rgb_sha256'],
                  'render_crop_box': [0, 0, 256, 159],
                  'expected_native_source': r['kimg'], 'expected_native_sha256': sha(r['kimg']),
                  'hotspot_json': rel(SRC / 'hotspots/scenes' / (key + '.json')),
                  'observation_mode': 'saved_observations', 'observations': rel(SRC / 'observations.json'),
                  'origin_manifest': r['origin_manifest'], 'origin_hotspot': r['origin_hotspot']}
        records.append(record)
    write(rel(SRC / 'observations.json'), observations)
    schema = read('schemas/scene-hotspots-v1.schema.json')
    for record in records:
        hot = scenes[record['asset_key']]
        hot['localization']['observations_sha256'] = sha(rel(SRC / 'observations.json'))
        jsonschema.validate(hot, schema)
        write(record['hotspot_json'], hot)
        record['hotspot_sha256'] = sha(record['hotspot_json'])
        record['observations_sha256'] = sha(record['observations'])
        native = encode(hot)
        parsed = decode(native)
        assert (parsed['room'], parsed['state']) == (record['room'], record['state'])
        for row in [
            {'id': record['asset_key'] + '.img', 'type': 'scene', 'path': 'assets/runtime/scenes/' + record['asset_key'] + '.img',
             'room': record['room'], 'state': record['state'], 'hotspots': record['asset_key'] + '.wht',
             'source': record['source'], 'specification': record['specification'], 'crop_box': record['crop_box'],
             'render_source': record['render_source'], 'render_crop_box': record['render_crop_box'],
             'size': [256, 159], 'mode': 'yae', 'resample': 'box', 'yjk_quality': 'optimized'},
            {'id': record['asset_key'] + '.wht', 'type': 'hotspots', 'path': 'assets/runtime/hotspots/' + record['asset_key'] + '.wht',
             'room': record['room'], 'state': record['state'], 'image': record['asset_key'] + '.img', 'source': record['hotspot_json']},
        ]:
            resources['resources'].append(row)
            # Preserve the approved native bytes. The normal resource build
            # verifies/reproduces them using the approved 256x159 RGB crop.
            (ROOT / row['path']).write_bytes((ROOT / record['expected_native_source']).read_bytes() if row['type'] == 'scene' else native)
    collection = {'schema': 'woh_approved_scene_package_v1', 'created': '2026-12-01',
                  'approval_basis': 'User approved all artwork and requested completion of bindings and full packaging before preload planning.',
                  'story_sha256': sha('libzvm/build/ZORK1.Z3'), 'new_image_generation_calls': 0,
                  'records': sorted(records, key=lambda r: (r['room'], r['state']))}
    write(rel(SRC / 'manifest.json'), collection)
    resources.setdefault('additional_scene_collections', []).append(rel(SRC / 'manifest.json'))
    write('assets/manifests/resources.json', resources)
    expected = {(room_ids[name], n) for name, states in mapping.items() for n in states.values()}
    actual = {(r['room'], r['state']) for r in resources['resources'] if r['type'] == 'scene'}
    assert actual == expected and len(actual) == 204
    write(rel(REV / 'binding-validation.json'), {'schema': 'woh_complete_art_binding_v1',
          'rooms': 110, 'pairs': 204, 'newly_bound_pairs': len(records), 'errors': [],
          'all_runtime_pairs_have_selected_artwork': True, 'new_image_calls': 0})
    print('Declared all 204 scene/hotspot pairs. Installed room 126 states 1..5 and all other remaining artwork.')


if __name__ == '__main__':
    main()
