# -*- coding: utf-8 -*-
"""PACKER 短进料带的支撑重排（第二轮）。

上一轮缩短了 feed_belt 并删了旧导板，结果：
- 新导板/过渡块与 CHECKWEIGH 的金属件相交（跨设备）；
- 旧导板顶部的一块薄板失去支撑；
- 原先给长带端部加的 endroll/sidecap 细节悬空。

本脚本：
1) 删除所有 `PACKER_001__fix_feed_*`，按 x>=3.87 重新布置（避开 CHECKWEIGH）；
2) 加落地支腿，支在 PACK_FLOOR 上，支撑过渡块/斜带；
3) 加横梁+立柱，把失去支撑的薄板重新接回；
4) 删除旧端部 endroll/sidecap 3 件（短带已经不再需要）。
"""
import bpy
import bmesh

PACK = "PACKER_001"
ROOT = bpy.data.objects.get(PACK)
if ROOT is None:
    print("### 找不到 PACKER_001")
    raise SystemExit

STEEL = "mat_c9ced2_0.85_0.28_1.00"
STEEL2 = "mat_b5c2c6_0.80_0.25_1.00"

# 清掉上一轮 fix_feed_* 与旧端部细节
for o in list(bpy.data.objects):
    if o.name.startswith("PACKER_001__fix_feed_"):
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
for nm in ("PACKER_001__detail_feed_endroll_1",
           "PACKER_001__detail_feed_sidecap_1_0",
           "PACKER_001__detail_feed_sidecap_1_1"):
    o = bpy.data.objects.get(nm)
    if o is not None:
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


def make_box(name, size, loc, mat, rot=None, bevel=0.001):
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


# 侧面导板：只放 x>=3.87，避开 CHECKWEIGH（其右侧到 x=3.86）
for k, yy in enumerate((-0.252, -0.148)):
    make_box(f"PACKER_001__fix_feed_side_{k}", (0.135, 0.008, 0.140),
             (3.9375, yy, 0.842), STEEL2, bevel=0.0006)

# 过渡板 + 过渡块：也退到 x>=3.87；用落地支腿支撑，不压 CHECKWEIGH
make_box("PACKER_001__fix_feed_ramp", (0.120, 0.140, 0.009),
         (3.940, -0.200, 0.7645), STEEL, bevel=0.0008)
make_box("PACKER_001__fix_feed_ramp_block", (0.120, 0.120, 0.014),
         (3.930, -0.200, 0.7550), STEEL2, bevel=0.0008)
make_box("PACKER_001__fix_feed_leg", (0.030, 0.030, 0.730),
         (3.930, -0.200, 0.3850), STEEL2, bevel=0.0006)
make_box("PACKER_001__fix_feed_foot", (0.120, 0.120, 0.018),
         (3.930, -0.200, 0.0130), STEEL, bevel=0.0008)

# 斜带下支撑柱 + 上端托架
make_box("PACKER_001__fix_feed_post", (0.020, 0.020, 0.124),
         (3.970, -0.200, 0.828), STEEL2, bevel=0.0006)
make_box("PACKER_001__fix_feed_top_bracket", (0.020, 0.020, 0.025),
         (4.000, -0.200, 0.8895), STEEL2, bevel=0.0006)

# 旧导板顶部的薄板（x3.95~4.01,z0.9835~0.9865）已失去支撑：
# 横梁架在两根新导板上，再从横梁立柱顶住薄板
make_box("PACKER_001__fix_feed_cross", (0.040, 0.124, 0.020),
         (3.950, -0.200, 0.910), STEEL2, bevel=0.0006)
make_box("PACKER_001__fix_feed_plate_post", (0.020, 0.020, 0.070),
         (3.960, -0.200, 0.951), STEEL2, bevel=0.0006)

# 短溜槽：带端 -> 立管低位进料口（70mm 宽、55mm 长，避开料片轨迹）
make_box("PACKER_001__fix_feed_chute", (0.055, 0.056, 0.003),
         (4.005, -0.200, 0.883), STEEL, rot=(0.0, -0.64, 0.0), bevel=0.0)

# 进料口框（下沿已随窗口下移到 z=0.885）
for k, (by, bz) in enumerate(((-0.235, 0.945), (-0.165, 0.945),
                              (-0.200, 1.005), (-0.200, 0.885))):
    if by == -0.200:
        size = (0.012, 0.076, 0.006)
    else:
        size = (0.012, 0.006, 0.120)
    make_box(f"PACKER_001__fix_feed_window_{k}", size,
             (4.022, by, bz), STEEL, bevel=0.0)

bpy.context.view_layer.update()
print("### PACKER 进料带支撑重排完成（避开 CHECKWEIGH + 落地支腿）")
