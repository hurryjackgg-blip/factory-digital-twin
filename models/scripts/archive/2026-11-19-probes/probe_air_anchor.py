# -*- coding: utf-8 -*-
"""探测 3：气源站立管支架可依附的实体面（北墙 z=2.5~3.3 一带）+ 窗带分布。"""
import bpy, json, traceback
from mathutils import Vector


def bbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return [min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)]


def main():
    out = {'band_high': [], 'band_mid': [], 'windows': [], 'sill': []}
    boxes = []
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        if o.hide_render:
            continue
        b = bbox(o)
        boxes.append((o.name, b, [c.name for c in o.users_collection]))

    for name, b, cols in boxes:
        x0, x1, y0, y1, z0, z1 = b
        hit = not (x1 < -8.6 or x0 > -7.4)
        if not hit:
            continue
        if y1 < 5.4 or y0 > 6.4:
            continue
        if z0 <= 3.15 <= z1:
            out['band_high'].append({'name': name, 'bbox': [round(v, 4) for v in b], 'cols': cols})
        if z0 <= 2.62 <= z1:
            out['band_mid'].append({'name': name, 'bbox': [round(v, 4) for v in b], 'cols': cols})

    for name, b, cols in boxes:
        if '5mm玻璃' in name or '窗台' in name or '窗下墙' in name:
            out['windows'].append({'name': name, 'bbox': [round(v, 4) for v in b]})

    print('PROBE_JSON_BEGIN')
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print('PROBE_JSON_END')


try:
    main()
except Exception:
    print('PROBE_ERROR', traceback.format_exc())
