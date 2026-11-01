# -*- coding: utf-8 -*-
"""PACKER / SEALER 细节补强（活场景，2026-10-27）。

针对用户截图里的粗糙位置：
1) PACKER 成型肩/颈口：加法兰环 + 6 颗夹紧螺栓；
2) PACKER 膜卷 + SEALER 两卷胶带：加轮毂、辐条、标签色带；
3) SEALER 黄色护罩：加包边、角螺栓、警示牌、散热槽；
4) SEALER 两侧驱动带：端部张紧座 + 螺栓；
5) PACKER 进料/出料带：端部导辊 + 侧端盖；
6) 压印铭牌过渡（另一个脚本 refine_nameplate_transition.py）。

只加细节，不改原网格/动画；可重复运行（先删 __detail_*）。
用法：
    python models\\scripts\\blender_bridge.py codefile models\\scripts\\refine_packer_sealer_details.py
"""
import bpy
import bmesh
import math
from mathutils import Vector, Matrix

STEEL = "mat_c9ced2_0.85_0.28_1.00"
STEEL2 = "mat_b5c2c6_0.80_0.25_1.00"
DARK = "mat_1e2226_0.55_0.38_1.00"
BLACK = "mat_16191c_0.30_0.55_1.00"
SAFE = "mat_e3b341_0.10_0.55_1.00"
TAPE = "mat_b99a6b_0.20_0.55_1.00"
BLUE = "mat_2a5fa8_0.15_0.45_1.00"


def clear_old():
    for o in list(bpy.data.objects):
        if "__detail_" in o.name:
            me = o.data if o.type == "MESH" else None
            bpy.data.objects.remove(o, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)


def make_box(name, size, loc, mat, parent, bevel=0.0008, rot=None, local=False):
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
    (parent.users_collection[0] if parent.users_collection
     else bpy.context.scene.collection).objects.link(ob)
    ob.parent = parent
    ob.matrix_parent_inverse = (Matrix.Identity(4) if local
                                else parent.matrix_world.inverted())
    ob.location = loc
    if rot:
        ob.rotation_euler = rot
    ob["deviceCode"] = parent.name
    return ob


def make_cyl(name, radius, length, loc, axis, mat, parent, segments=20, local=False):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                          segments=segments, radius1=radius,
                          radius2=radius, depth=length)
    bm.to_mesh(me)
    bm.free()
    m = bpy.data.materials.get(mat)
    if m:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    (parent.users_collection[0] if parent.users_collection
     else bpy.context.scene.collection).objects.link(ob)
    ob.parent = parent
    ob.matrix_parent_inverse = (Matrix.Identity(4) if local
                                else parent.matrix_world.inverted())
    ob.location = loc
    if axis == "x":
        ob.rotation_euler = (0.0, math.radians(90), 0.0)
    elif axis == "y":
        ob.rotation_euler = (math.radians(90), 0.0, 0.0)
    ob["deviceCode"] = parent.name
    return ob


def make_ring(name, r_in, r_out, h, loc, mat, parent, segments=32):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    top = h / 2.0
    bot = -h / 2.0
    vo_t, vi_t, vo_b, vi_b = [], [], [], []
    for i in range(segments):
        a = 2.0 * math.pi * i / segments
        c, s = math.cos(a), math.sin(a)
        vo_t.append(bm.verts.new((r_out * c, r_out * s, top)))
        vi_t.append(bm.verts.new((r_in * c, r_in * s, top)))
        vo_b.append(bm.verts.new((r_out * c, r_out * s, bot)))
        vi_b.append(bm.verts.new((r_in * c, r_in * s, bot)))
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new((vo_t[j], vo_t[i], vo_b[i], vo_b[j]))  # outer wall
        bm.faces.new((vi_t[i], vi_t[j], vi_b[j], vi_b[i]))  # inner wall
        bm.faces.new((vo_t[i], vi_t[i], vi_t[j], vo_t[j]))  # top annulus
        bm.faces.new((vo_b[j], vi_b[j], vi_b[i], vo_b[i]))  # bottom annulus
    bm.to_mesh(me)
    bm.free()
    m = bpy.data.materials.get(mat)
    if m:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    (parent.users_collection[0] if parent.users_collection
     else bpy.context.scene.collection).objects.link(ob)
    ob.parent = parent
    ob.matrix_parent_inverse = parent.matrix_world.inverted()
    ob.location = loc
    ob["deviceCode"] = parent.name
    return ob


