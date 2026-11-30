"""Reject a story layout that a held story mapping cannot run under.

The story's pages are shown in the data zone `story`; the VM and its
callers run wherever the placer put them, so the check is that the story
callbacks and the output hooks (reached through function pointers) are
permanent and that no segment is linked in the story zone.  The SDK placer
computes the call closure; this check pins the intended roots in the
packaged application's placement report.
"""
import json
from pathlib import Path
import sys

required = {'mapped_story.rel', 'game_output.rel'}
report = json.loads(Path(sys.argv[1]).read_text())
units = report['units']
for member in sorted(required):
    found = sorted(set(where for path, where in units.items()
                       if Path(path).name.split('_', 1)[-1] == member))
    if found != ['permanent']:
        raise SystemExit(f'the story callbacks need {member} permanent; got {found}')
story = [z for z in report['zones'] if z.get('name') == 'story']
if not story or story[0].get('use') != 'data':
    raise SystemExit('no data zone story')
for segment in report['segments']:
    if segment['zone_name'] == 'story':
        raise SystemExit(f"segment {segment['name']} is linked in the story zone")
print(f'story mapping: OK ({len(required)} callback members permanent, '
      f'{len(report["segments"])} segments outside the story zone)')
