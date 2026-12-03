import hashlib,json,subprocess,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path('/home/kitamura/Documents/WestOfHouse'); SRC=ROOT/'assets/source/machine-room-20261202'; REV=ROOT/'assets/review/machine-room-20261202'; ENC=Path('/home/kitamura/Documents/ZephyrOS/build-mk2/sys/kos-sdk-0.2.0-mk2/tools/kimg.py');sys.path.insert(0,str(ROOT/'tools/scene-hotspots'));from codec import encode,decode
import jsonschema
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest(); rel=lambda p:str(Path(p).relative_to(ROOT))
def convert(orig,slug,dark=False):
 if dark: im=Image.new('RGB',(256,159),(0,0,0));box=[0,0,256,159];size=[256,159];im.save(orig)
 else:
  with Image.open(orig) as src:
   im=src.convert('RGB');w,h=im.size;ratio=256/159
   if w/h>ratio: cw=int(h*ratio);x=(w-cw)//2;box=[x,0,x+cw,h]
   else: ch=int(w/ratio);y=(h-ch)//2;box=[0,y,w,y+ch]
   size=[w,h];im=im.crop(box).resize((256,159),Image.Resampling.BOX)
 rp=REV/'rgb'/f'{slug}.png';im.save(rp);kp=REV/'yae'/f'{slug}.kimg';yp=REV/'yae'/f'{slug}.png';subprocess.run([sys.executable,str(ENC),'convert',str(rp),str(kp),'--mode','yae','--size','256x159','--resample','box','--yjk-quality','optimized'],check=True);subprocess.run([sys.executable,str(ENC),'preview',str(kp),str(yp)],check=True)
 blob=kp.read_bytes();assert blob[:4]==b'KIMG' and blob[5]==3 and len(blob)==16+40704
 return im,box,size,rp,kp,yp
specs=[('machine-closed','closed','machine-closed-correction.md','exec-5270933e-833a-4b33-8b8b-18fa9f30dfaf.png',False,'assets/source/mine-core-20261130/originals/room-19-state-1.png'),('machine-open','open','machine-open-selected.md','exec-fff0b4d8-0bc1-47f0-ae51-a203d2c0e27e.png',False,'assets/source/mine-core-20261130/originals/room-19-state-1.png'),('machine-dark','VISIBILITY-DARK','machine-dark.md',None,True,None)]
records=[];obs={'schema':'woh_visual_observations_v1','method':'Visual inspection of 256x159 final crops. North exit and machine are distinct visible targets; action syntax is source-backed.','scenes':{}}
for slug,state,prompt,cid,dark,ref in specs:
 orig=SRC/'originals'/f'{slug}.png'; im,box,size,rp,kp,yp=convert(orig,slug,dark)
 H=[]
 if not dark:
  H=[{'id':'h1','object_id':'EXIT-NORTH','label':'North passage','rect':[74,19,105,74],'confidence':'medium','background':False,'basis':'The sole north passage is visible in the back wall.','actions':[{'label':'NORTH','command':'north','source_refs':['SRC-ROOM-MACHINE-ROOM'],'parser_source':{'file':'vendor/infocom-zork1/1dungeon.zil','line':2557},'authority':'Source room exit.'}],'provenance':{'pointer':'/exits/EXIT-NORTH','source_refs':['SRC-ROOM-MACHINE-ROOM']}}, {'id':'h2','object_id':'MACHINE','label':'Dryer-like machine','rect':[179,60,57,60],'confidence':'medium','background':False,'basis':'Large machine is visible in the room corner.','actions':[{'label':'LOOK','command':'look at machine','source_refs':['SRC-OBJECT-MACHINE','SRC-ROUTINE-MACHINE-ROOM-FCN'],'parser_source':{'file':'vendor/infocom-zork1/1actions.zil','line':2488},'authority':'Machine object synonyms and LOOK room description.'}],'provenance':{'pointer':'/objects/MACHINE','source_refs':['SRC-OBJECT-MACHINE','SRC-ROUTINE-MACHINE-ROOM-FCN']}}]
 obs['scenes'][slug]={'image_sha256':sha(rp),'hotspots':H,'unresolved':[],'visual_note':'Pure black with no features.' if dark else f'Machine lid {state}; one north passage.'}
 records.append({'slug':slug,'room':'MACHINE-ROOM','number':157,'presentation':state,'runtime_state':None,'binding':'unbound-concept','asset_key':'room-157-state-unbound','dark':dark,'image_generation_call_id':cid,'original':rel(orig),'original_sha256':sha(orig),'prompt':rel(SRC/'prompts'/prompt),'prompt_sha256':sha(SRC/'prompts'/prompt),'reference':ref,'reference_sha256':sha(ROOT/ref) if ref else None,'source_dimensions':size,'crop_box':box,'rgb_preview':rel(rp),'rgb_sha256':sha(rp),'kimg':rel(kp),'kimg_sha256':sha(kp),'yae_preview':rel(yp),'yae_preview_sha256':sha(yp),'status':'approved_unbound_runtime_binding_pending'})
