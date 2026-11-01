# -*- coding: utf-8 -*-
"""CHECKWEIGH_001 剔除推杆（reject_pusher）精细化，减少乐高感。

用户红圈（2026-11-01）：检重秤出口外侧、滑道旁边的蓝色小推板 + 灰色方块。
定位实测：`reject_pusher` 空物体 (3.58, -0.05, 0.7305)，绕 z 旋转 180°；
  - `reject_pusher__painted_2a5fa8` 蓝推板 70×93×40 mm（实心砖块，20 面）
  - `reject_pusher__painted_6f7780` 灰方块 90×80×100 mm（26 面）
  - `DEMO_pusher_rod` 蓝方杆 20×135×30 mm
  - `CHECKWEIGH_001__detail_cw_pusher_rubber` 黑胶垫（挂在父级，不随推板动）
动画（保持不动）：推板 location[1] 0→0.17，帧 31~36 推出，
世界 y 从 -0.148~-0.055 推到 -0.318~-0.225（朝 -y 废料箱）。

改动：
1. 推板重建为 70×12×44 圆角板 + 背面杆座/加强筋 + 4 颗沉头螺丝；
2. 橡胶垫改挂推板下（跟随推出），做成 66×3×36 贴板面；
3. 灰方块改成 Ø32×80 推杆导向座（杆从中间穿过）；
4. 新增固定件：Ø32 气缸筒 + 前后端盖 + 端盖螺栓 + 导向套/防尘圈 +
   2 快插接头 + 2 根蓝色气管 + 2 磁性开关 + 方管立柱/法兰/地脚 +
   电磁阀组 + 电缆 + 铭牌，共 28 件
   （全部 `CHECKWEIGH_001__detail_cw_push_*`）；
5. `DEMO_pusher_rod` 隐藏（被 Ø14 不锈钢活塞杆替代；DEMO_ 件本就不导出）。

幂等：先删本轮 `..._detail_cw_push_*` 再重建；可反复运行。
用法：
    python models\\scripts\\blender_bridge.py codefile models\\scripts\\refine_checkweigh_pusher.py
"""
import bpy
import bmesh
import math
from mathutils import Matrix, Vector

ROOT = "CHECKWEIGH_001"
PUSH = "reject_pusher"
PLATE = "reject_pusher__painted_2a5fa8"
BASE = "reject_pusher__painted_6f7780"
RUBBER = "CHECKWEIGH_001__detail_cw_pusher_rubber"
OLD_ROD = "DEMO_pusher_rod"
PREFIX = ROOT + "__detail_cw_push_"

root = bpy.data.objects.get(ROOT)
if root is None:
    print("### 找不到", ROOT, "未修改")
    raise SystemExit

M_ALU = "mat_c9ced2_0.85_0.28_1.00"
M_DARK = "mat_1e2226_0.55_0.38_1.00"
M_STEEL = "mat_d5d8dc_1.00_0.12_1.00"
M_MID = "mat_8d9aa0_0.85_0.30_1.00"
M_RUBBER = "mat_1c1e20_0.05_0.72_1.00"
M_BLUE = "mat_2a5fa8_0.15_0.45_1.00"
M_SIDE = "mat_b5c2c6_0.80_0.25_1.00"
M_SAFE = "mat_e3b341_0.10_0.55_1.00"
M_DARK2 = "mat_16191c_0.30_0.55_1.00"

# 世界坐标常量
CX = 3.58          # 机构中心 x
Z_CYL = 0.765      # 气缸轴线高度
Y_PLATE_FRONT = -0.148   # 推板前表面（保持原值）
Y_PLATE_BACK = -0.136    # 新板厚 12 mm
Y_CYL_FRONT = 0.0        # 气缸前端盖外表面
Y_CYL_BACK = 0.12        # 气缸后端盖外表面


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        print("### 缺材质", name)
    return m


