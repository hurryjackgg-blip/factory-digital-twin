# -*- coding: utf-8 -*-
"""在 CHECKWEIGH 出料端与 PACKER 斜进料带之间加滑道，并加铭牌工件运输。

几何：
- CHECKWEIGH belt.002 末端 x=3.51，z_top≈0.7505；
- PACKER feed_belt 下端 x≈3.84，z_top≈0.7667；
- 滑道板 x3.50~3.845，从 z0.7505 抬到 z0.7705，两侧黄色短导板；
- 滑道搭在检重秤带末和 PACKER 进料带下端上，不落地。

工件：
- 4 件 `DEMO_feed_part_0..3`，复制 `product_001_0` 的铭牌网格；
- 只在 PACKER 进料带上 x3.86~3.96 循环运输，两条车道
  y=-0.168 / -0.232，避让原有 `DEMO_part_0/1`（y=-0.200）和溜槽；
- 原有 `DEMO_part_0/1` 的起步段由 `fix_nameplate_path_slide.py`
  改到滑道上（x3.50→3.70→3.88）。

进料带下端导辊/侧端盖已删除：它们会插进 CHECKWEIGH 机架和铭牌路径。
"""
import bpy
import bmesh
import math
from mathutils import Vector

PACK = "PACKER_001"
ROOT = bpy.data.objects.get(PACK)
if ROOT is None:
    print("### 找不到 PACKER_001")
    raise SystemExit

STEEL = "mat_c9ced2_0.85_0.28_1.00"
YELLOW = "mat_e3b341_0.10_0.55_1.00"

# 清掉旧的滑道/工件
for o in list(bpy.data.objects):
    if o.name.startswith("PACKER_001__fix_feed_slide"):
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
for o in list(bpy.data.objects):
    if o.name.startswith("DEMO_feed_part_"):
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)

# ---- 1. 删掉进料带下端导辊/侧端盖：它们会插进检重秤机架和铭牌路径 ----
for nm in ("PACKER_001__detail_feed_endroll_0",
           "PACKER_001__detail_feed_sidecap_0_0",
           "PACKER_001__detail_feed_sidecap_0_1"):
    o = bpy.data.objects.get(nm)
    if o is not None:
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
        print("### 删除", nm)


def make_box(name, size, loc, mat, rot=None, bevel=0.0008):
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
    if rot:
        ob.rotation_euler = rot
    ob["deviceCode"] = PACK
    return ob


# ---- 2. 滑道板 + 两侧短导板 ----
# 板顶：x3.50 z0.7535 → x3.845 z0.7735；板厚 3mm，底面正好落在两条带上。
# 宽度收到 70mm、整体前移，避开 CHECKWEIGH 的 reject_pusher（y -0.318~-0.225）。
make_box("PACKER_001__fix_feed_slide", (0.345, 0.070, 0.003),
         (3.6725, -0.185, 0.7620), STEEL, rot=(0.0, -0.058, 0.0))
for k, yy in enumerate((-0.220, -0.150)):
    make_box(f"PACKER_001__fix_feed_slide_rail_{k}", (0.345, 0.006, 0.025),
             (3.6725, yy, 0.7745), YELLOW, rot=(0.0, -0.058, 0.0))

# ---- 3. 铭牌工件：复制 product_001_0 ----
src = bpy.data.objects.get("product_001_0")
if src is None:
    print("### 找不到 product_001_0，无法创建铭牌工件")
    raise SystemExit

CYCLE = 60.0      # 2.5 s @24fps
COUNT = 4
# 两条车道，避开原有 DEMO_part_0/1（y=-0.200）和进料带两侧导板
LANES = (-0.168, -0.232)


def feed_point(u, lane_y):
    # 只放在 PACKER 进料带上，x3.86~3.96；不跨滑道/不碰前端溜槽
    x = 3.860 + u * (3.960 - 3.860)
    z = 0.7667 + (x - 3.84) * 0.7448 + 0.004
    return Vector((x, lane_y, z))


for i in range(COUNT):
    me = src.data.copy()
    ob = bpy.data.objects.new(f"DEMO_feed_part_{i}", me)
    bpy.context.scene.collection.objects.link(ob)
    lane_y = LANES[i % 2]
    phase = (i // 2) * 30.0 + (0.0 if i % 2 == 0 else 15.0)
    ob.rotation_mode = 'XYZ'
    for f in list(range(1, 361, 2)) + [360]:
        u = ((f - 1) / CYCLE + phase / CYCLE) % 1.0
        p = feed_point(u, lane_y)
        ob.location = p
        ob.rotation_euler = (0.0, -0.64, 0.0)
        ob.scale = (1.0, 1.0, 1.0) if 0.02 < u < 0.96 else (0.0, 0.0, 0.0)
        ob.keyframe_insert("location", frame=f)
        ob.keyframe_insert("rotation_euler", index=1, frame=f)
        ob.keyframe_insert("scale", frame=f)
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'

bpy.context.view_layer.update()
print("### CHECKWEIGH→PACKER 滑道与 4 件铭牌工件完成")
