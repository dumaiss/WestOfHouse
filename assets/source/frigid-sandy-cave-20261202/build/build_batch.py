import hashlib,json,subprocess,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path('/home/kitamura/Documents/WestOfHouse'); SRC=ROOT/'assets/source/frigid-sandy-cave-20261202'; REV=ROOT/'assets/review/frigid-sandy-cave-20261202'; KIMG=Path('/home/kitamura/Documents/ZephyrOS/build-mk2/sys/kos-sdk-0.2.0-mk2/tools/kimg.py')
sys.path.insert(0,str(ROOT/'tools/scene-hotspots')); from codec import encode,decode
import jsonschema
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest(); rel=lambda p:str(Path(p).relative_to(ROOT))

def prepare(p):
 with Image.open(p) as im:
  im=im.convert('RGB');w,h=im.size;ratio=256/159
  if w/h>ratio:
   cw=int(h*ratio);x=(w-cw)//2;box=(x,0,x+cw,h)
  else:
   ch=int(w/ratio);y=(h-ch)//2;box=(0,y,w,y+ch)
  return im.crop(box).resize((256,159),Image.Resampling.BOX),list(box),[w,h]
items=[
 ('undug','UNDUG',[-1],'undug.png','undug.md','exec-f3c2b93e-4282-4d22-96ad-4ef426924e73.png','assets/source/frigid-river-shores-20261129/originals/room-120-state-1.png'),
 ('shallow-hole','SHALLOW-HOLE',[0],'shallow-hole.png','shallow.md','exec-76808c87-6bb3-4952-894d-db943e360263.png','assets/source/frigid-sandy-cave-20261202/originals/undug.png'),
 ('deeper-hole','DEEPER-HOLE',[1],'deeper-hole.png','deeper.md','exec-5f4a9014-541a-409f-b8a6-5212737e8a7e.png','assets/source/frigid-sandy-cave-20261202/originals/shallow-hole.png'),
 ('deepest-hole','DEEPEST-HOLE-WALLS-OF-SAND',[2,3],'deepest-hole.png','deepest.md','exec-3e621ed9-1b85-4839-a750-baee6ce2fb20.png','assets/source/frigid-sandy-cave-20261202/originals/deeper-hole.png'),
 ('visibility-dark','VISIBILITY-DARK',[],'visibility-dark.png','dark.md',None,None),
]
records=[]
for slug,presentation,values,filename,prompt,callid,ref in items:
 original=SRC/'originals'/filename
 if callid is None: Image.new('RGB',(256,159),(0,0,0)).save(original);rgb=Image.open(original).convert('RGB');crop=[0,0,256,159];raw=[256,159]
 else: rgb,crop,raw=prepare(original)
 rp=REV/'rgb'/f'{slug}.png';rp.parent.mkdir(parents=True,exist_ok=True);rgb.save(rp)
 yp=REV/'yae'/f'{slug}.kimg';yp.parent.mkdir(parents=True,exist_ok=True); preview=REV/'yae'/f'{slug}.png'
 subprocess.run([sys.executable,str(KIMG),'convert',str(rp),str(yp),'--mode','yae','--size','256x159','--resample','box','--yjk-quality','optimized'],check=True)
 subprocess.run([sys.executable,str(KIMG),'preview',str(yp),str(preview)],check=True)
 packed=yp.read_bytes()
 if packed[:4]!=b'KIMG' or packed[5]!=3 or len(packed)!=16+256*159: raise ValueError('invalid KIMG '+slug)
 subprocess.run([sys.executable,str(KIMG),'info',str(yp)],check=True,stdout=subprocess.DEVNULL)
 records.append({'slug':slug,'presentation':presentation,'source_values':values,'room':'SANDY-CAVE','runtime_room':126,'runtime_state':None,'binding':'unbound-concept','asset_key':'room-126-state-unbound','original':rel(original),'original_sha256':sha(original),'source_dimensions':raw,'crop_box':crop,'prompt':rel(SRC/'prompts'/prompt),'prompt_sha256':sha(SRC/'prompts'/prompt),'imagegen_call_id':callid,'reference':ref,'reference_sha256':sha(ROOT/ref) if ref else None,'rgb_preview':rel(rp),'rgb_sha256':sha(rp),'kimg':rel(yp),'kimg_sha256':sha(yp),'yae_preview':rel(preview),'yae_preview_sha256':sha(preview),'status':'approved_unbound_runtime_binding_pending','background_reuse':'Shared by source values 2 and 3' if len(values)==2 else None})

