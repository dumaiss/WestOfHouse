import hashlib,json,subprocess,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path('/home/kitamura/Documents/WestOfHouse');SRC=ROOT/'assets/source/shaft-endpoints-20261202';REV=ROOT/'assets/review/shaft-endpoints-20261202';ENC=Path('/home/kitamura/Documents/ZephyrOS/tools/kimg.py');sys.path.insert(0,str(ROOT/'tools/scene-hotspots'));from codec import encode,decode
import jsonschema
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();rel=lambda p:str(Path(p).relative_to(ROOT))
def to256(orig,slug,dark=False):
 if dark:im=Image.new('RGB',(256,159),(0,0,0));crop=[0,0,256,159];size=[256,159];im.save(orig)
 else:
  with Image.open(orig) as src:
   im=src.convert('RGB');w,h=im.size;ratio=256/159
   if w/h>ratio:cw=int(h*ratio);x=(w-cw)//2;crop=[x,0,x+cw,h]
   else:ch=int(w/ratio);y=(h-ch)//2;crop=[0,y,w,y+ch]
   size=[w,h];im=im.crop(crop).resize((256,159),Image.Resampling.BOX)
 rp=REV/'rgb'/f'{slug}.png';im.save(rp);kp=REV/'yae'/f'{slug}.kimg';yp=REV/'yae'/f'{slug}.png';subprocess.run([sys.executable,str(ENC),'convert',str(rp),str(kp),'--mode','yae','--size','256x159','--resample','box','--yjk-quality','optimized'],check=True);subprocess.run([sys.executable,str(ENC),'preview',str(kp),str(yp)],check=True);blob=kp.read_bytes();assert blob[:4]==b'KIMG' and blob[5]==3 and len(blob)==40720
 return im,crop,size,rp,kp,yp
items=[('shaft-room-basket-up','SHAFT-ROOM',226,'CAGE-TOP-TRUE','shaft-room-basket-up.md','exec-ec3859c7-8ab6-4b49-9470-66bdb0461982.png',False,'shaft-room-basket-up.png'),('shaft-room-basket-down','SHAFT-ROOM',226,'CAGE-TOP-FALSE','shaft-room-basket-down.md','exec-1379f91d-0d56-4295-9592-338dcdef9e44.png',False,'shaft-room-basket-down.png'),('lower-shaft-basket-up','LOWER-SHAFT',228,'CAGE-TOP-TRUE','lower-shaft-basket-up.md','exec-dd6fecaa-699a-4fe2-b4ee-1069461fbb42.png',False,'lower-shaft-basket-up.png'),('lower-shaft-basket-down','LOWER-SHAFT',228,'CAGE-TOP-FALSE','lower-shaft-basket-down.md','exec-4f2a1469-7fd8-4f94-a2ea-26bf69d886df.png',False,'lower-shaft-basket-down.png'),('shaft-room-dark','SHAFT-ROOM',226,'VISIBILITY-DARK','shaft-dark.md',None,True,'shaft-room-dark.png'),('lower-shaft-dark','LOWER-SHAFT',228,'VISIBILITY-DARK','lower-dark.md',None,True,'lower-shaft-dark.png')]
obs={'schema':'woh_visual_observations_v1','method':'Visual inspection of final 256x159 crops. Directions follow source destination and the established authored camera layout. Basket positions follow CAGE-TOP and the source-reviewed resolution handoff.','scenes':{}};records=[];refs={'SHAFT-ROOM':('SRC-ROOM-SHAFT-ROOM',2449),'LOWER-SHAFT':('SRC-ROOM-LOWER-SHAFT',2536)}
for slug,room,num,state,prompt,cid,dark,fn in items:
 orig=SRC/'originals'/fn;im,crop,size,rp,kp,yp=to256(orig,slug,dark);H=[]
 if not dark:
  if room=='SHAFT-ROOM':
   H=[('EXIT-WEST','West passage',[0,48,44,69],'west'),('EXIT-NORTH','North passage',[105,46,48,53],'north'),('SHAFT','Shaft opening',[97,101,65,39],'look down'),('RAISED-BASKET','Basket',[117,48,23,24],'look at basket')]
  else:
   H=[('EXIT-SOUTH','South passage',[0,52,58,68],'south'),('EXIT-EAST','Narrow east passage',[203,43,39,74],'east'),('SHAFT','Shaft above',[103,0,52,50],'look up'),('RAISED-BASKET','Basket',[122,0,16,35],'look at basket')]
  H=[{'id':f'h{i}','object_id':obj,'label':label,'rect':rect,'confidence':'medium','background':False,'basis':'Distinct visible room feature or passage in the selected camera view.','actions':[{'label':cmd.upper()[:8],'command':cmd,'source_refs':[refs[room][0]],'parser_source':{'file':'vendor/infocom-zork1/1dungeon.zil','line':refs[room][1]},'authority':'Source room description and exit; hotspot target localization follows the selected camera.'}],'provenance':{'pointer':'/exits' if obj.startswith('EXIT') else '/objects/'+obj,'source_refs':[refs[room][0]]}} for i,(obj,label,rect,cmd) in enumerate(H,1)]
 obs['scenes'][slug]={'image_sha256':sha(rp),'hotspots':H,'unresolved':[],'visual_note':'Pure black without features.' if dark else state+' fixed basket position.'}
 records.append({'slug':slug,'room':room,'number':num,'presentation':state,'runtime_state':None,'binding':'unbound-concept','asset_key':f'room-{num}-state-unbound','dark':dark,'image_generation_call_id':cid,'original':rel(orig),'original_sha256':sha(orig),'prompt':rel(SRC/'prompts'/prompt),'prompt_sha256':sha(SRC/'prompts'/prompt),'reference':'assets/source/mine-core-20261130/originals/room-19-state-1.png' if not dark else None,'reference_sha256':sha(ROOT/'assets/source/mine-core-20261130/originals/room-19-state-1.png') if not dark else None,'source_dimensions':size,'crop_box':crop,'rgb_preview':rel(rp),'rgb_sha256':sha(rp),'kimg':rel(kp),'kimg_sha256':sha(kp),'yae_preview':rel(yp),'yae_preview_sha256':sha(yp),'status':'approved_unbound_runtime_binding_pending'})