clear_old()
pack = bpy.data.objects.get("PACKER_001")
seal = bpy.data.objects.get("SEALER_001")
if pack is None or seal is None:
    print("### 缺 PACKER_001 / SEALER_001，未修改")
    raise SystemExit

# ---- 1. PACKER 成型肩/颈口法兰 + 夹紧螺栓 ----
make_ring("PACKER_001__detail_former_flange", 0.190, 0.232, 0.012,
          (4.55, -0.20, 1.615), STEEL, pack)
for k in range(6):
    a = 2.0 * math.pi * k / 6.0
    make_cyl(f"PACKER_001__detail_former_bolt_{k}", 0.007, 0.012,
             (4.55 + 0.210 * math.cos(a), -0.20 + 0.210 * math.sin(a),
              1.624), "z", BLACK, pack, segments=8)

# ---- 2. PACKER 膜卷：轮毂 + 辐条（挂在 film_roll 空物体上，随卷旋转） ----
fl = bpy.data.objects.get("film_roll")
if fl is not None:
    for k, yy in enumerate((-0.108, 0.108)):
        make_cyl(f"PACKER_001__detail_film_hub_{k}", 0.052, 0.030,
                 (0.0, yy, 0.0), "y", STEEL, fl, local=True)
        make_cyl(f"PACKER_001__detail_film_bolt_{k}", 0.012, 0.014,
                 (0.0, yy + (-0.018 if yy < 0 else 0.018), 0.0),
                 "y", BLACK, fl, segments=8, local=True)
        for sp in range(4):
            ang = math.pi * sp / 2.0
            make_box(f"PACKER_001__detail_film_spoke_{k}_{sp}",
                     (0.210, 0.005, 0.014), (0.0, yy, 0.0),
                     STEEL, fl, bevel=0.0006, rot=(0.0, ang, 0.0), local=True)

# ---- 3. SEALER 两卷胶带：轮毂 + 辐条 + 标签带 ----
# 胶带卷细节：第一卷挂 film_roll.001 空物体并随卷旋转；
# 第二卷没有可动节点，挂 SEALER 根。都不加整圈色带，避免蓝色大圆盘。
node1 = bpy.data.objects.get("film_roll.001")
for k, yy in enumerate((-0.036, 0.036)):
    if node1 is not None:
        make_cyl(f"SEALER_001__detail_tape_hub_5.95_{k}",
                 0.035, 0.018, (0.0, yy, 0.0), "y", STEEL, node1, local=True)
        for sp in range(4):
            ang = math.pi * sp / 2.0
            make_box(f"SEALER_001__detail_tape_spoke_5.95_{k}_{sp}",
                     (0.210, 0.005, 0.014), (0.0, yy, 0.0),
                     STEEL, node1, bevel=0.0004, rot=(0.0, ang, 0.0), local=True)
    yy2 = yy - 0.02   # 第二卷胶带中心 y=-0.02，±0.036 对应 -0.056/+0.016
    make_cyl(f"SEALER_001__detail_tape_hub_6.35_{k}",
             0.035, 0.018, (6.35, yy2, 1.10), "y", STEEL, seal)
    for sp in range(4):
        ang = math.pi * sp / 2.0
        make_box(f"SEALER_001__detail_tape_spoke_6.35_{k}_{sp}",
                 (0.210, 0.005, 0.014), (6.35, yy2, 1.10),
                 STEEL, seal, bevel=0.0004, rot=(0.0, ang, 0.0))