# Visible passage at left; sand/hole interaction surface in the foreground.
obs={'schema':'woh_visual_observations_v1','method':'Visual inspection of each final 256x159 RGB crop; regions are based on visible passage and sand floor. Parser command syntax is source-cited but was not exercised in the game.','scenes':{}}
for r in records:
 dark=r['presentation']=='VISIBILITY-DARK'; spots=[]
 if not dark:
  spots=[
   {'id':'h1','object_id':'EXIT-SW','label':'Southwest exit','rect':[0,38,52,78],'confidence':'medium','background':False,'basis':'The single clear passage mouth is visibly present on the left; the source room has a southwest exit.','actions':[{'label':'SW','command':'southwest','source_refs':['SRC-ROOM-SANDY-CAVE'],'parser_source':{'file':'vendor/infocom-zork1/1dungeon.zil','line':2316},'authority':'Source room exit; direction command was not run through parser.'}],'provenance':{'pointer':'/exits/1','source_refs':['SRC-ROOM-SANDY-CAVE']}},
   {'id':'h2','object_id':'SAND','label':'Sand','rect':[72,84,166,72],'confidence':'medium','background':False,'basis':'Visible sand floor and state-specific hole occupy this foreground area.','actions':[{'label':'LOOK','command':'look at sand','source_refs':['SRC-OBJECT-SAND'],'parser_source':{'file':'vendor/infocom-zork1/gsyntax.zil','line':301},'authority':'Source-backed LOOK AT syntax; shovel-dependent digging is omitted from the menu.'}],'provenance':{'pointer':'/objects/SAND','source_refs':['SRC-OBJECT-SAND']}}
  ]
 obs['scenes'][r['slug']]={'image_sha256':r['rgb_sha256'],'hotspots':spots,'unresolved':[],'visual_note':'Pitch black, no features or hotspots.' if dark else 'Single southwest passage and sandy dig area; scarab intentionally absent from permanent room art.'}
