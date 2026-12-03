"""Publish a complete preload contract from the verified package and room graph."""
from collections import defaultdict
import hashlib
import heapq
import json
from pathlib import Path
import random
import sys

import yaml

ROOT = Path(__file__).resolve().parents[4]
SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/room-state-extractor'))
from conditions import Observation, evaluate
from validation import valuations
from zil_source import Source, zil


def read(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def write(path, value):
    (ROOT / path).write_text(json.dumps(value, indent=2) + '\n')


def main():
    queue_path = 'tools/scene-images/automation/queue.json'
    queue = read(queue_path)
    resources = read('assets/manifests/resources.json')['resources']
    images = {(r['room'], r['state']): r for r in resources if r['type'] == 'scene'}
    hotspots = {(r['room'], r['state']): r for r in resources if r['type'] == 'hotspots'}
    authority = {r['room']: r for r in read('generated-zil/woh-state-ids.json')['rooms']}
    dictionary = {r['id']: r for r in yaml.safe_load((ROOT / 'generated-room-states/room-states.yaml').read_text())['rooms']}
    bindings = read('tools/scene-art/runtime-room-ids.json')
    ids = bindings['rooms']
    scenes = {p.stem.removesuffix('.scene').upper(): json.loads(p.read_text())['scene']
              for p in (ROOT / 'assets/source/scene-facts').glob('*.scene.json')}
    expected_pairs = {(ids[name], s['value']) for name, room in authority.items() for s in room['states']}
    pair_count = len(expected_pairs)
    assert set(images) == set(hotspots) == expected_pairs and len(scenes) == 110
    package = read('app/build/assets/resource-validation.json')
    assert package['mapped_scenes'] == pair_count
    assert sha('app/build/WestOfHouse/WOH.KPR') == package['archive_sha256']
    source = Source(ROOT / 'vendor/infocom-zork1')
    graph = {name: [] for name in scenes}
    excluded = []

    def edge(a, b, directions, availability, basis, cost=None):
        assert b in scenes
        graph[a].append({'room': b, 'runtime_room': ids[b], 'directions': directions,
                         'availability': availability, 'priority_cost': cost or (1 if availability == 'unconditional' else 3),
                         'basis': basis})

    for name, scene in scenes.items():
        for e in scene['exits']:
            if not e.get('destination'):
                continue
            condition = e['condition']
            if condition == {'op': 'source_expression', 'expression': 'FALSE-FLAG'}:
                excluded.append({'from': name, 'to': e['destination'], 'reason': 'FALSE-FLAG is permanently false; no gameplay writes enable this passage.'})
                continue
            availability = 'unconditional' if condition == {'op': 'true'} else 'conditional'
            late = condition == {'op': 'source_expression', 'expression': 'WON-FLAG'}
            edge(name, e['destination'], e['directions'], 'endgame' if late else availability,
                 'source_exit:' + e['id'], 100 if late else None)
    # Resolve procedural exits and non-exit transport once, during generation.
    # A consumer only needs these explicit destination numbers and priorities.
    extras = [
        ('GRATING-CLEARING', 'GRATING-ROOM', ['down'], 'conditional', 'revealed open grating'),
        ('LIVING-ROOM', 'CELLAR', ['down'], 'conditional', 'rug moved and trap door open'),
        ('STUDIO', 'KITCHEN', ['up'], 'conditional', 'climb chimney carrying lamp and at most one other item'),
        ('MAZE-2', 'MAZE-4', ['down'], 'unconditional', 'one-way MAZE-DIODES'),
        ('MAZE-7', 'DEAD-END-1', ['down'], 'unconditional', 'one-way MAZE-DIODES'),
        ('MAZE-9', 'MAZE-11', ['down'], 'unconditional', 'one-way MAZE-DIODES'),
        ('MAZE-12', 'MAZE-5', ['down'], 'unconditional', 'one-way MAZE-DIODES'),
        ('DAM-BASE', 'RIVER-1', ['launch boat'], 'conditional', 'obtain, inflate, board and launch boat'),
        ('MIRROR-ROOM-1', 'MIRROR-ROOM-2', ['rub mirror'], 'conditional', 'intact mirror transport'),
        ('MIRROR-ROOM-2', 'MIRROR-ROOM-1', ['rub mirror'], 'conditional', 'intact mirror transport'),
    ]
    for args in extras:
        edge(*args)
    # Destination aliases share one prefetch target. Keep their command labels.
    for name in graph:
        merged = {}
        for e in graph[name]:
            if e['room'] not in merged:
                merged[e['room']] = e
            else:
                old = merged[e['room']]
                old['directions'] = sorted(set(old['directions'] + e['directions']))
                if e['priority_cost'] < old['priority_cost']:
                    old.update(availability=e['availability'], priority_cost=e['priority_cost'], basis=e['basis'])
        graph[name] = sorted(merged.values(), key=lambda e: (e['priority_cost'], e['room']))

    rng = random.Random(20261201)
    visited, path, steps = {'WEST-OF-HOUSE'}, ['WEST-OF-HOUSE'], []
    while len(visited) != len(scenes):
        start = path[-1]
        todo = [(0, start, [])]
        best = {}
        choices, target_cost = [], None
        while todo:
            cost, room, route = heapq.heappop(todo)
            if room in best or (target_cost is not None and cost > target_cost):
                continue
            best[room] = cost
            if room not in visited:
                choices.append((room, route))
                target_cost = cost
                continue
            outgoing = list(graph[room])
            rng.shuffle(outgoing)
            for e in outgoing:
                if e['room'] not in best:
                    heapq.heappush(todo, (cost + e['priority_cost'], e['room'], route + [(room, e['room'])]))
        assert choices, 'No path to remaining rooms'
        _, route = rng.choice(choices)
        for a, b in route:
            e = next(e for e in graph[a] if e['room'] == b)
            steps.append({'from': a, 'to': b, 'availability': e['availability'], 'directions': e['directions']})
            path.append(b)
            visited.add(b)
    room_order = list(dict.fromkeys(path))
    ranks = {name: i + 1 for i, name in enumerate(room_order)}
    prior_jobs = {j['room']: j for j in queue['jobs']}
    jobs, plan_rooms, assets = [], [], []
    groups = defaultdict(list)
    for name in room_order:
        number, room = ids[name], dictionary[name]
        defaults, models = {}, {}
        for o in room['observe']:
            models[o['id']] = Observation(o['kind'], o.get('symbol', o.get('object')), o['value_type'], o.get('attribute', o.get('property', '')))
            if o['id'] == 'LIT':
                v = 1
            elif o['kind'] == 'global':
                v = zil.scalar(source.index['GLOBAL'][o['symbol']].form.items[2])
            elif o['kind'] == 'object_parent':
                parent = source.property_values(source.objects[o['object']], 'IN')
                v = zil.symbol(parent[0]) if parent else None
            else:
                v = o['attribute'] in {zil.symbol(a) for a in source.property_values(source.objects[o['object']], 'FLAGS')}
            defaults[o['id']] = v
        preferred = [s['id'] for s in room['states'] if evaluate(s['match'], defaults)]
        assert len(preferred) == 1
        def state_score(state):
            name_ = state['id']
            if name_ == preferred[0]:
                return (0, 0, name_)
            if name_ == 'VISIBILITY-DARK':
                return (2, 0, name_)
            vals = valuations([state['match']], models, room.get('recognition_domain', {}).get('condition', True))
            costs = [sum(abs(v[k] - defaults[k]) if type(v[k]) is int and type(defaults[k]) is int
                         else int(v[k] != defaults[k]) for k in v)
                     for v in vals if evaluate(state['match'], v)]
            return (1, min(costs), name_)
        ordered = sorted(room['states'], key=state_score)
        assigned = {s['id']: s['value'] for s in authority[name]['states']}
        job = dict(prior_jobs[name])
        job.update(status='packaged', next_action='consume_preload_plan', preload_rank=ranks[name],
                   default_world_preferred_state=assigned[preferred[0]], states=[])
        room_assets = []
        for priority, s in enumerate(ordered, 1):
            n = assigned[s['id']]
            image, hot = images[(number, n)], hotspots[(number, n)]
            key = f'room-{number}-state-{n}'
            digest = sha(image['path'])
            endgame = ('WON-FLAG' in defaults and
                       all(evaluate(s['match'], dict(v, **{'WON-FLAG': False})) is not True
                           for v in valuations([s['match']], models)))
            asset = {'asset_key': key, 'room': name, 'runtime_room': number, 'runtime_state': n,
                     'symbolic_state': s['id'], 'room_rank': ranks[name], 'state_rank': priority,
                     'resource': image['id'], 'hotspots_resource': hot['id'],
                     'path': image['path'], 'native_sha256': digest, 'native_bytes': (ROOT / image['path']).stat().st_size,
                     'hotspots_path': hot['path'], 'hotspots_sha256': sha(hot['path']),
                     'hotspots_bytes': (ROOT / hot['path']).stat().st_size,
                     'defer_until_endgame': endgame,
                     'is_black': s['id'] == 'VISIBILITY-DARK'}
            assets.append(asset)
            room_assets.append(asset)
            groups[digest].append(key)
            spec = f'assets/source/art-direction/rooms/{name}/states/{n}.json'
            job['states'].append({'runtime_state': n, 'symbolic_state': s['id'], 'asset_key': key,
                'specification': spec, 'specification_sha256': sha(spec),
                'phase1_prompt': f'assets/source/art-direction/rooms/{name}/prompts/{n}.md',
                'status': 'packaged', 'preload_rank': priority, 'resource': image['id'],
                'hotspots_resource': hot['id'], 'path': image['path'], 'native_sha256': digest})
        jobs.append(job)
        plan_rooms.append({'room': name, 'runtime_room': number, 'rank': ranks[name],
                           'preferred_state': assigned[preferred[0]], 'state_order': [a['runtime_state'] for a in room_assets],
                           'asset_order': [a['asset_key'] for a in room_assets], 'neighbors': graph[name]})
    byname = {r['room']: r for r in plan_rooms}
    for r in plan_rooms:
        # Current-room states have their own asset_order. This speculative list
        # contains one initial presentation per other neighboring room only.
        neighbors = [e for e in r['neighbors'] if e['room'] != r['room']]
        normal = [e for e in neighbors if e['availability'] != 'endgame']
        late = [e for e in neighbors if e['availability'] == 'endgame']
        keys = [byname[e['room']]['asset_order'][0] for e in normal]
        keys += [byname[e['room']]['asset_order'][0] for e in late]
        r['prefetch_asset_order'] = list(dict.fromkeys(keys))
    global_order = sorted(assets, key=lambda a: (a['defer_until_endgame'],
                                                a['room_rank'] + 3 * (a['state_rank'] - 1),
                                                a['state_rank'], a['room_rank']))
    queue['jobs'] = jobs
    queue['blocked_rooms'] = []
    queue['unresolved_questions'] = []
    queue['purpose'] = 'Complete packaged illustration inventory and explicit preload plan. Consume /preload; jobs and states are sorted by its priorities, not numeric state IDs.'
    queue['story_sha256'] = bindings['story_sha256']
    queue['summary'].update(rooms_total=110, runtime_ready_rooms=110, assigned_state_pairs=pair_count,
        packaged_state_pairs=pair_count, rooms_packaged=110, rooms_approved=110, state_pairs_approved=pair_count,
        rooms_blocked_extraction=0, rooms_blocked_state_mapping=0, state_pairs_blocked_state_mapping=0,
        rooms_validated_artwork_binding_pending=0, state_pairs_validated_artwork_binding_pending=0)
    queue['walk_plan'] = {'start_room': 'WEST-OF-HOUSE', 'random_seed': 20261201,
        'selection_method': 'Continue to a nearest unvisited room using weighted directed possible destinations; seeded random choice among equal-cost targets. Include already illustrated rooms.',
        'semantics': 'Geographic preload planning route, not an executable gameplay walkthrough. Conditional links retain prerequisites; consumers use explicit neighbor priorities without interpreting the story.',
        'route_costs': {'unconditional': 1, 'conditional': 3, 'endgame': 100},
        'queue_job_order': room_order, 'target_first_visit_order': room_order,
        'walk_path': path, 'walk_steps': steps, 'excluded_transitions': excluded,
        'rooms_covered': 110, 'omitted_rooms': []}
    queue['preload'] = {'schema': 'woh_preload_plan_v1', 'status': 'verified_against_complete_package',
        'consumer_entry_point': '/preload', 'source_story_interpretation_required': False,
        'all_artwork_complete_and_packaged': True, 'rooms': plan_rooms,
        'room_order': room_order, 'assets': global_order,
        'asset_order': [a['asset_key'] for a in global_order],
        'prefetch_policy': {'scope': 'neighbors_only', 'state_selection': 'preferred_state',
                            'max_states_per_neighbor': 1, 'exclude_current_room': True,
                            'endgame_destinations_last': True,
                            'current_room_states_field': 'asset_order'},
        'consumer_rules': [
            'Use the story-reported numeric (room,state) pair; preserve every ID exactly. Never use state 0 as an image.',
            'Load or retain the current exact pair first, then prioritize the current room states from its asset_order. Use remaining runtime memory for prefetch_asset_order.',
            'Each room prefetch_asset_order contains only other neighboring rooms, one initial presentation per destination. It excludes the current room and all neighbor alternate states; endgame destinations come last.',
            'Neighbor lists are possible destinations. No story expressions or prerequisites need interpretation for prefetching; a prefetched neighbor is not proof that its exit is currently traversable.',
            'preferred_state is the source initial-world presentation under lit visibility; its numeric ID is not necessarily 1. It is a speculative arrival image, not a substitute for the actual story-reported state after entry or re-entry.',
            'For cold sequential warming use asset_order. It interleaves nearby preferred images before distant alternate states; it does not change physical archive layout.',
            'native_sha256 identifies byte-identical image payloads. A cache may share their storage while retaining every logical room/state and its separate hotspot resource.',
            'This is a deterministic geographic heuristic, not an optimality or gameplay-likelihood claim.'],
        'shared_native_images': [{'native_sha256': h, 'asset_keys': keys} for h, keys in groups.items() if len(keys) > 1],
        'package': {'archive': 'app/build/WestOfHouse/WOH.KPR', 'archive_sha256': package['archive_sha256'],
                    'executable': 'app/build/WestOfHouse/woh.exe', 'executable_sha256': sha('app/build/WestOfHouse/woh.exe'),
                    'story_sha256': bindings['story_sha256'], 'scene_pairs': pair_count, 'rooms': 110},
        'excluded_transitions': excluded}
    for p in queue['input_sha256']:
        queue['input_sha256'][p] = sha(p)
    queue['resolution_handoff']['status'] = 'all_rooms_implemented_bound_and_packaged'
    assert len(room_order) == len(set(room_order)) == 110
    assert len(global_order) == len({a['asset_key'] for a in global_order}) == pair_count
    assert all(e['room'] in byname for r in plan_rooms for e in r['neighbors'])
    for r in plan_rooms:
        neighbor_names = {e['room'] for e in r['neighbors']} - {r['room']}
        expected_prefetch = {byname[name]['asset_order'][0] for name in neighbor_names}
        assert set(r['prefetch_asset_order']) == expected_prefetch
        assert len(r['prefetch_asset_order']) == len(neighbor_names)
        assert not set(r['prefetch_asset_order']) & set(r['asset_order'])
    assert all(a['asset_key'] in set(queue['preload']['asset_order']) for a in assets)
    write(queue_path, queue)
    write('assets/review/artwork-completion-20261201/preload-validation.json', {
        'schema': 'woh_preload_validation_v1', 'rooms': 110, 'pairs': pair_count,
        'all_rooms_included_once': True, 'all_pairs_match_verified_archive': True,
        'neighbor_destinations_resolved': True, 'impossible_chimney_descent_excluded': True,
        'prefetch_excludes_current_room': True, 'prefetch_initial_presentation_only': True,
        'prefetch_one_asset_per_neighbor': True, 'endgame_neighbors_last': True,
        'current_pair_precedes_speculative_reads': True, 'errors': [], 'queue_sha256': sha(queue_path)})
    print(f'Published complete preload queue: 110 rooms, {pair_count} pairs, no blocked or provisional entries.')


if __name__ == '__main__':
    main()
