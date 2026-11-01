# -*- coding: utf-8 -*-
"""CHECKWEIGH_001：蓝管末端接上塔座 + 塔后斜杆不再穿带。

用户红圈（2026-11-01 第二轮反馈）：
1. 蓝管 `CHECKWEIGH_001__painted_2a5fa8` 的 free end 悬空（没接上）；
   实测管身从 (3.43, -0.33, 0.995) 下弯到 (3.58, -0.36, 0.775) 后断开。
2. 塔后黑斜杆（`CHECKWEIGH_001__dark_16191c` 的 island0）低端
   落在 (3.11, -0.20, 0.713)，穿过带面 (z 0.749) —— 穿模。

修复：
- 新增蓝管尾段 `CHECKWEIGH_001__detail_cw_hose_tail`：从管口
  (3.58,-0.36,0.775) 下折 -> 沿 -x -> 接入塔底安装座顶面 (3.45,-0.36,0.748)；
  另加快插接头 + 管夹。
- 黑斜杆只平移低端 8 个顶点（z<0.735 且 x<3.16）：y-0.115、z+0.038，
  使低端落到侧梁 (z≈0.757, y=-0.32) 上，不再插进带子。

幂等：尾段每次重建；斜杆检测低端是否已上移（z>0.74）则跳过。
用法：
    python models\\scripts\\blender_bridge.py codefile models\\scripts\\fix_checkweigh_hose_mount.py
"""
import bpy
import bmesh
import math
from mathutils import Matrix, Vector

ROOT = "CHECKWEIGH_001"
HOSE = "CHECKWEIGH_001__painted_2a5fa8"
DARK = "CHECKWEIGH_001__dark_16191c"
PREFIX = ROOT + "__detail_cw_hose_"

M_BLUE = "mat_2a5fa8_0.15_0.45_1.00"
M_STEEL = "mat_d5d8dc_1.00_0.12_1.00"
M_MID = "mat_8d9aa0_0.85_0.30_1.00"

root = bpy.data.objects.get(ROOT)
hose = bpy.data.objects.get(HOSE)
dark = bpy.data.objects.get(DARK)
if not (root and hose and dark):
    print("### 缺对象，未修改")
    raise SystemExit


def mat(n):
    m = bpy.data.materials.get(n)
    if m is None:
        print("### 缺材质", n)
    return m


def add_tube(bm, p1, p2, radius, segs=12):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    L = d.length
    if L < 1e-6:
        return
    before = set(bm.faces)
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=radius, radius2=radius, depth=L)
    new = [f for f in bm.faces if f not in before]
    vs = set(v for f in new for v in f.verts)
    rot = d.normalized().to_track_quat("Z", "Y").to_matrix()
    mid = (p1 + p2) / 2.0
    for v in vs:
        v.co = rot @ v.co + mid


def add_cyl(bm, radius, length, center, axis="z", segs=12):
    before = set(bm.faces)
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=radius, radius2=radius, depth=length)
    new = [f for f in bm.faces if f not in before]
    vs = set(v for f in new for v in f.verts)
    if axis == "y":
        rot = Matrix.Rotation(math.radians(90), 3, "X")
    elif axis == "x":
        rot = Matrix.Rotation(math.radians(90), 3, "Y")
    else:
        rot = Matrix.Identity(3)
    for v in vs:
        v.co = rot @ v.co + Vector(center)


def new_obj(bm, name, mat_name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    m = mat(mat_name)
    if m:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll = root.users_collection[0] if root.users_collection else bpy.context.scene.collection
    coll.objects.link(ob)
    ob.parent = root
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob["deviceCode"] = ROOT
    return ob


# ---------------------------------------------------------------- 0. 清理
for o in list(bpy.data.objects):
    if o.name.startswith(PREFIX):
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)

# ---------------------------------------------------------------- 1. 蓝管尾段
# 管口 (3.58,-0.36,0.775) -> 下折 -> 沿 -x -> 塔座顶面 (3.45,-0.36,0.748)
bm = bmesh.new()
p0 = (3.578, -0.360, 0.777)
p1 = (3.556, -0.360, 0.756)
p2 = (3.462, -0.360, 0.750)
add_tube(bm, p0, p1, 0.0072)
add_tube(bm, p1, p2, 0.0072)
new_obj(bm, PREFIX + "tail", M_BLUE)

# 快插接头（贴在塔座顶面，朝向 +x）
bm = bmesh.new()
add_cyl(bm, 0.0105, 0.012, (3.452, -0.360, 0.752), axis="x", segs=6)
add_cyl(bm, 0.0075, 0.012, (3.464, -0.360, 0.752), axis="x", segs=12)
new_obj(bm, PREFIX + "fitting", M_MID)

# 管夹（卡在尾段水平段上）
bm = bmesh.new()
add_cyl(bm, 0.0092, 0.010, (3.520, -0.360, 0.7505), axis="x", segs=14)
new_obj(bm, PREFIX + "clamp", M_STEEL)

print("### 蓝管尾段 + 接头 + 管夹 已加（管口 -> 塔座顶面）")

# ---------------------------------------------------------------- 2. 黑斜杆低端
me = dark.data
moved = 0
for v in me.vertices:
    w = dark.matrix_world @ v.co
    if w.z < 0.735 and w.x < 3.16 and -0.25 < w.y < -0.15:
        v.co.y += -0.115
        v.co.z += 0.038
        moved += 1
me.update()
print("### 黑斜杆低端顶点平移:", moved, "个")
if moved:
    bpy.context.view_layer.update()

bpy.context.view_layer.update()
print("### 完成")