obs_path=SRC/'metadata/visual-observations.json';obs_path.write_text(json.dumps(obs,indent=2)+'\n'); obsh=sha(obs_path); font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',8)
for r in records:
 sf=ROOT/'assets/source/scene-facts/machine-room.scene.json';sp=ROOT/'assets/source/art-direction/rooms/MACHINE-ROOM/room.json';spots=obs['scenes'][r['slug']]['hotspots']; scene={'schema':'scene_hotspots_v1','room':157,'state':None,'room_name':'MACHINE-ROOM','binding':'unbound-concept','asset_key':r['asset_key'],'image_size':[256,159],'image':{'path':r['rgb_preview'],'sha256':r['rgb_sha256'],'original_path':r['original'],'original_sha256':r['original_sha256'],'crop_box':r['crop_box'],'coordinate_reference':'final 256x159 RGB preview; no additional scaling transform'},'hotspots':spots,'unresolved':[],'localization':{'method':obs['method'],'observations':rel(obs_path),'observations_sha256':obsh},'provenance':{'scene_file':rel(sf),'scene_sha256':sha(sf),'phase1_specification':rel(sp),'pilot_manifest':rel(SRC/'manifest.json'),'zil_source_sha256':{'1dungeon.zil':sha(ROOT/'vendor/infocom-zork1/1dungeon.zil'),'1actions.zil':sha(ROOT/'vendor/infocom-zork1/1actions.zil'),'gsyntax.zil':sha(ROOT/'vendor/infocom-zork1/gsyntax.zil')}},'overlap_policy':'Smallest rectangle wins.'};jsonschema.validate(scene,json.load(open(ROOT/'schemas/scene-hotspots-v1.schema.json')))
 jp=REV/'hotspots'/f"{r['slug']}.json";jp.write_text(json.dumps(scene,indent=2)+'\n');data=encode(scene);d=decode(data);assert d['room']==157 and d['state'] is None and len(d['hotspots'])==len(spots);(SRC/'hotspots'/f"{r['slug']}.wht").write_bytes(data)
 ov=Image.open(ROOT/r['rgb_preview']).convert('RGB');dr=ImageDraw.Draw(ov)
 for h in spots:
  x,y,w,hh=h['rect'];dr.rectangle((x,y,x+w-1,y+hh-1),outline='#ffcf40');dr.text((x,y+1),h['id'],font=font,fill='white',stroke_width=1,stroke_fill='black')
 ov.save(REV/'hotspots'/f"{r['slug']}-overlay.png")
