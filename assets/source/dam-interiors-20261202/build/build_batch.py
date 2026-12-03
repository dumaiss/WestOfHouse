import hashlib,json,subprocess,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path('/home/kitamura/Documents/WestOfHouse');SRC=ROOT/'assets/source/dam-interiors-20261202';REV=ROOT/'assets/review/dam-interiors-20261202';ENC=Path('/home/kitamura/Documents/ZephyrOS/build-mk2/sys/kos-sdk-0.2.0-mk2/tools/kimg.py');sys.path.insert(0,str(ROOT/'tools/scene-hotspots'));from codec import encode,decode
import jsonschema
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();rel=lambda p:str(Path(p).relative_to(ROOT))
def prepare(path):
 with Image.open(path) as im:
  im=im.convert('RGB');w,h=im.size;ratio=256/159
  if w/h>ratio:
   cw=int(h*ratio);x=(w-cw)//2;box=(x,0,x+cw,h)
  else:
   ch=int(w/ratio);y=(h-ch)//2;box=(0,y,w,y+ch)
  return im.crop(box).resize((256,159),Image.Resampling.BOX),list(box),[w,h]
items=[
 {'slug':'dam-lobby-initial','room':'DAM-LOBBY','number':154,'presentation':'INITIAL','original':'dam-lobby.png','prompt':'dam-lobby-correction.md','callid':'exec-12f76493-d1dc-4bc9-8ad7-1dc49dc99665.png','reference':'assets/source/dam-stream-upper-20261129/originals/room-215-state-1.png','dark':False},
 {'slug':'maintenance-dry','room':'MAINTENANCE-ROOM','number':199,'presentation':'INITIAL-DRY','original':'maintenance-dry.png','prompt':'maintenance-dry.md','callid':'exec-81fe0f36-f5b8-419a-ac06-d57436ca9fcc.png','reference':'assets/source/dam-interiors-20261202/originals/dam-lobby.png','dark':False},
 {'slug':'maintenance-dark','room':'MAINTENANCE-ROOM','number':199,'presentation':'VISIBILITY-DARK','original':'maintenance-dark.png','prompt':'maintenance-dark.md','callid':None,'reference':None,'dark':True},
]
records=[]
for it in items:
 orig=SRC/'originals'/it['original']
 if it['dark']:Image.new('RGB',(256,159),(0,0,0)).save(orig);rgb=Image.open(orig).convert('RGB');crop=[0,0,256,159];size=[256,159]
 else:rgb,crop,size=prepare(orig)
 rp=REV/'rgb'/f"{it['slug']}.png";rp.parent.mkdir(parents=True,exist_ok=True);rgb.save(rp)
 kp=REV/'yae'/f"{it['slug']}.kimg";kp.parent.mkdir(parents=True,exist_ok=True);yp=REV/'yae'/f"{it['slug']}.png"
 subprocess.run([sys.executable,str(ENC),'convert',str(rp),str(kp),'--mode','yae','--size','256x159','--resample','box','--yjk-quality','optimized'],check=True);subprocess.run([sys.executable,str(ENC),'preview',str(kp),str(yp)],check=True)
 blob=kp.read_bytes()
 if blob[:4]!=b'KIMG' or blob[5]!=3 or len(blob)!=16+40704:raise ValueError('KIMG bad '+it['slug'])
 records.append({**it,'runtime_state':None,'binding':'unbound-concept','asset_key':f"room-{it['number']}-state-unbound",'original':rel(orig),'original_sha256':sha(orig),'prompt':rel(SRC/'prompts'/it['prompt']),'prompt_sha256':sha(SRC/'prompts'/it['prompt']),'reference_sha256':sha(ROOT/it['reference']) if it['reference'] else None,'source_dimensions':size,'crop_box':crop,'rgb_preview':rel(rp),'rgb_sha256':sha(rp),'kimg':rel(kp),'kimg_sha256':sha(kp),'yae_preview':rel(yp),'yae_preview_sha256':sha(yp),'status':'approved_unbound_runtime_binding_pending'})
