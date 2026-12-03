"""Bind the six approved shaft presentations without regenerating artwork."""
import hashlib
import json
from pathlib import Path
import sys

import jsonschema

ROOT = Path(__file__).resolve().parents[4]
SRC = Path(__file__).resolve().parents[1]
REV = ROOT / 'assets/review/shaft-endpoints-20261202'
sys.path.insert(0, str(ROOT / 'tools/scene-hotspots'))
from codec import encode, decode


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def main():
    mapping_path = ROOT / 'generated-zil/woh-state-ids.json'
    mapping = {r['room']: r for r in json.loads(mapping_path.read_text())['rooms']}
    room_ids_path = ROOT / 'tools/scene-art/runtime-room-ids.json'
    room_ids = json.loads(room_ids_path.read_text())
    story = ROOT / 'libzvm/build/ZORK1.Z3'
    assert sha(story) == room_ids['story_sha256']
    sidecar = (ROOT / 'libzvm/build/ZORK1.WOH').read_bytes()
    assert len(sidecar) == 70 and sidecar[:4] == b'WOH1' and sidecar[6:] == story.read_bytes()[:64]
    manifest = json.loads((SRC / 'manifest.json').read_text())
    schema = json.loads((ROOT / 'schemas/scene-hotspots-v1.schema.json').read_text())
    bound = []
    for r in manifest['records']:
        for field, hashfield in [('original', 'original_sha256'), ('rgb_preview', 'rgb_sha256'),
                                 ('kimg', 'kimg_sha256'), ('yae_preview', 'yae_preview_sha256')]:
            assert sha(ROOT / r[field]) == r[hashfield], (r['slug'], field)
        symbolic = ('VISIBILITY-DARK' if r['dark'] else
                    'INITIAL' if r['presentation'] == 'CAGE-TOP-TRUE' else 'BASKET-LOWERED')
        states = {s['id']: s['value'] for s in mapping[r['room']]['states']}
        assert mapping[r['room']]['status'] == 'ready'
        assert set(states) == {'INITIAL', 'BASKET-LOWERED', 'VISIBILITY-DARK'}
        number = states[symbolic]
        assert r['number'] == room_ids['rooms'][r['room']]
        key = f"room-{r['number']}-state-{number}"
        r.update(runtime_state=number, symbolic_state=symbolic, binding='mapped',
                 asset_key=key, status='approved')
        spec = ROOT / f"assets/source/art-direction/rooms/{r['room']}/states/{number}.json"
        specification = json.loads(spec.read_text())
        assert specification['symbolic_state'] == symbolic
        r['state_specification'] = str(spec.relative_to(ROOT))
        r['state_specification_sha256'] = sha(spec)
        path = REV / 'hotspots' / (r['slug'] + '.json')
        scene = json.loads(path.read_text())
        scene.update(state=number, binding='mapped', asset_key=key)
        if r['dark']:
            assert not scene['hotspots']
        scene['provenance']['phase1_specification'] = r['state_specification']
        jsonschema.validate(scene, schema)
        payload = encode(scene)
        parsed = decode(payload)
        assert (parsed['room'], parsed['state'], len(parsed['hotspots'])) == (
            r['number'], number, len(scene['hotspots']))
        write(path, scene)
        binary = SRC / 'hotspots' / (r['slug'] + '.wht')
        binary.write_bytes(payload)
        r['hotspot_json'] = str(path.relative_to(ROOT))
        r['hotspot_json_sha256'] = sha(path)
        r['wht1'] = str(binary.relative_to(ROOT))
        r['wht1_sha256'] = sha(binary)
        bound.append({'room': r['room'], 'room_number': r['number'], 'state': number,
                      'symbolic_state': symbolic, 'slug': r['slug'], 'asset_key': key})
    assert len({(r['room_number'], r['state']) for r in bound}) == 6
    manifest['status'] = 'approved'
    manifest['runtime_binding'] = {
        'story': str(story.relative_to(ROOT)), 'story_sha256': sha(story),
        'state_mapping': str(mapping_path.relative_to(ROOT)), 'state_mapping_sha256': sha(mapping_path),
        'room_binding': str(room_ids_path.relative_to(ROOT)), 'room_binding_sha256': sha(room_ids_path)}
    manifest['notes'] = [n for n in manifest['notes'] if 'unbound' not in n.lower()]
    manifest['notes'].append('All six approved presentations are bound to the matching compiled story; no images were regenerated and no archive was packaged.')
    for job in manifest['room_jobs']:
        job['state_binding'] = 'mapped'
    write(SRC / 'manifest.json', manifest)
    write(SRC / 'metadata/runtime-binding.json', {
        'schema': 'woh_scene_runtime_binding_v1', 'status': 'validated',
        **manifest['runtime_binding'], 'records': bound, 'errors': [],
        'artwork_hashes_preserved': True, 'new_image_calls': 0, 'packaged': False})
    validation = json.loads((SRC / 'metadata/validation.json').read_text())
    validation['runtime_binding'] = 'six positive compiled room/state pairs; schema and WHT1 round trips pass'
    write(SRC / 'metadata/validation.json', validation)
    review = REV / 'review.md'
    text = review.read_text().replace('Runtime state IDs remain unbound for the code agent.',
        'Both rooms are now bound to the rebuilt Z3 story: state 1 = lit/basket at top, state 2 = lit/basket lowered, state 3 = pure black. The six original/RGB/YAE image hashes are preserved. Hotspot JSON and WHT1 contain the compiled positive state IDs; see metadata/runtime-binding.json in the source batch.')
    review.write_text(text)
    print('Bound six approved shaft presentations; images preserved, no package created.')


if __name__ == '__main__':
    main()
