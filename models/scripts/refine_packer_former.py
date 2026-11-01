# -*- coding: utf-8 -*-
"""PACKER_001 立式包装机精细化（去乐高感），活场景、幂等。

用户口径（2026-11-01 第十五轮）：
    「对这个部分进行精细化建模，减少乐高感」（红圈 = PACKER_001 包装机本体）

基线实测（Blender 5.2.2，OBJECT 模式）：
- PACKER_001 x3.5~5.4 / y-0.65~0.66 / z0~2.192；
- 机柜 = `metal_c9ced2` 里一个 1.05x0.85x0.75 的六面盒子 + 底座；
- 玻璃罩 = 4 根 30x30 方管 + 上下框，玻璃 6 片薄面；
- 漏斗/成型锥 = `metal_b5c2c6` 一个 255 顶点 island（0.52x0.52x0.56）；
- 观察窗 `sight_d6e6ee` = Ø0.18 圆筒；成型大法兰 detail_former_flange（Ø0.464, z1.615）；
- 袋钳 `bag_jaw` = 16 根独立梳齿，空物体 scale-y 动画（1→0.3）；
- 膜卷 `film_roll` = 2 盘 + 膜卷，空物体 rotation-y 动画（0→-25.13 rad）。

本脚本：
1. 机柜重做：折边底板 + 侧板/背板压筋 + 双玻璃门（门框/铰链/拉手/锁）
   + 踢脚通风百叶 + 可调地脚 + 铭牌。
2. 玻璃罩重做：40x40 带槽型材立柱 + 上下框 + 角件 + 端盖 + 底框密封条；
   正面（+y）整块玻璃门（门框/铰链/拉手/密封条）；两端加侧玻璃（进料侧留口）。
3. 顶部漏斗重做：双壁锥壳 + 卷边 + 颈管 + 法兰 + 6 支耳 + 料位视镜 + U 形提手。
4. 成型筒重做：锥形导膜段 + 直筒观察窗 + 上下压环 + 12 片导膜鳍片
   + 2 块折边导膜板 + 支撑立柱/横臂/吊杆。
5. 膜卷工位：端盘/卷芯/轴/卡槽/快拆螺母 + 3 根导辊（带轴承座）+ 张力臂。
6. 袋钳重做：两排梳齿 + 背板 + 封口刀 + 加热条 + 隔热垫 + 气缸/导向杆。
7. 出料端：托板/侧挡板/张紧螺杆；进料口折边框 + 导料板。
8. 控制箱：折边箱 + 门板 + 屏幕框 + 按钮圈 + 灯座 + 电缆/格兰。
9. 紧固件/型材端盖/角件/槽嵌条/警示标签/流向箭头。

不保存 .blend、不导出 GLB、不动 PRESS_001、不切用户模式。
可重复运行：先删全部 `*__detail_pk_*`，再原位重建。
"""
import bpy
import bmesh
import math
from mathutils import Matrix, Vector

if bpy.context.mode != "OBJECT":
    print("### ABORT: 当前模式 %s，不是 OBJECT；未修改" % bpy.context.mode)
    raise SystemExit

ROOT = "PACKER_001"
FRAME = "PACKER_001__metal_c9ced2"
METAL = "PACKER_001__metal_b5c2c6"
GLASS = "PACKER_001__glass_cfe0ea"
SIGHT = "PACKER_001__sight_d6e6ee"
GUIDE = "PACKER_001__plain_e8e6df"
BLUE = "PACKER_001__painted_2a5fa8"
PLATE = "PACKER_001__metal_c2c6cb"
STRIP = "PACKER_001__metal_1e2226"
YELLOW = "PACKER_001__painted_e3b341"
PANEL = "PACKER_001__glass_0d1317"
DARK = "PACKER_001__dark_16191c"
JAW_METAL = "bag_jaw__metal_b5c2c6"
JAW_STEEL = "bag_jaw__metal_c9ced2"
JAW_WHITE = "bag_jaw__plain_e8e6df"
ROLL_METAL = "film_roll__metal_b5c2c6"
ROLL_GLASS = "film_roll__glass_dfe7ea"
ROLL_DARK = "film_roll__dark_16191c"
BELT = "belt.003"
FEED = "feed_belt"
STATUS = "status_light.008"

M_STEEL = "mat_c9ced2_0.85_0.28_1.00"
M_STEEL2 = "mat_b5c2c6_0.80_0.25_1.00"
M_DARK = "mat_1e2226_0.55_0.38_1.00"
M_BLACK = "mat_16191c_0.30_0.55_1.00"
M_WHITE = "mat_e8e6df_0.00_0.30_1.00"
M_BLUE = "mat_2a5fa8_0.15_0.45_1.00"
M_YELLOW = "mat_e3b341_0.10_0.55_1.00"
M_RUBBER = "mat_1c1e20_0.05_0.72_1.00"
M_GLASS = "mat_cfe0ea_0.02_0.08_1.018"
M_SIGHT = "mat_d6e6ee_0.02_0.08_1.00"
M_RED = "mat_c0392b_0.10_0.26_1.00"
M_GREEN = "mat_1e8449_0.10_0.26_1.00"
M_AMBER = "mat_d68910_0.10_0.26_1.00"
M_FILM = "mat_dfe7ea_0.00_0.12_1.00"

# ---- 关键尺寸（Blender 世界坐标；x 输送方向，y 横向，z 高） ----
CAB = (4.025, -0.625, 0.095, 5.075, 0.225, 0.850)       # 柜体外沿
BASE = (4.000, -0.650, 0.000, 5.100, 0.250, 0.100)      # 底座
FRAME_X = (4.045, 5.055)
FRAME_Y = (-0.615, 0.215)
FRAME_Z = (0.845, 2.065)
GLASS_X = (4.085, 5.015)
GLASS_Y = (-0.575, 0.175)
GLASS_Z = (0.890, 2.020)
HOP = (4.550, -0.200)                                    # 漏斗轴心
HOP_TOP_Z = 2.180
HOP_NECK_Z = (1.870, 1.990)
FORMER_Z = (1.700, 1.980)
TUBE_Z = (1.300, 1.700)
TUBE_R = 0.090
ROLL_C = (4.100, 0.300, 1.380)
JAW_C = (4.550, -0.200, 1.200)


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        raise RuntimeError("缺少材质 %s" % name)
    return m


def axis_rot(axis):
    if axis == "X":
        return Matrix.Rotation(math.radians(90.0), 4, "Y")
    if axis == "Y":
        return Matrix.Rotation(math.radians(90.0), 4, "X")
    return Matrix.Identity(4)