for fld,out in [('rgb_preview','contact-sheet-rgb.png'),('yae_preview','contact-sheet-yae.png')]:
 cv=Image.new('RGB',(3*276,2*204),'#202328');dr=ImageDraw.Draw(cv)
 for i,r in enumerate(records):
  im=Image.open(ROOT/r[fld]).convert('RGB');x=(i%3)*276+10;y=(i//3)*204;cv.paste(im,(x,y));dr.text((x,y+163),r['slug'],font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',10),fill='white')
 cv.save(REV/out)
# sha, bounds and pixel checks
errs=[]
for r in records:
 with Image.open(ROOT/r['rgb_preview']) as im:
  if im.size!=(256,159):errs.append(r['slug']+' RGB dimensions')
 if r['dark'] and Image.open(ROOT/r['original']).convert('RGB').getbbox():errs.append('dark not pure black')
validation={'schema':'woh_batch_artifact_validation_v1','records':len(records),'image_generation_calls':2,'limit':12,'errors':errs,'checks':['original/RGB/KIMG/decoded-YAE SHA-256 recorded','256x159 previews and KIMG yae mode=3, 40720 bytes','hotspot JSON schema validation','WHT1 decode identity/state/hotspot count','pure-black unlit image']};(SRC/'metadata/validation.json').write_text(json.dumps(validation,indent=2)+'\n')
conv={'schema':'woh_scene_batch_conversion_v1','target':[256,159],'mode':'YJK+YAE','kimg_mode_number':3,'encoder':str(ENC),'encoder_sha256':sha(ENC),'records':[{'slug':r['slug'],'crop_box':r['crop_box'],'kimg_sha256':r['kimg_sha256'],'info':f"KIMG v1 mode=yae 256x159 payload=40704"} for r in records],'errors':errs,'scope':'Host decoded previews only; no emulator/hardware check.'};(SRC/'metadata/conversion.json').write_text(json.dumps(conv,indent=2)+'\n')
(SRC/'metadata/reference-graph.json').write_text(json.dumps({'schema':'woh_scene_reference_graph_v1','records':{r['slug']:{'original':r['original'],'original_sha256':r['original_sha256'],'reference':r['reference'],'reference_sha256':r['reference_sha256'],'prompt':r['prompt'],'prompt_sha256':r['prompt_sha256']} for r in records}},indent=2)+'\n')
(SRC/'metadata/imagegen-calls.json').write_text(json.dumps({'schema':'imagegen_call_ledger_v1','batch_limit':12,'calls_used':2,'calls':[{'call_id':'exec-fff0b4d8-0bc1-47f0-ae51-a203d2c0e27e.png','status':'selected-open-state-despite-closed-prompt','selected_as':'machine-open','prompt_path':'assets/source/machine-room-20261202/prompts/machine-closed.md','output_path':records[1]['original']},{'call_id':'exec-5270933e-833a-4b33-8b8b-18fa9f30dfaf.png','status':'selected-closed-state-targeted-edit','selected_as':'machine-closed','prompt_path':records[0]['prompt'],'output_path':records[0]['original']} ]},indent=2)+'\n')
m=json.load(open(SRC/'manifest.json'));m['scope']['image_generation_calls_used']=2;m['status']='approved_art_runtime_binding_pending';m['records']=records;m['notes']=['MACHINE.OPENBIT yields distinct closed and open lid views; no contents or momentary switch display are depicted.','Unlit view is pure black.','Runtime state binding remains null pending authoritative code-agent mapping.'];(SRC/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
(REV/'review.md').write_text('# Machine Room artwork review — 2026-12-02\n\nThree presentations are approved under the standing instruction for this goal. Lid closed and lid open follow MACHINE.OPENBIT. Contents and the momentary switch display do not create additional background states. The unlit view is pure black. Runtime state IDs remain unbound pending the code agent.\n\nThe only exit is north. Hotspots identify that passage and the machine in the two lit views; the black view has none. Exact prompts, calls, source references, hashes, conversion information, and validation are in the source batch. No package or shared mapping was changed.\n')
if errs: raise SystemExit(errs)
print('built',len(records),'machine presentations; 2 calls')
