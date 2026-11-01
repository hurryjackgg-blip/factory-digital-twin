# -*- coding: utf-8 -*-
"""SEALER_001 胶带封箱机精细化（去乐高感），活场景、幂等。

用户口径（2026-11-01 第十四轮）：
    「对这个部分进行精细化建模，减少乐高感」（红圈 = SEALER_001）

基线实测（Blender 5.2.2，帧 238，OBJECT 模式）：
- SEALER_001 x5.37~7.10 / y-0.51~0.027 / z0~1.19；
  `metal_c9ced2` = 35x35 方管侧梁 + 4 条方管腿 + 30x30 胶带立柱；
  `metal_b5c2c6` = 10 根光滚筒 + 小块轴承座；
  `painted_e3b341` = 2 根 30x30 黄色方管 + 小黄牌；
  `painted_e9eae7` = 一块 0.9x0.62 平板；
  `rubber_2e7350` = 一块 36x100 mm 绿色板条；
  `dark_2c3136` = 200 mm 见方黑盒；
  胶带盘只有光圆柱 + 过长的辐条（0.21 m 伸出盘缘）。

本脚本：
1. 原位重建框架：折弯 C 型钢侧梁、40x40 腿、下横梁/中横梁、
   可调地脚（螺纹杆+六角锁母+橡胶垫）、入口/出口过渡板折边。
2. 原位重建滚筒：钢管+贯穿轴+两侧轴承座+轴端锁母；
   侧置链传动（10 个链轮+链环+链罩）+ 中置绿色平带（环形带+端轮+张紧轮）。
3. 黄色方管改为 3 mm 折弯侧导向板（上/下回边 + 入口喇叭口），
   6 组滑槽支架 + 黑色手轮；侧导向立辊。
4. 胶带工位：后部门架 + 承载板 + 两根 Ø12 轴 + 快拆螺母；
   胶带盘加钢法兰/纸芯/短辐条（随盘旋转）；
   两个压头改为侧板+导辊+橡胶压轮+刀口护板+弹簧臂；
   保留 `film_roll.001` / `DEMO_sealer_roll2` / `seal_head_1/2` 的动画。
5. 床下驱动：电机+减速箱+风扇罩+接线盒+安装板+立式传动罩。
6. 前侧 Ø18 管护栏 + 警示牌；后侧 3 mm 折边白护板（压筋/散热槽/螺钉）。
7. 控制箱重做：内凹门板、铰链、锁扣、屏幕、按钮、急停、铭牌、格兰；
   电缆槽沿侧梁到电机；入口/出口光电眼+反光板+线缆；状态灯底座护笼。
8. 紧固件/警示标签/铭牌/流向箭头。

不保存 .blend、不导出 GLB、不动 PRESS_001、不切用户模式。
可重复运行：先删全部 `SEALER_001__detail_*`，再原位重建。
"""
import bpy
import bmesh
import math
from mathutils import Matrix, Vector

if bpy.context.mode != "OBJECT":
    print("### ABORT: 当前模式 %s，不是 OBJECT；未修改" % bpy.context.mode)
    raise SystemExit

ROOT = "SEALER_001"
FRAME = "SEALER_001__metal_c9ced2"
ROLLERS = "SEALER_001__metal_b5c2c6"
GREY = "SEALER_001__painted_6f7780"
WHITE = "SEALER_001__painted_e9eae7"
YELLOW = "SEALER_001__painted_e3b341"
DARKBOX = "SEALER_001__dark_2c3136"
DARKDUCT = "SEALER_001__dark_16191c"
RUBBER_MAT = "SEALER_001__rubber_1c1e20"
BELT = "SEALER_001__rubber_2e7350"
PLATE = "SEALER_001__metal_c2c6cb"
G_AMBER = "SEALER_001__glass_d68910"
G_GREEN = "SEALER_001__glass_1e8449"
G_RED = "SEALER_001__glass_c0392b"

M_STEEL = "mat_c9ced2_0.85_0.28_1.00"
M_STEEL2 = "mat_b5c2c6_0.80_0.25_1.00"
M_DARK = "mat_1e2226_0.55_0.38_1.00"
M_BLACK = "mat_16191c_0.30_0.55_1.00"
M_WHITE = "mat_e9eae7_0.10_0.50_1.00"
M_YELLOW = "mat_e3b341_0.10_0.55_1.00"
M_RUBBER = "mat_1c1e20_0.05_0.72_1.00"
M_GREEN = "mat_2e7350_0.00_0.78_1.00"
M_TAPE = "mat_b99a6b_0.20_0.55_1.00"
M_GREY = "mat_6f7780_0.35_0.50_1.00"
M_BLUE = "mat_2a5fa8_0.15_0.45_1.00"
M_RED = "mat_b92f3d_0.10_0.45_1.00"
M_AMBER = "mat_d68910_0.10_0.26_1.00"

# ---- 关键尺寸（Blender 世界坐标；x 输送方向，y 横向，z 高） ----
ROLL_X = [5.50 + 0.15 * i for i in range(10)]
ROLL_Z = 0.720
ROLL_R = 0.030
ROLL_TUBE_Y0, ROLL_TUBE_Y1 = -0.383, -0.017
NEAR_WEB_Y = (-0.420, -0.417)
FAR_WEB_Y = (0.015, 0.018)
BEAM_Z = (0.672, 0.728)
LEG_X = (5.550, 6.750)
LEG_Y = (-0.380, -0.020)
LEG_Z = (0.150, 0.700)
RAIL_Z = (0.240, 0.265)
GUIDE_NEAR_Y = (-0.281, -0.278)
GUIDE_FAR_Y = (-0.122, -0.119)
GUIDE_X = (5.580, 6.740)
GUIDE_Z = (0.752, 0.812)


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

    def box(self, lo, hi, bevel=0.0012, segments=2):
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

    def cone(self, center, r_big, r_small, depth, axis="Z", segments=24):
        bm = self.bm
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                                    segments=segments, radius1=r_big,
                                    radius2=r_small, depth=depth)
        verts = ret["verts"]
        m = Matrix.Translation(center) @ axis_rot(axis)
        bmesh.ops.transform(bm, matrix=m, verts=verts)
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

    def cyl_between(self, p1, p2, radius, segments=16):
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

    def prism_xz(self, pts, y0, y1):
        bm = self.bm
        a = [bm.verts.new((x, y0, z)) for x, z in pts]
        b = [bm.verts.new((x, y1, z)) for x, z in pts]
        bm.faces.new(list(reversed(a)))
        bm.faces.new(b)
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
        return self

    def plate_quad(self, pts, y_off, z0, z1):
        """pts = [(x0,y0),(x1,y1)] 两条竖直边；厚度沿 y 偏移。"""
        bm = self.bm
        a0 = bm.verts.new((pts[0][0], pts[0][1], z0))
        a1 = bm.verts.new((pts[1][0], pts[1][1], z0))
        a2 = bm.verts.new((pts[1][0], pts[1][1], z1))
        a3 = bm.verts.new((pts[0][0], pts[0][1], z1))
        b0 = bm.verts.new((pts[0][0], pts[0][1] + y_off, z0))
        b1 = bm.verts.new((pts[1][0], pts[1][1] + y_off, z0))
        b2 = bm.verts.new((pts[1][0], pts[1][1] + y_off, z1))
        b3 = bm.verts.new((pts[0][0], pts[0][1] + y_off, z1))
        bm.faces.new((a0, a1, a2, a3))
        bm.faces.new((b0, b3, b2, b1))
        bm.faces.new((a0, a3, b3, b0))
        bm.faces.new((a1, b1, b2, a2))
        bm.faces.new((a0, b0, b1, a1))
        bm.faces.new((a3, a2, b2, b3))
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