class B:
    """一个材质的 bmesh 累加器。"""

    def __init__(self):
        self.bm = bmesh.new()

    def _bevel(self, verts, bevel, segments=2):
        if bevel <= 0.0:
            return
        edges = set()
        for v in verts:
            for e in v.link_edges:
                edges.add(e)
        if edges:
            bmesh.ops.bevel(self.bm, geom=list(edges), offset=bevel,
                            segments=segments, affect="EDGES",
                            clamp_overlap=True, profile=0.5)

    def box(self, lo, hi, bevel=0.0008, segments=2):
        bm = self.bm
        ret = bmesh.ops.create_cube(bm, size=1.0)
        verts = ret["verts"]
        dx = hi[0] - lo[0]
        dy = hi[1] - lo[1]
        dz = hi[2] - lo[2]
        cx = (lo[0] + hi[0]) * 0.5
        cy = (lo[1] + hi[1]) * 0.5
        cz = (lo[2] + hi[2]) * 0.5
        m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((dx, dy, dz, 1.0))
        bmesh.ops.transform(bm, matrix=m, verts=verts)
        self._bevel(verts, bevel, segments)
        return self

    def box_rot(self, center, size, rz=0.0, bevel=0.0006, segments=2):
        bm = self.bm
        ret = bmesh.ops.create_cube(bm, size=1.0)
        verts = ret["verts"]
        m = (Matrix.Translation(center) @ Matrix.Rotation(rz, 4, "Z")
             @ Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
        bmesh.ops.transform(bm, matrix=m, verts=verts)
        self._bevel(verts, bevel, segments)
        return self

    def cyl(self, center, radius, depth, axis="Z", segments=24, bevel=0.0):
        bm = self.bm
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                                    segments=segments, radius1=radius,
                                    radius2=radius, depth=depth)
        verts = ret["verts"]
        m = Matrix.Translation(center) @ axis_rot(axis)
        bmesh.ops.transform(bm, matrix=m, verts=verts)
        self._bevel(verts, bevel, 2)
        return self

    def cone(self, center, r_bottom, r_top, depth, axis="Z", segments=32):
        bm = self.bm
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                                    segments=segments, radius1=r_bottom,
                                    radius2=r_top, depth=depth)
        verts = ret["verts"]
        m = Matrix.Translation(center) @ axis_rot(axis)
        bmesh.ops.transform(bm, matrix=m, verts=verts)
        return self

    def cone_shell(self, cx, cy, z0, z1, r0, r1, t, segments=48):
        """开口锥壳：外壁从 z0(r0) 到 z1(r1)，壁厚 t。"""
        bm = self.bm
        ob, ot, ib, it = [], [], [], []
        for i in range(segments):
            a = 2.0 * math.pi * i / segments
            c, s = math.cos(a), math.sin(a)
            ob.append(bm.verts.new((cx + r0 * c, cy + r0 * s, z0)))
            ot.append(bm.verts.new((cx + r1 * c, cy + r1 * s, z1)))
            ib.append(bm.verts.new((cx + (r0 - t) * c, cy + (r0 - t) * s, z0)))
            it.append(bm.verts.new((cx + (r1 - t) * c, cy + (r1 - t) * s, z1)))
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((ob[i], ob[j], ot[j], ot[i]))
            bm.faces.new((ib[j], ib[i], it[i], it[j]))
            bm.faces.new((ob[j], ob[i], ib[i], ib[j]))
            bm.faces.new((ot[i], ot[j], it[j], it[i]))
        return self

    def ring(self, center, r_out, r_in, depth, axis="Y", segments=32):
        bm = self.bm
        top = depth * 0.5
        bot = -top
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
            bm.faces.new((vo_t[j], vo_t[i], vo_b[i], vo_b[j]))
            bm.faces.new((vi_t[i], vi_t[j], vi_b[j], vi_b[i]))
            bm.faces.new((vo_t[i], vi_t[i], vi_t[j], vo_t[j]))
            bm.faces.new((vo_b[j], vi_b[j], vi_b[i], vo_b[i]))
        m = Matrix.Translation(center) @ axis_rot(axis)
        bmesh.ops.transform(bm, matrix=m, verts=(vo_t + vi_t + vo_b + vi_b))
        return self

    def cyl_between(self, p1, p2, radius, segments=12):
        p1 = Vector(p1)
        p2 = Vector(p2)
        d = p2 - p1
        L = d.length
        if L <= 1e-9:
            return self
        mid = (p1 + p2) * 0.5
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bm = self.bm
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                                    segments=segments, radius1=radius,
                                    radius2=radius, depth=L)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ rot,
                            verts=ret["verts"])
        return self

    def sphere(self, center, radius, subdivisions=2):
        bm = self.bm
        ret = bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(center), verts=ret["verts"])
        return self


def emit(name, b, material, parent_name=ROOT):
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces[:])
    me = bpy.data.meshes.new(name)
    b.bm.to_mesh(me)
    b.bm.free()
    me.materials.append(mat(material))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    par = bpy.data.objects[parent_name]
    ob.parent = par
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob["deviceCode"] = ROOT
    return ob


def replace_mesh(name, b, material, local_origin=None):
    ob = bpy.data.objects.get(name)
    if ob is None:
        raise RuntimeError("缺少对象 %s" % name)
    if local_origin is not None:
        bmesh.ops.translate(b.bm, vec=-Vector(local_origin), verts=b.bm.verts[:])
    bname = "PK_ORIG_" + name
    if bname not in bpy.data.meshes:
        cp = ob.data.copy()
        cp.name = bname
        cp.use_fake_user = True
    old = ob.data
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces[:])
    me = bpy.data.meshes.new(name + "_refined")
    b.bm.to_mesh(me)
    b.bm.free()
    me.materials.append(mat(material))
    ob.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    print("  rebuilt %-40s faces=%5d verts=%5d" %
          (name, len(me.polygons), len(me.vertices)))


