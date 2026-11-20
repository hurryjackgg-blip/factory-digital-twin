# -*- coding: utf-8 -*-
"""探测 4：AIR_STATION_001 各子件 bbox / 材质 / 面数，核对压力表各层前后顺序。"""
import bpy, json, traceback
from mathutils import Vector


def main():
    root = bpy.data.objects.get("AIR_STATION_001")
    out = []
    for ch in root.children:
        if ch.type != 'MESH':
            continue
        pts = [ch.matrix_world @ Vector(c) for c in ch.bound_box]
        xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
        out.append({
            'name': ch.name,
            'mats': [m.name if m else None for m in ch.data.materials],
            'polys': len(ch.data.polygons),
            'verts': len(ch.data.vertices),
            'bbox': [round(min(xs), 4), round(max(xs), 4),
                     round(min(ys), 4), round(max(ys), 4),
                     round(min(zs), 4), round(max(zs), 4)],
        })
    out.sort(key=lambda d: d['bbox'][4])
    print('PROBE_JSON_BEGIN')
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print('PROBE_JSON_END')


try:
    main()
except Exception:
    print('PROBE_ERROR', traceback.format_exc())
