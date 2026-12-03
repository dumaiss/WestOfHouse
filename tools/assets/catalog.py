"""Authored asset ownership, story identity and review validation.

The catalog selects IDs; a scene record owns its inputs and review. Runtime
paths, native hashes and KRES declarations are generated, never authored.
"""
import hashlib
from functools import lru_cache
import jsonschema
import importlib.util
import json
from pathlib import Path
import re
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools/scene-hotspots'))
from codec import encode, decode

SCENE_RECIPE = {'mode':'yae', 'size':[256,159], 'resample':'box', 'yjk_quality':'optimized'}
KEY = re.compile(r'room-([1-9][0-9]*)-state-([1-9][0-9]*)\Z')


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def local(path, base='assets/source'):
    path = (ROOT/path).resolve()
    if not path.is_relative_to((ROOT/base).resolve()):
        raise ValueError('Path outside '+base+': '+str(path))
    return path


def relative(path):
    return str(Path(path).relative_to(ROOT))


def scene_folder(key):
    match = KEY.fullmatch(key)
    if not match:
        raise ValueError('Invalid scene identity: '+key)
    room, state = map(int, match.groups())
    if max(room,state) > 255:
        raise ValueError('Scene identity exceeds runtime byte fields: '+key)
    return ROOT/f'assets/source/scenes/room-{room}/state-{state}'


def inputs(record, folder):
    return {key:local(relative(folder/value)) for key,value in record['inputs'].items()}


def check_approval(record, folder):
    paths = inputs(record,folder)
    approval = record['approval']
    if not isinstance(approval.get('reviewer'),str) or not approval['reviewer'].strip():
        raise ValueError('Missing asset reviewer: '+str(folder))
    actual = {key:sha(path) for key,path in paths.items()}
    if approval['sha256'] != actual:
        raise ValueError('Asset input changed; review and approve: '+str(folder))
    return paths


def story_authority(story):
    """Use the story compiler's symbols and state generator's local values."""
    path = ROOT/'tools/state-reporting/bindings.py'
    spec = importlib.util.spec_from_file_location('woh_asset_bindings',path)
    bindings = importlib.util.module_from_spec(spec);spec.loader.exec_module(bindings)
    symbols = bindings.compiled_symbols(local(story['symbols'],'build/state-reporting'))
    states = read(local(story['states'],'generated-zil'))
    if states['schema'] != 'woh_local_state_ids_v1' or states['unknown_value'] != 0:
        raise ValueError('Unsupported story state mapping')
    known = {}
    for room in states['rooms']:
        for state in room['states']:
            number = symbols['objects'][room['room']]
            key = 'room-%d-state-%d' % (number,state['value'])
            if key in known:
                raise ValueError('Duplicate story state: '+key)
            known[key] = room['room']
    return known


@lru_cache(maxsize=None)
def schema(name):
    return jsonschema.Draft7Validator(read(ROOT/'schemas'/name))


def validate_schema(name, value):
    errors=list(schema(name).iter_errors(value))
    if errors:
        raise ValueError('Asset schema: '+errors[0].message)


def validate_hotspots(scene):
    validate_schema('asset-hotspots-v1.schema.json',scene)
    if scene.get('schema') != 'woh_hotspots_v1' or set(scene) != {'schema','hotspots','unresolved'}:
        raise ValueError('Unsupported hotspot annotations')
    for spot in scene['hotspots']:
        if set(spot) != {'object_id','label','rect','actions'}:
            raise ValueError('Invalid/duplicate hotspot object')
        if (not isinstance(spot['object_id'],str) or not spot['object_id'] or
                not isinstance(spot['rect'],list) or len(spot['rect']) != 4 or
                any(type(v) is not int for v in spot['rect'])):
            raise ValueError('Invalid hotspot identity/geometry')
        for action in spot['actions']:
            if set(action) != {'label','command'}:
                raise ValueError('Unsupported hotspot action')
    # Codec validates limits, printable labels, command grammar and rectangles.
    decode(encode({'room':1,'state':1,'image':{'sha256':'00'*32},'hotspots':scene['hotspots']}))


def hotspot_scene(row):
    data = read(local(row['source']))
    validate_hotspots(data)
    return {'room':row['room'],'state':row['state'],
            'image':{'sha256':sha(local(row['reference']))},'hotspots':data['hotspots']}


