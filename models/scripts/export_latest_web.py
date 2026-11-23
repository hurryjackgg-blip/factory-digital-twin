"""Export the production equipment and its fixtures without saving the source."""
import bpy, json, hashlib, time, os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get('TWIN_MODEL_OUTPUT', REPO / 'models/continuous-factory-web/releases/20261120'))
OUT.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
scene.frame_set(1)
objects = list(scene.objects)
bench_names = [
 '检修工作台台面', '检修工作台腿', '检修工作台腿.001', '工具柜',
 '工具抽屉', '工具抽屉.001', '工具抽屉.002', '工具抽屉.003',
]
cad = {k: bpy.data.objects['CAD_' + k] for k in ['silo','assembly','accessories','belt']}
transfer = bpy.data.objects['Continuous_Process']
groups = {k: set([r, *r.children_recursive]) for k,r in cad.items()}
groups['transfer'] = set([transfer, *transfer.children_recursive])
assigned = set().union(*groups.values())
hall = set()
for c in bpy.data.collections:
 if c.name.startswith('Hall |') and c.name != 'Hall | CAD设备机构动作':
  hall.update(c.all_objects)
hall.difference_update(assigned)
# New authored props have deviceCode/Prop_Type rather than the legacy Equipment_ID.
for o in objects:
 if o in assigned: continue
 root=o
 while root.parent: root=root.parent
 eid=o.get('Equipment_ID')
 if not eid:
  a=o.parent
  while a:
   if a.get('Equipment_ID'): eid=a['Equipment_ID'];break
   a=a.parent
 if not eid:
  if root.name.startswith('六轴机械手'): eid='ur5'
  elif o in hall or root.get('Prop_Type') or '消火栓' in root.name or root.name.startswith('AIR_STATION'): eid='hall_services'
  else: eid='facility'
 o['Equipment_ID']=eid
 if o in hall:
  if not o.get('Hall_Layer'): o['Hall_Layer']='services';o['Facility_Shell']=True
groups['core']=set(objects)-assigned-hall
groups['workbench']={scene.objects[name] for name in bench_names}
for k in groups:
 groups[k]={o for o in groups[k] if o.type not in {'LIGHT','CAMERA'} and o.name!='Studio ground'}
 # Retain the author's hidden templates as nodes, but don't export their geometry.
 groups[k]={o for o in groups[k] if not o.hide_render or o.get('Hall_Layer') or o.get('Inspection_Cover')}
report={'sourceSha256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'version':'20261120','source':str(Path(bpy.data.filepath).relative_to(REPO)),'files':{},'objects':len(objects)}
if (OUT/'manifest.json').exists():
 previous=json.loads((OUT/'manifest.json').read_text(encoding='utf8'))
 if previous.get('sourceSha256')==report['sourceSha256']:
  report['files']={key:entry for key,entry in previous['files'].items() if key in groups}
for key in os.environ.get('TWIN_EXPORT_GROUPS','core,silo,assembly,accessories,belt,transfer,workbench').split(','):
 scene.frame_set(1)
 bpy.ops.object.select_all(action='DESELECT')
 selected=groups[key]
 for o in selected: o.hide_set(False);o.select_set(True)
 root=cad.get(key)
 original=root.location.copy() if root else None
 if root: root.location=(0,0,0)
 bpy.context.view_layer.update()
 path=OUT/(key+'.glb')
 print('EXPORT_START',key,len(selected),flush=True)
 bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,
  export_extras=True,export_animations=True,export_animation_mode='SCENE',
  export_force_sampling=True,export_frame_step=6,export_frame_range=True,
  export_merge_animation='ACTION',export_cameras=False,export_lights=False)
 if root:root.location=original
 report['files'][key]={'path':'releases/20261120/'+path.name,'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'objects':len(selected)}
 (OUT/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print('EXPORT_DONE',key,path.stat().st_size,flush=True)
print('LATEST_WEB_EXPORT_COMPLETE',flush=True)
