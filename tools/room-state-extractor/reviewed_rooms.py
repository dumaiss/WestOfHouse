"""Source-reviewed background projections for the nine artwork handoff rooms.

Portable contents, action replies and score changes stay supporting context.
The pinned source review is intentionally conservative: changed source must be
reviewed before these presentation projections can be reused.
"""
from conditions import Observation, combine, refs
from zil_source import zil, provenance

ROOMS = {'UP-A-TREE', 'DAM-LOBBY', 'SOUTH-TEMPLE', 'ROUND-ROOM',
         'GRATING-ROOM', 'MACHINE-ROOM', 'CYCLOPS-ROOM', 'SANDY-CAVE',
         'MAINTENANCE-ROOM'}
SOURCE_HASHES = {
    '1actions.zil': '443b9e0082f51b04ae053418039005945efa29945d945102cf7d494fef02fdf7',
    '1dungeon.zil': '8e223dc75ce64cff8542266101742ea73774533787c5257e8df4a262e4f02766',
    'gverbs.zil': 'e1150d6300e262f774b59fe96f8139980dfad3c41f0e93f3af49140b5f57e74e',
    'gparser.zil': '869e1391bdd1518495a9f36391ec36045f5f5af401f18edb921b5c9cfd442397',
}


def project_reviewed_room(d):
    if d.room not in ROOMS:
        return False
    from discovery import State
    from validation import validate
    source = d.source
    room = source.objects[d.room]
    origin = provenance(room.form)
    if any(source.source_hashes.get(f) != h for f, h in SOURCE_HASHES.items()):
        d.add(State('INITIAL', {'unknown': 'Reviewed room source hashes changed'},
                    'reviewed_background_projection', origin))
        return True
    action = source.property_values(room, 'ACTION')
    handler = source.index['ROUTINE'].get(zil.symbol(action[0])) if action else None
    base = tuple(zil.strings_in(source.property_values(room, 'LDESC')))
    d.reviewed_projection = {
        'handoff': 'tools/scene-images/automation/blocked-room-resolutions.json',
        'source_hashes': SOURCE_HASHES,
        'supporting_context': ['Portable contents and transient action replies do not add room backgrounds.',
                               'Fixed mechanisms and source LOOK branches remain explicit presentations.']}

    def add(name, condition=True, text=None):
        d.add(State(name, condition, 'reviewed_background_projection', origin,
                    base if text is None else text))

    def global_(name, kind='boolean'):
        return d.norm.observe(Observation('global', name, kind)).id

    def attribute(obj, flag):
        return d.norm.observe(Observation('object_attribute', obj, 'boolean', flag)).id

    def scalar_domain(name, low, high, proof, extra=True):
        condition = combine('all', [{'ref': name, 'ge': low}, {'ref': name, 'le': high}, extra])
        d.recognition_domain = {'condition': condition, 'source_proof': proof,
                                'source_hashes': SOURCE_HASHES,
                                'outside_domain': 'unknown_state_0'}

    if d.room in {'GRATING-ROOM', 'MACHINE-ROOM', 'CYCLOPS-ROOM'}:
        d.look_states(handler)
        # ZERO?/positive/negative exhaust the signed anger counter. The source
        # has an implicit empty ELSE; prove it contradictory before removing it.
        dead = validate(d.states, d.norm.observations, source)['contradictory_states']
        d.reviewed_projection['proven_impossible_candidates'] = dead
        d.states = [s for s in d.states if s.id not in dead]
    elif d.room == 'UP-A-TREE':
        d.look_states(handler)
        common = tuple(t for t in d.states[0].text if all(t in s.text for s in d.states))
        d.reviewed_projection['supporting_context'].append('The PATH object list below the tree is inventory context.')
        d.states = []
        add('INITIAL', text=common)
    elif d.room == 'SANDY-CAVE':
        counter = global_('BEACH-DIG', 'signed16')
        scalar_domain(counter, -1, 3,
            'BEACH-DIG starts at -1. SAND-FUNCTION increments it; values above 3 '
            'immediately reset to -1 and kill the player. Every write is in the pinned source.')
        table = source.index['GLOBAL']['BDIGS'].form.items[2]
        phrases = tuple(zil.strings_in(table))
        add('INITIAL', {'ref': counter, 'eq': -1})
        add('DIG-SHALLOW', {'ref': counter, 'eq': 0})
        add('DIG-DEEPER', {'ref': counter, 'eq': 1})
        scarab_parent = d.norm.observe(Observation('object_parent', 'SCARAB', 'object_ref')).id
        scarab_hidden = attribute('SCARAB', 'INVISIBLE')
        revealed = combine('all', [{'ref': counter, 'eq': 3},
                                  {'ref': scarab_parent, 'eq': 'SANDY-CAVE'},
                                  {'ref': scarab_hidden, 'eq': False}])
        add('DIG-DEEPEST', combine('all', [
            {'any': [{'ref': counter, 'eq': 2}, {'ref': counter, 'eq': 3}]},
            {'not': revealed}]), base)
        # Scene facts retain only LDESC for this room. Trace indexed action
        # descriptions separately instead of inventing scene-JSON pointers.
        for state, index in zip(d.states[1:], (0, 1, 2)):
            state.source = {**state.source, 'reviewed_background_change': {
                'table': 'BDIGS', 'index': index, 'text': phrases[index],
                'source': provenance(source.index['GLOBAL']['BDIGS'].form)}}
        add('VISIBLE-SCARAB', revealed, base)
        d.states[-1].source = {**d.states[-1].source, 'reviewed_background_change': {
            'description': 'You can see a scarab here in the sand.',
            'source': provenance(source.index['ROUTINE']['SAND-FUNCTION'].form),
            'user_direction': 'Show the unearthed scarab after discovery, never on the undug floor.'}}
        d.reviewed_projection['supporting_context'].append(
            'User-requested scarab artwork exception: counter 3, visible flag, and immediate room parent '
            'select the revealed scarab view. Taking it restores the empty deepest-hole view. '
            'INITIAL and both earlier dig stages keep the concealed scarab hidden.')
    elif d.room == 'MAINTENANCE-ROOM':
        water = global_('WATER-LEVEL', 'signed16')
        munged = attribute('MAINTENANCE-ROOM', 'RMUNGBIT')
        scalar_domain(water, -1, 13,
            'WATER-LEVEL starts at 0; blue sets 1. I-MAINT-ROOM reports the old '
            'height then increments. At 14 it mungs the room and kills an occupant. '
            'FIX-MAINT-LEAK sets -1 and cancels the event. A munged room is inaccessible.',
            {'ref': munged, 'eq': False})
        add('INITIAL', {'ref': water, 'eq': 0})
        add('LEAK-STOPPED', {'ref': water, 'eq': -1})
        bands = [('ANKLES', 1, 2), ('SHIN', 3, 4), ('KNEES', 5, 6),
                 ('HIPS', 7, 8), ('WAIST', 9, 10), ('CHEST', 11, 12), ('NECK', 13, 13)]
        for name, low, high in bands:
            add('WATER-' + name, combine('all', [{'ref': water, 'ge': low}, {'ref': water, 'le': high}]))
        d.reviewed_projection['supporting_context'].append(
            'Stopped leak uses generalized retained water by user decision. Band bounds apply at the input prompt after incrementing.')
    else:
        add('INITIAL')

    if d.room not in {'UP-A-TREE', 'DAM-LOBBY', 'SOUTH-TEMPLE'}:
        lit = global_('LIT', 'unsigned16')
        for state in d.states:
            state.condition = combine('all', [state.condition, {'ref': lit, 'ne': 0}])
        dark_origin = provenance(source.index['ROUTINE']['DESCRIBE-ROOM'].form)
        dark_origin['description'] = 'It is pitch black.'
        d.add(State('VISIBILITY-DARK', {'ref': lit, 'eq': 0},
                    'shared_darkness_description', dark_origin))
    return True