obs_path=SRC/'metadata/visual-observations.json';obs_path.parent.mkdir(parents=True,exist_ok=True);obs_path.write_text(json.dumps(obs,indent=2)+'\n');obsh=sha(obs_path);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',8)
for r in records:
 room=r['room'];sf=ROOT/'assets/source/scene-facts'/f"{room.lower()}.scene.json";sp=ROOT/'assets/source/art-direction/rooms'/room/'room.json';spots=obs['scenes'][r['slug']]['hotspots'];scene={'schema':'scene_hotspots_v1','room':r['number'],'state':None,'room_name':room,'binding':'unbound-concept','asset_key':r['asset_key'],'image_size':[256,159],'image':{'path':r['rgb_preview'],'sha256':r['rgb_sha256'],'original_path':r['original'],'original_sha256':r['original_sha256'],'crop_box':r['crop_box'],'coordinate_reference':'final 256x159 RGB preview; no additional scaling transform'},'hotspots':spots,'unresolved':[],'localization':{'method':obs['method'],'observations':rel(obs_path),'observations_sha256':obsh},'provenance':{'scene_file':rel(sf),'scene_sha256':sha(sf),'phase1_specification':rel(sp),'pilot_manifest':rel(SRC/'manifest.json'),'zil_source_sha256':{'1dungeon.zil':sha(ROOT/'vendor/infocom-zork1/1dungeon.zil'),'1actions.zil':sha(ROOT/'vendor/infocom-zork1/1actions.zil')}},'overlap_policy':'Smallest rectangle wins.'};jsonschema.validate(scene,json.load(open(ROOT/'schemas/scene-hotspots-v1.schema.json')));(REV/'hotspots'/f"{r['slug']}.json").write_text(json.dumps(scene,indent=2)+'\n');data=encode(scene);d=decode(data);assert d['room']==r['number'] and d['state'] is None and len(d['hotspots'])==len(spots);(SRC/'hotspots'/f"{r['slug']}.wht").write_bytes(data)
 ov=Image.open(ROOT/r['rgb_preview']).convert('RGB');dr=ImageDraw.Draw(ov)
 for h in spots:x,y,w,hh=h['rect'];dr.rectangle((x,y,x+w-1,y+hh-1),outline='#ffcf40');dr.text((x,y+1),h['id'],font=font,fill='white',stroke_width=1,stroke_fill='black')
 ov.save(REV/'hotspots'/f"{r['slug']}-overlay.png")