# Direction assignment for private lobby doors is a stated camera/art choice, not a new source fact.
obs={'schema':'woh_visual_observations_v1','method':'Visual inspection of final 256x159 crops; exits are assigned using the authored camera layout and source room destinations. Button commands use source parser syntax; none were exercised in a running game.','scenes':{}}
for r in records:
 H=[];dark=r['dark']
 if r['slug']=='dam-lobby-initial':
  def exitspot(i,obj,label,rect,cmd,line):return {'id':f'h{i}','object_id':obj,'label':label,'rect':rect,'confidence':'medium','background':False,'basis':'Distinct visible opening; direction follows the authored visual layout in the selected camera.','actions':[{'label':cmd.upper(),'command':cmd,'source_refs':['SRC-ROOM-DAM-LOBBY'],'parser_source':{'file':'vendor/infocom-zork1/1dungeon.zil','line':line},'authority':'Source room exit; direction-to-opening mapping is an explicit artistic camera choice.'}],'provenance':{'pointer':'/exits','source_refs':['SRC-ROOM-DAM-LOBBY']}}
  H=[exitspot(1,'EXIT-NORTH','North doorway',[48,39,31,65],'north',2155),exitspot(2,'EXIT-EAST','East doorway',[218,39,32,65],'east',2156),exitspot(3,'EXIT-SOUTH','Dam path',[100,22,86,74],'south',2154)]
 elif r['slug']=='maintenance-dry':
  H=[]
  buttons=[('BLUE-BUTTON','Blue button',[119,48,10,17],1302),('YELLOW-BUTTON','Yellow button',[128,48,10,17],1327),('BROWN-BUTTON','Brown button',[138,48,10,17],1323),('RED-BUTTON','Red button',[148,48,10,17],1315)]
  for i,(obj,label,rect,line) in enumerate(buttons,1):
   color=obj.split('-')[0].lower()
   H.append({'id':f'h{i}','object_id':obj,'label':label,'rect':rect,'confidence':'medium','background':False,'basis':'One of the four colored wall buttons is visibly distinct in the final crop.','actions':[{'label':'PUSH','command':f'push {color} button','source_refs':['SRC-OBJECT-'+obj,'SRC-ROUTINE-BUTTON-F'],'parser_source':{'file':'vendor/infocom-zork1/gsyntax.zil','line':378},'authority':'Source-backed PUSH syntax and BUTTON-F handler.'}],'provenance':{'pointer':'/objects/'+obj,'source_refs':['SRC-OBJECT-'+obj,'SRC-ROUTINE-BUTTON-F']}})
  H.extend([
   {'id':'h5','object_id':'EXIT-WEST','label':'West door','rect':[8,31,34,94],'confidence':'medium','background':False,'basis':'Open doorway on left; this is the authored west doorway in the selected camera layout.','actions':[{'label':'WEST','command':'west','source_refs':['SRC-ROOM-MAINTENANCE-ROOM'],'parser_source':{'file':'vendor/infocom-zork1/1dungeon.zil','line':2167},'authority':'Source room exit; visual layout is artistic.'}],'provenance':{'pointer':'/exits','source_refs':['SRC-ROOM-MAINTENANCE-ROOM']}},
   {'id':'h6','object_id':'EXIT-SOUTH','label':'South door','rect':[214,31,35,94],'confidence':'medium','background':False,'basis':'Open doorway on right; this is the authored south doorway in the selected camera layout.','actions':[{'label':'SOUTH','command':'south','source_refs':['SRC-ROOM-MAINTENANCE-ROOM'],'parser_source':{'file':'vendor/infocom-zork1/1dungeon.zil','line':2166},'authority':'Source room exit; visual layout is artistic.'}],'provenance':{'pointer':'/exits','source_refs':['SRC-ROOM-MAINTENANCE-ROOM']}}])
 obs['scenes'][r['slug']]={'image_sha256':r['rgb_sha256'],'hotspots':H,'unresolved':[],'visual_note':'Pure black, no features.' if dark else ('Private north/east doorways and south dam path.' if r['room']=='DAM-LOBBY' else 'Dry stripped maintenance room with four colored buttons and west/south doors.')}
