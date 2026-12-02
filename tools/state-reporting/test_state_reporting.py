"""Compile and execute the actual Zork I source using the existing toolchain."""
import copy
import ctypes as C
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from bindings import compiled_symbols, write_bindings
from build_story import ROOT, build
from generate_states import Emitter, generate, yaml
from host_vm import VM, Context
from conditions import evaluate

OUT = ROOT/'build/state-reporting'


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.dictionary = yaml.safe_load((ROOT/'generated-room-states/room-states.yaml').read_text())

    def test_all_ready_rooms_and_stable_local_ids(self):
        text, mapping = generate(self.dictionary)
        self.assertEqual(110, sum(r['status'] == 'ready' for r in mapping['rooms']))
        self.assertEqual(0, sum(r['status'] == 'incomplete' for r in mapping['rooms']))
        self.assertEqual(110, text.count('(<EQUAL? ,HERE '))
        self.assertIn('<SETG WOH-STATE 0>', text)
        self.assertNotIn('<TELL', text)
        reversed_input = copy.deepcopy(self.dictionary)
        reversed_input['rooms'].reverse()
        for room in reversed_input['rooms']:
            room['states'].reverse()
        self.assertEqual((text, mapping), generate(reversed_input))
        for room in mapping['rooms']:
            self.assertEqual(list(range(1, len(room['states']) + 1)), [s['value'] for s in room['states']])

    def test_invalid_ready_dictionary_rejected(self):
        room = next(r for r in self.dictionary['rooms'] if r['id'] == 'WEST-OF-HOUSE')
        room['states'][1]['match'] = room['states'][0]['match']
        with self.assertRaises(ValueError):
            generate(self.dictionary)
        room['states'].pop()
        with self.assertRaises(ValueError):
            generate(self.dictionary)

    def test_signed_unsigned_parent_and_property_operators(self):
        emitter = Emitter([
            {'id': 'word', 'kind': 'global', 'symbol': 'WORD', 'value_type': 'unsigned16'},
            {'id': 'signed', 'kind': 'global', 'symbol': 'COUNT', 'value_type': 'signed16'},
            {'id': 'parent', 'kind': 'object_parent', 'object': 'BOX', 'value_type': 'object_ref'},
            {'id': 'property', 'kind': 'object_property', 'object': 'BOX', 'property': 'P?SIZE', 'value_type': 'signed16'},
        ])
        self.assertEqual('<NOT <L? <+ ,WORD -32768> 0>>', emitter.condition({'ref': 'word', 'ge': 32768}))
        self.assertEqual('<L? ,COUNT 0>', emitter.condition({'ref': 'signed', 'lt': 0}))
        self.assertEqual('<EQUAL? <LOC ,BOX> ,ROOM>', emitter.condition({'ref': 'parent', 'eq': 'ROOM'}))
        self.assertEqual('<NOT <EQUAL? <GETP ,BOX ,P?SIZE> 2>>', emitter.condition({'ref': 'property', 'ne': 2}))
        with self.assertRaises(ValueError):
            emitter.condition({'ref': 'parent', 'lt': 'ROOM'})

    def test_bindings_follow_compiler_global_order(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            data = folder/'symbols.zap'
            story = folder/'story.z3'
            raw = bytearray(1024)
            raw[0] = 3
            raw[12:14] = (64).to_bytes(2, 'big')
            story.write_bytes(raw)
            data.write_text('.GVAR PREFIX=0\n.GVAR HERE=0\n.GVAR WOH-STATE=0\n')
            manifest = write_bindings(story, data, folder/'story.WOH')
            self.assertEqual({'HERE': 1, 'WOH-STATE': 2}, manifest['globals'])
            self.assertEqual(70, len((folder/'story.WOH').read_bytes()))


class StoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = build(OUT/'baseline', baseline=True)
        cls.instrumented = build(OUT/'instrumented')
        cls.library = OUT/'libzvm-host.so'
        subprocess.run(['cc', '-shared', '-fPIC', '-O2', '-DZVM_PROFILE=1',
                        '-I'+str(ROOT/'libzvm/tests/host/include'), '-I'+str(ROOT/'libzvm/include'),
                        '-I'+str(ROOT/'libzvm/src'), '-I'+str(ROOT/'libzvm/tests'),
                        *map(str, sorted((ROOT/'libzvm/src').glob('*.c'))),
                        str(ROOT/'libzvm/tests/state_report.c'), '-o', str(cls.library)], check=True)
        cls.symbols = compiled_symbols(cls.instrumented/'zork1_data.zap')
        cls.mapping = json.loads((ROOT/'generated-zil/woh-state-ids.json').read_text())
        cls.dictionary = yaml.safe_load((ROOT/'generated-room-states/room-states.yaml').read_text())
        cls.results = {}

    @classmethod
    def tearDownClass(cls):
        (OUT/'host-acceptance.json').write_text(json.dumps(cls.results, indent=2) + '\n')

    def machine(self):
        vm = VM(self.library, self.instrumented/'ZORK1.Z3')
        vm.advance()
        return vm

    def observed(self, vm):
        # Exercise exactly the C adapter used by target ZVMTest, not a second
        # symbolic selector or hard-coded compiled-global location.
        report = (C.c_uint8 * 3)()
        payload = (C.c_uint8 * 70).from_buffer_copy((self.instrumented/'ZORK1.WOH').read_bytes())
        header = (C.c_uint8 * 64).from_buffer_copy(vm.original_header)
        init = vm.lib.woh_state_report_init
        init.argtypes = [C.c_void_p, C.c_void_p, C.c_uint16, C.c_void_p]
        self.assertEqual(1, init(report, payload, 70, header))
        read = vm.lib.woh_state_report_read
        read.argtypes = [C.POINTER(Context), C.c_void_p, C.POINTER(C.c_uint16), C.POINTER(C.c_uint16)]
        here, state = C.c_uint16(), C.c_uint16()
        before = bytes(vm.story)
        self.assertEqual(0, read(C.byref(vm.context), report, C.byref(here), C.byref(state)))
        self.assertEqual(before, bytes(vm.story))
        return here.value, state.value

    def place(self, vm, name):
        target = self.symbols['objects'][name]
        vm.move_object(vm.global_value(self.symbols['globals']['PLAYER']), target)
        vm.set_global(self.symbols['globals']['HERE'], target)

    def test_initial_transition_and_window(self):
        vm = self.machine()
        pairs = [self.observed(vm)]
        for command in ['north', 'east', 'open window', 'close window']:
            vm.advance(command)
            pairs.append(self.observed(vm))
        objects = self.symbols['objects']
        self.assertEqual([(objects['WEST-OF-HOUSE'], 1), (objects['NORTH-OF-HOUSE'], 1),
                          (objects['EAST-OF-HOUSE'], 1), (objects['EAST-OF-HOUSE'], 2),
                          (objects['EAST-OF-HOUSE'], 1)], pairs)
        self.results['normal_transitions_and_window'] = pairs

    def test_global_dependent_state(self):
        vm = self.machine()
        seen = []
        for won in (0, 1, 0):
            vm.set_global(self.symbols['globals']['WON-FLAG'], won)
            vm.advance('look')
            seen.append(self.observed(vm)[1])
        self.assertEqual([1, 2, 1], seen)
        self.results['won_flag_fixture'] = seen

    def test_dam_multiple_observations(self):
        vm = self.machine()
        self.place(vm, 'DAM-ROOM')
        room = next(r for r in self.dictionary['rooms'] if r['id'] == 'DAM-ROOM')
        mapping = next(r for r in self.mapping['rooms'] if r['room'] == 'DAM-ROOM')
        numeric = {s['id']: s['value'] for s in mapping['states']}
        results = []
        for values in itertools.product((False, True), repeat=3):
            readings = dict(zip(('GATE-FLAG', 'GATES-OPEN', 'LOW-TIDE'), values))
            for key, value in readings.items():
                vm.set_global(self.symbols['globals'][key], int(value))
            vm.advance('look')
            actual = self.observed(vm)
            matches = [s for s in room['states'] if evaluate(s['match'], readings)]
            self.assertEqual(1, len(matches))
            self.assertEqual((self.symbols['objects']['DAM-ROOM'], numeric[matches[0]['id']]), actual)
            results.append({'values': readings, 'state': actual[1]})
        self.assertEqual(set(range(1, 9)), {r['state'] for r in results})
        self.results['dam_room_fixture'] = results

    def test_out_of_domain_room_and_reset(self):
        vm = self.machine()
        self.place(vm, 'SANDY-CAVE')
        vm.set_global(self.symbols['globals']['BEACH-DIG'], -32768)
        vm.set_global(self.symbols['globals']['WOH-STATE'], 99)
        vm.advance('look')
        self.assertEqual((self.symbols['objects']['SANDY-CAVE'], 0), self.observed(vm))
        self.results['out_of_domain_sandy_cave'] = self.observed(vm)

    def test_living_room_all_eight_presentations(self):
        vm = self.machine()
        self.place(vm, 'LIVING-ROOM')
        room = next(r for r in self.dictionary['rooms'] if r['id'] == 'LIVING-ROOM')
        mapping = next(r for r in self.mapping['rooms'] if r['room'] == 'LIVING-ROOM')
        numeric = {s['id']: s['value'] for s in mapping['states']}
        trap = self.symbols['objects']['TRAP-DOOR']
        results = []
        for magic, rug, opened in itertools.product((False, True), repeat=3):
            readings = {'MAGIC-FLAG': magic, 'RUG-MOVED': rug, 'TRAP-DOOR.OPENBIT': opened}
            vm.set_global(self.symbols['globals']['MAGIC-FLAG'], int(magic))
            vm.set_global(self.symbols['globals']['RUG-MOVED'], int(rug))
            vm.attribute(trap, self.symbols['constants']['OPENBIT'], opened)
            text = vm.advance('look').decode('ascii')
            matches = [s for s in room['states'] if evaluate(s['match'], readings)]
            self.assertEqual(1, len(matches))
            actual = self.observed(vm)
            self.assertEqual((self.symbols['objects']['LIVING-ROOM'], numeric[matches[0]['id']]), actual)
            self.assertEqual(magic, 'cyclops-shaped' in text)
            self.assertEqual(opened, 'open trap door' in text)
            results.append({'values': readings, 'state': actual[1]})
        self.assertEqual(set(range(1, 9)), {r['state'] for r in results})
        self.results['living_room_fixture'] = results

    def test_house_walkthrough_preserves_gameplay_and_reports_attic(self):
        baseline = VM(self.library, self.baseline/'ZORK1.Z3')
        instrumented = VM(self.library, self.instrumented/'ZORK1.Z3')
        commands = [None, 'north', 'east', 'open window', 'enter', 'west',
                    'take lamp', 'turn on lamp', 'east', 'up', 'look', 'down',
                    'west', 'move rug', 'open trap door', 'close trap door']
        results = []
        for command in commands:
            self.assertEqual(baseline.advance(command), instrumented.advance(command), command)
            here, state = self.observed(instrumented)
            self.assertGreater(state, 0)
            if command == 'up':
                self.assertEqual((self.symbols['objects']['ATTIC'], 1), (here, state))
            results.append({'command': command, 'room': here, 'state': state})
        self.assertNotEqual(results[-4]['state'], results[-3]['state'])
        self.assertNotEqual(results[-3]['state'], results[-2]['state'])
        self.assertEqual(results[-3]['state'], results[-1]['state'])
        self.results['house_walkthrough'] = results

    def test_attic_and_cellar_use_shared_light_not_lantern_inventory(self):
        vm = self.machine()
        for command in ['north', 'east', 'open window', 'enter', 'up']:
            vm.advance(command)
        self.assertEqual((self.symbols['objects']['ATTIC'], 2), self.observed(vm))
        self.assertIn(b'pitch black', vm.advance('look'))
        # Return by the known stair rather than attempting random dark movement.
        for command in ['down', 'west', 'take lamp', 'east', 'up']:
            vm.advance(command)
        self.assertEqual((self.symbols['objects']['ATTIC'], 2), self.observed(vm))
        states = []
        for command, expected in [('turn on lamp', 1), ('turn off lamp', 2), ('turn on lamp', 1)]:
            vm.advance(command)
            self.assertEqual((self.symbols['objects']['ATTIC'], expected), self.observed(vm))
            states.append(self.observed(vm))
        for command in ['down', 'west', 'move rug', 'open trap door', 'down']:
            vm.advance(command)
        self.assertEqual((self.symbols['objects']['CELLAR'], 1), self.observed(vm))
        for command, expected in [('turn off lamp', 2), ('turn on lamp', 1)]:
            vm.advance(command)
            self.assertEqual((self.symbols['objects']['CELLAR'], expected), self.observed(vm))
            states.append(self.observed(vm))
        self.results['house_visibility_transitions'] = states

    def test_loud_room_shared_input_path(self):
        vm = self.machine()
        self.place(vm, 'ROUND-ROOM')
        vm.move_object(self.symbols['objects']['LAMP'], vm.global_value(self.symbols['globals']['PLAYER']))
        vm.attribute(self.symbols['objects']['LAMP'], self.symbols['constants']['ONBIT'], True)
        for key in ('GATES-OPEN', 'LOW-TIDE', 'LOUD-FLAG'):
            vm.set_global(self.symbols['globals'][key], 0)
        vm.advance('east')
        self.assertEqual((self.symbols['objects']['LOUD-ROOM'], 2), self.observed(vm))
        vm.advance('echo')
        self.assertEqual((self.symbols['objects']['LOUD-ROOM'], 1), self.observed(vm))
        self.results['loud_room_shared_read'] = self.observed(vm)

    def test_shaft_basket_commands_and_draft(self):
        results = []
        for room in ('SHAFT-ROOM', 'LOWER-SHAFT'):
            vm = self.machine()
            self.place(vm, room)
            player = vm.global_value(self.symbols['globals']['PLAYER'])
            vm.move_object(self.symbols['objects']['LAMP'], player)
            vm.move_object(self.symbols['objects']['MATCH'], player)
            sequence = [('turn on lamp', 1), ('lower basket', 2),
                        ('raise basket', 1), ('turn off lamp', 3),
                        ('light match', 1 if room == 'SHAFT-ROOM' else 3)]
            for command, expected in sequence:
                text = vm.advance(command)
                self.assertEqual((self.symbols['objects'][room], expected), self.observed(vm),
                                 (room, command, text))
                if room == 'LOWER-SHAFT' and command == 'light match':
                    self.assertIn(b'match goes out instantly', text)
                results.append({'room': room, 'command': command, 'state': expected})
        self.results['shaft_commands_and_draft'] = results

    def test_shaft_light_moves_with_basket(self):
        results = []
        for room in ('SHAFT-ROOM', 'LOWER-SHAFT'):
            vm = self.machine()
            self.place(vm, room)
            objects, globals_ = self.symbols['objects'], self.symbols['globals']
            lamp = objects['LAMP']
            vm.move_object(lamp, objects['RAISED-BASKET'])
            vm.attribute(lamp, self.symbols['constants']['ONBIT'], True)
            if room == 'LOWER-SHAFT':
                # Establish the lowered fixture consistently, then use a real
                # RAISE command to move its only light away from the player.
                vm.move_object(objects['RAISED-BASKET'], objects['LOWER-SHAFT'])
                vm.move_object(objects['LOWERED-BASKET'], objects['SHAFT-ROOM'])
                vm.set_global(globals_['CAGE-TOP'], 0)
            vm.advance('look')
            self.assertEqual((objects[room], 1 if room == 'SHAFT-ROOM' else 2), self.observed(vm))
            command = 'lower basket' if room == 'SHAFT-ROOM' else 'raise basket'
            vm.advance(command)
            self.assertEqual((objects[room], 3), self.observed(vm))
            self.assertEqual(0, vm.global_value(globals_['LIT']))
            results.append({'room': room, 'command': command, 'state': 3})
        self.results['shaft_moving_light'] = results

    def test_completed_room_states_and_counter_domains(self):
        cases = {
            'UP-A-TREE': [({}, {})], 'DAM-LOBBY': [({}, {})], 'SOUTH-TEMPLE': [({}, {})],
            'ROUND-ROOM': [({}, {})],
            'GRATING-ROOM': [({'GRUNLOCK': unlocked}, {'GRATE': {'OPENBIT': opened}})
                             for opened, unlocked in itertools.product((False, True), repeat=2)],
            'MACHINE-ROOM': [({}, {'MACHINE': {'OPENBIT': opened}}) for opened in (False, True)],
            'CYCLOPS-ROOM': [({'MAGIC-FLAG': magic, 'CYCLOPS-FLAG': asleep, 'CYCLOWRATH': anger}, {})
                             for magic, asleep, anger in itertools.product((0, 1), (0, 1), (-1, 0, 1))],
            'SANDY-CAVE': [({'BEACH-DIG': n}, {}) for n in (-32768, -2, -1, 0, 1, 2, 3, 4, 32767)],
            'MAINTENANCE-ROOM': [({'WATER-LEVEL': n}, {}) for n in (-32768, -2, -1, *range(15), 32767)],
        }
        results = []
        for name, fixtures in cases.items():
            room = next(r for r in self.dictionary['rooms'] if r['id'] == name)
            numbers = {s['id']: s['value'] for r in self.mapping['rooms']
                       if r['room'] == name for s in r['states']}
            for globals_, attributes in fixtures:
                vm = self.machine()
                self.place(vm, name)
                player = vm.global_value(self.symbols['globals']['PLAYER'])
                vm.move_object(self.symbols['objects']['LAMP'], player)
                vm.attribute(self.symbols['objects']['LAMP'], self.symbols['constants']['ONBIT'], True)
                for key, value in globals_.items():
                    vm.set_global(self.symbols['globals'][key], value)
                for obj, flags in attributes.items():
                    for flag, enabled in flags.items():
                        vm.attribute(self.symbols['objects'][obj], self.symbols['constants'][flag], enabled)
                vm.advance('look')
                values = {}
                for o in room['observe']:
                    if o['kind'] == 'global':
                        value = vm.global_value(self.symbols['globals'][o['symbol']])
                        if o['value_type'] == 'signed16' and value >= 32768:
                            value -= 65536
                    elif o['kind'] == 'object_parent':
                        entry = vm.object_entry(self.symbols['objects'][o['object']])
                        parent = vm.story[entry + 4]
                        value = next((name for name, number in self.symbols['objects'].items()
                                      if number == parent), None)
                    else:
                        entry = vm.object_entry(self.symbols['objects'][o['object']])
                        flag = self.symbols['constants'][o['attribute']]
                        value = bool(vm.story[entry + flag // 8] & (0x80 >> (flag & 7)))
                    values[o['id']] = value
                valid = evaluate(room.get('recognition_domain', {}).get('condition', True), values)
                matches = [s for s in room['states'] if evaluate(s['match'], values)] if valid else []
                expected = numbers[matches[0]['id']] if matches else 0
                self.assertEqual((self.symbols['objects'][name], expected), self.observed(vm), (name, values))
                results.append({'room': name, 'values': values, 'state': expected})
        self.results['completed_room_fixtures'] = results

    def test_maintenance_water_uses_post_event_prompt_level(self):
        vm = self.machine()
        self.place(vm, 'MAINTENANCE-ROOM')
        player = vm.global_value(self.symbols['globals']['PLAYER'])
        vm.move_object(self.symbols['objects']['LAMP'], player)
        vm.attribute(self.symbols['objects']['LAMP'], self.symbols['constants']['ONBIT'], True)
        vm.move_object(self.symbols['objects']['PUTTY'], player)
        numeric = {s['id']: s['value'] for r in self.mapping['rooms']
                   if r['room'] == 'MAINTENANCE-ROOM' for s in r['states']}
        trace = []
        for command in ['push blue button', 'wait', 'wait', 'plug leak with gunk']:
            text = vm.advance(command).decode('ascii')
            level = vm.global_value(self.symbols['globals']['WATER-LEVEL'])
            symbolic = ('LEAK-STOPPED' if level == 65535 else 'WATER-ANKLES' if level <= 2
                        else 'WATER-SHIN' if level <= 4 else 'WATER-KNEES')
            self.assertEqual(numeric[symbolic], self.observed(vm)[1], (command, level, text))
            trace.append({'command': command, 'prompt_water_level': level, 'state': symbolic, 'text': text})
        self.assertEqual(65535, trace[-1]['prompt_water_level'])
        self.results['maintenance_event_timing'] = trace

    def test_metadata_rejection(self):
        vm = self.machine()
        report = (C.c_uint8 * 3)()
        data = bytearray((self.instrumented/'ZORK1.WOH').read_bytes())
        header = (C.c_uint8 * 64).from_buffer_copy(vm.original_header)
        init = vm.lib.woh_state_report_init
        init.argtypes = [C.c_void_p, C.c_void_p, C.c_uint16, C.c_void_p]
        for index in (0, 6, 20, 69):
            corrupted = data.copy()
            corrupted[index] ^= 1
            payload = (C.c_uint8 * 70).from_buffer_copy(corrupted)
            self.assertEqual(0, init(report, payload, 70, header))
            self.assertEqual(0, report[2])
        payload = (C.c_uint8 * 70).from_buffer_copy(data)
        self.assertEqual(0, init(report, payload, 69, header))
        self.assertEqual(1, init(report, payload, 70, header))

    def test_gameplay_regression_and_instruction_cost(self):
        baseline = VM(self.library, self.baseline/'ZORK1.Z3')
        instrumented = VM(self.library, self.instrumented/'ZORK1.Z3')
        b_symbols = compiled_symbols(self.baseline/'zork1_data.zap')
        self.assertEqual(b_symbols['objects'], self.symbols['objects'])
        commands = [None, 'look', 'open mailbox', 'take leaflet', 'read leaflet', 'inventory',
                    'score', 'look', 'examine mailbox', 'close mailbox', 'open mailbox',
                    'north', 'east', 'open window', 'close window', 'quit', 'y']
        results = []
        b_before = i_before = 0
        digest = hashlib.sha256()
        for command in commands:
            if command == 'quit':
                instrumented.set_global(self.symbols['globals']['WOH-STATE'], 4242)
            b_text = baseline.advance(command)
            i_text = instrumented.advance(command)
            self.assertEqual(b_text, i_text, command)
            self.assertEqual(baseline.last_status, instrumented.last_status)
            if command in ('quit', 'y'):
                self.assertEqual(4242, instrumented.global_value(self.symbols['globals']['WOH-STATE']))
            self.assertEqual(baseline.status_events, instrumented.status_events)
            for name in ('HERE', 'SCORE', 'MOVES', 'PLAYER', 'WINNER', 'WON-FLAG'):
                self.assertEqual(baseline.global_value(b_symbols['globals'][name]),
                                 instrumented.global_value(self.symbols['globals'][name]), (command, name))
            for object_id in self.symbols['objects'].values():
                b = baseline.object_entry(object_id)
                i = instrumented.object_entry(object_id)
                self.assertEqual(baseline.story[b:b + 7], instrumented.story[i:i + 7])
            digest.update(b_text)
            b_count, i_count = baseline.instructions - b_before, instrumented.instructions - i_before
            results.append({'command': command, 'baseline_instructions': b_count,
                            'instrumented_instructions': i_count, 'added_instructions': i_count - b_count})
            b_before, i_before = baseline.instructions, instrumented.instructions
        self.assertEqual(5, instrumented.last_status)
        # Confirmation is a separate native READ: resolver is not called again.
        self.assertEqual(0, results[-1]['added_instructions'])
        self.assertLessEqual(results[-2]['added_instructions'], 1)  # Return from preceding WOH-READ only.
        self.results['regression'] = {'turns': results, 'identical_output_sha256': digest.hexdigest(),
                                      'termination': 'ZVM_FINISHED',
                                      'fixture_note': 'Global/Dam fixtures use public logical writes; no full win walkthrough claimed.'}

    def test_reproducible_story(self):
        with tempfile.TemporaryDirectory(dir=OUT) as directory:
            repeated = build(directory)
            self.assertEqual((self.instrumented/'ZORK1.Z3').read_bytes(), (repeated/'ZORK1.Z3').read_bytes())
            self.assertEqual((self.instrumented/'ZORK1.WOH').read_bytes(), (repeated/'ZORK1.WOH').read_bytes())


if __name__ == '__main__':
    unittest.main()
