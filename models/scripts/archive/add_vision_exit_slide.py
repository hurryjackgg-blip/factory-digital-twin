# -*- coding: utf-8 -*-
"""VISION 出口/OUTFEED 末端 → CHECKWEIGH（后方绿带）加滑道和铭牌运输。

- 滑道：x2.58~2.735，y=-0.22~-0.15，板顶 z0.7535；
  搭在 OUTFEED belt.001 末端（x2.6）和 CHECKWEIGH belt.002 起点（x2.71）上。
- 铭牌：4 件 DEMO_checkweigh_part_0..3，复制 product_001_0；
  在 CHECKWEIGH 带上 x2.76~3.40 两条车道（y=-0.168/-0.232）循环。
- 避开 CHECKWEIGH 的 scale_pan（z0.751）和 reject_pusher（x3.545 起）。
"""
import bpy
import bmesh
from mathutils import Vector

OUT = "OUTFEED_001"
ROOT = bpy.data.objects.get(OUT)
if ROOT is None:
    print("### 找不到 OUTFEED_001")
    raise SystemExit

STEEL = "mat_c9ced2_0.85_0.28_1.00"
YELLOW = "mat_e3b341_0.10_0.55_1.00"

for o in list(bpy.data.objects):
    if o.name.startswith("OUTFEED_001__fix_exit_slide"):
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
for o in list(bpy.data.objects):
    if o.name.startswith("DEMO_checkweigh_part_"):
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


def make_box(name, size, loc, mat, bevel=0.0008):
    sx, sy, sz = size
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel,
                        segments=2, affect="EDGES")
    bm.to_mesh(me)
    bm.free()
    m = bpy.data.materials.get(mat)
    if m:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    ROOT.users_collection[0].objects.link(ob)
    ob.parent = ROOT
    ob.matrix_parent_inverse = ROOT.matrix_world.inverted()
    ob.location = loc
    ob["deviceCode"] = OUT
    return ob


# 滑道
make_box("OUTFEED_001__fix_exit_slide", (0.155, 0.070, 0.003),
         (2.6575, -0.185, 0.7520), STEEL)
for k, yy in enumerate((-0.220, -0.150)):
    make_box(f"OUTFEED_001__fix_exit_slide_rail_{k}", (0.155, 0.006, 0.025),
             (2.6575, yy, 0.7660), YELLOW)

src = bpy.data.objects.get("product_001_0")
if src is None:
    print("### 找不到 product_001_0")
    raise SystemExit

CYCLE = 60.0
COUNT = 4
LANES = (-0.168, -0.232)


def point(u, lane_y):
    x = 2.760 + u * (3.400 - 2.760)
    z = 0.7534 if 3.08 < x < 3.18 else 0.7522
    return Vector((x, lane_y, z))


for i in range(COUNT):
    me = src.data.copy()
    ob = bpy.data.objects.new(f"DEMO_checkweigh_part_{i}", me)
    bpy.context.scene.collection.objects.link(ob)
    lane_y = LANES[i % 2]
    phase = (i // 2) * 30.0 + (0.0 if i % 2 == 0 else 15.0)
    ob.rotation_mode = 'XYZ'
    for f in list(range(1, 361, 2)) + [360]:
        u = ((f - 1) / CYCLE + phase / CYCLE) % 1.0
        ob.location = point(u, lane_y)
        ob.rotation_euler = (0.0, 0.0, 0.0)
        ob.scale = (1.0, 1.0, 1.0) if 0.02 < u < 0.96 else (0.0, 0.0, 0.0)
        ob.keyframe_insert("location", frame=f)
        ob.keyframe_insert("scale", frame=f)
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'

bpy.context.view_layer.update()
print("### VISION 出口/OUTFEED→CHECKWEIGH 滑道与 4 件铭牌完成")