def replace_mesh(name, b, material):
    ob = bpy.data.objects.get(name)
    if ob is None:
        raise RuntimeError("缺少对象 %s" % name)
    bname = "SL_ORIG_" + name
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
    print("  rebuilt %-38s faces=%d verts=%d" % (name, len(me.polygons), len(me.vertices)))


def delete_old_details():
    n = 0
    for o in list(bpy.data.objects):
        if o.name.startswith("SEALER_001__detail_"):
            me = o.data if o.type == "MESH" else None
            bpy.data.objects.remove(o, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
            n += 1
    print("  removed old detail objects:", n)


def bolt(b, center, axis, r=0.0055, length=0.010, head_r=0.0085):
    """内六角螺栓：沿 axis 方向，中心点嵌在宿主表面内。"""
    b.cyl(center, r, length, axis=axis, segments=10)
    if axis == "X":
        c2 = (center[0] + length * 0.42, center[1], center[2])
    elif axis == "Y":
        c2 = (center[0], center[1] + length * 0.42, center[2])
    else:
        c2 = (center[0], center[1], center[2] + length * 0.42)
    b.cyl(c2, head_r, 0.0016, axis=axis, segments=6)


# ==========================================================================
# 0. 清旧细节
# ==========================================================================
print("=== refine SEALER_001 ===")
delete_old_details()

seal = bpy.data.objects.get(ROOT)
if seal is None:
    raise RuntimeError("缺少 SEALER_001")
for nm in (FRAME, ROLLERS, GREY, WHITE, YELLOW, DARKBOX, DARKDUCT,
           RUBBER_MAT, BELT, PLATE, G_AMBER, G_GREEN, G_RED):
    if bpy.data.objects.get(nm) is None:
        raise RuntimeError("缺少对象 %s" % nm)
    if "deviceCode" not in bpy.data.objects[nm].keys():
        bpy.data.objects[nm]["deviceCode"] = ROOT

# ==========================================================================
# 1. 框架 metal_c9ced2：C 型侧梁 + 腿 + 下框 + 过渡板 + 胶带门架 + 箱支架
# ==========================================================================
f = B()

# ---- 近侧 C 型梁（开口朝内 +y） ----
fw0, fw1 = NEAR_WEB_Y
f.box((5.450, fw0, BEAM_Z[0]), (6.850, fw1, BEAM_Z[1]), 0.0012)
f.box((5.450, fw1, BEAM_Z[1] - 0.003), (6.850, -0.380, BEAM_Z[1]), 0.0010)
f.box((5.450, fw1, BEAM_Z[0]), (6.850, -0.380, BEAM_Z[0] + 0.003), 0.0010)
f.box((5.450, -0.383, BEAM_Z[0] + 0.003), (6.850, -0.380, BEAM_Z[1] - 0.003), 0.0008)
f.box((5.446, fw0 - 0.002, BEAM_Z[0]), (5.452, -0.380, BEAM_Z[1]), 0.0008)
f.box((6.848, fw0 - 0.002, BEAM_Z[0]), (6.854, -0.380, BEAM_Z[1]), 0.0008)

# ---- 远侧 C 型梁（开口朝内 -y） ----
bw0, bw1 = FAR_WEB_Y
f.box((5.450, bw0, BEAM_Z[0]), (6.850, bw1, BEAM_Z[1]), 0.0012)
f.box((5.450, -0.018, BEAM_Z[1] - 0.003), (6.850, bw0, BEAM_Z[1]), 0.0010)
f.box((5.450, -0.018, BEAM_Z[0]), (6.850, bw0, BEAM_Z[0] + 0.003), 0.0010)
f.box((5.450, -0.018, BEAM_Z[0] + 0.003), (6.850, -0.015, BEAM_Z[1] - 0.003), 0.0008)
f.box((5.446, -0.018, BEAM_Z[0]), (5.452, bw1 + 0.002, BEAM_Z[1]), 0.0008)
f.box((6.848, -0.018, BEAM_Z[0]), (6.854, bw1 + 0.002, BEAM_Z[1]), 0.0008)

# ---- 4 条腿 40x40 ----
for lx in LEG_X:
    for ly in LEG_Y:
        f.box((lx - 0.020, ly - 0.020, LEG_Z[0]),
              (lx + 0.020, ly + 0.020, LEG_Z[1]), 0.0015)

# ---- 下框 25x25 ----
for lx in LEG_X:
    f.box((lx - 0.0125, -0.380, RAIL_Z[0]),
          (lx + 0.0125, -0.020, RAIL_Z[1]), 0.0010)
for ly in LEG_Y:
    f.box((5.550, ly - 0.0125, RAIL_Z[0]),
          (6.750, ly + 0.0125, RAIL_Z[1]), 0.0010)
f.box((6.0375, -0.380, RAIL_Z[0]), (6.0625, -0.020, RAIL_Z[1]), 0.0010)

# ---- 腿-梁角撑 ----
for lx in LEG_X:
    f.prism_xz([(lx - 0.060, 0.665), (lx + 0.060, 0.665), (lx - 0.060, 0.780)],
               -0.420, -0.417)
    f.prism_xz([(lx - 0.060, 0.665), (lx + 0.060, 0.665), (lx - 0.060, 0.780)],
               0.015, 0.018)

# ---- 入口/出口过渡板 + 折边 + 支撑 ----
for x0, x1 in ((5.400, 5.480), (6.860, 7.100)):
    f.box((x0, -0.270, 0.747), (x1, -0.130, 0.750), 0.0008)
    fx1 = 7.095 if x1 > 7.0 else x1
    for yy in (-0.270, -0.130):
        f.box((x0, yy - 0.002, 0.728), (fx1, yy + 0.002, 0.749), 0.0006)
f.box((5.435, -0.270, 0.728), (5.465, -0.130, 0.749), 0.0006)
f.box((6.835, -0.270, 0.728), (6.865, -0.130, 0.749), 0.0006)

# ---- 胶带门架：2 立柱 + 顶梁 + 下横梁 + 中横梁（开口框架，不做整块背板） ----
for mx in (5.805, 6.495):
    f.box((mx - 0.015, 0.012, 0.720), (mx + 0.015, 0.027, 1.190), 0.0012)
f.box((5.780, 0.012, 1.165), (6.520, 0.027, 1.190), 0.0012)        # 顶梁
f.box((5.790, 0.012, 0.900), (6.510, 0.027, 0.930), 0.0010)        # 下横梁
f.box((5.790, 0.012, 1.060), (6.510, 0.027, 1.090), 0.0010)        # 中横梁（轴座梁）
f.cyl_between((5.805, 0.0195, 0.930), (6.150, 0.0195, 1.060), 0.007, segments=10)
f.cyl_between((6.495, 0.0195, 0.930), (6.150, 0.0195, 1.060), 0.007, segments=10)
for ax in (5.950, 6.350):
    f.cyl((ax, 0.0135, 1.075), 0.030, 0.027, axis="Y", segments=24)
    f.cyl((ax, -0.020, 1.100), 0.012, 0.090, axis="Y", segments=14)
    f.cyl((ax, -0.062, 1.100), 0.021, 0.012, axis="Y", segments=18)
    # 压头悬臂（T 形：纵梁 + 前横梁）+ 两根前导轨（避开胶带帘 y-0.26~-0.02）
    f.box((ax - 0.014, -0.292, 1.191), (ax + 0.014, 0.020, 1.199), 0.0008)
    f.box((ax - 0.060, -0.292, 1.191), (ax + 0.060, -0.270, 1.199), 0.0008)
    f.box((ax - 0.015, 0.012, 1.185), (ax + 0.015, 0.027, 1.199), 0.0008)
    f.cyl((ax - 0.045, -0.285, 1.050), 0.004, 0.300, axis="Z", segments=10)
    f.cyl((ax + 0.045, -0.285, 1.050), 0.004, 0.300, axis="Z", segments=10)

# ---- 控制箱支架 ----
f.box((6.690, -0.400, 0.718), (6.720, -0.370, 0.905), 0.0010)
f.box((6.520, -0.400, 0.880), (6.700, -0.370, 0.905), 0.0010)
f.cyl_between((6.730, -0.386, 0.735), (6.610, -0.386, 0.875), 0.007, segments=10)

# ---- 电机安装板 ----
f.box((5.800, -0.380, 0.263), (6.300, -0.020, 0.271), 0.0008)
f.box((6.170, -0.405, 0.263), (6.310, -0.380, 0.300), 0.0008)

# ---- 传感器支架 ----
for sx in (5.660, 6.660):
    f.box((sx - 0.010, -0.290, 0.790), (sx + 0.010, -0.278, 0.810), 0.0006)
    f.box((sx - 0.010, -0.122, 0.790), (sx + 0.010, -0.110, 0.810), 0.0006)

replace_mesh(FRAME, f, M_STEEL)

# ==========================================================================
# 2. 滚筒 metal_b5c2c6
# ==========================================================================
r = B()
for cx in ROLL_X:
    r.cyl((cx, -0.200, ROLL_Z), ROLL_R, ROLL_TUBE_Y1 - ROLL_TUBE_Y0,
          axis="Y", segments=28, bevel=0.0006)
    r.cyl((cx, -0.2195, ROLL_Z), 0.007, 0.491, axis="Y", segments=12)
    r.box((cx - 0.019, -0.440, 0.700), (cx + 0.019, -0.416, 0.740), 0.0010)
    r.box((cx - 0.019, 0.014, 0.700), (cx + 0.019, 0.026, 0.740), 0.0008)
    r.cyl((cx, -0.442, ROLL_Z), 0.011, 0.005, axis="Y", segments=16)
    r.cyl((cx, 0.0265, ROLL_Z), 0.010, 0.005, axis="Y", segments=16)
    r.box((cx - 0.024, -0.441, 0.694), (cx + 0.024, -0.415, 0.704), 0.0008)
    r.box((cx - 0.024, 0.013, 0.694), (cx + 0.024, 0.027, 0.704), 0.0006)
replace_mesh(ROLLERS, r, M_STEEL2)

# ==========================================================================
# 3. 灰色件 painted_6f7780：中带端轮罩 + 张紧座 + 链罩端头
# ==========================================================================
g = B()
for x in (5.580, 6.720):
    g.box((x - 0.030, -0.250, 0.690), (x + 0.030, -0.150, 0.765), 0.0010)
    g.cyl((x, -0.200, 0.722), 0.034, 0.055, axis="Y", segments=24)
g.box((6.500, -0.245, 0.682), (6.590, -0.155, 0.712), 0.0008)
g.cyl((6.545, -0.200, 0.705), 0.012, 0.070, axis="Y", segments=14)
for x in (5.470, 6.870):
    g.box((x - 0.020, -0.475, 0.690), (x + 0.020, -0.440, 0.755), 0.0008)
replace_mesh(GREY, g, M_GREY)

# ==========================================================================
# 4. 后白护板 painted_e9eae7
# ==========================================================================
w = B()
w.box((5.420, 0.003, 0.120), (6.800, 0.006, 0.740), 0.0010)
w.box((5.420, -0.012, 0.725), (6.800, 0.003, 0.740), 0.0008)
w.box((5.420, -0.012, 0.120), (6.800, 0.003, 0.135), 0.0008)
w.box((5.420, -0.012, 0.135), (5.435, 0.003, 0.725), 0.0008)
w.box((6.785, -0.012, 0.135), (6.800, 0.003, 0.725), 0.0008)
w.box((5.445, -0.003, 0.360), (6.775, 0.003, 0.375), 0.0008)
w.box((5.445, -0.003, 0.500), (6.775, 0.003, 0.515), 0.0008)
for i in range(6):
    z = 0.625 + i * 0.011
    w.box((6.600, 0.0022, z), (6.760, 0.0032, z + 0.006), 0.0000)
replace_mesh(WHITE, w, M_WHITE)

# ==========================================================================
# 5. 黄色导向板 painted_e3b341
# ==========================================================================
y = B()
SEGS = ((5.580, 5.900), (5.940, 6.380), (6.420, 6.740))
for x0, x1 in SEGS:
    # 近侧
    y.box((x0, GUIDE_NEAR_Y[0], GUIDE_Z[0]),
          (x1, GUIDE_NEAR_Y[1], GUIDE_Z[1]), 0.0010)
    y.box((x0, -0.301, GUIDE_Z[1] - 0.003),
          (x1, GUIDE_NEAR_Y[0], GUIDE_Z[1]), 0.0008)
    y.box((x0, -0.301, GUIDE_Z[0]),
          (x1, GUIDE_NEAR_Y[0], GUIDE_Z[0] + 0.003), 0.0008)
    for xx in (x0 + 0.004, x1 - 0.004):
        y.box((xx - 0.003, -0.301, GUIDE_Z[0]),
              (xx + 0.003, GUIDE_NEAR_Y[0], GUIDE_Z[1]), 0.0005)
    # 远侧
    y.box((x0, GUIDE_FAR_Y[0], GUIDE_Z[0]),
          (x1, GUIDE_FAR_Y[1], GUIDE_Z[1]), 0.0010)
    y.box((x0, GUIDE_FAR_Y[1], GUIDE_Z[1] - 0.003),
          (x1, -0.099, GUIDE_Z[1]), 0.0008)
    y.box((x0, GUIDE_FAR_Y[1], GUIDE_Z[0]),
          (x1, -0.099, GUIDE_Z[0] + 0.003), 0.0008)
    for xx in (x0 + 0.004, x1 - 0.004):
        y.box((xx - 0.003, GUIDE_FAR_Y[1], GUIDE_Z[0]),
              (xx + 0.003, -0.099, GUIDE_Z[1]), 0.0005)
y.plate_quad([(5.520, -0.301), (5.586, -0.279)], 0.003, GUIDE_Z[0], GUIDE_Z[1])
y.plate_quad([(5.520, -0.099), (5.586, -0.121)], -0.003, GUIDE_Z[0], GUIDE_Z[1])
replace_mesh(YELLOW, y, M_YELLOW)

# ==========================================================================
# 6. 绿色中置平带 rubber_2e7350
# ==========================================================================
b = B()
b.box((5.580, -0.218, 0.748), (6.720, -0.182, 0.751), 0.0005)
b.box((5.580, -0.218, 0.688), (6.720, -0.182, 0.691), 0.0005)
b.box((5.580, -0.218, 0.688), (5.583, -0.182, 0.751), 0.0005)
b.box((6.717, -0.218, 0.688), (6.720, -0.182, 0.751), 0.0005)
b.box((6.130, -0.219, 0.7465), (6.150, -0.181, 0.751), 0.0003)
replace_mesh(BELT, b, M_GREEN)

# ==========================================================================
# 7. 橡胶地脚垫 rubber_1c1e20
# ==========================================================================
rb = B()
for lx in LEG_X:
    for ly in LEG_Y:
        rb.box((lx - 0.030, ly - 0.030, 0.000),
               (lx + 0.030, ly + 0.030, 0.020), 0.0020)
replace_mesh(RUBBER_MAT, rb, M_RUBBER)

# ==========================================================================
# 8. 控制箱 dark_2c3136
# ==========================================================================
db = B()
db.box((6.520, -0.500, 0.900), (6.720, -0.352, 1.100), 0.0020)
db.box((6.516, -0.497, 0.896), (6.724, -0.356, 0.904), 0.0010)
replace_mesh(DARKBOX, db, "mat_2c3136_0.45_0.45_1.00")

# ==========================================================================
# 9. 黑色件 dark_16191c：电缆槽 + 警示牌底板 + 接线盒
# ==========================================================================
dk = B()
dk.box((6.585, -0.445, 0.720), (6.620, -0.413, 0.905), 0.0008)
dk.box((5.600, -0.445, 0.720), (6.620, -0.413, 0.748), 0.0008)
dk.box((5.600, -0.447, 0.748), (6.620, -0.411, 0.751), 0.0004)
dk.box((6.040, -0.398, 0.430), (6.260, -0.392, 0.530), 0.0008)
for px in (6.065, 6.235):
    dk.cyl((px, -0.381, 0.480), 0.006, 0.026, axis="Y", segments=10)
dk.box((5.690, -0.360, 0.275), (5.790, -0.300, 0.345), 0.0010)
dk.box((5.686, -0.356, 0.340), (5.794, -0.296, 0.346), 0.0008)
replace_mesh(DARKDUCT, dk, M_BLACK)

# ==========================================================================
# 10. 小钢牌 metal_c2c6cb（控制箱铭牌）
# ==========================================================================
pl = B()
pl.box((6.555, -0.5090, 0.930), (6.635, -0.5035, 0.952), 0.0004)
replace_mesh(PLATE, pl, "mat_c2c6cb_0.85_0.34_1.00")

# ==========================================================================
# 11. 控制箱按钮/指示灯（原玻璃小件重定位）
# ==========================================================================
ga = B()
ga.cyl((6.678, -0.508, 1.062), 0.0085, 0.008, axis="Y", segments=16)
replace_mesh(G_AMBER, ga, "mat_d68910_0.10_0.26_1.00")

gg = B()
gg.cyl((6.562, -0.508, 1.010), 0.016, 0.008, axis="Y", segments=18)
replace_mesh(G_GREEN, gg, "mat_1e8449_0.10_0.26_1.00")

gr = B()
gr.cyl((6.604, -0.508, 1.010), 0.016, 0.008, axis="Y", segments=18)
replace_mesh(G_RED, gr, "mat_c0392b_0.10_0.26_1.00")

print("=== base meshes done ===")

# ==========================================================================
# 12. 可调地脚（钢件）
# ==========================================================================
ft = B()
for lx in LEG_X:
    for ly in LEG_Y:
        ft.box((lx - 0.025, ly - 0.025, 0.018), (lx + 0.025, ly + 0.025, 0.026), 0.0010)
        ft.cyl((lx, ly, 0.090), 0.006, 0.140, axis="Z", segments=12)
        ft.cyl((lx, ly, 0.138), 0.013, 0.012, axis="Z", segments=6)
        ft.cyl((lx, ly, 0.152), 0.013, 0.012, axis="Z", segments=6)
emit("SEALER_001__detail_sl_feet", ft, M_STEEL)

# ==========================================================================
# 13. 侧置链传动（链轮 + 链环 + 轴端锁母）
# ==========================================================================
ch = B()
for cx in ROLL_X:
    ch.cyl((cx, -0.452, ROLL_Z), 0.024, 0.008, axis="Y", segments=18)
    ch.cyl((cx, -0.462, ROLL_Z), 0.011, 0.010, axis="Y", segments=6)
for z in (0.744, 0.696):
    ch.box((5.470, -0.455, z - 0.003), (6.880, -0.449, z + 0.003), 0.0004)
for x in (5.470, 6.880):
    ch.box((x - 0.003, -0.455, 0.693), (x + 0.003, -0.449, 0.747), 0.0004)
for i in range(9):
    xm = (ROLL_X[i] + ROLL_X[i + 1]) * 0.5
    for z in (0.744, 0.696):
        ch.box((xm - 0.010, -0.456, z - 0.005), (xm + 0.010, -0.448, z + 0.005), 0.0003)
emit("SEALER_001__detail_sl_chain", ch, M_DARK)

# ==========================================================================
# 14. 链罩（上盖 + 4 个支架）+ 边梁端盖
# ==========================================================================
cg = B()
cg.box((5.450, -0.461, 0.748), (6.880, -0.441, 0.752), 0.0008)
for bx in (5.500, 6.050, 6.600, 6.850):
    cg.box((bx - 0.012, -0.443, 0.725), (bx + 0.012, -0.410, 0.750), 0.0006)
emit("SEALER_001__detail_sl_chain_guard", cg, M_STEEL)

cap = B()
for x in (5.450, 6.850):
    cap.box((x - 0.005, -0.423, 0.727), (x + 0.005, -0.377, 0.732), 0.0006)
    cap.box((x - 0.005, -0.021, 0.727), (x + 0.005, 0.021, 0.732), 0.0006)
emit("SEALER_001__detail_sl_beam_caps", cap, M_BLACK)

# ==========================================================================
# 15. 床下电机 + 减速箱 + 接线盒（灰/钢/黑三件）
# ==========================================================================
mo = B()
mo.cyl((5.980, -0.290, 0.333), 0.060, 0.220, axis="X", segments=24)
mo.box((6.090, -0.360, 0.263), (6.230, -0.220, 0.403), 0.0015)
mo.cone((5.845, -0.290, 0.333), 0.060, 0.050, 0.080, axis="X", segments=24)
mo.box((5.950, -0.320, 0.388), (6.030, -0.260, 0.443), 0.0010)
mo.box((5.900, -0.330, 0.263), (6.060, -0.250, 0.285), 0.0010)
emit("SEALER_001__detail_sl_motor_body", mo, M_GREY)

md = B()
md.cyl((5.807, -0.290, 0.333), 0.048, 0.006, axis="X", segments=20)
md.box((5.950, -0.310, 0.440), (6.030, -0.270, 0.446), 0.0006)
md.cyl((5.990, -0.290, 0.438), 0.010, 0.020, axis="Z", segments=12)
emit("SEALER_001__detail_sl_motor_dark", md, M_BLACK)

ms = B()
for i in range(7):
    ms.ring((5.900 + i * 0.024, -0.290, 0.333), 0.066, 0.057, 0.005,
            axis="X", segments=24)
ms.cyl((6.255, -0.290, 0.333), 0.010, 0.090, axis="X", segments=12)
ms.cyl((6.273, -0.290, 0.333), 0.032, 0.018, axis="X", segments=20)
ms.box((5.900, -0.300, 0.390), (5.950, -0.280, 0.410), 0.0005)
ms.box((5.810, -0.334, 0.300), (5.814, -0.316, 0.366), 0.0003)
ms.cyl((5.880, -0.340, 0.300), 0.004, 0.012, axis="Y", segments=10)
emit("SEALER_001__detail_sl_motor_steel", ms, M_STEEL)

# ==========================================================================
# 16. 立式传动罩（折边）+ 散热槽
# ==========================================================================
dg = B()
dg.box((6.160, -0.406, 0.300), (6.340, -0.399, 0.700), 0.0010)
dg.box((6.160, -0.406, 0.300), (6.340, -0.385, 0.306), 0.0006)
dg.box((6.160, -0.406, 0.694), (6.340, -0.385, 0.700), 0.0006)
dg.box((6.154, -0.406, 0.300), (6.160, -0.385, 0.700), 0.0006)
dg.box((6.340, -0.406, 0.300), (6.346, -0.385, 0.700), 0.0006)
dg.box((6.180, -0.406, 0.263), (6.320, -0.390, 0.310), 0.0008)
emit("SEALER_001__detail_sl_drive_guard", dg, M_STEEL)

dl = B()
for z in (0.545, 0.575, 0.605):
    dl.box((6.195, -0.4075, z), (6.305, -0.4055, z + 0.006), 0.0000)
emit("SEALER_001__detail_sl_drive_louvers", dl, M_BLACK)

# ==========================================================================
# 17. 侧导向板支架 + 黑色手轮
# ==========================================================================
gb = B()
for bx in (5.620, 6.160, 6.700):
    gb.box((bx - 0.010, -0.400, 0.722), (bx + 0.010, -0.320, 0.732), 0.0006)
    gb.box((bx - 0.010, -0.340, 0.722), (bx + 0.010, -0.320, 0.800), 0.0006)
    gb.box((bx - 0.010, -0.340, 0.786), (bx + 0.010, -0.277, 0.800), 0.0006)
    gb.box((bx - 0.010, -0.080, 0.722), (bx + 0.010, -0.010, 0.732), 0.0006)
    gb.box((bx - 0.010, -0.060, 0.722), (bx + 0.010, -0.040, 0.800), 0.0006)
    gb.box((bx - 0.010, -0.120, 0.786), (bx + 0.010, -0.060, 0.800), 0.0006)
emit("SEALER_001__detail_sl_guide_brackets", gb, M_STEEL)

kn = B()
for bx in (5.620, 6.160, 6.700):
    for ky in (-0.305, -0.095):
        kn.cyl((bx, ky, 0.810), 0.014, 0.018, axis="Z", segments=12)
        kn.cyl((bx, ky, 0.800), 0.004, 0.024, axis="Z", segments=8)
        kn.box((bx - 0.008, ky - 0.003, 0.792), (bx + 0.008, ky + 0.003, 0.795), 0.0000)
emit("SEALER_001__detail_sl_guide_knobs", kn, M_BLACK)

# ==========================================================================
# 18. 前侧管护栏（z0.32~0.64）+ 立杆 + 夹块
# ==========================================================================
gd = B()
for gx in (5.560, 6.150, 6.740):
    gd.cyl((gx, -0.375, 0.480), 0.009, 0.320, axis="Z", segments=16)
for gz in (0.320, 0.640):
    gd.cyl((6.150, -0.375, gz), 0.009, 1.180, axis="X", segments=16)
for gx in (5.560, 6.150, 6.740):
    for gz in (0.320, 0.640):
        gd.sphere((gx, -0.375, gz), 0.012, 2)
for gx in (5.560, 6.740):
    gd.box((gx - 0.022, -0.398, 0.300), (gx + 0.022, -0.352, 0.340), 0.0010)
for bx in (6.065, 6.235):
    gd.box((bx - 0.010, -0.380, 0.310), (bx + 0.010, -0.372, 0.650), 0.0006)
emit("SEALER_001__detail_sl_guard", gd, M_STEEL)

gd2 = B()
for gx in (5.560, 6.740):
    for gz in (0.320, 0.640):
        gd2.cyl((gx + (0.006 if gx < 6 else -0.006), -0.375, gz),
                0.011, 0.008, axis="X", segments=12)
emit("SEALER_001__detail_sl_guard_caps", gd2, M_BLACK)

# ==========================================================================
# 19. 后白板细节：线缆护圈 + 检修门缝/拉手
# ==========================================================================
pd = B()
pd.ring((6.680, 0.003, 0.600), 0.014, 0.008, 0.010, axis="Y", segments=20)
emit("SEALER_001__detail_sl_panel_grommet", pd, M_BLACK)

pt = B()
pt.box((5.700, 0.0015, 0.200), (6.700, 0.0035, 0.206), 0.0003)
pt.box((5.700, 0.0015, 0.654), (6.700, 0.0035, 0.660), 0.0003)
pt.box((5.700, 0.0015, 0.206), (5.706, 0.0035, 0.654), 0.0003)
pt.box((6.694, 0.0015, 0.206), (6.700, 0.0035, 0.654), 0.0003)
pt.box((5.545, -0.004, 0.452), (5.615, 0.004, 0.468), 0.0005)
pt.box((5.550, -0.004, 0.440), (5.565, 0.004, 0.460), 0.0005)
pt.box((5.595, -0.004, 0.440), (5.610, 0.004, 0.460), 0.0005)
emit("SEALER_001__detail_sl_panel_trim", pt, M_DARK)

# ==========================================================================
# 19b. 导向板黑色胶条 + 调节槽
# ==========================================================================
ge = B()
for x0, x1 in SEGS:
    ge.box((x0 + 0.006, -0.301, 0.810), (x1 - 0.006, -0.281, 0.816), 0.0004)
    ge.box((x0 + 0.006, -0.119, 0.810), (x1 - 0.006, -0.099, 0.816), 0.0004)
for bx in (5.620, 6.160, 6.700):
    ge.box((bx - 0.018, -0.283, 0.778), (bx + 0.018, -0.280, 0.786), 0.0002)
    ge.box((bx - 0.018, -0.124, 0.778), (bx + 0.018, -0.121, 0.786), 0.0002)
emit("SEALER_001__detail_sl_guide_edges", ge, M_BLACK)

# ==========================================================================
# 20. 标签：黄/黑/白（警示条、铭牌、流向箭头）
# ==========================================================================
ly = B()
ly.box((6.055, -0.399, 0.455), (6.245, -0.397, 0.475), 0.0003)   # 护栏黄条
ly.box((5.820, 0.0015, 0.592), (6.000, 0.003, 0.608), 0.0003)    # 白板铭牌黄底
for x in (5.490, 5.530, 5.570):
    ly.box((x, -0.421, 0.688), (x + 0.018, -0.419, 0.716), 0.0003)
for x in (6.730, 6.770, 6.810):
    ly.box((x, -0.421, 0.688), (x + 0.018, -0.419, 0.716), 0.0003)
ly.box((5.620, -0.421, 0.699), (5.720, -0.419, 0.707), 0.0003)
ly.prism_xz([(5.720, 0.694), (5.720, 0.712), (5.752, 0.703)], -0.421, -0.419)
ly.box((6.200, -0.4075, 0.600), (6.300, -0.4055, 0.620), 0.0003)  # 传动罩黄牌
emit("SEALER_001__detail_sl_labels_yellow", ly, M_YELLOW)

ld = B()
for x in (5.508, 5.548, 5.588):
    ld.box((x, -0.421, 0.688), (x + 0.018, -0.419, 0.716), 0.0003)
for x in (6.748, 6.788, 6.828):
    ld.box((x, -0.421, 0.688), (x + 0.018, -0.419, 0.716), 0.0003)
ld.box((5.850, 0.0010, 0.595), (5.970, 0.0025, 0.605), 0.0003)
emit("SEALER_001__detail_sl_labels_dark", ld, M_BLACK)

lw = B()
for x in (5.860, 5.900, 5.940):
    lw.box((x, -0.0005, 0.598), (x + 0.024, 0.0020, 0.602), 0.0002)
for x in (6.080, 6.110, 6.140):
    lw.box((x, -0.4005, 0.485), (x + 0.020, -0.3975, 0.489), 0.0002)
emit("SEALER_001__detail_sl_labels_white", lw, M_WHITE)

# ==========================================================================
# 21. 状态灯底座 + 护笼（status_light.009 保持不动）
# ==========================================================================
st = B()
st.box((6.600, -0.445, 1.094), (6.640, -0.415, 1.100), 0.0006)
for a in (0.0, 2.094, 4.189):
    px = 6.620 + 0.016 * math.cos(a)
    py = -0.430 + 0.016 * math.sin(a)
    st.cyl((px, py, 1.116), 0.002, 0.032, axis="Z", segments=8)
st.ring((6.620, -0.430, 1.132), 0.018, 0.015, 0.003, axis="Z", segments=24)
emit("SEALER_001__detail_sl_status_base", st, M_BLACK)

# ==========================================================================
# 22. 胶带盘细节（随盘旋转）：法兰 + 轮毂 + 短辐条 + 螺栓 + 快拆螺母
# ==========================================================================
def build_roll(parent, tag):
    rs = B()
    rs.ring((0.0, -0.031, 0.0), 0.056, 0.034, 0.004, axis="Y", segments=36)
    rs.ring((0.0, 0.031, 0.0), 0.056, 0.034, 0.004, axis="Y", segments=36)
    rs.cyl((0.0, 0.0, 0.0), 0.036, 0.066, axis="Y", segments=24)
    for k in range(6):
        a = 2.0 * math.pi * k / 6.0
        rs.cyl((0.046 * math.cos(a), -0.034, 0.046 * math.sin(a)),
               0.0040, 0.008, axis="Y", segments=8)
    emit("SEALER_001__detail_sl_roll%s_steel" % tag, rs, M_STEEL, parent)

    rn = B()
    rn.cyl((0.0, -0.050, 0.0), 0.020, 0.014, axis="Y", segments=16)
    rn.cyl((0.0, -0.056, 0.0), 0.008, 0.008, axis="Y", segments=10)
    emit("SEALER_001__detail_sl_roll%s_nut" % tag, rn, M_BLACK, parent)


build_roll("film_roll.001", "1")
build_roll("DEMO_sealer_roll2", "2")

# ==========================================================================
# 23. 两个胶带压头：侧板 + 导辊 + 橡胶压轮 + 刀口护板 + 弹簧臂 + 胶带尾
# ==========================================================================
def build_head(idx, parent):
    hs = B()
    # 后段侧板（支撑两只导辊）
    hs.box((-0.055, -0.170, -0.018), (-0.052, -0.110, 0.060), 0.0010)
    hs.box((0.052, -0.170, -0.018), (0.055, -0.110, 0.060), 0.0010)
    # 前立柱
    hs.box((-0.055, -0.280, -0.018), (-0.052, -0.258, 0.060), 0.0010)
    hs.box((0.052, -0.280, -0.018), (0.055, -0.258, 0.060), 0.0010)
    # 下纵梁（支撑压轮和刀口）
    hs.box((-0.055, -0.280, -0.018), (-0.052, -0.110, -0.010), 0.0008)
    hs.box((0.052, -0.280, -0.018), (0.055, -0.110, -0.010), 0.0008)
    # 顶梁 + 后连接板
    hs.box((-0.055, -0.280, 0.055), (0.055, 0.023, 0.060), 0.0008)
    hs.box((-0.055, 0.020, -0.018), (0.055, 0.023, 0.060), 0.0008)
    hs.box((-0.020, 0.010, 0.040), (0.020, 0.024, 0.070), 0.0006)
    hs.box((-0.055, -0.292, 0.020), (-0.038, -0.258, 0.050), 0.0006)
    hs.box((0.038, -0.292, 0.020), (0.055, -0.258, 0.050), 0.0006)
    hs.cyl((0.0, -0.115, 0.030), 0.010, 0.116, axis="Y", segments=16)
    hs.cyl((0.0, -0.155, 0.012), 0.010, 0.116, axis="Y", segments=16)
    hs.cyl((0.0, -0.205, -0.004), 0.012, 0.116, axis="Y", segments=20)
    hs.box((-0.058, -0.165, 0.012), (-0.050, -0.115, 0.018), 0.0006)
    emit("SEALER_001__detail_sl_head%d_steel" % idx, hs, M_STEEL, parent)

    hd = B()
    hd.box((-0.058, -0.280, -0.020), (0.058, -0.255, 0.008), 0.0006)
    for tx in (-0.030, 0.0, 0.030):
        hd.box((tx - 0.008, -0.281, -0.026), (tx + 0.008, -0.263, -0.014), 0.0003)
    hd.cyl((0.0, -0.205, -0.004), 0.004, 0.120, axis="Y", segments=10)
    hd.cyl((-0.058, -0.150, 0.016), 0.006, 0.014, axis="X", segments=10)
    for sx in (-0.0555, 0.0555):
        for sy in (-0.135, -0.250):
            hd.cyl((sx, sy, 0.040), 0.0035, 0.007, axis="X", segments=8)
    emit("SEALER_001__detail_sl_head%d_dark" % idx, hd, M_BLACK, parent)

    hr = B()
    hr.cyl((0.0, -0.205, -0.004), 0.0135, 0.100, axis="Y", segments=20)
    emit("SEALER_001__detail_sl_head%d_rubber" % idx, hr, M_RUBBER, parent)

    ht = B()
    ht.box((-0.025, -0.208, -0.018), (0.025, -0.202, -0.004), 0.0002)
    emit("SEALER_001__detail_sl_head%d_tape" % idx, ht, M_TAPE, parent)


build_head(1, "seal_head_1")
build_head(2, "seal_head_2")

# ==========================================================================
# 24. 光电眼 + 反光板 + 传感器线缆
# ==========================================================================
sn = B()
for sx in (5.660, 6.660):
    sn.cyl((sx, -0.300, 0.800), 0.009, 0.045, axis="Y", segments=16)
emit("SEALER_001__detail_sl_sensors", sn, M_BLACK)

sl = B()
for sx in (5.660, 6.660):
    sl.cyl((sx, -0.277, 0.800), 0.006, 0.006, axis="Y", segments=12)
emit("SEALER_001__detail_sl_sensor_lens", sl, M_RED)

sr = B()
for sx in (5.660, 6.660):
    sr.cyl((sx, -0.116, 0.800), 0.015, 0.008, axis="Y", segments=20)
emit("SEALER_001__detail_sl_reflectors", sr, M_STEEL)

cb = B()
cb.cyl_between((5.660, -0.322, 0.790), (5.660, -0.335, 0.773), 0.0045, 10)
cb.cyl_between((5.660, -0.335, 0.773), (6.620, -0.335, 0.773), 0.0045, 10)
cb.cyl_between((6.620, -0.335, 0.773), (6.620, -0.440, 0.773), 0.0045, 10)
cb.cyl_between((6.620, -0.440, 0.773), (6.620, -0.440, 0.735), 0.0045, 10)
cb.cyl_between((6.660, -0.322, 0.790), (6.660, -0.335, 0.773), 0.0045, 10)
# 控制箱 -> 电机主电缆
cb.cyl_between((6.600, -0.440, 0.880), (6.600, -0.440, 0.740), 0.0060, 12)
cb.cyl_between((6.600, -0.440, 0.740), (6.735, -0.405, 0.740), 0.0060, 12)
cb.cyl_between((6.735, -0.405, 0.740), (6.735, -0.405, 0.270), 0.0060, 12)
cb.cyl_between((6.735, -0.405, 0.270), (5.800, -0.405, 0.270), 0.0060, 12)
cb.cyl_between((5.800, -0.405, 0.270), (5.760, -0.360, 0.300), 0.0060, 12)
cb.cyl_between((5.760, -0.360, 0.300), (5.740, -0.330, 0.300), 0.0060, 12)
# 格兰
cb.cyl((6.600, -0.440, 0.892), 0.010, 0.020, axis="Z", segments=14)
cb.cyl((5.740, -0.330, 0.300), 0.008, 0.014, axis="Y", segments=12)
emit("SEALER_001__detail_sl_cables", cb, M_BLACK)

cc = B()
for cx in (5.740, 6.060, 6.380, 6.560):
    cc.box((cx - 0.010, -0.340, 0.767), (cx + 0.010, -0.281, 0.783), 0.0005)
for cx in (6.735,):
    cc.box((cx - 0.010, -0.413, 0.540), (cx + 0.010, -0.397, 0.560), 0.0005)
for cx in (6.300, 5.950):
    cc.box((cx - 0.014, -0.413, 0.258), (cx + 0.014, -0.390, 0.276), 0.0005)
emit("SEALER_001__detail_sl_cable_clamps", cc, M_STEEL)

# ==========================================================================
# 25. 控制箱门板/门缝/铰链/锁扣/屏幕/急停/按钮圈
# ==========================================================================
dr = B()
dr.box((6.534, -0.505, 0.915), (6.706, -0.498, 1.085), 0.0012)
dr.box((6.548, -0.5065, 0.928), (6.692, -0.504, 1.072), 0.0010)
emit("SEALER_001__detail_sl_door", dr, M_GREY)

seam = B()
seam.box((6.530, -0.5055, 0.909), (6.710, -0.4980, 0.915), 0.0004)
seam.box((6.530, -0.5055, 1.085), (6.710, -0.4980, 1.091), 0.0004)
seam.box((6.530, -0.5055, 0.915), (6.536, -0.4980, 1.085), 0.0004)
seam.box((6.704, -0.5055, 0.915), (6.710, -0.4980, 1.085), 0.0004)
emit("SEALER_001__detail_sl_door_seam", seam, M_BLACK)

hw = B()
for z in (0.945, 1.050):
    hw.box((6.536, -0.5075, z - 0.010), (6.550, -0.4995, z + 0.010), 0.0008)
    hw.cyl((6.543, -0.5035, z), 0.004, 0.030, axis="Z", segments=10)
hw.box((6.696, -0.5075, 0.990), (6.710, -0.4995, 1.010), 0.0008)
emit("SEALER_001__detail_sl_door_hw", hw, M_STEEL)

dbz = B()
dbz.box((6.548, -0.510, 1.030), (6.632, -0.5055, 1.078), 0.0008)
emit("SEALER_001__detail_sl_hmi_bezel", dbz, M_BLACK)

scr = B()
scr.box((6.556, -0.5115, 1.038), (6.624, -0.5090, 1.070), 0.0003)
emit("SEALER_001__detail_sl_hmi_screen", scr, M_BLUE)

est = B()
est.ring((6.662, -0.508, 1.010), 0.024, 0.016, 0.010, axis="Y", segments=28)
emit("SEALER_001__detail_sl_estop_ring", est, M_YELLOW)

esm = B()
esm.cyl((6.662, -0.516, 1.010), 0.015, 0.012, axis="Y", segments=22)
emit("SEALER_001__detail_sl_estop", esm, M_RED)

brg = B()
brg.ring((6.562, -0.512, 1.010), 0.020, 0.016, 0.004, axis="Y", segments=24)
brg.ring((6.604, -0.512, 1.010), 0.020, 0.016, 0.004, axis="Y", segments=24)
brg.ring((6.678, -0.510, 1.062), 0.013, 0.009, 0.006, axis="Y", segments=20)
emit("SEALER_001__detail_sl_button_rings", brg, M_STEEL)

# ==========================================================================
# 26. 紧固件
# ==========================================================================
bo = B()
# 侧梁腹板
for bx in (5.580, 5.880, 6.180, 6.480, 6.780):
    bolt(bo, (bx, -0.419, 0.694), "Y", r=0.0042, length=0.008)
    bolt(bo, (bx, 0.0165, 0.694), "Y", r=0.0042, length=0.008)
# 后白板
for bx in (5.470, 6.750):
    for bz in (0.170, 0.430, 0.680):
        bolt(bo, (bx, 0.0045, bz), "Y", r=0.0040, length=0.008)
# 导向支架
for bx in (5.620, 6.160, 6.700):
    bolt(bo, (bx, -0.360, 0.727), "Z", r=0.0040, length=0.008)
    bolt(bo, (bx, -0.045, 0.727), "Z", r=0.0040, length=0.008)
# 护栏夹块
for bx in (5.560, 6.740):
    bolt(bo, (bx, -0.397, 0.320), "Y", r=0.0042, length=0.008)
# 控制箱门角
for bx in (6.542, 6.698):
    for bz in (0.920, 1.080):
        bolt(bo, (bx, -0.5035, bz), "Y", r=0.0038, length=0.008)
# 电机减速箱
for bx in (6.100, 6.220):
    for bz in (0.313, 0.383):
        bolt(bo, (bx, -0.361, bz), "Y", r=0.0038, length=0.008)
# 胶带门架
for bx in (5.805, 6.495):
    bolt(bo, (bx, 0.0105, 1.170), "Y", r=0.0040, length=0.008)
# 传动罩
for bx in (6.200, 6.300):
    for bz in (0.340, 0.660):
        bolt(bo, (bx, -0.404, bz), "Y", r=0.0036, length=0.008)
emit("SEALER_001__detail_sl_bolts", bo, M_BLACK)

# ==========================================================================
# 27. 压头侧板螺钉（随压头运动）
# ==========================================================================
for idx, parent in ((1, "seal_head_1"), (2, "seal_head_2")):
    hb = B()
    for sx in (-0.0555, 0.0555):
        for sy in (-0.135, -0.250):
            hb.cyl((sx, sy, 0.040), 0.0035, 0.007, axis="X", segments=8)
    emit("SEALER_001__detail_sl_head%d_bolts" % idx, hb, M_BLACK, parent)

bpy.context.view_layer.update()
print("=== SEALER_001 refined ===")
print("  detail objects:", sum(1 for o in bpy.data.objects if o.name.startswith("SEALER_001__detail_sl_")))
print("  frame faces:", len(bpy.data.objects[FRAME].data.polygons))
print("  rollers faces:", len(bpy.data.objects[ROLLERS].data.polygons))
print("  frame:", bpy.context.scene.frame_current, "mode:", bpy.context.mode)