def link(ob, parent):
    if parent is None:
        bpy.context.scene.collection.objects.link(ob)
        return ob
    coll = parent.users_collection[0] if parent.users_collection else bpy.context.scene.collection
    coll.objects.link(ob)
    ob.parent = parent
    ob.matrix_parent_inverse = Matrix.Identity(4)
    return ob


def bm_to_obj(bm, name, mat_name, parent, loc, device=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    m = mat(mat_name)
    if m:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    link(ob, parent).location = loc
    if device:
        ob["deviceCode"] = ROOT
    return ob


def add_box(bm, size, center=(0, 0, 0), bevel=0.001):
    sx, sy, sz = size
    before = set(bm.faces)
    bmesh.ops.create_cube(bm, size=1.0)
    new = [f for f in bm.faces if f not in before]
    vs = set(v for f in new for v in f.verts)
    for v in vs:
        v.co.x = v.co.x * sx + center[0]
        v.co.y = v.co.y * sy + center[1]
        v.co.z = v.co.z * sz + center[2]
    if bevel > 0:
        edges = set(e for f in new for e in f.edges)
        bmesh.ops.bevel(bm, geom=list(edges), offset=bevel, segments=2, affect="EDGES")
    return new


def add_tube(bm, p1, p2, radius, segs=12):
    """两点之间的圆柱（用于气管折弯段）。"""
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    L = d.length
    if L < 1e-6:
        return []
    before = set(bm.faces)
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=radius, radius2=radius, depth=L)
    new = [f for f in bm.faces if f not in before]
    vs = set(v for f in new for v in f.verts)
    rot = d.normalized().to_track_quat("Z", "Y").to_matrix()
    mid = (p1 + p2) / 2.0
    for v in vs:
        v.co = rot @ v.co + mid
    return new


def add_cyl(bm, radius, length, center=(0, 0, 0), axis="y", segs=24):
    before = set(bm.faces)
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=radius, radius2=radius, depth=length)
    new = [f for f in bm.faces if f not in before]
    vs = set(v for f in new for v in f.verts)
    if axis == "y":
        rot = Matrix.Rotation(math.radians(90), 3, "X")
        for v in vs:
            v.co = rot @ v.co
    elif axis == "x":
        rot = Matrix.Rotation(math.radians(90), 3, "Y")
        for v in vs:
            v.co = rot @ v.co
    for v in vs:
        v.co += Vector(center)
    return new


# ---------------------------------------------------------------- 0. 清理
for o in list(bpy.data.objects):
    if o.name.startswith(PREFIX):
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
print("### 已清理旧 %s*" % PREFIX)

plate = bpy.data.objects.get(PLATE)
push = bpy.data.objects.get(PUSH)
base = bpy.data.objects.get(BASE)
rubber = bpy.data.objects.get(RUBBER)
if not (plate and push and base):
    print("### 缺 reject_pusher 组件，未修改")
    raise SystemExit

# ---------------------------------------------------------------- 1. 推板
# 推板本地坐标（父级绕 z 转 180°）：local_y = -(world_y + 0.05)
def ly(world_y):
    return -(world_y + 0.05)


bm = bmesh.new()
# 板体 70(x) × 12(y) × 44(z)，圆角 3 mm
add_box(bm, (0.070, Y_PLATE_BACK - Y_PLATE_FRONT, 0.044),
        (0.0, (ly(Y_PLATE_FRONT) + ly(Y_PLATE_BACK)) / 2.0,
         Z_CYL - 0.7305), bevel=0.003)
# 背面 2 条竖向加强筋（在板背面，向 +y/world 后侧）
for sx in (-0.022, 0.022):
    add_box(bm, (0.008, 0.012, 0.032),
            (sx, ly(Y_PLATE_BACK) - 0.006, Z_CYL - 0.7305), bevel=0.001)
# 背面杆座 Ø30×12
add_cyl(bm, 0.015, 0.012, (0.0, ly(Y_PLATE_BACK) - 0.006, Z_CYL - 0.7305),
        axis="y", segs=24)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
