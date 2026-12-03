import hashlib, json, os, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path('/home/kitamura/Documents/WestOfHouse')
SRC=ROOT/'assets/source/maze-scenes-followup-20261202'
REV=ROOT/'assets/review/maze-scenes-followup-20261202'
KIMG=Path('/home/kitamura/Documents/ZephyrOS/build-mk2/sys/kos-sdk-0.2.0-mk2/tools/kimg.py')
sys.path.insert(0,str(ROOT/'tools/scene-hotspots'))
from codec import encode,decode
import jsonschema

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p): return str(Path(p).relative_to(ROOT))

def prepare(path):
    with Image.open(path) as im:
        im=im.convert('RGB'); w,h=im.size; target=256/159
        if w/h>target:
            cw=int(h*target); x=(w-cw)//2; box=(x,0,x+cw,h)
        else:
            ch=int(w/target); y=(h-ch)//2; box=(0,y,w,y+ch)
        return im.crop(box).resize((256,159),Image.Resampling.BOX),list(box),[w,h]

# Reused originals and new originals; every conceptual presentation remains unbound.
items=[
 ('grating-open','GRATING-ROOM',57,'OPEN','grating-open.png','grating-open.md','copied-selected','assets/source/maze-cyclops-resolutions-20261201/originals/grating-open.png','exec-6f18d512-4859-4567-b723-9507cedf9379.png'),
 ('grating-closed-unlocked','GRATING-ROOM',57,'CLOSED-UNLOCKED','grating-closed-unlocked.png','grating-closed-unlocked.md','copied-selected','assets/source/maze-cyclops-resolutions-20261201/originals/grating-closed-unlocked.png','exec-5a9f4c2f-1050-41a6-91e4-bfb1c900cee7.png'),
 ('grating-closed-locked','GRATING-ROOM',57,'CLOSED-LOCKED','grating-closed-locked.png','grating-closed-locked.md','copied-selected','assets/source/maze-cyclops-resolutions-20261201/originals/grating-closed-locked.png','exec-637dad65-befc-4011-9ffa-1643ed48710a.png'),
 ('grating-dark','GRATING-ROOM',57,'VISIBILITY-DARK','grating-dark.png',None,'procedural-black',None,None),
 ('cyclops-sleeping','CYCLOPS-ROOM',185,'SLEEPING','cyclops-sleeping-one-eye.png','cyclops-sleeping-one-eye.md','imagegen','assets/source/maze-scenes-followup-20261202/originals/cyclops-blocking-one-eye.png','exec-0af1a36f-855e-49e9-a66e-9ac5dd73a69f.png'),
 ('cyclops-gone-opening','CYCLOPS-ROOM',185,'GONE-EAST-OPENING','cyclops-gone-opening.png','cyclops-gone-opening.md','copied-selected','assets/source/maze-cyclops-resolutions-20261201/originals/cyclops-gone-opening.png','exec-e948618d-ca15-4d4d-9e1f-c53cab1d2342.png'),
 ('cyclops-blocking','CYCLOPS-ROOM',185,'BLOCKING','cyclops-blocking-one-eye.png','cyclops-blocking-one-eye.md','imagegen','assets/source/maze-scenes-followup-20261202/originals/cyclops-blocking-one-eye.png','exec-a474079e-9955-47d5-b16b-a4396b8b7a10.png'),
 ('cyclops-hungry','CYCLOPS-ROOM',185,'HUNGRY','cyclops-hungry-one-eye.png','cyclops-hungry-one-eye.md','imagegen','assets/source/maze-scenes-followup-20261202/originals/cyclops-blocking-one-eye.png','exec-e59152e7-239e-421c-949d-0ad127b9acbd.png'),
 ('cyclops-gasping','CYCLOPS-ROOM',185,'GASPING','cyclops-gasping-one-eye.png','cyclops-gasping-one-eye.md','imagegen','assets/source/maze-scenes-followup-20261202/originals/cyclops-blocking-one-eye.png','exec-14d6d2b6-38b8-4289-85da-666688d7d1db.png'),
 ('cyclops-dark','CYCLOPS-ROOM',185,'VISIBILITY-DARK','cyclops-dark.png',None,'procedural-black',None,None),
 ('round-room-lit','ROUND-ROOM',107,'INITIAL','round-room-lit.png','round-room-lit.md','imagegen','assets/source/caves-cyclops-20261129/originals/room-44-state-1.png','exec-925653e8-6571-44e0-a6b9-386ac8c099e0.png'),
 ('round-room-dark','ROUND-ROOM',107,'VISIBILITY-DARK','round-room-dark.png',None,'procedural-black',None,None),
]
records=[]
for slug,room,num,presentation,orig_name,prompt_name,origin,ref,callid in items:
    original=SRC/'originals'/orig_name
    if origin=='procedural-black':
        Image.new('RGB',(256,159),(0,0,0)).save(original)
        rgb=Image.open(original).convert('RGB'); crop=[0,0,256,159]; raw_size=[256,159]
    else:
        rgb,crop,raw_size=prepare(original)
    rgb_path=REV/'rgb'/f'{slug}.png'; rgb_path.parent.mkdir(parents=True,exist_ok=True); rgb.save(rgb_path)
    yae_dir=REV/'yae'; yae_dir.mkdir(parents=True,exist_ok=True)
    kimg_path=yae_dir/f'{slug}.kimg'; yae_png=yae_dir/f'{slug}.png'
    subprocess.run([sys.executable,str(KIMG),'convert',str(rgb_path),str(kimg_path),'--mode','yae','--size','256x159','--resample','box','--yjk-quality','optimized'],check=True)
    subprocess.run([sys.executable,str(KIMG),'preview',str(kimg_path),str(yae_png)],check=True)
    packed=kimg_path.read_bytes()
    if packed[:4]!=b'KIMG' or len(packed)!=16+256*159: raise ValueError('bad KIMG '+slug)
    prompt_path=(SRC/'prompts'/prompt_name) if prompt_name else None
    records.append({'slug':slug,'room':room,'runtime_room':num,'presentation':presentation,'runtime_state':None,'binding':'unbound-concept','asset_key':f'room-{num}-state-unbound','origin':origin,'original':rel(original),'original_sha256':sha(original),'prompt':rel(prompt_path) if prompt_path else None,'prompt_sha256':sha(prompt_path) if prompt_path else None,'imagegen_call_id':callid,'reference':ref,'reference_sha256':sha(ROOT/ref) if ref else None,'reference_role':'continuity / architecture anchor' if ref else None,'source_dimensions':raw_size,'crop_box':crop,'rgb_preview':rel(rgb_path),'rgb_sha256':sha(rgb_path),'kimg':rel(kimg_path),'kimg_sha256':sha(kimg_path),'yae_preview':rel(yae_png),'yae_preview_sha256':sha(yae_png),'status':'approved_unbound_runtime_binding_pending'})

