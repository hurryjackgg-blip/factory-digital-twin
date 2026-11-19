# -*- coding: utf-8 -*-
"""改完后的核对：对象数、网格共享、属性保留、几何一致性。只读。"""
import bpy
from mathutils import Vector

print("OBJECTS", len(bpy.data.objects), "MESHES", len(bpy.data.meshes))

def base(n):
    h, _, t = n.rpartition('.')
    return h if (h and t.isdigit()) else n

groups = {}
for o in bpy.data.objects:
    b = base(o.name)
    if b in ('框架柱', '柱脚承台', '柱角防护', '柱角警示带'):
        groups.setdefault(b, []).append(o)

for k in ('框架柱', '柱脚承台', '柱角防护', '柱角警示带'):
    objs = groups.get(k, [])
    datas = {}
    for o in objs:
        datas.setdefault(o.data.name, 0)
        datas[o.data.name] += 1
    zs = sorted(set(round(o.location.z, 3) for o in objs))
    xs = sorted(set(round(o.location.x, 2) for o in objs))
    ys = sorted(set(round(o.location.y, 2) for o in objs))
    o0 = objs[0]
    dim = tuple(round(v, 3) for v in o0.dimensions)
    props = sorted(k2 for k2 in o0.keys())
    print("%s n=%d datas=%s dims=%s x=%s y=%s z=%s props=%s scale=%s" % (
        k, len(objs), {d: c for d, c in datas.items()}, dim, xs[:6], ys, zs, props,
        tuple(round(v, 3) for v in o0.scale)))

# 柱身与柱帽关键标高
c = groups['框架柱'][0]
bb = [c.matrix_world @ Vector(v) for v in c.bound_box]
print("COLUMN bbox x=%.3f..%.3f y=%.3f..%.3f z=%.3f..%.3f" % (
    min(v.x for v in bb), max(v.x for v in bb),
    min(v.y for v in bb), max(v.y for v in bb),
    min(v.z for v in bb), max(v.z for v in bb)))
print("COLUMN verts=%d faces=%d" % (len(c.data.vertices), len(c.data.polygons)))
print("DONE")