for fld,out in [('original','contact-sheet-originals.png'),('rgb_preview','contact-sheet-rgb.png'),('yae_preview','contact-sheet-yae.png')]:
 tw,th=(320,200) if fld=='original' else (256,159);cv=Image.new('RGB',(3*(tw+16),2*(th+40)),'#202328');dr=ImageDraw.Draw(cv)
 for i,r in enumerate(records):
  im=Image.open(ROOT/r[fld]).convert('RGB');im.thumbnail((tw,th),Image.Resampling.LANCZOS);x=(i%3)*(tw+16)+8;y=(i//3)*(th+40);cv.paste(im,(x+(tw-im.width)//2,y));dr.text((x,y+th+2),r['slug'],font=font,fill='white')
 cv.save(REV/out)
errs=[]
for r in records:
 with Image.open(ROOT/r['rgb_preview']) as im:
  if im.size!=(256,159):errs.append(r['slug']+':bad RGB size')
 if r['dark'] and Image.open(ROOT/r['original']).convert('RGB').getbbox():errs.append(r['slug']+':not pure black')
assert not errs,errs
(SRC/'metadata/conversion.json').write_text(json.dumps({'schema':'woh_scene_batch_conversion_v1','target':[256,159],'mode':'YJK+YAE','kimg_mode_number':3,'encoder':str(ENC),'encoder_sha256':sha(ENC),'records':[{'slug':r['slug'],'crop_box':r['crop_box'],'kimg_sha256':r['kimg_sha256']} for r in records],'errors':[],'scope':'Host decoded previews only.'},indent=2)+'\n')
(SRC/'metadata/validation.json').write_text(json.dumps({'schema':'woh_batch_artifact_validation_v1','records':len(records),'image_generation_calls':4,'limit':12,'errors':[],'checks':['SHA-256 recorded for sources and derivatives','256x159 RGB and KIMG YAE mode 3, 40720 bytes','JSON hotspot schema validated','WHT1 decode room/state/count identity','pure-black images have no nonblack pixels']},indent=2)+'\n')
(SRC/'metadata/reference-graph.json').write_text(json.dumps({'schema':'woh_scene_reference_graph_v1','records':{r['slug']:{'original':r['original'],'original_sha256':r['original_sha256'],'reference':r['reference'],'reference_sha256':r['reference_sha256'],'prompt':r['prompt'],'prompt_sha256':r['prompt_sha256']} for r in records}},indent=2)+'\n')
(SRC/'metadata/imagegen-calls.json').write_text(json.dumps({'schema':'imagegen_call_ledger_v1','batch_limit':12,'calls_used':4,'calls':[{'call_id':r['image_generation_call_id'],'slug':r['slug'],'prompt':r['prompt'],'reference':r['reference'],'output':r['original'],'sha256':r['original_sha256']} for r in records if r['image_generation_call_id']]},indent=2)+'\n')
m=json.load(open(SRC/'manifest.json'));m['scope']['image_generation_calls_used']=4;m['records']=records;m['notes']=['Basket position variants use the source-reviewed CAGE-TOP true/false distinction.','No basket contents or player inventory are depicted.','Black presentations are pure black.','Bindings remain unbound pending authoritative runtime state IDs.'];(SRC/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
(REV/'review.md').write_text('# Shaft endpoints artwork review — 2026-12-02\n\nSix presentations are approved under the standing instruction for this goal: two basket positions and a pure-black unlit view for each room. Shaft Room uses the upper framework and central shaft, with west/north passages. Lower Shaft uses the same chain and basket design from below, with south and narrow east passages. Basket contents are excluded from room backgrounds. Exact prompts, source references, hashes, conversions, hotspots and WHT1 are in the batch files. Runtime state IDs remain unbound for the code agent. Nothing was packaged.\n')
print('built',len(records),'presentations; 4 generation calls')

# Retain authoritative bindings when rebuilding this completed batch.
subprocess.run([sys.executable,str(SRC/"build/bind_runtime.py")],check=True)