def load():
    game = read(ROOT/'assets/catalog/game.json')
    recipes = read(ROOT/'assets/catalog/recipes.json')
    if (game.get('schema') != 'woh_game_assets_v1' or
            set(game) != {'schema','scenes','title','music','story'} or
            recipes != {'schema':'woh_asset_recipes_v1','scene':SCENE_RECIPE,'native':{'operation':'copy'}}):
        raise ValueError('Unsupported asset catalog or conversion recipe')
    keys = game['scenes']
    if len(keys) != len(set(keys)) or not keys:
        raise ValueError('Empty/duplicate scene selection')
    story = read(local(game['story']))
    if story.get('schema') != 'woh_story_asset_v1':
        raise ValueError('Unsupported story asset')
    known = story_authority(story)
    if set(keys) != set(known):
        raise ValueError('Asset selection differs from story states: missing=%s extra=%s' %
                         (sorted(set(known)-set(keys)),sorted(set(keys)-set(known))))
    owned = {p.resolve() for p in (ROOT/'assets/source/scenes').glob('room-*/state-*/asset.json')}
    if owned != {(scene_folder(k)/'asset.json').resolve() for k in keys}:
        raise ValueError('Scene folders and explicit catalog selection differ')
    for name in ('style-guide.json','continuity.json'):
        read(ROOT/'assets/source/style'/name)
    source_hashes={p.name:sha(p) for p in (ROOT/'vendor/infocom-zork1').glob('*.zil')}
    rows = [{'id':story['resource'],'type':'story','path':'build/assets/runtime/story/'+story['resource'],
             'source':story['source'],'bindings':story['bindings']}]
    for key in keys:
        folder = scene_folder(key);record = read(folder/'asset.json')
        validate_schema('asset-scene-v1.schema.json',record)
        match = KEY.fullmatch(key);room,state = map(int,match.groups())
        if (record.get('schema') != 'woh_scene_v1' or
                set(record) != {'schema','room','state','room_name','recipe','inputs','approval'} or
                (record['room'],record['state'],record['room_name'],record['recipe']) !=
                (room,state,known[key],'scene') or
                set(record['inputs']) != {'image','reference','original','hotspots','specification','brief','provenance'}):
            raise ValueError('Scene record identity/inputs differ: '+key)
        paths = check_approval(record,folder)
        for name in ('image','reference'):
            with Image.open(paths[name]) as image:
                if image.size != (256,159) or image.mode != 'RGB':
                    raise ValueError('Scene input must be RGB 256x159: '+key+'/'+name)
        specification = read(paths['specification'])
        if (specification['runtime_room'],specification['runtime_state']) != (room,state):
            raise ValueError('Scene specification identity differs: '+key)
        validate_hotspots(read(paths['hotspots']))
        provenance=read(paths['provenance'])
        for name,digest in provenance.get('grounding',{}).get('zil_source_sha256',{}).items():
            source_path=local(name if '/' in name else 'vendor/infocom-zork1/'+name,'vendor/infocom-zork1')
            if source_hashes.get(source_path.name)!=digest:
                raise ValueError('Source grounding changed; review scene: '+key+'/'+name)
        rows += [dict(id=key+'.img',type='scene',path='build/assets/runtime/scenes/'+key+'.img',
                      room=room,state=state,hotspots=key+'.wht',source=relative(paths['image']),
                      specification=relative(paths['specification']),crop_box=[0,0,256,159],**SCENE_RECIPE),
                 dict(id=key+'.wht',type='hotspots',path='build/assets/runtime/hotspots/'+key+'.wht',
                      room=room,state=state,image=key+'.img',source=relative(paths['hotspots']),
                      reference=relative(paths['reference']))]
    for category in ('title','music'):
        if game[category] is None and category == 'music':
            continue
        path = local(game[category]);record = read(path)
        expected = 'ui' if category == 'title' else 'music'
        if (record.get('schema') != 'woh_native_asset_v1' or record['type'] != expected or record['recipe'] != 'native'):
            raise ValueError('Unsupported native asset: '+category)
        required={'native','original'} if category=='title' else {'native','master'}
        if set(record['inputs'])!=required:
            raise ValueError('Native asset inputs differ: '+category)
        paths = check_approval(record,path.parent)
        row = dict(id=record['resource'],type=expected,path='build/assets/runtime/'+expected+'/'+record['resource'],source=relative(paths['native']))
        if category == 'title':row['role']='title'
        rows.append(row)
    result = {'schema':'woh_resources_v1','archive':'WOH.KPR','resources':rows}
    declaration(result)
    return result