# ---- 4. SEALER 黄色护罩：包边 + 角螺栓 + 警示牌 + 散热槽 ----
gx0, gx1 = 5.55, 6.75
gz0, gz1 = 0.40, 0.915
gy = -0.370
make_box("SEALER_001__detail_guard_top", (gx1 - gx0, 0.012, 0.020),
         ((gx0 + gx1) / 2, gy, gz1 - 0.012), STEEL2, seal)
make_box("SEALER_001__detail_guard_bottom", (gx1 - gx0, 0.012, 0.020),
         ((gx0 + gx1) / 2, gy, gz0 + 0.012), STEEL2, seal)
make_box("SEALER_001__detail_guard_left", (0.020, 0.012, gz1 - gz0),
         (gx0 + 0.012, gy, (gz0 + gz1) / 2), STEEL2, seal)
make_box("SEALER_001__detail_guard_right", (0.020, 0.012, gz1 - gz0),
         (gx1 - 0.012, gy, (gz0 + gz1) / 2), STEEL2, seal)
for k, (bx, bz) in enumerate(((gx0 + 0.022, gz0 + 0.018),
                              (gx0 + 0.022, gz1 - 0.018),
                              (gx1 - 0.022, gz0 + 0.018),
                              (gx1 - 0.022, gz1 - 0.018),
                              (6.15, gz1 - 0.018), (6.15, gz0 + 0.018))):
    make_cyl(f"SEALER_001__detail_guard_bolt_{k}", 0.008, 0.014,
             (bx, gy + 0.002, bz), "y", BLACK, seal, segments=8)
make_box("SEALER_001__detail_guard_label", (0.220, 0.006, 0.100),
         (6.15, gy + 0.001, 0.70), DARK, seal, bevel=0.0)
make_box("SEALER_001__detail_guard_label_bar", (0.180, 0.003, 0.018),
         (6.15, gy - 0.003, 0.70), SAFE, seal, bevel=0.0)
for k, bx in enumerate((5.98, 6.08, 6.18)):
    make_box(f"SEALER_001__detail_guard_vent_{k}", (0.060, 0.006, 0.008),
             (bx, gy + 0.002, gz1 - 0.018), DARK, seal, bevel=0.0)

# ---- 5. SEALER 两侧驱动带：端部张紧座 + 螺栓 ----
for k, xx in enumerate((5.56, 6.74)):
    make_box(f"SEALER_001__detail_sideblock_{k}", (0.040, 0.070, 0.080),
             (xx, -0.200, 0.800), STEEL, seal)
    for s, (yy, zz) in enumerate(((-0.238, 0.820), (-0.238, 0.780))):
        make_cyl(f"SEALER_001__detail_sidebolt_{k}_{s}", 0.007, 0.012,
                 (xx, yy, zz), "y", BLACK, seal, segments=8)

# ---- 6. PACKER 进料/出料带端部导辊 + 侧端盖 ----
# 出料带 x 5.04~5.40
for k, xx in enumerate((5.04, 5.30)):
    make_cyl(f"PACKER_001__detail_out_endroll_{k}", 0.024, 0.120,
             (xx, -0.200, 0.750), "y", STEEL, pack, segments=18)
    make_box(f"PACKER_001__detail_out_endcap_{k}", (0.030, 0.020, 0.060),
             (xx, -0.266, 0.750), STEEL2, pack)
    make_box(f"PACKER_001__detail_out_endcap2_{k}", (0.030, 0.020, 0.060),
             (xx, -0.134, 0.750), STEEL2, pack)
# 进料斜带：已缩短到 x 3.84~4.00（上端接立管低位进料口）。
# 进料带下端导辊/侧端盖不再建：它们会插进 CHECKWEIGH 机架和铭牌工件路径；
# 进料带下端由 fix_feed_ramp/leg 和滑道支撑。

bpy.context.view_layer.update()
print("### PACKER/SEALER 细节补丁完成：成型法兰、膜卷/胶带、护罩包边、侧带张紧座、端部导辊")
