"""Authored ownership, review invalidation and dependency safety."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import asset
import catalog


class CatalogTests(unittest.TestCase):
    def test_story_authority_and_complete_source_selection(self):
        game=catalog.read(catalog.ROOT/'assets/catalog/game.json')
        story=catalog.read(catalog.local(game['story']))
        known=catalog.story_authority(story)
        self.assertEqual(set(game['scenes']),set(known))
        self.assertEqual(known['room-180-state-1'],'WEST-OF-HOUSE')
        self.assertEqual(known['room-201-state-2'],'ATTIC')
        with self.assertRaises(ValueError):catalog.scene_folder('room-180-state-0')
        with self.assertRaises(ValueError):catalog.scene_folder('../outside')

    def test_review_invalidation_and_explicit_approval(self):
        original=catalog.scene_folder('room-180-state-1')
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);folder=root/'assets/source/scenes/room-180/state-1'
            shutil.copytree(original,folder)
            with patch.object(catalog,'ROOT',root),patch.object(asset,'ROOT',root):
                record=catalog.read(folder/'asset.json')
                catalog.check_approval(record,folder)
                for name in ('brief','image','hotspots'):
                    path=folder/record['inputs'][name];before=path.read_bytes()
                    path.write_bytes(before+b' ')
                    with self.assertRaisesRegex(ValueError,'review and approve'):
                        catalog.check_approval(record,folder)
                    path.write_bytes(before)
                (folder/'brief.md').write_text('Explicitly reviewed revised brief.\n')
                with patch.object(catalog,'load',return_value={}):
                    result=asset.approve('room-180-state-1','Test reviewer','Brief and image reviewed')
                self.assertEqual(result['approval']['reviewer'],'Test reviewer')
                catalog.check_approval(catalog.read(folder/'asset.json'),folder)

    def test_failed_approval_preserves_record(self):
        original=catalog.scene_folder('room-180-state-1')
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);folder=root/'assets/source/scenes/room-180/state-1'
            shutil.copytree(original,folder);before=(folder/'asset.json').read_bytes()
            with patch.object(catalog,'ROOT',root),patch.object(asset,'ROOT',root),patch.object(catalog,'load',side_effect=ValueError('invalid catalog')):
                with self.assertRaisesRegex(ValueError,'invalid catalog'):
                    asset.approve('room-180-state-1','Test reviewer','Visual review')
            self.assertEqual((folder/'asset.json').read_bytes(),before)

    def test_input_paths_cannot_escape_source_tree(self):
        folder=catalog.scene_folder('room-180-state-1');record=catalog.read(folder/'asset.json')
        record['inputs']['image']='../../../../../../outside.png'
        with self.assertRaisesRegex(ValueError,'Path outside'):
            catalog.inputs(record,folder)

    def test_annotation_schema_and_codec_reject_malformed_data(self):
        path=catalog.scene_folder('room-180-state-1')/'hotspots.json';original=catalog.read(path)
        for mutate in (lambda s:s['hotspots'][0].update(rect=[255,158,2,2]),
                       lambda s:s['hotspots'][0].update(rect=[-1,0,10,10]),
                       lambda s:s['hotspots'][0].update(actions=[]),
                       lambda s:s['hotspots'][0]['actions'][0].update(command='open mailbox\nquit'),
                       lambda s:s.update(extra='unowned field')):
            scene=copy.deepcopy(original);mutate(scene)
            with self.assertRaises(ValueError):catalog.validate_hotspots(scene)
        repeated=copy.deepcopy(original);repeated['hotspots'].append(copy.deepcopy(repeated['hotspots'][0]))
        catalog.validate_hotspots(repeated)

    def test_preload_references_order_and_endgame(self):
        plan=catalog.read(catalog.ROOT/'assets/catalog/preload.json')
        keys=set(catalog.read(catalog.ROOT/'assets/catalog/game.json')['scenes'])
        catalog.validate_preload(plan,keys)
        for mutate in (lambda p:p['rooms'][0]['prefetch_asset_order'].append('room-1-state-1'),
                       lambda p:p['rooms'][0]['asset_order'].append(p['rooms'][0]['asset_order'][0]),
                       lambda p:p['rooms'][0].update(runtime_room=255),
                       lambda p:p['rooms'][0].update(prefetch_asset_order=[p['defer_until_endgame'][0],'room-78-state-1'])):
            broken=copy.deepcopy(plan);mutate(broken)
            with self.assertRaises(ValueError):catalog.validate_preload(broken,keys)

    def test_removal_dry_run_reports_dependencies_without_changes(self):
        folder=catalog.scene_folder('room-180-state-1')
        before={p.name:p.read_bytes() for p in folder.iterdir() if p.is_file()}
        result=asset.remove_plan('room-180-state-1')
        self.assertTrue(result['dry_run']);self.assertTrue(result['blocked_by_story'])
        self.assertEqual(result['story_state'],'WEST-OF-HOUSE')
        self.assertTrue(result['incoming_prefetch']);self.assertTrue(result['preload_room_orders'])
        self.assertEqual(before,{p.name:p.read_bytes() for p in folder.iterdir() if p.is_file()})
        failed=subprocess.run([sys.executable,str(Path(asset.__file__)),'remove','room-180-state-1'],capture_output=True)
        self.assertNotEqual(failed.returncode,0)

    def test_review_writes_only_generated_preview(self):
        folder=catalog.scene_folder('room-180-state-1')
        before={p.name:p.read_bytes() for p in folder.iterdir() if p.is_file()}
        result=asset.review('room-180-state-1')
        self.assertTrue(Path(result['preview']).is_file())
        self.assertTrue(Path(result['preview']).is_relative_to(catalog.ROOT/'build/assets'))
        self.assertEqual(before,{p.name:p.read_bytes() for p in folder.iterdir() if p.is_file()})


if __name__=='__main__':unittest.main()