old = plate.data
me_new = bpy.data.meshes.new(PLATE)
bm.to_mesh(me_new)
bm.free()
me_new.materials.append(mat(M_BLUE))
plate.data = me_new
plate.location = (0.0, 0.0, 0.0)
plate.matrix_parent_inverse = Matrix.Identity(4)
if old.users == 0:
    bpy.data.meshes.remove(old)
print("### 推板重建：70×12×44 圆角板 + 加强筋 + 杆座")

# 推板正面 4 颗沉头内六角螺丝（跟随推板动）
bm = bmesh.new()
for sx in (-0.024, 0.024):
    for dz in (-0.011, 0.011):
        add_cyl(bm, 0.0045, 0.0018,
                (sx, ly(Y_PLATE_FRONT) - 0.0009, Z_CYL - 0.7305 + dz),
                axis="y", segs=14)
bolts = bm_to_obj(bm, PREFIX + "plate_bolts", M_STEEL, plate, (0, 0, 0))

# ---------------------------------------------------------------- 2. 橡胶垫
if rubber is not None:
    bm = bmesh.new()
    add_box(bm, (0.066, 0.003, 0.036),
            (0.0, ly(Y_PLATE_FRONT) - 0.0015, Z_CYL - 0.7305), bevel=0.0008)
    old = rubber.data
    me_new = bpy.data.meshes.new(RUBBER)
    bm.to_mesh(me_new)
    bm.free()
    me_new.materials.append(mat(M_RUBBER))
    rubber.data = me_new
    rubber.parent = plate
    rubber.matrix_parent_inverse = Matrix.Identity(4)
    rubber.location = (0.0, 0.0, 0.0)
    if old.users == 0:
        bpy.data.meshes.remove(old)
    print("### 橡胶垫改挂推板下，66×3×36")

# ---------------------------------------------------------------- 3. 导向座
bm = bmesh.new()
add_cyl(bm, 0.016, 0.080, (0.0, 0.0, Z_CYL - 0.7305), axis="y", segs=24)
# 靠推板侧的压盖法兰
add_cyl(bm, 0.024, 0.008, (0.0, 0.036, Z_CYL - 0.7305), axis="y", segs=20)
# 座体下部支架块
add_box(bm, (0.052, 0.030, 0.030), (0.0, 0.0, Z_CYL - 0.7305 - 0.024), bevel=0.001)
# 2 颗锁紧螺栓
for sx in (-0.020, 0.020):
    add_cyl(bm, 0.0030, 0.006, (sx, 0.040, Z_CYL - 0.7305 + 0.016), axis="y", segs=6)
old = base.data
me_new = bpy.data.meshes.new(BASE)
bm.to_mesh(me_new)
bm.free()
me_new.materials.append(bpy.data.materials.get("mat_6f7780_0.35_0.50_1.00") or mat(M_SIDE))
base.data = me_new
if old.users == 0:
    bpy.data.meshes.remove(old)
print("### 灰方块 -> Ø32 推杆导向座")

# 新活塞杆 Ø14（挂推板，随推出伸缩），world y -0.136 ~ 0.020
bm = bmesh.new()
add_cyl(bm, 0.007, abs(ly(0.02) - ly(Y_PLATE_BACK)), (0.0, (ly(0.02) + ly(Y_PLATE_BACK)) / 2.0, Z_CYL - 0.7305), axis="y", segs=20)
bm_to_obj(bm, PREFIX + "rod", M_STEEL, plate, (0, 0, 0))

# ---------------------------------------------------------------- 4. 气缸（固定）
bm = bmesh.new()
add_cyl(bm, 0.016, Y_CYL_BACK - Y_CYL_FRONT, (CX, (Y_CYL_FRONT + Y_CYL_BACK) / 2, Z_CYL), axis="y", segs=28)
bm_to_obj(bm, PREFIX + "cyl_body", M_ALU, root, (0, 0, 0))

