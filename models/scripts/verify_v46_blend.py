# verify_v46_blend.py - read-only stats of the v46 .blend for the delivery check.
# usage: blender -b "<blend>" --python-exit-code 1 --python verify_v46_blend.py -- "<out.json>"
import bpy, json, sys

out = sys.argv[-1]
scn = bpy.context.scene
d = {}
d['blender'] = bpy.app.version_string
d['filepath'] = bpy.data.filepath
d['objects_in_scene'] = len(scn.objects)
d['objects_all'] = len(bpy.data.objects)
d['meshes'] = len(bpy.data.meshes)
d['materials'] = len(bpy.data.materials)
d['collections'] = len(bpy.data.collections)
d['scene_children'] = len(scn.collection.children)
d['actions'] = len(bpy.data.actions)
d['frame_start'] = scn.frame_start
d['frame_end'] = scn.frame_end
d['fps'] = scn.render.fps
d['images'] = len(bpy.data.images)
d['images_packed'] = sum(1 for im in bpy.data.images if im.packed_file)
d['hide_viewport'] = sum(1 for o in scn.objects if o.hide_viewport)
d['hide_render'] = sum(1 for o in scn.objects if o.hide_render)
d['unit_scale'] = round(scn.unit_settings.scale_length, 6)
d['cameras'] = sum(1 for o in scn.objects if o.type == 'CAMERA')
d['lights'] = sum(1 for o in scn.objects if o.type == 'LIGHT')
d['empty_objects'] = sum(1 for o in scn.objects if o.type == 'EMPTY')
d['render_engine'] = scn.render.engine
for k in ['hall_roof', 'hall_back', 'hall_front', 'floor_slab', 'hall_end_left', 'hall_end_right', 'office_block']:
    d['has_' + k] = k in scn.objects
d['has_wall_mat'] = '厂房 · 墙面_贴图' in bpy.data.materials
d['has_floor_mat'] = '厂房 · 车间地面_贴图' in bpy.data.materials
d['has_arm_mat_0'] = '机械臂 · mat_0' in bpy.data.materials

with open(out, 'w', encoding='utf-8') as f:
    json.dump(d, f, ensure_ascii=False, indent=1)
print('WROTE', out)
