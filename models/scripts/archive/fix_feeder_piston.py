# -*- coding: utf-8 -*-
"""FEEDER_001 吸头：固定缸体 + 外伸活塞杆（活场景演示补丁，不改 FEEDER 模型）。

用户指出截图里的吸头是“整个头下移脱离结构”。这里：
- 把原吸头 body / 顶盖 / 内置短杆隐藏；
- 用原 body 的真实高度做固定缸体（z 0.939~1.076，随吸头 x 移动、
  高度固定，顶面接机架横梁）；
- 从缸体底部到吸头杯口加一根可伸缩活塞杆（长度 0.053~0.145 m）；
- 只让杯口/产品随 suction_head 下移，缸体不再整体下移。
- 注意：高度取 Blender z（js y），不是 p.y；旧版取错轴，杆长恒为 1.1 m。
原 FEEDER_001 网格不删不改；新增件全部是 DEMO_feeder_*，不参与设备自检。

用法：
    python models\\scripts\\blender_bridge.py codefile models\\scripts\\fix_feeder_piston.py
"""
import bpy
import bmesh
import math
from mathutils import Vector

F0, F1 = 1, 360
COLL_NAME = "DEMO_FEEDER"
CACHE = {
    "body": "suction_head__metal_c2c6cb",
    "cap": "suction_head__dark_2b3339",
    "rod_old": "suction_head__metal_d5d8dc",
}


def mat(name):
    return bpy.data.materials.get(name)


def ensure_coll():
    coll = bpy.data.collections.get(COLL_NAME)
    if coll is None:
        coll = bpy.data.collections.new(COLL_NAME)
        bpy.context.scene.collection.children.link(coll)
    return coll


def make_box(name, size_js, pos_js, mat_name, coll):
    sx, sy, sz = size_js
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sz       # Blender y = js z
        v.co.z *= sy       # Blender z = js y
    bm.to_mesh(me)
    bm.free()
    m = mat(mat_name)
    if m:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.location = (pos_js[0], -pos_js[2], pos_js[1])
    return ob


def make_cyl_y(name, radius, length, pos_js, mat_name, coll, segments=20):
    """沿 js y（Blender z）的圆柱，用作固定缸体/顶盖。"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                          segments=segments, radius1=radius,
                          radius2=radius, depth=length)
    bm.to_mesh(me)
    bm.free()
    m = mat(mat_name)
    if m:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.location = (pos_js[0], -pos_js[2], pos_js[1])
    return ob


def make_rod(name, radius, length, pos_js, mat_name, coll):
    """沿 js y（Blender z）的圆柱；scale.z 控制伸出长度。"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                          segments=16, radius1=radius, radius2=radius,
                          depth=length)
    bm.to_mesh(me)
    bm.free()
    m = mat(mat_name)
    if m:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.location = (pos_js[0], -pos_js[2], pos_js[1])
    return ob


coll = ensure_coll()

# 先清掉上次补丁，并恢复原吸头网格
for o in list(coll.objects):
    me = o.data if o.type == "MESH" else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)
for nm in CACHE.values():
    o = bpy.data.objects.get(nm)
    if o:
        o.hide_render = False
        o.hide_viewport = False

head = bpy.data.objects.get("suction_head")
if head is None:
    print("### 找不到 suction_head，未修改")
    raise SystemExit

# 隐藏原吸头的 body / 顶盖 / 内置短杆
for nm in CACHE.values():
    o = bpy.data.objects.get(nm)
    if o:
        o.hide_render = True
        o.hide_viewport = True

# 尺寸直接取原 body 的真实 bbox（Blender z）：0.939~1.076。
# 这个顶面正好接在 FEEDER 机架顶（z≈1.07）上；旧补丁按 0.836~0.973
# 建缸体，缸体整体低了 10 cm，和机架之间是空的。
BODY_TOP = 1.076
BODY_BOT = 0.939
BODY_CY = (BODY_TOP + BODY_BOT) / 2.0
CUP_OFFSET = 0.164          # 杯口顶 = 吸头原点 z - 0.164
body = make_cyl_y("DEMO_feeder_body", 0.035, BODY_TOP - BODY_BOT,
                  (-0.716, BODY_CY, 0.0),
                  "mat_c2c6cb_0.85_0.34_1.00", coll)
# 与原模型一样放在上部做加强环，不另加悬空滑架
cap = make_cyl_y("DEMO_feeder_cap", 0.040, 0.012,
                 (-0.716, 1.024, 0.0),
                 "mat_16191c_0.30_0.55_1.00", coll)
# 抬料立板下的支撑柱（原模型这块白立板是悬空的）
make_box("DEMO_feeder_lift_post", (0.030, 0.060, 0.030),
         (-1.000, 0.535, 0.0),
         "mat_c2c6cb_0.85_0.34_1.00", coll)
rod = make_rod("DEMO_feeder_rod", 0.010, 1.0,
               (-0.716, BODY_BOT, 0.0),
               "mat_d5d8dc_1.00_0.12_1.00", coll)
rod.scale = (1.0, 1.0, 0.053)

sc = bpy.context.scene
for f in range(F0, F1 + 1):
    sc.frame_set(f)
    bpy.context.view_layer.update()
    p = head.matrix_world.translation       # Blender (x, y, z)
    x = p.x                                  # 水平随动
    # 高度是 Blender z（js y），不是 p.y（js -z）；旧代码这里取错轴，
    # 导致活塞杆长度恒定 1.102 m，直接扎到地面以下。
    cup_top = p.z - CUP_OFFSET
    length = max(0.020, BODY_BOT - cup_top)
    center = BODY_BOT - length / 2.0
    for ob, pz in ((body, BODY_CY), (cap, 1.024)):
        ob.location = (x, 0.0, pz)
        ob.keyframe_insert(data_path="location", frame=f)
    rod.location = (x, 0.0, center)
    rod.scale = (1.0, 1.0, length)
    rod.keyframe_insert(data_path="location", frame=f)
    rod.keyframe_insert(data_path="scale", frame=f)

sc.frame_set(1)
bpy.context.view_layer.update()
print("### FEEDER 活塞补丁完成：缸体固定、活塞杆外伸；"
      "原 body/cap/rod 已隐藏，新增件在 DEMO_FEEDER")
