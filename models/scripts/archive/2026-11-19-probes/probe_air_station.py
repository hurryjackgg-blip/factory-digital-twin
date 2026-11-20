# -*- coding: utf-8 -*-
# 探测 2：气源处理装置三套实例的完整信息 + 墙面/环网参照
import bpy, json, traceback
from mathutils import Vector

PREF = ('气源', '过滤减压阀', '压力指针')

def bbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return [round(min(xs), 4), round(max(xs), 4), round(min(ys), 4),
            round(max(ys), 4), round(min(zs), 4), round(max(zs), 4)]

def info(o):
    d = {'name': o.name, 'type': o.type,
         'parent': o.parent.name if o.parent else None,
         'cols': [c.name for c in o.users_collection],
         'hide_render': o.hide_render,
         'loc': [round(v, 4) for v in o.matrix_world.translation],
         'scale': [round(v, 4) for v in o.scale],
         'rot': [round(v, 4) for v in o.rotation_euler]}
    if o.type == 'MESH':
        d['mesh'] = o.data.name
        d['mesh_users'] = o.data.users
        d['verts'] = len(o.data.vertices)
        d['polys'] = len(o.data.polygons)
        d['mat'] = [m.name if m else None for m in o.data.materials]
        d['bbox'] = bbox(o)
    return d

def main():
    out = {'stations': [], 'ring': [], 'mats': [], 'wall_ref': [], 'collections': []}

    for o in bpy.data.objects:
        if any(o.name.startswith(p) for p in PREF):
            out['stations'].append(info(o))

    for o in bpy.data.objects:
        n = o.name
        if '压缩空气' in n or '环网' in n:
            out['ring'].append(info(o))

    # 北墙一带的墙体构件（用来确定室内墙面 y）
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        if not any(k in o.name for k in ('窗下墙', '窗台', '窗玻璃', '窗竖框', '窗横框', 'C-1')):
            continue
        b = bbox(o)
        if b[0] < -7.0 and b[1] > -9.0:
            out['wall_ref'].append({'name': o.name, 'bbox': b})

    for m in bpy.data.materials:
        out['mats'].append(m.name)

    for c in bpy.data.collections:
        out['collections'].append([c.name, len(c.objects)])

    print('PROBE_JSON_BEGIN')
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print('PROBE_JSON_END')

try:
    main()
except Exception:
    print('PROBE_ERROR', traceback.format_exc())
