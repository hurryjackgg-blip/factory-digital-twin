# -*- coding: utf-8 -*-
"""CHECKWEIGH_001：校正 belt.002 位置 + 把两段带之间的称重段做成可见秤台。

背景：
- `belt.002` 本地网格本来就在 x 2.71~3.51、z 0.748~0.75；
  用户把它移动到了 location=(0.179, 0.0404, 0.0486)，所以两段带
  看起来又高又偏、像断带。这里把 location/rot/scale 归零。
- 两段带之间 8 cm 的缺口是称重平台/传感器位置。原来只有一块
  6 cm 的薄板（x 3.08~3.14），从下面看不出是秤台。这里补：
  * 不锈钢秤台板（覆盖 x 3.09~3.17，略低于带面）；
  * 两条黄色导向边框（在带外侧，不挡产品）；
  * 秤台下方的称重传感器；
  * 前侧小数字称重显示 + 支架。

只改 CHECKWEIGH_001 相关对象，不动其他设备；可重复运行。
用法：
    python models\\scripts\\blender_bridge.py codefile models\\scripts\\refine_checkweigh_scale.py
"""
import bpy
import bmesh

ROOT = "CHECKWEIGH_001"
root = bpy.data.objects.get(ROOT)
if root is None:
    print("### 找不到", ROOT, "未修改")
    raise SystemExit

# ---- 1. 校正 belt.002 位置 ----
belt = bpy.data.objects.get("belt.002")
if belt is not None:
    print("### belt.002 before loc",
          tuple(round(x, 4) for x in belt.location),
          "rot", tuple(round(x, 4) for x in belt.rotation_euler),
          "scale", tuple(round(x, 4) for x in belt.scale))
    belt.location = (0.0, 0.0, 0.0)
    belt.rotation_euler = (0.0, 0.0, 0.0)
    belt.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()
    print("### belt.002 after loc",
          tuple(round(x, 4) for x in belt.location))

# ---- 2. 清理旧补丁 ----
coll = root.users_collection[0] if root.users_collection else bpy.context.scene.collection
for o in list(bpy.data.objects):
    if o.name.startswith(ROOT + "__scale_") or o.name.startswith("DEMO_checkweigh_"):
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        print("### 缺材质", name)
    return m


def make_box(name, size, loc, mat_name, bevel=0.001):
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
    m = mat(mat_name)
    if m:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.parent = root
    ob.matrix_parent_inverse = root.matrix_world.inverted()
    ob.location = loc
    ob["deviceCode"] = ROOT
    return ob


M_STEEL = "mat_c9ced2_0.85_0.28_1.00"
M_SIDE = "mat_b5c2c6_0.80_0.25_1.00"
M_DARK = "mat_1e2226_0.55_0.38_1.00"
M_SAFE = "mat_e3b341_0.10_0.55_1.00"
M_SCREEN = "mat_0d1317_0.00_0.06_1.00"

# 秤台：覆盖两段带之间 x 3.09~3.17，顶面 0.7505（比带面高 0.5 mm，
# 从上方能看见；产品通过时只有 0.5 mm 台阶）
make_box(ROOT + "__scale_pan", (0.084, 0.140, 0.008),
         (3.130, -0.200, 0.7465), M_STEEL, bevel=0.001)
# 秤台两侧黄色导向边框（沿 x，位于带外侧，不挡产品）
for i, y in enumerate((-0.273, -0.127)):
    make_box(f"{ROOT}__scale_rail_{i}", (0.100, 0.006, 0.012),
             (3.130, y, 0.7545), M_SAFE, bevel=0.0008)
# 称重传感器（在秤台下方，压进原有平台/床身）
make_box(ROOT + "__scale_loadcell", (0.060, 0.080, 0.018),
         (3.130, -0.200, 0.7345), M_DARK, bevel=0.001)
# 前侧数字称重显示：支架 + 外壳 + 屏幕
make_box(ROOT + "__scale_display_post", (0.030, 0.025, 0.030),
         (3.130, -0.330, 0.750), M_SIDE, bevel=0.0008)
make_box(ROOT + "__scale_display", (0.100, 0.045, 0.070),
         (3.130, -0.345, 0.790), M_DARK, bevel=0.001)
make_box(ROOT + "__scale_screen", (0.075, 0.006, 0.040),
         (3.130, -0.366, 0.790), M_SCREEN, bevel=0.0)

bpy.context.view_layer.update()
print("### CHECKWEIGH 秤台补丁完成：belt.002 归零，新增 7 件秤台/显示对象")