obs_path=SRC/'metadata/visual-observations.json';obs_path.parent.mkdir(parents=True,exist_ok=True);obs_path.write_text(json.dumps(obs,indent=2)+'\n');obsh=sha(obs_path)
jsondir=REV/'hotspots';bindir=SRC/'hotspots';jsondir.mkdir(parents=True,exist_ok=True);bindir.mkdir(parents=True,exist_ok=True);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',9)
for r in records:
 scene_file=ROOT/'assets/source/scene-facts/sandy-cave.scene.json'; spec=ROOT/'assets/source/art-direction/rooms/SANDY-CAVE/room.json'; spots=obs['scenes'][r['slug']]['hotspots']
 scene={'schema':'scene_hotspots_v1','room':126,'state':None,'room_name':'SANDY-CAVE','binding':'unbound-concept','asset_key':r['asset_key'],'image_size':[256,159],
 'image':{'path':r['rgb_preview'],'sha256':r['rgb_sha256'],'original_path':r['original'],'original_sha256':r['original_sha256'],'crop_box':r['crop_box'],'coordinate_reference':'final 256x159 RGB preview; no additional scaling transform'},
 'hotspots':spots,'unresolved':[],'localization':{'method':obs['method'],'observations':rel(obs_path),'observations_sha256':obsh},
 'provenance':{'scene_file':rel(scene_file),'scene_sha256':sha(scene_file),'phase1_specification':rel(spec),'pilot_manifest':'assets/source/frigid-sandy-cave-20261202/manifest.json','zil_source_sha256':{'1dungeon.zil':sha(ROOT/'vendor/infocom-zork1/1dungeon.zil'),'1actions.zil':sha(ROOT/'vendor/infocom-zork1/1actions.zil'),'gsyntax.zil':sha(ROOT/'vendor/infocom-zork1/gsyntax.zil')}},'overlap_policy':'Smaller target wins; sand area excludes passage target.'}
 jsonschema.validate(scene,json.load(open(ROOT/'schemas/scene-hotspots-v1.schema.json'))); jf=jsondir/f"{r['slug']}.json";jf.write_text(json.dumps(scene,indent=2)+'\n')
 data=encode(scene);d=decode(data)
 if d['room']!=126 or d['state'] is not None or len(d['hotspots'])!=len(spots):raise ValueError('WHT1 mismatch '+r['slug'])
 (bindir/f"{r['slug']}.wht").write_bytes(data)
 with Image.open(ROOT/r['rgb_preview']) as im: overlay=im.convert('RGB')
 dr=ImageDraw.Draw(overlay)
 for h in spots:
  x,y,w,hh=h['rect'];dr.rectangle((x,y,x+w-1,y+hh-1),outline='#ffcf40',width=1);dr.text((x,y+2),h['id'],font=font,fill='white',stroke_width=1,stroke_fill='black')
 overlay.save(jsondir/f"{r['slug']}-overlay.png")

# Contacts
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',12)
def sheet(field,path,original=False):
 col=3;tw,th=(320,240) if original else (256,159);cw,ch=tw+20,th+46
 cv=Image.new('RGB',(col*cw,((len(records)+col-1)//col)*ch),'#202328');dr=ImageDraw.Draw(cv)
 for i,r in enumerate(records):
  p=ROOT/r[field];im=Image.open(p).convert('RGB');im.thumbnail((tw,th),Image.Resampling.LANCZOS);x=(i%col)*cw+10;y=(i//col)*ch;cv.paste(im,(x+(tw-im.width)//2,y+(th-im.height)//2));dr.text((x,y+th+3),r['slug'],font=font,fill='white');dr.text((x,y+th+21),r['presentation'],font=font,fill='#e0c88a')
 cv.save(path)
sheet('original','assets/review/frigid-sandy-cave-20261202/contact-sheet-originals.png',True);sheet('rgb_preview','assets/review/frigid-sandy-cave-20261202/contact-sheet-rgb.png');sheet('yae_preview','assets/review/frigid-sandy-cave-20261202/contact-sheet-yae.png')

m=json.load(open(SRC/'manifest.json'));m['status']='approved_art_runtime_binding_pending';m['scope']['image_generation_calls_used']=4;m['records']=records;m['notes']=['Five presentations: source values -1, 0, 1, and shared deepest background for 2 and 3, plus pure black when unlit.','No scarab is painted into room art; it is portable story/object content.','Every artifact remains unbound until authoritative state IDs and domain invariant support are supplied by the code agent.','Queue resources hash is stale from unrelated concurrent code work; no shared inventory or code was changed.'];(SRC/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
calls=[]
for r in records:
 if r['imagegen_call_id']:
  calls.append({'call_id':r['imagegen_call_id'],'slug':r['slug'],'prompt_path':r['prompt'],'prompt_sha256':r['prompt_sha256'],'reference_path':r['reference'],'reference_sha256':r['reference_sha256'],'output':r['original'],'output_sha256':r['original_sha256']})
(SRC/'metadata/imagegen-calls.json').write_text(json.dumps({'schema':'imagegen_call_ledger_v1','batch_limit':12,'calls_used':4,'calls':calls},indent=2)+'\n')
print('built',len(records),'records with',len(calls),'ImageGen calls')