# Contact sheets with captions.
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',12)
def sheet(key,out,original=False):
    cols=3; tw,th=(320,240) if original else (256,159); cellw,cellh=tw+20,th+45
    canvas=Image.new('RGB',(cols*cellw,((len(records)+cols-1)//cols)*cellh),'#202328'); d=ImageDraw.Draw(canvas)
    for i,r in enumerate(records):
        p=ROOT/r[key]; im=Image.open(p).convert('RGB'); im.thumbnail((tw,th),Image.Resampling.LANCZOS)
        x=(i%cols)*cellw+10; y=(i//cols)*cellh
        canvas.paste(im,(x+(tw-im.width)//2,y+(th-im.height)//2))
        d.text((x,y+th+3),r['slug'],font=font,fill='white')
        d.text((x,y+th+20),f"{r['room']} / {r['presentation']}",font=font,fill='#e0c88a')
    canvas.save(out)
sheet('original','assets/review/maze-scenes-followup-20261202/contact-sheet-originals.png',True)
sheet('rgb_preview','assets/review/maze-scenes-followup-20261202/contact-sheet-rgb.png')
sheet('yae_preview','assets/review/maze-scenes-followup-20261202/contact-sheet-yae.png')

# Image-specific visual observations: all dark rooms are explicitly empty. Lit
# geometry is documented; semantic hotspot rectangles await authoritative state
# partition/runtime bindings and parser review for these blocked source records.
spot_defs={
 'grating-open':[('GRATE','Grate',[72,0,122,47],[('LOOK','look at grate','gsyntax.zil',301,['SRC-OBJECT-GRATE']),('UP','up','1dungeon.zil',1671,['SRC-ROOM-GRATING-ROOM'])],'Upper grate aperture is clearly visible.')],
 'grating-closed-unlocked':[('GRATE','Grate',[72,0,122,47],[('LOOK','look at grate','gsyntax.zil',301,['SRC-OBJECT-GRATE']),('OPEN','open grate','gsyntax.zil',337,['SRC-OBJECT-GRATE'])],'Closed overhead grate is clearly visible.')],
 'grating-closed-locked':[('GRATE','Grate',[72,0,122,47],[('LOOK','look at grate','gsyntax.zil',301,['SRC-OBJECT-GRATE']),('OPEN','open grate','gsyntax.zil',337,['SRC-OBJECT-GRATE'])],'Locked overhead grate is clearly visible.')],
}
for r in records:
    if r['room']=='CYCLOPS-ROOM' and r['presentation']!='VISIBILITY-DARK':
        if r['presentation']=='GONE-EAST-OPENING':
            spot_defs[r['slug']]=[
              ('CYCLOPS-ROOM.EAST','East opening',[130,22,78,74],[('EAST','east','1dungeon.zil',1732,['SRC-ROOM-CYCLOPS-ROOM'])],'Cyclops-sized east opening is visible.'),
              ('CYCLOPS-ROOM.NORTHWEST','Northwest passage',[18,38,68,80],[('NW','northwest','1dungeon.zil',1731,['SRC-ROOM-CYCLOPS-ROOM'])],'Northwest passage opening is visible.'),
              ('STAIRS','Stairs',[178,0,72,110],[('CLIMB','climb stairs','gsyntax.zil',134,['SRC-OBJECT-STAIRS'])],'Stone stairs are visible; source condition may refuse passage.')]
        else:
            if r['presentation']=='SLEEPING': cycl=[90,68,94,82]
            elif r['presentation']=='HUNGRY': cycl=[95,31,87,110]
            elif r['presentation']=='GASPING': cycl=[134,10,82,121]
            else: cycl=[133,12,64,111]
            spot_defs[r['slug']]=[
              ('CYCLOPS','Cyclops',cycl,[('LOOK','look at cyclops','gsyntax.zil',301,['SRC-OBJECT-CYCLOPS'])],'Cyclops visible; anatomy constraint is exactly one centered eye.'),
              ('CYCLOPS-ROOM.NORTHWEST','Northwest passage',[18,38,68,80],[('NW','northwest','1dungeon.zil',1731,['SRC-ROOM-CYCLOPS-ROOM'])],'Northwest passage opening is visible.'),
              ('STAIRS','Stairs',[178,0,72,110],[('CLIMB','climb stairs','gsyntax.zil',134,['SRC-OBJECT-STAIRS'])],'Stone stairs are visible; source condition may refuse passage.')]
obs={'schema':'woh_visual_observations_v1','method':'Visual inspection of the final 256x159 RGB crops; directional commands cite the source room exits; no unsupported direction-to-opening correspondence is inferred. Parser commands were checked against source syntax, not exercised in a running game.','scenes':{}}
for r in records:
    dark=r['presentation']=='VISIBILITY-DARK'
    hs=[]
    for i,(obj,label,rect,actions,basis) in enumerate(spot_defs.get(r['slug'],[]),1):
        hs.append({'id':f'h{i}','object_id':obj,'label':label,'rect':rect,'confidence':'medium','background':False,'basis':basis,'actions':[{'label':a[0],'command':a[1],'source_refs':a[4],'parser_source':{'file':'vendor/infocom-zork1/'+a[2],'line':a[3]},'authority':'Source-backed parser syntax or room exit; runtime path remains state-conditional.'} for a in actions],'provenance':{'pointer':'/exits' if obj.startswith('CYCLOPS-ROOM.') else '/objects','source_refs':sorted({ref for a in actions for ref in a[4]})}})
    obs['scenes'][r['slug']]={'image_sha256':r['rgb_sha256'],'hotspots':hs, 'unresolved':[], 'visual_note':'Pure black with no visible features.' if dark else (f"Visible {r['room']} {r['presentation']} composition reviewed from this final crop." + (' Direction correspondence intentionally left unassigned per user guidance for maze rooms.' if r['room']=='ROUND-ROOM' else ''))}
obs_path=SRC/'metadata/visual-observations.json'; obs_path.parent.mkdir(parents=True,exist_ok=True); obs_path.write_text(json.dumps(obs,indent=2)+'\n'); obs_hash=sha(obs_path)

# Unbound JSON and WHT1 tables. Empty target lists are honest and independently
# serialized; no runtime state value or command has been invented.
json_dir=REV/'hotspots'; bin_dir=SRC/'hotspots'; json_dir.mkdir(parents=True,exist_ok=True); bin_dir.mkdir(parents=True,exist_ok=True)
for r in records:
    scene_file=ROOT/'vendor/infocom-zork1/1dungeon.zil'
    phase1=ROOT/'assets/source/art-direction/rooms'/r['room']/'room.json'
    state=None
    scene={'schema':'scene_hotspots_v1','room':r['runtime_room'],'state':state,'room_name':r['room'],'binding':'unbound-concept','asset_key':r['asset_key'],'image_size':[256,159],
      'image':{'path':r['rgb_preview'],'sha256':r['rgb_sha256'],'original_path':r['original'],'original_sha256':r['original_sha256'],'crop_box':r['crop_box'],'coordinate_reference':'final 256x159 RGB preview; no additional scaling transform'},
      'hotspots':obs['scenes'][r['slug']]['hotspots'],'unresolved':obs['scenes'][r['slug']]['unresolved'],
      'localization':{'method':obs['method'],'observations':rel(obs_path),'observations_sha256':obs_hash},
      'provenance':{'scene_file':rel(scene_file),'scene_sha256':sha(scene_file),'phase1_specification':rel(phase1),'pilot_manifest':'assets/source/maze-scenes-followup-20261202/manifest.json','zil_source_sha256':{'1dungeon.zil':sha(scene_file)}},
      'overlap_policy':'No regions; no overlap.'}
    schema=json.loads((ROOT/'schemas/scene-hotspots-v1.schema.json').read_text())
    jsonschema.validate(scene,schema)
    json_file=json_dir/f"{r['slug']}.json"; json_file.write_text(json.dumps(scene,indent=2)+'\n')
    binary=encode(scene); decoded=decode(binary)
    if decoded['room']!=r['runtime_room'] or decoded['state'] is not None or len(decoded['hotspots'])!=len(scene['hotspots']): raise ValueError('WHT decode mismatch '+r['slug'])
    (bin_dir/f"{r['slug']}.wht").write_bytes(binary)
    with Image.open(ROOT/r['rgb_preview']) as im: overlay=im.convert('RGB')
    draw=ImageDraw.Draw(overlay)
    for spot in scene['hotspots']:
        x,y,w,h=spot['rect']; draw.rectangle((x,y,x+w-1,y+h-1),outline='#ffcf40',width=1)
        draw.text((x,min(158,y+2)),spot['id'],font=font,fill='white',stroke_width=1,stroke_fill='black')
    overlay.save(REV/'hotspots'/f"{r['slug']}-overlay.png")

manifest={'schema':'woh_scene_batch_v1','batch':'maze-scenes-followup-20261202','scope':{'rooms':['GRATING-ROOM','CYCLOPS-ROOM','ROUND-ROOM'],'max_rooms':3,'image_generation_call_limit':12,'image_generation_calls_used':5,'packaged':False},'status':'approved_art_runtime_binding_pending','notes':['State IDs for these blocked room presentations are not authoritative yet; all artifacts remain unbound with null state.','Cyclops in every depicted state has exactly one centered eye.','Pure-black visibility states are generated directly as black RGB images and use empty hotspot tables.','Round Room passage directions remain visually ambiguous and have no directional hotspots. Existing selected originals are copied from the earlier checkpoint; original collections were left untouched.','Resource-input inventory hash is stale because another agent changed assets/manifests/resources.json; no shared inventory was edited here.'],'queue_input_sha256':json.loads((ROOT/'tools/scene-images/automation/queue.json').read_text())['input_sha256'],'records':records}
(SRC/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
# call metadata
calls=[]
for r in records:
    if r['imagegen_call_id'] and r['origin']=='imagegen':
        calls.append({'call_id':r['imagegen_call_id'],'slug':r['slug'],'prompt_path':r['prompt'],'prompt_sha256':r['prompt_sha256'],'reference_path':r['reference'],'reference_sha256':r['reference_sha256'],'output_original':r['original'],'output_sha256':r['original_sha256'],'origin':r['origin']})
(SRC/'metadata/imagegen-calls.json').write_text(json.dumps({'schema':'imagegen_call_ledger_v1','batch_limit':12,'calls_used':5,'calls':calls},indent=2)+'\n')
print('records',len(records),'calls',len(calls),'observation_sha256',obs_hash)
for r in records: print(r['slug'],r['crop_box'],r['rgb_sha256'],r['kimg_sha256'])