bm = bmesh.new()
add_cyl(bm, 0.019, 0.008, (CX, Y_CYL_FRONT - 0.004, Z_CYL), axis="y", segs=28)
bm_to_obj(bm, PREFIX + "cyl_front_cap", M_DARK, root, (0, 0, 0))

bm = bmesh.new()
add_cyl(bm, 0.019, 0.008, (CX, Y_CYL_BACK + 0.004, Z_CYL), axis="y", segs=28)
bm_to_obj(bm, PREFIX + "cyl_rear_cap", M_DARK, root, (0, 0, 0))

# 前端盖 4 颗内六角螺栓（不再用贯穿拉杆，避免 4 根细长杆悬空）
bm = bmesh.new()
for dx in (-0.014, 0.014):
    for dz in (-0.014, 0.014):
        add_cyl(bm, 0.0035, 0.004, (CX + dx, Y_CYL_FRONT - 0.002, Z_CYL + dz), axis="y", segs=6)
bm_to_obj(bm, PREFIX + "cyl_cap_bolts", M_STEEL, root, (0, 0, 0))

bm = bmesh.new()
add_cyl(bm, 0.0095, 0.007, (CX, Y_CYL_FRONT - 0.0115, Z_CYL), axis="y", segs=20)
bm_to_obj(bm, PREFIX + "cyl_bush", M_MID, root, (0, 0, 0))

bm = bmesh.new()
add_cyl(bm, 0.0115, 0.0025, (CX, Y_CYL_FRONT - 0.016, Z_CYL), axis="y", segs=20)
bm_to_obj(bm, PREFIX + "cyl_wiper", M_RUBBER, root, (0, 0, 0))

# 快插接头 + 气管（顶部两个气口，软管拉向立柱侧电磁阀）
for i, py in enumerate((0.030, 0.085)):
    bm = bmesh.new()
    add_cyl(bm, 0.0065, 0.008, (CX, py, Z_CYL + 0.019), axis="z", segs=6)
    add_cyl(bm, 0.0040, 0.011, (CX, py, Z_CYL + 0.028), axis="z", segs=12)
    bm_to_obj(bm, PREFIX + "port_%d" % i, M_MID, root, (0, 0, 0))

    # 气管：上折 22 mm -> 贴缸体上方沿 +y 走 -> 下折到电磁阀顶
    bm = bmesh.new()
    zt = Z_CYL + 0.030 + i * 0.008
    yend = 0.135 + i * 0.030
    p0 = (CX, py, Z_CYL + 0.028)
    p1 = (CX, py, zt)
    p2 = (CX, yend, zt)
    p3 = (3.538, yend, 0.632)
    p4 = (3.538, yend, 0.626)
    for a, b in ((p0, p1), (p1, p2), (p2, p3), (p3, p4)):
        add_tube(bm, a, b, 0.0022)
    bm_to_obj(bm, PREFIX + "hose_%d" % i, M_BLUE, root, (0, 0, 0))

# 磁性开关 ×2 + 卡箍
for i, py in enumerate((0.030, 0.090)):
    bm = bmesh.new()
    add_box(bm, (0.007, 0.018, 0.006), (CX + 0.0175, py, Z_CYL), bevel=0.0008)
    bm_to_obj(bm, PREFIX + "sensor_%d" % i, M_DARK2, root, (0, 0, 0))
    bm = bmesh.new()
    add_box(bm, (0.0025, 0.004, 0.004), (CX + 0.0205, py + 0.008, Z_CYL + 0.001), bevel=0.0)
    bm_to_obj(bm, PREFIX + "sensor_led_%d" % i, M_SAFE, root, (0, 0, 0))

# ---------------------------------------------------------------- 5. 落地立柱与支架
POST_Y = 0.16
bm = bmesh.new()
add_box(bm, (0.040, 0.040, 0.690), (CX, POST_Y, 0.006 + 0.345), bevel=0.002)
bm_to_obj(bm, PREFIX + "post", M_SIDE, root, (0, 0, 0))