obs_path=SRC/'metadata/visual-observations.json';obs_path.parent.mkdir(parents=True,exist_ok=True);obs_path.write_text(json.dumps(obs,indent=2)+'\n');obsh=sha(obs_path)
jsondir=REV/'hotspots';bindir=SRC/'hotspots';jsondir.mkdir(parents=True,exist_ok=True);bindir.mkdir(parents=True,exist_ok=True);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',8)
for r in records:
 file=ROOT/'assets/source/scene-facts'/f"{r['room'].lower()}.scene.json";spec=ROOT/'assets/source/art-direction/rooms'/r['room']/'room.json';spots=obs['scenes'][r['slug']]['hotspots']
 scene={'schema':'scene_hotspots_v1','room':r['number'],'state':None,'room_name':r['room'],'binding':'unbound-concept','asset_key':r['asset_key'],'image_size':[256,159],'image':{'path':r['rgb_preview'],'sha256':r['rgb_sha256'],'original_path':r['original'],'original_sha256':r['original_sha256'],'crop_box':r['crop_box'],'coordinate_reference':'final 256x159 RGB preview; no additional scaling transform'},'hotspots':spots,'unresolved':[],'localization':{'method':obs['method'],'observations':rel(obs_path),'observations_sha256':obsh},'provenance':{'scene_file':rel(file),'scene_sha256':sha(file),'phase1_specification':rel(spec),'pilot_manifest':'assets/source/dam-interiors-20261202/manifest.json','zil_source_sha256':{'1dungeon.zil':sha(ROOT/'vendor/infocom-zork1/1dungeon.zil'),'1actions.zil':sha(ROOT/'vendor/infocom-zork1/1actions.zil'),'gsyntax.zil':sha(ROOT/'vendor/infocom-zork1/gsyntax.zil')}},'overlap_policy':'Smallest rectangle wins; button target regions are disjoint.'}
 jsonschema.validate(scene,json.load(open(ROOT/'schemas/scene-hotspots-v1.schema.json')));(jsondir/f"{r['slug']}.json").write_text(json.dumps(scene,indent=2)+'\n')
 data=encode(scene);d=decode(data)
 if d['room']!=r['number'] or d['state'] is not None or len(d['hotspots'])!=len(spots):raise ValueError('WHT mismatch '+r['slug'])
 (bindir/f"{r['slug']}.wht").write_bytes(data)
 with Image.open(ROOT/r['rgb_preview']) as im:ov=im.convert('RGB')
 draw=ImageDraw.Draw(ov)
 for h in spots:
  x,y,w,hh=h['rect'];draw.rectangle((x,y,x+w-1,y+hh-1),outline='#ffcf40',width=1);draw.text((x,y+1),h['id'],font=font,fill='white',stroke_width=1,stroke_fill='black')
 ov.save(jsondir/f"{r['slug']}-overlay.png")
# contact sheets
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',11)
for field,path,large in [('original','assets/review/dam-interiors-20261202/contact-sheet-originals.png',True),('rgb_preview','assets/review/dam-interiors-20261202/contact-sheet-rgb.png',False),('yae_preview','assets/review/dam-interiors-20261202/contact-sheet-yae.png',False)]:
 tw,th=(320,240) if large else (256,159);cv=Image.new('RGB',(3*(tw+20),((len(records)+2)//3)*(th+45)),'#202328');d=ImageDraw.Draw(cv)
 for i,r in enumerate(records):
  im=Image.open(ROOT/r[field]).convert('RGB');im.thumbnail((tw,th),Image.Resampling.LANCZOS);x=(i%3)*(tw+20)+10;y=(i//3)*(th+45);cv.paste(im,(x+(tw-im.width)//2,y+(th-im.height)//2));d.text((x,y+th+3),r['slug'],font=font,fill='white')
 cv.save(path)
m=json.load(open(SRC/'manifest.json'));m['scope']['image_generation_calls_used']=3;m['status']='approved_art_runtime_binding_pending';m['records']=records;m['notes']=['DAM-LOBBY is own-ONBIT and has one image, no black pair.','MAINTENANCE-ROOM includes independent dry view and pure-black view. Water height variants and the plugged-leak representation remain excluded pending source timing implementation and the open user decision.','All state bindings remain null/unbound pending code-agent authoritative mappings.'];(SRC/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
(SRC/'metadata/imagegen-calls.json').write_text(json.dumps({'schema':'imagegen_call_ledger_v1','batch_limit':12,'calls_used':3,'calls':[{'call_id':'exec-239aeeee-5879-4542-8eb5-db5e8cb6d619.png','status':'revised_candidate_not_selected','slug':'dam-lobby-initial','prompt_path':'assets/source/dam-interiors-20261202/prompts/dam-lobby.md','reference_path':'assets/source/dam-stream-upper-20261129/originals/room-215-state-1.png','output_path':'/home/kitamura/.codex/generated_images/01a224a2-225b-7342-9c98-861b3177f617/exec-239aeeee-5879-4542-8eb5-db5e8cb6d619.png','output_sha256':sha(Path('/home/kitamura/.codex/generated_images/01a224a2-225b-7342-9c98-861b3177f617/exec-239aeeee-5879-4542-8eb5-db5e8cb6d619.png'))},{'call_id':'exec-12f76493-d1dc-4bc9-8ad7-1dc49dc99665.png','status':'selected','slug':'dam-lobby-initial','prompt_path':'assets/source/dam-interiors-20261202/prompts/dam-lobby-correction.md','reference_path':'/home/kitamura/.codex/generated_images/01a224a2-225b-7342-9c98-861b3177f617/exec-239aeeee-5879-4542-8eb5-db5e8cb6d619.png','output':records[0]['original'],'output_sha256':records[0]['original_sha256']},{'call_id':'exec-81fe0f36-f5b8-419a-ac06-d57436ca9fcc.png','status':'selected','slug':'maintenance-dry','prompt_path':records[1]['prompt'],'reference_path':records[1]['reference'],'output':records[1]['original'],'output_sha256':records[1]['original_sha256']} ]},indent=2)+'\n')
print('built',len(records),'presentations; 3 calls')
