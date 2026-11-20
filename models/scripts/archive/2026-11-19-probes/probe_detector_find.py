# -*- coding: utf-8 -*-
# 探测：找出北墙窗区那两件"检测器"到底是什么对象
import bpy, json, traceback

KEY = ('报警', '警铃', '声光', '手报', '按钮', '铃', 'bell', 'alarm', 'button',
       'detector', '探测', '烟感', '温感', 'switch', 'sensor')

def main():
    out = {'keyword_hits': [], 'wall_zone': [], 'collections': {}}

    for o in bpy.data.objects:
        ln = o.name.lower()
        if any(k.lower() in ln for k in KEY):
            out['keyword_hits'].append({
                'name': o.name, 'type': o.type,
                'parent': o.parent.name if o.parent else None,
                'cols': [c.name for c in o.users_collection],
                'hide': o.hide_get() if hasattr(o, 'hide_get') else None,
                'loc': [round(v, 4) for v in o.matrix_world.translation],
            })

    # 北墙一带（y>5.3）z 在 1.0..2.6 之间的网格
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        ws = [o.matrix_world @ v.co for v in o.data.vertices[:0]]  # 不用，走 bbox
        bb = [o.matrix_world @ __import__('mathutils').Vector(c) for c in o.bound_box]
        xs = [p.x for p in bb]; ys = [p.y for p in bb]; zs = [p.z for p in bb]
        cy = (min(ys) + max(ys)) / 2
        cz = (min(zs) + max(zs)) / 2
        if cy > 5.3 and 1.0 < cz < 2.7 and (max(xs) - min(xs)) < 1.2:
            out['wall_zone'].append({
                'name': o.name,
                'parent': o.parent.name if o.parent else None,
                'cols': [c.name for c in o.users_collection],
                'bbox': [round(min(xs), 3), round(max(xs), 3), round(min(ys), 3),
                         round(max(ys), 3), round(min(zs), 3), round(max(zs), 3)],
                'verts': len(o.data.vertices), 'polys': len(o.data.polygons),
                'mat': [m.name if m else None for m in o.data.materials],
                'hide': o.hide_get() if hasattr(o, 'hide_get') else None,
                'scale': [round(v, 3) for v in o.scale],
                'mesh_users': o.data.users,
            })

    for c in bpy.data.collections:
        if any(k in c.name for k in ('消防', '机电', '照明')):
            out['collections'][c.name] = len(c.objects)

    print('PROBE_JSON_BEGIN')
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print('PROBE_JSON_END')

try:
    main()
except Exception:
    print('PROBE_ERROR', traceback.format_exc())