bm = bmesh.new()
add_box(bm, (0.100, 0.100, 0.008), (CX, POST_Y, 0.010), bevel=0.002)
bm_to_obj(bm, PREFIX + "foot", M_SIDE, root, (0, 0, 0))

bm = bmesh.new()
for ang in (45, 135, 225, 315):
    a = math.radians(ang)
    add_cyl(bm, 0.0055, 0.006, (CX + 0.033 * math.cos(a), POST_Y + 0.033 * math.sin(a), 0.017), axis="z", segs=6)
bm_to_obj(bm, PREFIX + "foot_bolts", M_STEEL, root, (0, 0, 0))

bm = bmesh.new()
add_box(bm, (0.060, 0.060, 0.010), (CX, POST_Y, 0.695), bevel=0.002)
bm_to_obj(bm, PREFIX + "post_flange", M_ALU, root, (0, 0, 0))

# 立板：连接立柱顶与气缸后端盖（y 0.128~0.148）
bm = bmesh.new()
add_box(bm, (0.060, 0.020, 0.086), (CX, 0.138, 0.722), bevel=0.0015)
bm_to_obj(bm, PREFIX + "bracket", M_SIDE, root, (0, 0, 0))

bm = bmesh.new()
add_box(bm, (0.060, 0.030, 0.008), (CX, 0.145, 0.672), bevel=0.0008)
bm_to_obj(bm, PREFIX + "bracket_ribs", M_SIDE, root, (0, 0, 0))

# 连接螺栓 4 颗（后盖 -> 立板）
bm = bmesh.new()
for dx in (-0.026, 0.026):
    for dz in (-0.026, 0.026):
        add_cyl(bm, 0.0055, 0.026, (CX + dx, 0.140, Z_CYL + dz), axis="y", segs=6)
bm_to_obj(bm, PREFIX + "cap_bolts", M_STEEL, root, (0, 0, 0))

# 电磁阀组（贴立柱 -x 面，避免插进 PACKER 玻璃 x>=3.612）
bm = bmesh.new()
add_box(bm, (0.040, 0.040, 0.046), (3.538, POST_Y, 0.600), bevel=0.0015)
bm_to_obj(bm, PREFIX + "valve_body", M_DARK, root, (0, 0, 0))

bm = bmesh.new()
add_box(bm, (0.026, 0.026, 0.026), (3.506, POST_Y, 0.600), bevel=0.0012)
bm_to_obj(bm, PREFIX + "valve_coil", M_DARK2, root, (0, 0, 0))

bm = bmesh.new()
for py in (POST_Y - 0.014, POST_Y + 0.014):
    add_cyl(bm, 0.0055, 0.014, (3.538, py, 0.568), axis="z", segs=12)
bm_to_obj(bm, PREFIX + "valve_mufflers", M_MID, root, (0, 0, 0))

bm = bmesh.new()
add_cyl(bm, 0.0040, 0.090, (3.506, POST_Y, 0.545), axis="z", segs=10)
bm_to_obj(bm, PREFIX + "valve_cable", M_DARK2, root, (0, 0, 0))

# 铭牌
bm = bmesh.new()
add_box(bm, (0.030, 0.0015, 0.010), (CX - 0.020, POST_Y - 0.0201, 0.690), bevel=0.0)
bm_to_obj(bm, PREFIX + "nameplate", M_SAFE, root, (0, 0, 0))

# ---------------------------------------------------------------- 6. 旧演示杆隐藏
old_rod = bpy.data.objects.get(OLD_ROD)
if old_rod is not None:
    old_rod.hide_viewport = True
    old_rod.hide_render = True
    print("### 已隐藏", OLD_ROD, "（由 %srod 替代）" % PREFIX)

bpy.context.view_layer.update()
print("### CHECKWEIGH 剔除推杆精细化完成")
