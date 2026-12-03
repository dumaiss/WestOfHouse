#!/usr/bin/env python3
"""Inspect, validate, review and build the game's explicitly selected assets."""
import argparse
import json
from pathlib import Path
import shutil
import sys

import catalog
from catalog import ROOT, read, sha, inputs, scene_folder


def emit(value):
    print(json.dumps(value,ensure_ascii=False,indent=2))


def record_path(key):
    if catalog.KEY.fullmatch(key):
        return scene_folder(key)/'asset.json'
    if key in ('title','music','story'):
        value=read(ROOT/'assets/catalog/game.json')[key]
        if value is None:
            raise ValueError('Asset is not selected: '+key)
        return catalog.local(value)
    raise ValueError('Unknown asset: '+key)


def review(key):
    """Render editable annotations; never change source pixels or menus."""
    from PIL import Image, ImageDraw
    path=record_path(key);folder=path.parent;record=read(path);paths=inputs(record,folder)
    if record.get('type') in ('music','ui'):
        return {'asset':key,'inputs':{name:str(p) for name,p in paths.items()},
                'review':'Inspect/play the authoritative native input and original/master before approval.'}
    annotations = read(paths['hotspots']);catalog.validate_hotspots(annotations)
    output = ROOT/'build/assets/previews';output.mkdir(parents=True,exist_ok=True)
    with Image.open(paths['image']) as source:
        image = source.convert('RGB');draw = ImageDraw.Draw(image)
        for spot in annotations['hotspots']:
            x,y,w,h = spot['rect']
            draw.rectangle((x,y,x+w-1,y+h-1),outline='magenta',width=1)
            draw.text((x,y),spot['label'],fill='white',stroke_width=1,stroke_fill='black')
        path = output/(key+'.png');image.save(path)
    return {'asset':key,'preview':str(path),'hotspots':annotations['hotspots']}


def remove_plan(key):
    folder = scene_folder(key);record = read(folder/'asset.json')
    game = read(ROOT/'assets/catalog/game.json');plan = read(ROOT/'assets/catalog/preload.json')
    story = read(catalog.local(game['story']));known = catalog.story_authority(story)
    return {'asset':key,'dry_run':True,'selected':key in game['scenes'],
            'story_state':known.get(key),'blocked_by_story':key in known,
            'preload_room_orders':[r['runtime_room'] for r in plan['rooms'] if key in r['asset_order']],
            'incoming_prefetch':[r['runtime_room'] for r in plan['rooms'] if key in r['prefetch_asset_order']],
            'deferred':key in plan['defer_until_endgame'],
            'owned_files':[str(p.relative_to(ROOT)) for p in sorted(folder.iterdir()) if p.is_file()],
            'shared_inputs':[str(p.relative_to(ROOT)) for p in inputs(record,folder).values() if p.parent != folder],
            'instructions':'Resolve story/state selection and preload references before removing the folder. Shared inputs require a separate consumer check.'}


def approve(key,reviewer,note):
    path=record_path(key);folder=path.parent;record=read(path)
    if key=='story':raise ValueError('Story is validated by its build and binding sidecar')
    paths=inputs(record,folder)
    if 'hotspots' in paths:catalog.validate_hotspots(read(paths['hotspots']))
    if not reviewer.strip() or not note.strip():
        raise ValueError('A reviewer and review note are required')
    record['approval'] = {'reviewer':reviewer,'note':note,
                          'sha256':{name:sha(p) for name,p in paths.items()}}
    # Check the entire declaration before retaining a review update.
    previous = path.read_bytes()
    try:
        path.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
        catalog.load()
    except Exception:
        path.write_bytes(previous)
        raise
    return {'asset':key,'approval':record['approval']}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command',required=True)
    listing = sub.add_parser('list');listing.add_argument('--json',action='store_true')
    for name in ('inspect','remove','approve'):
        command = sub.add_parser(name);command.add_argument('asset')
        if name == 'remove':command.add_argument('--dry-run',action='store_true',required=True)
        if name == 'approve':
            command.add_argument('--reviewer',required=True);command.add_argument('--note',required=True)
    sub.add_parser('validate')
    command = sub.add_parser('review');command.add_argument('asset',nargs='?')
    command = sub.add_parser('build',add_help=False)
    command.add_argument('build_arguments',nargs=argparse.REMAINDER)
    sub.add_parser('clean')
    # Build options are owned by build.py, without a second option schema.
    if len(sys.argv)>1 and sys.argv[1]=='build':
        import build
        sys.argv=[sys.argv[0],*sys.argv[2:]];build.main();return
    args = p.parse_args()
    if args.command == 'clean':
        shutil.rmtree(ROOT/'build/assets',ignore_errors=True);return
    if args.command == 'list':
        game = read(ROOT/'assets/catalog/game.json')
        keys=[*game['scenes'],'title','story']+(['music'] if game['music'] else [])
        if args.json:emit(keys)
        else:print('\n'.join(keys))
    elif args.command == 'inspect':
        path=record_path(args.asset);record=read(path)
        emit({'record':record,'inputs':{k:str(v) for k,v in inputs(record,path.parent).items()} if 'inputs' in record else {}})
    elif args.command == 'remove':emit(remove_plan(args.asset))
    elif args.command == 'approve':emit(approve(args.asset,args.reviewer,args.note))
    elif args.command == 'review':
        keys = [args.asset] if args.asset else read(ROOT/'assets/catalog/game.json')['scenes']
        emit([review(key) for key in keys])
    elif args.command == 'validate':
        manifest = catalog.load();pairs = catalog.declaration(manifest)
        emit({'resources':len(manifest['resources']),'scenes':len(pairs['scene']),
              'rooms':len({r for r,_ in pairs['scene']}),'reviewed_inputs':True})


if __name__ == '__main__':
    try:main()
    except (ValueError,KeyError,OSError) as error:
        raise SystemExit('assets: '+str(error)) from None