def delete_old_details():
    n = 0
    for o in list(bpy.data.objects):
        if "__detail_pk_" in o.name:
            me = o.data if o.type == "MESH" else None
            bpy.data.objects.remove(o, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
            n += 1
    print("  removed old detail_pk objects:", n)


def bolt(b, center, axis, r=0.0050, length=0.010, head_r=0.0080):
    """内六角螺栓：沿 axis 方向，中心点嵌在宿主表面内。"""
    b.cyl(center, r, length, axis=axis, segments=10)
    if axis == "X":
        c2 = (center[0] + length * 0.40, center[1], center[2])
    elif axis == "Y":
        c2 = (center[0], center[1] + length * 0.40, center[2])
    else:
        c2 = (center[0], center[1], center[2] + length * 0.40)
    b.cyl(c2, head_r, 0.0016, axis=axis, segments=6)


# ==========================================================================
# 0. 清旧细节（只清 detail_pk_；detail_former / detail_out / detail_pneu 保留）
# ==========================================================================
print("=== refine PACKER_001 ===")
delete_old_details()

# 清掉历史遗留的 Ø0.464 成型法兰（悬在观察窗中段，与 Ø0.18 筒不符）
n_legacy = 0
for o in list(bpy.data.objects):
    if (o.name.startswith("PACKER_001__detail_former_flange")
            or o.name.startswith("PACKER_001__detail_former_bolt")):
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
        n_legacy += 1
print("  removed legacy former flange/bolts:", n_legacy)

for nm in (ROOT, FRAME, METAL, GLASS, SIGHT, GUIDE, BLUE, PLATE, STRIP,
           YELLOW, PANEL, DARK, JAW_METAL, JAW_STEEL, JAW_WHITE,
           ROLL_METAL, ROLL_GLASS, ROLL_DARK, BELT, FEED, STATUS):
    if bpy.data.objects.get(nm) is None:
        raise RuntimeError("缺少对象 %s" % nm)
    if "deviceCode" not in bpy.data.objects[nm].keys():
        bpy.data.objects[nm]["deviceCode"] = ROOT

X0, X1 = FRAME_X
Y0, Y1 = FRAME_Y
Z0, Z1 = FRAME_Z

# ==========================================================================
# 1. 机柜 + 玻璃罩框架（metal_c9ced2）
# ==========================================================================
f = B()

# ---- 底座：折边底框 + 底板 + 中间横梁 ----
bx0, by0, bz0, bx1, by1, bz1 = BASE
f.box((bx0, by0, bz0 + 0.030), (bx1, by1, bz1), 0.0012)          # 底框主体
f.box((bx0 + 0.003, by0 + 0.003, bz0 + 0.048), (bx1 - 0.003, by1 - 0.003, bz0 + 0.051), 0.0004)
for xx in (bx0 + 0.02, bx1 - 0.042):
    f.box((xx, by0 + 0.01, bz0 + 0.004), (xx + 0.022, by1 - 0.01, bz0 + 0.030), 0.0008)
f.box((bx0 + 0.02, -0.025, bz0 + 0.004), (bx1 - 0.02, 0.005, bz0 + 0.030), 0.0008)
# 底座上沿折边
f.box((bx0, by0, bz1 - 0.012), (bx1, by0 + 0.012, bz1), 0.0006)
f.box((bx0, by1 - 0.012, bz1 - 0.012), (bx1, by1, bz1), 0.0006)
f.box((bx0, by0, bz1 - 0.012), (bx0 + 0.012, by1, bz1), 0.0006)
f.box((bx1 - 0.012, by0, bz1 - 0.012), (bx1, by1, bz1), 0.0006)

# ---- 柜体：侧板 / 背板 / 顶板（3 mm 折边板） ----
cx0, cy0, cz0, cx1, cy1, cz1 = CAB
f.box((cx0, cy0, cz0), (cx0 + 0.003, cy1, cz1), 0.0006)          # x- 侧板
f.box((cx1 - 0.003, cy0, cz0), (cx1, cy1, cz1), 0.0006)          # x+ 侧板
f.box((cx0, cy0, cz0), (cx1, cy0 + 0.003, cz1), 0.0006)          # -y 背板
# 侧板上下折边
for xx0, xx1 in ((cx0, cx0 + 0.003), (cx1 - 0.003, cx1)):
    f.box((xx0, cy0, cz1 - 0.018), (xx1, cy1, cz1), 0.0005)
    f.box((xx0, cy0, cz0), (xx1, cy1, cz0 + 0.018), 0.0005)
    f.box((xx0, cy0, cz0 + 0.018), (xx1, cy0 + 0.018, cz1 - 0.018), 0.0005)
    f.box((xx0, cy1 - 0.018, cz0 + 0.018), (xx1, cy1, cz1 - 0.018), 0.0005)
# 侧板横向压筋（凸棱，2 道）
for zz in (0.350, 0.620):
    for xx0, xx1 in ((cx0 - 0.0015, cx0), (cx1, cx1 + 0.0015)):
        f.box((xx0, cy0 + 0.030, zz - 0.009), (xx1, cy1 - 0.030, zz + 0.009), 0.0005)
# 背板压筋
for zz in (0.350, 0.620):
    f.box((cx0 + 0.030, cy0 - 0.0015, zz - 0.009),
          (cx1 - 0.030, cy0, zz + 0.009), 0.0005)
# 顶板（玻璃罩底框落在其上）
f.box((cx0, cy0, cz1 - 0.003), (cx1, cy1, cz1), 0.0006)
f.box((cx0, cy0, cz1 - 0.020), (cx0 + 0.012, cy1, cz1 - 0.003), 0.0005)
f.box((cx1 - 0.012, cy0, cz1 - 0.020), (cx1, cy1, cz1 - 0.003), 0.0005)
f.box((cx0, cy0, cz1 - 0.020), (cx1, cy0 + 0.012, cz1 - 0.003), 0.0005)
f.box((cx0, cy1 - 0.012, cz1 - 0.020), (cx1, cy1, cz1 - 0.003), 0.0005)

# ---- 正面（+y）双玻璃门门框 ----
FY0, FY1 = 0.222, 0.245
f.box((4.025, FY0, 0.240), (5.075, FY1, 0.285), 0.0008)          # 下横
f.box((4.025, FY0, 0.762), (5.075, FY1, 0.802), 0.0008)          # 上横
f.box((4.025, FY0, 0.285), (4.085, FY1, 0.762), 0.0008)          # 左立
f.box((5.015, FY0, 0.285), (5.075, FY1, 0.762), 0.0008)          # 右立
f.box((4.535, FY0, 0.285), (4.575, FY1, 0.762), 0.0008)          # 中梃
# 门板（右门 / 左门）：只做四周 25 mm 门梃，中间开玻璃窗
for dx0, dx1 in ((4.085, 4.535), (4.575, 5.015)):
    f.box((dx0 + 0.002, 0.2375, 0.287), (dx1 - 0.002, 0.2415, 0.312), 0.0005)
    f.box((dx0 + 0.002, 0.2375, 0.735), (dx1 - 0.002, 0.2415, 0.760), 0.0005)
    f.box((dx0 + 0.002, 0.2375, 0.312), (dx0 + 0.027, 0.2415, 0.735), 0.0005)
    f.box((dx1 - 0.027, 0.2375, 0.312), (dx1 - 0.002, 0.2415, 0.735), 0.0005)
# 踢脚板（门下方）
f.box((4.025, FY0, 0.095), (5.075, FY1, 0.250), 0.0008)
f.box((4.025, FY1 - 0.012, 0.095), (5.075, FY1, 0.110), 0.0005)
f.box((4.025, FY1 - 0.012, 0.235), (5.075, FY1, 0.250), 0.0005)

# ---- 玻璃罩：40x40 型材底框 / 顶框 / 4 立柱 ----
def frame_tube(x0, y0, z0_, x1, y1, z1_):
    """带内凹槽的 40x40 型材（沿最长轴）。"""
    f.box((x0, y0, z0_), (x1, y1, z1_), 0.0010)
    # 两条纵向凹槽（浅槽，用切出的窄条代替：只做视觉嵌条，见 detail_pk_frame_slots）
    return None

for zz in (0.845, 2.025):
    frame_tube(X0, Y0, zz, X1, Y0 + 0.040, zz + 0.040)
    frame_tube(X0, Y1 - 0.040, zz, X1, Y1, zz + 0.040)
    frame_tube(X0, Y0 + 0.040, zz, X0 + 0.040, Y1 - 0.040, zz + 0.040)
    frame_tube(X1 - 0.040, Y0 + 0.040, zz, X1, Y1 - 0.040, zz + 0.040)
for xx in (X0, X1 - 0.040):
    for yy in (Y0, Y1 - 0.040):
        frame_tube(xx, yy, 0.880, xx + 0.040, yy + 0.040, 2.030)

# ---- 正面（+y）玻璃门门框（玻璃罩侧） ----
f.box((4.085, 0.175, 0.885), (4.105, 0.215, 2.025), 0.0008)      # 左立
f.box((4.995, 0.175, 0.885), (5.015, 0.215, 2.025), 0.0008)      # 右立
f.box((4.085, 0.175, 0.885), (5.015, 0.215, 0.905), 0.0008)      # 下横
f.box((4.085, 0.175, 2.005), (5.015, 0.215, 2.025), 0.0008)      # 上横
f.box((4.085, 0.175, 1.285), (5.015, 0.215, 1.305), 0.0008)      # 中横档

# ---- 顶盖（镂空框架，露出漏斗）+ 折边裙 + 4 根吊柱 ----
f.box((4.270, -0.480, 2.184), (4.830, -0.435, 2.188), 0.0006)
f.box((4.270, 0.035, 2.184), (4.830, 0.080, 2.188), 0.0006)
f.box((4.270, -0.435, 2.184), (4.315, 0.035, 2.188), 0.0006)
f.box((4.785, -0.435, 2.184), (4.830, 0.035, 2.188), 0.0006)
f.box((4.315, -0.210, 2.184), (4.785, -0.170, 2.188), 0.0006)
f.box((4.315, 0.000, 2.184), (4.785, 0.040, 2.188), 0.0006)
f.box((4.270, -0.480, 2.170), (4.832, -0.468, 2.184), 0.0006)
f.box((4.270, 0.068, 2.170), (4.832, 0.080, 2.184), 0.0006)
f.box((4.270, -0.468, 2.170), (4.282, 0.068, 2.184), 0.0006)
f.box((4.820, -0.468, 2.170), (4.832, 0.068, 2.184), 0.0006)
for xx in (4.285, 4.815):
    for yy in (-0.465, 0.065):
        f.cyl((xx, yy, 2.1205), 0.0045, 0.113, axis="Z", segments=10)

# ---- 控制箱（玻璃罩 x+ 侧外挂） ----
f.box((5.060, -0.645, 1.090), (5.060 + 0.090, -0.455, 1.390), 0.0010)
f.box((5.060, -0.645, 1.388), (5.150, -0.455, 1.390), 0.0005)
f.box((5.060, -0.645, 1.078), (5.150, -0.455, 1.090), 0.0005)
# 控制箱与立柱的连接支架
f.box((5.045, -0.600, 1.120), (5.070, -0.580, 1.360), 0.0006)
f.box((5.045, -0.520, 1.120), (5.070, -0.500, 1.360), 0.0006)

# ---- 膜卷支架：前立柱（柜顶上）+ 后立柱（落地）+ 顶部横梁 ----
f.box((4.080, 0.140, 0.845), (4.120, 0.180, 1.450), 0.0010)
f.box((4.080, 0.420, 0.000), (4.120, 0.460, 1.880), 0.0010)
f.box((4.050, 0.390, 0.000), (4.150, 0.490, 0.020), 0.0008)      # 地脚板
f.box((4.080, 0.180, 1.420), (4.120, 0.420, 1.450), 0.0008)      # 顶横梁

# ---- 出料端托板（belt.003 下方） ----
f.box((5.020, -0.285, 0.700), (5.400, -0.115, 0.745), 0.0010)
f.box((5.020, -0.285, 0.700), (5.400, -0.273, 0.718), 0.0006)
f.box((5.020, -0.127, 0.700), (5.400, -0.115, 0.718), 0.0006)

replace_mesh(FRAME, f, M_STEEL)

# ==========================================================================
# 2. 漏斗 + 成型筒 + 导辊 + 出料护栏（metal_b5c2c6）
# ==========================================================================
m = B()

# ---- 漏斗：双壁锥壳（顶 Ø0.52，颈 Ø0.10） ----
m.cone_shell(HOP[0], HOP[1], 1.980, HOP_TOP_Z, 0.100, 0.260, 0.003, 56)
m.ring((HOP[0], HOP[1], HOP_TOP_Z - 0.003), 0.263, 0.252, 0.007,
       axis="Z", segments=56)                                     # 顶部卷边
m.cyl((HOP[0], HOP[1], 1.930), 0.050, 0.120, axis="Z", segments=40)  # 颈管
m.ring((HOP[0], HOP[1], 1.880), 0.150, 0.050, 0.010, axis="Z", segments=40)  # 颈法兰
for i in range(6):
    a = math.radians(60.0 * i)
    m.box_rot((HOP[0] + 0.112 * math.cos(a), HOP[1] + 0.112 * math.sin(a), 1.883),
              (0.030, 0.016, 0.014), rz=a, bevel=0.0005)

# ---- 成型锥（上 Ø0.44 -> 下 Ø0.18）+ 上下法兰 + 锥口过渡环 ----
m.cone_shell(HOP[0], HOP[1], FORMER_Z[0], FORMER_Z[1],
             0.090, 0.220, 0.003, 48)
m.ring((HOP[0], HOP[1], FORMER_Z[1] - 0.006), 0.230, 0.215, 0.010,
       axis="Z", segments=48)
m.ring((HOP[0], HOP[1], FORMER_Z[1] - 0.012), 0.220, 0.050, 0.006,
       axis="Z", segments=48)
m.ring((HOP[0], HOP[1], FORMER_Z[0]), 0.190, 0.088, 0.010, axis="Z", segments=48)
m.ring((HOP[0], HOP[1], TUBE_Z[1]), 0.190, 0.088, 0.010, axis="Z", segments=48)
m.ring((HOP[0], HOP[1], TUBE_Z[0]), 0.190, 0.088, 0.010, axis="Z", segments=48)
# 锥形外 12 片导膜鳍片
for i in range(12):
    a = math.radians(30.0 * i)
    zc = 1.850
    rc = 0.160
    m.box_rot((HOP[0] + rc * math.cos(a), HOP[1] + rc * math.sin(a), zc),
              (0.030, 0.0045, 0.220), rz=a, bevel=0.0004)
# 观察窗 4 根竖筋（45° 方向）
for i in range(4):
    a = math.radians(45.0 + 90.0 * i)
    m.cyl((HOP[0] + 0.092 * math.cos(a), HOP[1] + 0.092 * math.sin(a), 1.500),
          0.0035, 0.400, axis="Z", segments=8)

# ---- 漏斗支撑：40x40 立柱 + 横臂 + 角撑 + 3 根吊杆 ----
m.box((4.040, -0.220, 0.880), (4.080, -0.180, 2.030), 0.0010)
m.box((4.075, -0.220, 1.985), (4.580, -0.180, 2.025), 0.0010)
m.box((4.040, -0.220, 1.985), (4.080, -0.180, 2.030), 0.0010)
m.cyl_between((4.090, -0.200, 1.900), (4.180, -0.200, 1.990), 0.005, segments=10)
for i in range(3):
    a = math.radians(120.0 * i + 90.0)
    m.cyl_between((4.550, -0.200, 1.990),
                  (HOP[0] + 0.055 * math.cos(a), HOP[1] + 0.055 * math.sin(a), 1.882),
                  0.0040, segments=8)

# ---- 膜卷导辊（3 根 Ø30 + 轴 + 轴承座） ----
for rx, ry0, ry1, rz in (
        (4.100, 0.180, 0.380, 1.115),
        (4.100, 0.180, 0.380, 1.620),
        (4.250, 0.180, 0.380, 1.750)):
    m.cyl((rx, (ry0 + ry1) * 0.5, rz), 0.015, ry1 - ry0, axis="Y", segments=28)
    m.cyl((rx, ry0 - 0.020, rz), 0.007, 0.040, axis="Y", segments=12)
    m.cyl((rx, ry0 - 0.040, rz), 0.016, 0.010, axis="Y", segments=16)
    m.cyl((rx, ry1 + 0.020, rz), 0.007, 0.040, axis="Y", segments=12)
    m.cyl((rx, ry1 + 0.040, rz), 0.016, 0.010, axis="Y", segments=16)
    m.box((rx - 0.012, ry0 - 0.048, rz - 0.016),
          (rx + 0.012, ry0 - 0.020, rz + 0.016), 0.0006)
    m.box((rx - 0.012, ry1 + 0.020, rz - 0.016),
          (rx + 0.012, ry1 + 0.048, rz + 0.016), 0.0006)
    # 轴承座 -> 立柱 桥接臂（前/后）
    m.box((min(rx - 0.012, 4.100), ry0 - 0.048, rz - 0.014),
          (max(rx + 0.012, 4.100), 0.180, rz + 0.014), 0.0006)
    m.box((min(rx - 0.012, 4.100), 0.400, rz - 0.014),
          (max(rx + 0.012, 4.100), ry1 + 0.048, rz + 0.014), 0.0006)

# ---- 膜卷轴（固定，y0.15~0.45） ----
m.cyl((ROLL_C[0], ROLL_C[1], ROLL_C[2]), 0.010, 0.300, axis="Y", segments=16)
m.ring((ROLL_C[0], 0.155, ROLL_C[2]), 0.030, 0.010, 0.010, axis="Y", segments=24)
m.ring((ROLL_C[0], 0.445, ROLL_C[2]), 0.030, 0.010, 0.010, axis="Y", segments=24)
m.box((4.070, 0.150, 1.330), (4.130, 0.170, 1.430), 0.0006)      # 轴承座
m.box((4.070, 0.430, 1.330), (4.130, 0.450, 1.430), 0.0006)

# ---- 出料端侧护栏（两侧 30x20 折边） ----
for yy0, yy1 in ((-0.282, -0.262), (-0.138, -0.118)):
    m.box((5.060, yy0, 0.740), (5.390, yy1, 0.790), 0.0008)
    m.box((5.060, yy0, 0.740), (5.390, yy1, 0.748), 0.0005)
    for xx in (5.075, 5.365):
        m.box((xx, yy0, 0.735), (xx + 0.010, yy1, 0.746), 0.0005)

replace_mesh(METAL, m, M_STEEL2)

# ==========================================================================
# 3. 玻璃（前后大面 + 两侧 + 机柜门玻璃 + 漏斗视镜片）
# ==========================================================================
g = B()
# 正面（-y）大玻璃
g.box((4.088, -0.578, 0.880), (5.012, -0.575, 2.030), 0.0003)
# 正面（+y）玻璃门整块
g.box((4.105, 0.178, 0.900), (4.995, 0.181, 2.010), 0.0003)
# x- 侧玻璃（进料口 z0.90~1.08, y-0.28~-0.12 留洞）
g.box((4.085, -0.575, 0.880), (4.088, 0.175, 0.900), 0.0003)
g.box((4.085, -0.575, 1.080), (4.088, 0.175, 2.030), 0.0003)
g.box((4.085, -0.575, 0.900), (4.088, -0.280, 1.080), 0.0003)
g.box((4.085, -0.120, 0.900), (4.088, 0.175, 1.080), 0.0003)
# x+ 侧玻璃
g.box((5.012, -0.575, 0.880), (5.015, 0.175, 2.030), 0.0003)
# 机柜双门玻璃
g.box((4.105, 0.239, 0.310), (4.515, 0.242, 0.740), 0.0003)
g.box((4.585, 0.239, 0.310), (4.995, 0.242, 0.740), 0.0003)
# 漏斗料位视镜（-y 面，z2.10）
g.cyl((HOP[0], -0.392, 2.100), 0.026, 0.004, axis="Y", segments=24)
replace_mesh(GLASS, g, M_GLASS)

# ==========================================================================
# 4. 观察窗（sight_d6e6ee）
# ==========================================================================
s = B()
s.ring((HOP[0], HOP[1], (TUBE_Z[0] + TUBE_Z[1]) * 0.5),
       TUBE_R, TUBE_R - 0.003, TUBE_Z[1] - TUBE_Z[0], axis="Z", segments=48)
replace_mesh(SIGHT, s, M_SIGHT)

# ==========================================================================
# 5. 导膜板（plain_e8e6df）
# ==========================================================================
p = B()
# 竖向导膜板 + 上下折边 + 两个安装耳
p.box((4.546, -0.313, 1.180), (4.549, -0.250, 1.600), 0.0004)
p.box((4.549, -0.313, 1.180), (4.578, -0.310, 1.600), 0.0004)
p.box((4.549, -0.313, 1.180), (4.578, -0.250, 1.183), 0.0004)
p.box((4.549, -0.313, 1.597), (4.578, -0.250, 1.600), 0.0004)
for zz in (1.230, 1.550):
    p.box((4.549, -0.330, zz - 0.012), (4.565, -0.313, zz + 0.012), 0.0004)
    p.box((4.565, -0.320, zz - 0.010), (4.580, -0.300, zz + 0.010), 0.0004)
replace_mesh(GUIDE, p, M_WHITE)

# ==========================================================================
# 6. 蓝色电控箱（painted_2a5fa8）
# ==========================================================================
bl = B()
bl.box((3.710, 0.209, 0.324), (4.159, 0.472, 0.888), 0.0012)
bl.box((3.710, 0.209, 0.870), (4.159, 0.472, 0.888), 0.0006)
bl.box((3.710, 0.209, 0.324), (4.159, 0.472, 0.342), 0.0006)
# 门上折边（+y 面）
bl.box((3.735, 0.472, 0.360), (4.134, 0.477, 0.852), 0.0006)
bl.box((3.735, 0.477, 0.360), (4.134, 0.480, 0.372), 0.0005)
bl.box((3.735, 0.477, 0.840), (4.134, 0.480, 0.852), 0.0005)
bl.box((3.735, 0.477, 0.360), (3.747, 0.480, 0.852), 0.0005)
bl.box((4.122, 0.477, 0.360), (4.134, 0.480, 0.852), 0.0005)
# 侧散热槽（x- 面 6 条）
for i in range(6):
    zz = 0.400 + 0.060 * i
    bl.box((3.708, 0.250, zz), (3.710, 0.430, zz + 0.020), 0.0004)
replace_mesh(BLUE, bl, M_BLUE)

# ==========================================================================
# 7. 小件：铭牌 / 横梁 / 黄标 / 控制箱屏幕
# ==========================================================================
pl = B()
pl.box((4.448, 0.222, 0.803), (4.652, 0.227, 0.837), 0.0004)
pl.box((4.454, 0.227, 0.809), (4.646, 0.2285, 0.831), 0.0002)
replace_mesh(PLATE, pl, M_DARK)

st = B()
st.box((4.100, 0.222, 0.792), (5.000, 0.230, 0.810), 0.0005)
st.box((4.100, 0.230, 0.796), (5.000, 0.232, 0.806), 0.0004)
replace_mesh(STRIP, st, M_DARK)

ye = B()
ye.box((5.072, -0.142, 0.596), (5.078, -0.058, 0.704), 0.0004)
ye.box((5.073, -0.136, 0.602), (5.077, -0.064, 0.698), 0.0003)
replace_mesh(YELLOW, ye, M_YELLOW)

pn = B()
pn.box((5.147, -0.612, 1.148), (5.152, -0.488, 1.332), 0.0004)
pn.box((5.149, -0.606, 1.153), (5.151, -0.494, 1.327), 0.0002)
replace_mesh(PANEL, pn, M_DARK)

# ==========================================================================
# 8. 袋钳（bag_jaw 子网格，局部坐标 = 世界 - 空物体原点）
# ==========================================================================
jx, jy, jz = JAW_C

jm = B()
# 两排梳齿（每排 9 齿）+ 背板 + 导向滑块
for side in (-1, 1):
    yy = side * 0.035
    for i in range(9):
        xx = -0.084 + 0.021 * i
        jm.box((jx + xx - 0.0045, jy + yy - 0.003, jz - 0.050),
               (jx + xx + 0.0045, jy + yy + 0.003, jz + 0.050), 0.0004)
    jm.box((jx - 0.098, jy + yy - 0.006, jz - 0.055),
           (jx + 0.098, jy + yy + 0.006, jz + 0.055), 0.0004)
    for xx in (-0.070, 0.070):
        jm.box((jx + xx - 0.012, jy + side * 0.040, jz - 0.062),
               (jx + xx + 0.012, jy + side * 0.050, jz - 0.020), 0.0004)
replace_mesh(JAW_METAL, jm, M_STEEL2, local_origin=JAW_C)

js = B()
# 封口刀（锯齿）+ 加热条压板
js.box((jx - 0.092, jy - 0.020, jz - 0.004),
       (jx + 0.092, jy - 0.010, jz + 0.004), 0.0003)
for i in range(12):
    xx = -0.084 + 0.0144 * i
    js.box_rot((jx + xx, jy - 0.015, jz + 0.008),
               (0.0055, 0.0055, 0.0055), rz=math.radians(45), bevel=0.0002)
js.box((jx - 0.092, jy + 0.010, jz - 0.004),
       (jx + 0.092, jy + 0.020, jz + 0.004), 0.0003)
js.box((jx - 0.080, jy - 0.026, jz - 0.018),
       (jx + 0.080, jy - 0.020, jz + 0.018), 0.0003)
replace_mesh(JAW_STEEL, js, M_STEEL, local_origin=JAW_C)

jw = B()
for side in (-1, 1):
    jw.box((jx - 0.090, jy + side * 0.029, jz - 0.026),
           (jx + 0.090, jy + side * 0.033, jz + 0.026), 0.0003)
replace_mesh(JAW_WHITE, jw, M_WHITE, local_origin=JAW_C)

# ==========================================================================
# 9. 膜卷（film_roll 子网格，局部坐标）
# ==========================================================================
rx, ry, rz = ROLL_C

rm = B()
rm.ring((0, -0.100, 0), 0.205, 0.040, 0.006, axis="Y", segments=48)   # 端盘
rm.ring((0, 0.100, 0), 0.205, 0.040, 0.006, axis="Y", segments=48)
rm.cyl((0, 0, 0), 0.038, 0.240, axis="Y", segments=32)                # 卷芯
rm.cyl((0, 0, 0), 0.012, 0.290, axis="Y", segments=16)                # 轴
rm.ring((0, -0.118, 0), 0.030, 0.012, 0.008, axis="Y", segments=24)
rm.ring((0, 0.118, 0), 0.030, 0.012, 0.008, axis="Y", segments=24)
replace_mesh(ROLL_METAL, rm, M_STEEL2)

rg = B()
rg.ring((0, 0, 0), 0.256, 0.040, 0.200, axis="Y", segments=64)        # 膜卷
replace_mesh(ROLL_GLASS, rg, M_FILM)

rd = B()
for side in (-1, 1):
    for i in range(4):
        a = math.radians(90.0 * i + 45.0)
        rd.box_rot((0.170 * math.cos(a), side * 0.101, 0.170 * math.sin(a)),
                   (0.030, 0.006, 0.045), rz=a, bevel=0.0003)
replace_mesh(ROLL_DARK, rd, M_BLACK)

# ==========================================================================
# 10. 门把手 + 防尘帘（dark_16191c）
# ==========================================================================
d = B()
for hx in (4.460, 4.960):
    d.box((hx - 0.006, 0.245, 0.455), (hx + 0.006, 0.257, 0.585), 0.0004)
    d.cyl((hx, 0.251, 0.470), 0.0045, 0.026, axis="Y", segments=12)
    d.cyl((hx, 0.251, 0.570), 0.0045, 0.026, axis="Y", segments=12)
    d.box((hx - 0.010, 0.242, 0.452), (hx + 0.010, 0.248, 0.462), 0.0003)
    d.box((hx - 0.010, 0.242, 0.578), (hx + 0.010, 0.248, 0.588), 0.0003)
# 防尘帘：5 条窄带（移到成型筒左侧，不挡观察窗）+ 圆杆吊架连前框
d.cyl_between((4.300, -0.580, 2.048), (4.300, -0.290, 2.048), 0.005, segments=10)
d.cyl_between((4.460, -0.580, 2.048), (4.460, -0.290, 2.048), 0.005, segments=10)
d.cyl_between((4.300, -0.295, 2.048), (4.460, -0.295, 2.048), 0.005, segments=10)
for i in range(5):
    xx0 = 4.300 + i * 0.036
    d.box((xx0, -0.305, 1.660), (xx0 + 0.030, -0.295, 2.043), 0.0003)
replace_mesh(DARK, d, M_BLACK)

# ==========================================================================
# 11. 出料带面（belt.003）
# ==========================================================================
bt = B()
bt.box((5.040, -0.255, 0.744), (5.400, -0.145, 0.750), 0.0004)
bt.box((5.040, -0.255, 0.735), (5.400, -0.250, 0.744), 0.0003)
bt.box((5.040, -0.150, 0.735), (5.400, -0.145, 0.744), 0.0003)
replace_mesh(BELT, bt, M_RUBBER, local_origin=(5.220, -0.200, 0.749))


def pk(name, b, material, parent=ROOT):
    return emit("PACKER_001__detail_pk_" + name, b, material, parent)


# ==========================================================================
# 12. 机柜五金：通风 / 门缝 / 铰链 / 拉手底座 / 锁 / 调节脚 / 螺栓 / 标签
# ==========================================================================
# ---- 12.1 踢脚百叶 + 侧板/背板通风格栅 ----
v = B()
for i in range(7):
    zz = 0.128 + 0.0145 * i
    v.box((4.280, 0.2452, zz), (4.820, 0.2472, zz + 0.0045), 0.0002)
for xx0, xx1 in ((4.0225, 4.0250), (5.0750, 5.0775)):
    v.box((xx0, -0.560, 0.180), (xx1, -0.300, 0.680), 0.0002)
for i in range(5):
    zz = 0.200 + 0.080 * i
    v.box((4.0215, -0.560, zz), (4.0230, -0.300, zz + 0.006), 0.0002)
    v.box((5.0770, -0.560, zz), (5.0785, -0.300, zz + 0.006), 0.0002)
for i in range(8):
    zz = 0.160 + 0.060 * i
    v.box((4.220, -0.6270, zz), (4.880, -0.6250, zz + 0.006), 0.0002)
pk("cab_vent", v, M_BLACK)

# ---- 12.2 门缝（深色底，模拟门与框之间的阴影） ----
sm = B()
for dx0, dx1 in ((4.085, 4.535), (4.575, 5.015)):
    sm.box((dx0, 0.2330, 0.2850), (dx0 + 0.0045, 0.2380, 0.7620), 0.0002)
    sm.box((dx1 - 0.0045, 0.2330, 0.2850), (dx1, 0.2380, 0.7620), 0.0002)
    sm.box((dx0 + 0.0045, 0.2330, 0.2850), (dx1 - 0.0045, 0.2380, 0.2895), 0.0002)
    sm.box((dx0 + 0.0045, 0.2330, 0.7575), (dx1 - 0.0045, 0.2380, 0.7620), 0.0002)
pk("cab_seams", sm, M_BLACK)

# ---- 12.3 门铰链（6 个：右门左侧 3，左门右侧 3） ----
hg = B()
for hx, sgn in ((4.085, 1.0), (5.015, -1.0)):
    for hz in (0.330, 0.520, 0.710):
        hg.box((hx - 0.007, 0.243, hz - 0.016), (hx + 0.007, 0.249, hz + 0.016), 0.0004)
        ax0, ax1 = sorted((hx + sgn * 0.007, hx + sgn * 0.024))
        hg.box((ax0, 0.239, hz - 0.011), (ax1, 0.245, hz + 0.011), 0.0004)
        hg.cyl((hx, 0.246, hz), 0.0042, 0.036, axis="Z", segments=12)
pk("cab_hinges", hg, M_STEEL)

# ---- 12.4 拉手金属底座 ----
hb = B()
for hx in (4.460, 4.960):
    for hz in (0.457, 0.583):
        hb.box((hx - 0.011, 0.2405, hz - 0.010), (hx + 0.011, 0.2455, hz + 0.010), 0.0003)
pk("cab_handle_bases", hb, M_STEEL)

# ---- 12.5 门锁 ----
lk = B()
lk.box((4.494, 0.2405, 0.504), (4.524, 0.2472, 0.536), 0.0004)
lk.cyl((4.509, 0.2490, 0.520), 0.0095, 0.006, axis="Y", segments=20)
lk.cyl((4.509, 0.2520, 0.520), 0.0040, 0.003, axis="Y", segments=10)
pk("cab_lock", lk, M_BLACK)

# ---- 12.6 可调地脚（4 组：螺杆 + 六角锁母 + 垫片） ----
ft = B()
for fx, fy in ((4.050, 0.200), (4.050, -0.600), (5.050, 0.200), (5.050, -0.600)):
    ft.cyl((fx, fy, 0.080), 0.0055, 0.050, axis="Z", segments=10)
    ft.cyl((fx, fy, 0.073), 0.0110, 0.010, axis="Z", segments=6)
    ft.cyl((fx, fy, 0.084), 0.0150, 0.003, axis="Z", segments=16)
pk("cab_feet", ft, M_STEEL)

# ---- 12.7 机柜螺栓 ----
cb = B()
for bx, bz in ((4.065, 0.270), (4.065, 0.780), (5.035, 0.270), (5.035, 0.780),
               (4.555, 0.270), (4.555, 0.780)):
    bolt(cb, (bx, 0.2470, bz), "Y", r=0.0040, length=0.008)
for bx in (4.300, 4.800):
    for bz in (0.300, 0.650):
        bolt(cb, (bx, -0.6250, bz), "Y", r=0.0036, length=0.007)
for by in (-0.450, -0.200):
    for bz in (0.300, 0.650):
        bolt(cb, (4.0250, by, bz), "X", r=0.0036, length=0.007)
        bolt(cb, (5.0750, by, bz), "X", r=0.0036, length=0.007)
pk("cab_bolts", cb, M_STEEL)

# ---- 12.8 标签（门板黄标 / 侧面警示 / 流向箭头） ----
lb = B()
for xx0, xx1, yy0, yy1, z0_, z1_ in (
        (4.200, 4.330, 0.2410, 0.2430, 0.360, 0.430),
        (3.790, 3.880, 0.4800, 0.4820, 0.760, 0.830),
        (5.0740, 5.0760, -0.200, -0.100, 0.300, 0.345)):
    lb.box((xx0, yy0, z0_), (xx1, yy1, z1_), 0.0003)
# 流向箭头（侧面）
lb.box((5.0755, -0.175, 0.320), (5.0765, -0.125, 0.332), 0.0002)
lb.box_rot((5.0760, -0.113, 0.326), (0.001, 0.030, 0.010),
           rz=math.radians(35), bevel=0.0)
pk("cab_labels", lb, M_YELLOW)

# ==========================================================================
# 13. 玻璃罩型材：端盖 / 角件 / 槽嵌条 / 底框密封 / 螺栓
# ==========================================================================
# ---- 13.1 型材端盖（8 个：4 柱顶 + 4 柱底） ----
cp = B()
for xx in (X0, X1 - 0.040):
    for yy in (Y0, Y1 - 0.040):
        cp.box((xx + 0.002, yy + 0.002, 0.881), (xx + 0.038, yy + 0.038, 0.885), 0.0003)
        cp.box((xx + 0.002, yy + 0.002, 2.025), (xx + 0.038, yy + 0.038, 2.029), 0.0003)
pk("frame_caps", cp, M_BLACK)

# ---- 13.2 角件（底框/顶框四角 L 形） ----
cr = B()
for zz in (0.849, 2.029):
    for cx, cy in ((X0 + 0.040, Y0 + 0.040), (X0 + 0.040, Y1 - 0.040),
                   (X1 - 0.040, Y0 + 0.040), (X1 - 0.040, Y1 - 0.040)):
        sx = 0.050 if cx < 4.5 else -0.050
        sy = 0.050 if cy < -0.2 else -0.050
        ax0, ax1 = sorted((cx, cx + sx))
        ay0, ay1 = sorted((cy, cy + sy))
        cr.box((ax0, ay0, zz), (ax1, ay0 + 0.004, zz + 0.040), 0.0004)
        cr.box((ax0, ay0, zz), (ax0 + 0.004, ay1, zz + 0.040), 0.0004)
pk("frame_corners", cr, M_STEEL)

# ---- 13.3 型材槽嵌条（4 柱朝内 + 顶框/底框） ----
sl = B()
for xx in (X0, X1 - 0.040):
    for yy in (Y0, Y1 - 0.040):
        sl.box((xx + 0.040 - 0.0015, yy + 0.012, 0.900),
               (xx + 0.040, yy + 0.026, 2.010), 0.0002)
for zz in (0.845, 2.025):
    for xx in (X0, X1 - 0.040):
        for yy in (Y0, Y1 - 0.040):
            sl.box((xx + 0.012, yy + 0.040 - 0.0015, zz + 0.004),
                   (xx + 0.028, yy + 0.040, zz + 0.036), 0.0002)
pk("frame_slots", sl, M_BLACK)

# ---- 13.4 底框密封条（4 条橡胶） ----
se = B()
se.box((X0, Y0, 0.843), (X1, Y0 + 0.040, 0.849), 0.0002)
se.box((X0, Y1 - 0.040, 0.843), (X1, Y1, 0.849), 0.0002)
se.box((X0, Y0 + 0.040, 0.843), (X0 + 0.040, Y1 - 0.040, 0.849), 0.0002)
se.box((X1 - 0.040, Y0 + 0.040, 0.843), (X1, Y1 - 0.040, 0.849), 0.0002)
pk("frame_seal", se, M_RUBBER)

# ---- 13.5 型材螺栓（角件处 8 个） ----
fb = B()
for zz in (0.865, 2.045):
    for xx in (X0 + 0.020, X1 - 0.020):
        for yy in (Y0 + 0.020, Y1 - 0.020):
            bolt(fb, (xx, yy, zz), "Z", r=0.0035, length=0.008)
pk("frame_bolts", fb, M_STEEL)

# ==========================================================================
# 14. 玻璃罩门五金：铰链 / 把手 / 密封条
# ==========================================================================
# ---- 14.1 铰链 3 个（左侧 x4.09） ----
dh = B()
for hz in (0.980, 1.360, 1.740):
    dh.box((4.082, 0.213, hz - 0.016), (4.095, 0.220, hz + 0.016), 0.0004)
    dh.box((4.095, 0.178, hz - 0.012), (4.112, 0.199, hz + 0.012), 0.0004)
    dh.cyl((4.094, 0.217, hz), 0.0042, 0.034, axis="Z", segments=12)
pk("door_hinges", dh, M_STEEL)

# ---- 14.2 门把手（右侧） ----
dhd = B()
dhd.box((4.950, 0.215, 1.420), (4.962, 0.237, 1.500), 0.0004)
for hz in (1.432, 1.488):
    dhd.cyl((4.956, 0.230, hz), 0.0045, 0.024, axis="Y", segments=12)
dhd.box((4.944, 0.181, 1.416), (4.968, 0.217, 1.426), 0.0003)
dhd.box((4.944, 0.181, 1.494), (4.968, 0.217, 1.504), 0.0003)
pk("door_handle", dhd, M_BLACK)

# ---- 14.3 门密封条（框内沿） ----
ds = B()
ds.box((4.100, 0.176, 0.900), (4.995, 0.181, 0.910), 0.0002)
ds.box((4.100, 0.176, 2.000), (4.995, 0.181, 2.010), 0.0002)
ds.box((4.100, 0.176, 0.910), (4.115, 0.181, 2.000), 0.0002)
ds.box((4.985, 0.176, 0.910), (5.000, 0.181, 2.000), 0.0002)
pk("door_seal", ds, M_RUBBER)

# ==========================================================================
# 15. 漏斗：口内衬 / 法兰螺栓 / 视镜压环 / U 形提手
# ==========================================================================
# ---- 15.1 漏斗口内衬 ----
hr = B()
hr.ring((HOP[0], HOP[1], HOP_TOP_Z - 0.005), 0.257, 0.251, 0.004,
        axis="Z", segments=56)
pk("hopper_liner", hr, M_WHITE)

# ---- 15.2 颈法兰螺栓 6 个 ----
hbo = B()
for i in range(6):
    a = math.radians(60.0 * i)
    bolt(hbo, (HOP[0] + 0.125 * math.cos(a), HOP[1] + 0.125 * math.sin(a), 1.886),
         "Z", r=0.0040, length=0.008)
pk("hopper_bolts", hbo, M_STEEL)

# ---- 15.3 视镜压环 + 螺栓 ----
hs = B()
hs.ring((HOP[0], -0.390, 2.100), 0.032, 0.026, 0.006, axis="Y", segments=24)
for i in range(3):
    a = math.radians(120.0 * i + 30.0)
    bolt(hs, (HOP[0] + 0.030 * math.cos(a), -0.392,
              2.100 + 0.030 * math.sin(a)), "Y", r=0.0028, length=0.006)
pk("hopper_sight_ring", hs, M_STEEL)

# ---- 15.4 U 形提手（前后各 1 个） ----
hh = B()
for yy in (-0.430, 0.030):
    for xx in (4.500, 4.600):
        # 连接杆：从漏斗外壁伸到提手
        hh.cyl_between((xx, -0.390 if yy < -0.2 else -0.010, 2.090),
                       (xx, yy, 2.090), 0.0040, segments=8)
        hh.cyl_between((xx, yy, 2.090), (xx, yy, 2.140), 0.0045, segments=10)
    hh.cyl_between((4.500, yy, 2.140), (4.600, yy, 2.140), 0.0045, segments=10)
pk("hopper_handles", hh, M_STEEL)

# ==========================================================================
# 16. 成型筒：导膜指 / 导膜板 / 法兰螺栓
# ==========================================================================
# ---- 16.1 导膜指 12 片（锥底下方 z1.62~1.70） ----
ff = B()
for i in range(12):
    a = math.radians(30.0 * i)
    ff.box_rot((HOP[0] + 0.094 * math.cos(a), HOP[1] + 0.094 * math.sin(a), 1.660),
               (0.006, 0.006, 0.080), rz=a, bevel=0.0003)
pk("former_fingers", ff, M_STEEL2)

# ---- 16.2 导膜板 2 块（y 两侧，带折边） ----
fg = B()
for yy0, yy1 in ((-0.211, -0.205), (0.205, 0.211)):
    fg.box((4.440, yy0, 1.720), (4.660, yy1, 1.940), 0.0004)
    fg.box((4.440, min(yy0, yy1), 1.720), (4.660, max(yy0, yy1), 1.728), 0.0003)
    fg.box((4.440, min(yy0, yy1), 1.932), (4.660, max(yy0, yy1), 1.940), 0.0003)
    fg.box((4.440, min(yy0, yy1), 1.728), (4.448, max(yy0, yy1), 1.932), 0.0003)
    # 折边指向锥面，与锥体搭接
    fg.box((4.440, min(yy0, yy1), 1.720),
           (4.660, max(yy0, yy1) + (-0.010 if yy1 > 0 else 0.010), 1.724), 0.0003)
pk("former_guides", fg, M_STEEL)

# ---- 16.3 成型法兰螺栓 6 个 ----
fbo = B()
for i in range(6):
    a = math.radians(60.0 * i + 30.0)
    bolt(fbo, (HOP[0] + 0.170 * math.cos(a), HOP[1] + 0.170 * math.sin(a), 1.705),
         "Z", r=0.0038, length=0.007)
pk("former_bolts", fbo, M_STEEL)

# ==========================================================================
# 17. 观察窗卡箍
# ==========================================================================
tc = B()
for zz in (1.315, 1.685):
    tc.ring((HOP[0], HOP[1], zz), 0.098, 0.089, 0.012, axis="Z", segments=48)
    tc.box((HOP[0] + 0.090, HOP[1] - 0.008, zz - 0.006),
           (HOP[0] + 0.102, HOP[1] + 0.008, zz + 0.006), 0.0004)
pk("tube_clamps", tc, M_STEEL2)

# ==========================================================================
# 18. 膜卷：张力臂 / 导辊挡圈 / 快拆螺母
# ==========================================================================
# ---- 18.1 张力臂 + 压辊 + 弹簧 ----
fa = B()
fa.cyl_between((4.100, 0.440, 1.760), (4.100, 0.300, 1.640), 0.0060, segments=10)
fa.cyl((4.100, 0.300, 1.645), 0.020, 0.040, axis="Y", segments=24)
fa.cyl((4.100, 0.276, 1.645), 0.008, 0.010, axis="Y", segments=12)
fa.cyl((4.100, 0.324, 1.645), 0.008, 0.010, axis="Y", segments=12)
fa.cyl_between((4.100, 0.440, 1.800), (4.100, 0.340, 1.700), 0.0055, segments=10)
pk("film_arm", fa, M_STEEL2)

# ---- 18.2 导辊轴端挡圈（3 辊 x 2） ----
fr = B()
for rz in (1.115, 1.620, 1.750):
    for yy in (0.132, 0.428):
        fr.ring((4.100 if rz != 1.750 else 4.250, yy, rz),
                0.021, 0.007, 0.006, axis="Y", segments=20)
pk("film_roller_collars", fr, M_STEEL)

# ---- 18.3 快拆螺母（轴向 y，两侧） ----
fn = B()
for yy in (0.148, 0.452):
    fn.cyl((4.100, yy, 1.380), 0.021, 0.012, axis="Y", segments=6)
    fn.cyl((4.100, yy + (0.008 if yy < 0.3 else -0.008), 1.380),
           0.008, 0.010, axis="Y", segments=12)
pk("film_nuts", fn, M_STEEL)

# ==========================================================================
# 19. 袋钳细节（父级 bag_jaw；局部坐标 = 世界 - JAW_C）
# ==========================================================================
def jpk(name, b, material):
    return emit("bag_jaw__detail_pk_" + name, b, material, "bag_jaw")

# ---- 19.1 气缸 + 活塞杆 + 支架 ----
jc = B()
jc.cyl((0.0, 0.0, -0.078), 0.012, 0.068, axis="Y", segments=20)
jc.cyl((0.0, 0.0, -0.078), 0.005, 0.100, axis="Y", segments=12)
for yy in (-0.040, 0.040):
    jc.box((-0.016, yy - 0.005, -0.094), (0.016, yy + 0.005, -0.050), 0.0004)
jc.box((-0.020, -0.006, -0.094), (0.020, 0.006, -0.084), 0.0004)
jpk("jaw_cyl", jc, M_STEEL)

# ---- 19.2 导向杆 2 根 ----
jg = B()
for xx in (-0.056, 0.056):
    jg.cyl((xx, 0.0, -0.052), 0.004, 0.110, axis="Y", segments=10)
    jg.cyl((xx, 0.0, -0.052), 0.007, 0.012, axis="Y", segments=12)
jpk("jaw_guides", jg, M_STEEL2)

# ---- 19.3 加热条 + 热电偶线 ----
jh = B()
for yy in (-0.034, 0.034):
    jh.box((-0.080, yy - 0.003, 0.014), (0.080, yy + 0.003, 0.024), 0.0003)
for xx in (-0.070, 0.070):
    jh.cyl((xx, 0.041, 0.019), 0.0025, 0.020, axis="Y", segments=8)
jpk("jaw_heater", jh, M_DARK)

# ---- 19.4 齿背板螺钉 ----
jb = B()
for yy in (-0.041, 0.041):
    for xx in (-0.070, -0.024, 0.024, 0.070):
        jb.cyl((xx, yy, 0.000), 0.0028, 0.006, axis="Y", segments=8)
jpk("jaw_bolts", jb, M_BLACK)

# ==========================================================================
# 20. 出料端：端部挡板 / 张紧螺杆
# ==========================================================================
og = B()
og.box((5.386, -0.285, 0.740), (5.397, -0.115, 0.800), 0.0006)
og.box((5.386, -0.285, 0.795), (5.397, -0.115, 0.802), 0.0004)
for yy in (-0.245, -0.155):
    og.cyl_between((5.350, yy, 0.710), (5.395, yy, 0.710), 0.0055, segments=10)
    og.cyl((5.370, yy, 0.710), 0.010, 0.008, axis="X", segments=6)
pk("out_endstop", og, M_STEEL)

# ==========================================================================
# 21. 进料口：折边框 / 导料板 / 密封条
# ==========================================================================
ig = B()
ig.box((4.075, -0.300, 1.075), (4.095, -0.100, 1.095), 0.0006)
ig.box((4.075, -0.300, 0.885), (4.095, -0.100, 0.905), 0.0006)
ig.box((4.075, -0.300, 0.905), (4.095, -0.280, 1.075), 0.0006)
ig.box((4.075, -0.120, 0.905), (4.095, -0.100, 1.075), 0.0006)
for yy0, yy1 in ((-0.272, -0.252), (-0.148, -0.128)):
    ig.box((4.000, yy0, 0.940), (4.090, yy1, 0.943), 0.0004)
    ig.box((4.000, yy0, 0.940), (4.090, yy1, 0.952), 0.0004)
pk("inlet_frame", ig, M_STEEL)

ise = B()
ise.box((4.083, -0.300, 0.895), (4.086, -0.100, 0.902), 0.0002)
ise.box((4.083, -0.300, 1.078), (4.086, -0.100, 1.085), 0.0002)
pk("inlet_seal", ise, M_RUBBER)

# ==========================================================================
# 22. 控制箱：屏幕边框 / 按钮圈 / 灯座 / 电缆格兰
# ==========================================================================
# ---- 22.1 屏幕边框 ----
hbz = B()
hbz.box((5.145, -0.618, 1.142), (5.153, -0.482, 1.150), 0.0003)
hbz.box((5.145, -0.618, 1.330), (5.153, -0.482, 1.338), 0.0003)
hbz.box((5.145, -0.618, 1.150), (5.153, -0.606, 1.330), 0.0003)
hbz.box((5.145, -0.494, 1.150), (5.153, -0.482, 1.330), 0.0003)
pk("hmi_bezel", hbz, M_STEEL)

# ---- 22.2 按钮圈（急停/指示灯） ----
br = B()
br.ring((5.1515, -0.550, 1.100), 0.023, 0.017, 0.006, axis="X", segments=24)
br.ring((5.1515, -0.550, 1.360), 0.017, 0.012, 0.005, axis="X", segments=20)
pk("button_rings", br, M_STEEL)

# ---- 22.3 灯座护笼 ----
sb = B()
sb.ring((5.090, -0.550, 1.392), 0.020, 0.014, 0.006, axis="Z", segments=20)
for i in range(4):
    a = math.radians(90.0 * i + 45.0)
    sb.cyl((5.090 + 0.016 * math.cos(a), -0.550 + 0.016 * math.sin(a), 1.408),
           0.0015, 0.032, axis="Z", segments=6)
sb.ring((5.090, -0.550, 1.424), 0.019, 0.014, 0.004, axis="Z", segments=20)
pk("status_base", sb, M_STEEL)

# ---- 22.4 电缆 + 格兰头 ----
cb2 = B()
cb2.cyl((5.105, -0.620, 1.086), 0.009, 0.014, axis="Z", segments=14)
cb2.cyl_between((5.105, -0.622, 1.082), (5.050, -0.590, 0.900), 0.006, segments=10)
cb2.cyl((5.050, -0.590, 0.892), 0.009, 0.012, axis="Z", segments=14)
cb2.cyl((4.140, 0.400, 1.560), 0.007, 0.012, axis="Y", segments=12)
pk("cable", cb2, M_BLACK)

# ==========================================================================
# 23. 顶盖：侧拉手
# ==========================================================================
th = B()
for yy in (-0.478, 0.068):
    th.cyl_between((4.360, yy, 2.172), (4.740, yy, 2.172), 0.0045, segments=10)
    for xx in (4.370, 4.730):
        th.cyl_between((xx, yy, 2.172), (xx, yy, 2.184), 0.0045, segments=8)
pk("top_handles", th, M_STEEL)

# ==========================================================================
# 24. 玻璃压块
# ==========================================================================
gc = B()
# 前后玻璃上下压块（连接玻璃与型材框）
for xx in (4.150, 4.550, 4.950):
    for zz in (0.885, 1.980):
        gc.box((xx - 0.012, -0.579, zz), (xx + 0.012, -0.566, zz + 0.030), 0.0003)
        gc.box((xx - 0.012, 0.166, zz), (xx + 0.012, 0.183, zz + 0.030), 0.0003)
# 两侧玻璃上下压块
for yy in (-0.400, 0.000):
    for zz in (0.885, 1.980):
        gc.box((4.074, yy - 0.012, zz), (4.090, yy + 0.012, zz + 0.030), 0.0003)
        gc.box((5.009, yy - 0.012, zz), (5.026, yy + 0.012, zz + 0.030), 0.0003)
pk("glass_clips", gc, M_STEEL)

# ==========================================================================
# 24.5 袋钳导杆支撑（固定，连成型筒下法兰与气缸支架）
# ==========================================================================
jsup = B()
for yy in (-0.262, -0.138):
    jsup.cyl((4.550, yy, 1.200), 0.005, 0.200, axis="Z", segments=12)
    jsup.cyl((4.550, yy, 1.300), 0.014, 0.015, axis="Z", segments=14)
    jsup.cyl((4.550, yy, 1.110), 0.011, 0.028, axis="Z", segments=14)
jsup.box((4.530, -0.262, 1.100), (4.570, -0.138, 1.122), 0.0005)
pk("jaw_support", jsup, M_STEEL2)

# ==========================================================================
# 25. 蓝色箱五金：铰链 / 拉手 / 散热片 / 格兰
# ==========================================================================
# 机柜内部深色衬板（让玻璃门后有内容）
ci = B()
ci.box((4.100, -0.120, 0.150), (5.000, -0.100, 0.760), 0.0006)
pk("cab_inner", ci, M_DARK)

bgh = B()
for bz in (0.420, 0.780):
    bgh.box((3.712, 0.480, bz - 0.015), (3.728, 0.486, bz + 0.015), 0.0003)
    bgh.cyl((3.720, 0.484, bz), 0.0035, 0.030, axis="Z", segments=10)
bgh.box((4.090, 0.480, 0.560), (4.130, 0.492, 0.620), 0.0004)
for i in range(4):
    bgh.box((3.760, 0.4805, 0.420 + 0.100 * i), (4.110, 0.4820, 0.428 + 0.100 * i), 0.0002)
for gx in (3.800, 4.000):
    bgh.cyl((gx, 0.340, 0.892), 0.007, 0.012, axis="Z", segments=12)
pk("blue_box_hw", bgh, M_STEEL)

# ==========================================================================
# 26. 统计
# ==========================================================================
bpy.context.view_layer.update()
print("=== PACKER_001 refined ===")
print("  detail_pk objects:", sum(1 for o in bpy.data.objects if "__detail_pk_" in o.name))
for nm in (FRAME, METAL, GLASS, SIGHT, GUIDE, BLUE, PLATE, STRIP,
           YELLOW, PANEL, DARK, JAW_METAL, JAW_STEEL, JAW_WHITE,
           ROLL_METAL, ROLL_GLASS, ROLL_DARK, BELT):
    print("  %-40s faces=%5d" % (nm, len(bpy.data.objects[nm].data.polygons)))
print("  frame:", bpy.context.scene.frame_current, "mode:", bpy.context.mode)
