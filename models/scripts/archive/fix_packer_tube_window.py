# -*- coding: utf-8 -*-
"""在 PACKER 立管 -x 侧切一个进料窗口。

立管是 8 边空心筒，侧面是一条通高长面；直接按面中心删会在错误高度。
这里用两条水平 bisect 平面（z=0.915 / 1.005）把筒壁切开，
再只删 -x 侧、窗口高度带内的内外壁面。
"""
import bpy
import bmesh
from mathutils import Vector

METAL = "PACKER_001__metal_b5c2c6"
ob = bpy.data.objects.get(METAL)
if ob is None:
    print("### 找不到", METAL)
    raise SystemExit

mw = ob.matrix_world
bm = bmesh.new()
bm.from_mesh(ob.data)
bm.verts.ensure_lookup_table()


def islands():
    seen = set()
    out = []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack = [v]
        seen.add(v.index)
        comp = []
        while stack:
            c = stack.pop()
            comp.append(c)
            for e in c.link_edges:
                w = e.other_vert(c)
                if w.index not in seen:
                    seen.add(w.index)
                    stack.append(w)
        out.append(comp)
    return out


def tube_component():
    best = None
    for comp in islands():
        cos = [mw @ c.co for c in comp]
        lo = Vector((min(p.x for p in cos), min(p.y for p in cos),
                     min(p.z for p in cos)))
        hi = Vector((max(p.x for p in cos), max(p.y for p in cos),
                     max(p.z for p in cos)))
        if ((hi.x - lo.x) < 0.10 and (hi.y - lo.y) < 0.10
                and (hi.z - lo.z) > 0.9 and 4.00 < lo.x < 4.10
                and -0.27 < lo.y < -0.13):
            best = comp
            break
    return best


def cut(z):
    comp = tube_component()
    if comp is None:
        print("### 找不到立管岛")
        return
    faces = set()
    for v in comp:
        faces.update(v.link_faces)
    verts = set()
    edges = set()
    for f in faces:
        verts.update(f.verts)
        edges.update(f.edges)
    bmesh.ops.bisect_plane(
        bm, geom=list(verts) + list(edges) + list(faces),
        dist=1e-5, plane_co=(0.0, 0.0, z), plane_no=(0.0, 0.0, 1.0),
        clear_outer=False, clear_inner=False)
    bm.verts.ensure_lookup_table()
    print("### bisect z=%.3f 完成" % z)


cut(0.915)
cut(1.005)

kill = []
for f in bm.faces:
    p = mw @ f.calc_center_median()
    if (4.012 < p.x < 4.050 and -0.238 < p.y < -0.162
            and 0.915 < p.z < 1.005):
        kill.append(f)
if kill:
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    print("### 立管进料窗删除面", len(kill))
else:
    print("### 警告：窗口高度带内没有匹配面")
bm.to_mesh(ob.data)
bm.free()
ob.data.update()
bpy.context.view_layer.update()
print("### PACKER 立管进料窗完成")