def scene_rows(pairs):
    return {row['id'][:-4]:row for row in pairs['scene'].values()}


def validate_preload(plan, keys):
    if plan.get('schema') != 'woh_preload_v1':
        raise ValueError('Unsupported preload policy')
    order = [key for room in plan['rooms'] for key in room['asset_order']]
    numbers = [room['runtime_room'] for room in plan['rooms']]
    if len(order) != len(set(order)) or set(order) != keys or len(numbers) != len(set(numbers)):
        raise ValueError('Preload rooms/selection differ')
    deferred = plan['defer_until_endgame']
    if len(deferred) != len(set(deferred)) or not set(deferred) <= keys:
        raise ValueError('Unknown/duplicate deferred scene')
    for room in plan['rooms']:
        if not room['asset_order'] or any(int(KEY.fullmatch(k)[1]) != room['runtime_room'] for k in room['asset_order']):
            raise ValueError('Preload scene assigned to wrong room')
        prefetch = room['prefetch_asset_order']
        if len(prefetch) != len(set(prefetch)) or not set(prefetch) <= keys:
            raise ValueError('Unknown/duplicate preload reference')
        endgame = [key in deferred for key in prefetch]
        if endgame != sorted(endgame):
            raise ValueError('Endgame prefetch must be last')


def declaration(manifest):
    if manifest.get('schema') != 'woh_resources_v1':
        raise ValueError('Unsupported resource declaration')
    names,paths = set(),set()
    pairs = {'scene':{},'hotspots':{}}
    for row in manifest['resources']:
        name,kind = row['id'],row['type']
        if (not name or not name.isascii() or len(name.encode('ascii')) > 48 or
                '/' in name or '\\' in name or name in ('.','..') or name in names):
            raise ValueError('Invalid/duplicate KRES name: '+name)
        names.add(name)
        suffix = {'scene':'.img','hotspots':'.wht','story':'.z3','ui':'.img','music':'.pcm'}.get(kind)
        path = local(row['path'],'build/assets/runtime')
        if not suffix or path.suffix.lower() != suffix or path in paths:
            raise ValueError('Unsupported type or duplicate runtime path')
        paths.add(path)
        source = local(row['source'],'assets/source' if kind != 'story' else 'libzvm/build')
        if not source.is_file():
            raise ValueError('Missing source: '+row['source'])
        if kind in pairs:
            pair = row['room'],row['state']
            if any(type(v) is not int or not 0 < v <= 255 for v in pair) or pair in pairs[kind]:
                raise ValueError('Invalid/duplicate room/state mapping')
            key = 'room-%d-state-%d' % pair
            if name != key+suffix:
                raise ValueError('Scene name/identity differ')
            pairs[kind][pair] = row
            if kind == 'scene' and (any(row.get(k) != v for k,v in SCENE_RECIPE.items()) or row['crop_box'] != [0,0,256,159]):
                raise ValueError('Unsupported scene recipe')
    if pairs['scene'].keys() != pairs['hotspots'].keys():
        raise ValueError('Scene/hotspot pair sets differ')
    for pair,scene in pairs['scene'].items():
        hot = pairs['hotspots'][pair]
        if scene['hotspots'] != hot['id'] or hot['image'] != scene['id']:
            raise ValueError('Scene/hotspot lookup association differs')
    for kind in ('ui','story'):
        rows = [r for r in manifest['resources'] if r['type'] == kind]
        if len(rows) != 1 or (kind == 'ui' and rows[0].get('role') != 'title'):
            raise ValueError('Exactly one title and story are required')
    if len([r for r in manifest['resources'] if r['type']=='music']) > 1:
        raise ValueError('At most one music resource is allowed')
    extras = {p.resolve() for p in (ROOT/'build/assets/runtime').rglob('*') if p.is_file()}-paths
    if extras:
        raise ValueError('Orphan runtime files: '+str(sorted(map(str,extras))))
    validate_preload(read(ROOT/'assets/catalog/preload.json'),set(scene_rows(pairs)))
    return pairs
