# -*- coding: utf-8 -*-
"""VISION_001 分拣台两处部件精细化（去乐高感）。

2026-11-01 用户截图红圈：
- 左圈：分拣台左侧灰色收料箱组
  `VISION_001__painted_7d838a`（箱体 + 台阶 + 立柱 + Γ 形悬臂，z0~1.80）
  + `VISION_001__painted_8c9298`（顶盖 / 台阶盖）
  + `VISION_001__metal_b5c2c62`（箱侧小件）；
- 右圈：右前白色双门工作台
  `VISION_001__painted_8f9396`（双门 / 三面围板）
  + `VISION_001__metal_1e22262`（40×30 深色框架）
  + `VISION_001__painted_e9eae72`（台面）
  + `VISION_001__painted_c9cccb2` / `painted_7f8588`（斜置屏）
  + `VISION_001__painted_2f7d4f`（台面绿色元件）。

本脚本只叠加细节，不改原网格、不动动画、不动 PRESS_001：
- 左箱：正面竖压筋 / 横向压筋 / 凸框观察窗 / 底部踢脚与橡胶条 /
  顶盖四边折边 / 顶面分缝 / 4 个吊装耳 / 台阶包边与踏面纹 /
  立柱四角角铁 + 根部加强板 + 铭牌 / 悬臂端盖、节点连接板、
  螺栓、线槽、波纹管、末端传感器 / 两侧 U 形提手 / 正面铭牌与警示标；
- 右台：门板内嵌（深色缝底 + 凸面门板）、中央锁柱、6 副铰链、
  2 副锁、2 个 U 形立式拉手、三面踢脚、4 个可调地脚、
  右侧散热百叶、背部电缆格兰 + 波纹管、台面前挡边 / 后挡水 /
  下折边、斜屏玻璃 / 品牌条 / 急停与按钮站 / 屏后盖 / 屏线缆、
  铭牌。

命名：`VISION_001__detail_vs_*`，挂 VISION_001，带 deviceCode。
幂等：每次运行先删同前缀对象再重建；所有新件与母体搭接 >= 2 mm。
不保存 .blend、不导出 GLB、不重渲视频。
"""
import bpy
import bmesh
import math
from mathutils import Matrix, Vector

PREFIX = "VISION_001__detail_vs_"
PARENT = "VISION_001"

M_BOX = "mat_7d838a_0.25_0.55_1.00"
M_BOXTOP = "mat_8c9298_0.25_0.55_1.00"
M_BENCHD = "mat_8f9396_0.25_0.50_1.00"
M_DOOR = "mat_b9bbb8_0.30_0.45_1.00"
M_TOP = "mat_c9cccb_0.20_0.50_1.00"
M_DARK = "mat_1e2226_0.55_0.38_1.00"
M_STEEL = "mat_b5c2c6_0.80_0.25_1.00"
M_STEEL2 = "mat_c9ced2_0.85_0.28_1.00"
M_BLACK = "mat_16191c_0.30_0.55_1.00"
M_DARK2 = "mat_2c3136_0.45_0.45_1.00"
M_RUBBER = "mat_1c1e20_0.05_0.72_1.00"
M_YELLOW = "mat_e3b341_0.10_0.55_1.00"
M_RED = "mat_b92f3d_0.10_0.45_1.00"
M_GREEN = "mat_1e8449_0.10_0.26_1.00"
M_SCREEN = "mat_0d1317_0.00_0.06_1.00"
M_WHITE = "mat_e9eae7_0.10_0.50_1.00"
M_CHROME = "mat_d5d8dc_1.00_0.12_1.00"
M_BLUE = "mat_2a5fa8_0.15_0.45_1.00"
M_PLATE = "mat_1a1a1a_0.20_0.50_1.00"

TH = 0.53                     # 斜屏自竖直面向后仰 30.4°
SIN, COS = math.sin(TH), math.cos(TH)
SCREEN_C = Vector((1.97, -1.06, 1.22))   # 斜屏中心
SCREEN_U = Vector((0.0, SIN, COS))       # 沿屏面向上
SCREEN_N = Vector((0.0, -COS, SIN))      # 屏面法向（朝前上）


def get_mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        raise RuntimeError("缺少材质 %s" % name)
    return m


class Builder:
    """把若干 bmesh 基元累积成一个对象。"""

    def __init__(self):
        self.bm = bmesh.new()

    def box(self, lo, hi, bevel=0.0, segments=2):
        bm = self.bm
        ret = bmesh.ops.create_cube(bm, size=1.0)
        verts = ret["verts"]
        dx, dy, dz = hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]
        cx, cy, cz = (lo[0] + hi[0]) / 2.0, (lo[1] + hi[1]) / 2.0, (lo[2] + hi[2]) / 2.0
        m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((dx, dy, dz, 1.0))
        bmesh.ops.transform(bm, matrix=m, verts=verts)
        if bevel > 0.0:
            edges = set()
            for v in verts:
                for e in v.link_edges:
                    edges.add(e)
            bmesh.ops.bevel(bm, geom=list(edges), offset=bevel, segments=segments,
                            affect="EDGES", clamp_overlap=True, profile=0.5)
        return self

    def box_rotx(self, center, size, angle_deg, bevel=0.0, segments=2):
        bm = self.bm
        ret = bmesh.ops.create_cube(bm, size=1.0)
        verts = ret["verts"]
        m = (Matrix.Translation(center)
             @ Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
        bmesh.ops.transform(bm, matrix=m, verts=verts)
        r = (Matrix.Translation(center)
             @ Matrix.Rotation(math.radians(angle_deg), 4, "X")
             @ Matrix.Translation((-center[0], -center[1], -center[2])))
        bmesh.ops.transform(bm, matrix=r, verts=verts)
        if bevel > 0.0:
            edges = set()
            for v in verts:
                for e in v.link_edges:
                    edges.add(e)
            bmesh.ops.bevel(bm, geom=list(edges), offset=bevel, segments=segments,
                            affect="EDGES", clamp_overlap=True, profile=0.5)
        return self

    def cyl(self, center, radius, depth, axis="Z", segments=24, radius2=None):
        bm = self.bm
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                                    segments=segments, radius1=radius,
                                    radius2=radius if radius2 is None else radius2,
                                    depth=depth)
        verts = ret["verts"]
        rot = Matrix.Identity(4)
        if axis == "X":
            rot = Matrix.Rotation(math.radians(90.0), 4, "Y")
        elif axis == "Y":
            rot = Matrix.Rotation(math.radians(90.0), 4, "X")
        bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ rot, verts=verts)
        return self

    def rod(self, p1, p2, radius, segments=12):
        bm = self.bm
        a, b = Vector(p1), Vector(p2)
        d = b - a
        if d.length < 1e-6:
            return self
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                                    segments=segments, radius1=radius,
                                    radius2=radius, depth=d.length)
        verts = ret["verts"]
        quat = d.to_track_quat("Z", "Y")
        m = Matrix.Translation((a + b) / 2) @ quat.to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=m, verts=verts)
        return self

    def sphere(self, center, radius, segments=12):
        bm = self.bm
        ret = bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=segments // 2,
                                        radius=radius)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(center), verts=ret["verts"])
        return self


def finish(name, builder, mat_name, parent=PARENT):
    bm = builder.bm
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(get_mat(mat_name))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    par = bpy.data.objects[parent]
    ob.parent = par
    ob.matrix_parent_inverse = par.matrix_world.inverted()
    ob["deviceCode"] = PARENT
    return ob


def cleanup():
    n = 0
    for ob in list(bpy.data.objects):
        if ob.name.startswith(PREFIX):
            bpy.data.objects.remove(ob, do_unlink=True)
            n += 1
    print("  cleanup: removed %d old detail objects" % n)


# ==========================================================================
# 左：灰色收料箱组
# 箱体 x0.36~1.14 / y-1.36~-0.74 / z0~0.98，顶盖到 z1.00
# 台阶 z0.99~1.15，立柱 x0.84~1.10 / y-1.24~-0.86 / z0.99~1.66
# 悬臂 x0.58~1.10 / y-1.26~-0.84 / z1.62~1.80
# ==========================================================================
def build_box_group():
    # ---- 正面竖压筋 ×2（凸 6 mm，嵌入前壁 8 mm）----
    b = Builder()
    for cx in (0.475, 1.025):
        b.box((cx - 0.009, -1.366, 0.14), (cx + 0.009, -1.352, 0.90),
              bevel=0.0015, segments=2)
    finish(PREFIX + "box_front_ribs_v", b, M_BOXTOP)

    # ---- 正面横向压筋（z0.88~0.90，跨 x0.42~1.08）----
    b = Builder()
    b.box((0.42, -1.366, 0.878), (1.08, -1.352, 0.902), bevel=0.0015)
    finish(PREFIX + "box_front_rib_top", b, M_BOXTOP)

    # ---- 观察窗：凸框 + 内凹深色玻璃 + 4 颗螺钉 ----
    b = Builder()
    x0, x1, z0, z1 = 0.585, 0.915, 0.330, 0.710
    t = 0.018
    b.box((x0, -1.369, z1 - t), (x1, -1.352, z1), bevel=0.0012)      # 上
    b.box((x0, -1.369, z0), (x1, -1.352, z0 + t), bevel=0.0012)      # 下
    b.box((x0, -1.369, z0 + t), (x0 + t, -1.352, z1 - t), bevel=0.0012)  # 左
    b.box((x1 - t, -1.369, z0 + t), (x1, -1.352, z1 - t), bevel=0.0012)  # 右
    finish(PREFIX + "box_window_frame", b, M_BOXTOP)

    b = Builder()
    b.box((x0 + t - 0.003, -1.3610, z0 + t - 0.003),
          (x1 - t + 0.003, -1.3570, z1 - t + 0.003))
    finish(PREFIX + "box_window_glass", b, M_SCREEN)

    b = Builder()
    for cx in (x0 + 0.008, x1 - 0.008):
        for cz in (z0 + 0.008, z1 - 0.008):
            b.cyl((cx, -1.3705, cz), 0.0065, 0.010, axis="Y", segments=6)
    finish(PREFIX + "box_window_screws", b, M_STEEL)

    # ---- 底部踢脚（三面）+ 橡胶底条 ----
    b = Builder()
    b.box((0.368, -1.366, 0.004), (1.132, -1.352, 0.052), bevel=0.0012)
    b.box((0.352, -1.350, 0.004), (0.368, -0.752, 0.052), bevel=0.0012)
    b.box((1.132, -1.350, 0.004), (1.148, -0.752, 0.052), bevel=0.0012)
    finish(PREFIX + "box_kick_plinth", b, M_DARK2)

    b = Builder()
    b.box((0.40, -1.360, 0.0), (1.10, -1.320, 0.008), bevel=0.001)
    finish(PREFIX + "box_kick_rubber", b, M_RUBBER)

    # ---- 顶盖四边折边（下垂 17 mm）----
    b = Builder()
    b.box((0.340, -1.380, 0.966), (1.160, -1.375, 0.985), bevel=0.0010)
    b.box((0.340, -0.748, 0.966), (1.160, -0.742, 0.985), bevel=0.0010)
    b.box((0.340, -1.375, 0.966), (0.345, -0.742, 0.985), bevel=0.0010)
    b.box((1.155, -1.375, 0.966), (1.160, -0.742, 0.985), bevel=0.0010)
    finish(PREFIX + "box_top_folds", b, M_BOXTOP)

    # ---- 顶面分缝 ----
    b = Builder()
    b.box((0.355, -1.058, 0.998), (1.145, -1.052, 1.0015))
    finish(PREFIX + "box_top_seam", b, M_DARK2)

    # ---- 吊装耳 ×4（L 形，顶部弯板）----
    b = Builder()
    for cx in (0.400, 1.100):
        for cy in (-1.335, -0.765):
            b.box((cx - 0.022, cy - 0.004, 0.994), (cx + 0.022, cy + 0.004, 1.028),
                  bevel=0.0010)
            b.box((cx - 0.022, cy - 0.004, 1.024), (cx + 0.022, cy + 0.020, 1.030),
                  bevel=0.0010)
    finish(PREFIX + "box_lift_ears", b, M_STEEL)

    # ---- 落料口折边（后壁 x0.46~0.66 / z0.64~0.78）----
    b = Builder()
    b.box((0.455, -0.752, 0.632), (0.665, -0.744, 0.646), bevel=0.0010)
    b.box((0.455, -0.752, 0.774), (0.665, -0.744, 0.788), bevel=0.0010)
    b.box((0.455, -0.752, 0.646), (0.468, -0.744, 0.774), bevel=0.0010)
    b.box((0.652, -0.752, 0.646), (0.665, -0.744, 0.774), bevel=0.0010)
    finish(PREFIX + "box_drop_lip", b, M_STEEL)

    # ---- 台阶包边 ----
    b = Builder()
    b.box((0.440, -1.272, 1.000), (0.920, -1.258, 1.108), bevel=0.0012)   # 台阶 1
    b.box((0.470, -1.223, 1.098), (0.810, -1.209, 1.158), bevel=0.0012)   # 台阶 2
    finish(PREFIX + "box_step_trims", b, M_TOP)

    # ---- 踏面防滑纹（台阶 1 露出部分）----
    b = Builder()
    for cy in (-1.240, -1.165, -1.090):
        b.box((0.455, cy - 0.006, 1.097), (0.905, cy + 0.006, 1.1015))
    finish(PREFIX + "box_step_treads", b, M_DARK2)

    # ---- 台阶侧面黄色标识 ----
    b = Builder()
    b.box((0.436, -1.272, 1.020), (0.444, -1.255, 1.062))
    finish(PREFIX + "box_step_label", b, M_YELLOW)

    # ---- 立柱四角角铁（向外包角 L 形，每板向柱内嵌 2 mm）----
    b = Builder()
    ax0, ax1 = 0.840, 1.100
    ay0, ay1 = -1.240, -0.860
    zc0, zc1 = 0.995, 1.658
    leg, th, inset = 0.022, 0.0018, 0.002
    for cx, ox in ((ax0, -1), (ax1, 1)):
        for cy, oy in ((ay0, -1), (ay1, 1)):
            x_out, x_in = cx + ox * leg, cx - ox * inset
            b.box((min(x_out, x_in), cy - th, zc0),
                  (max(x_out, x_in), cy + th, zc1), bevel=0.0008)
            y_out, y_in = cy + oy * leg, cy - oy * inset
            b.box((cx - th, min(y_out, y_in), zc0),
                  (cx + th, max(y_out, y_in), zc1), bevel=0.0008)
    finish(PREFIX + "box_column_angles", b, M_STEEL)

    # ---- 立柱根部垫板 ×4（贴四侧面）----
    b = Builder()
    b.box((0.860, -1.247, 0.998), (1.080, -1.235, 1.052), bevel=0.0010)
    b.box((0.860, -0.865, 0.998), (1.080, -0.853, 1.052), bevel=0.0010)
    b.box((0.833, -1.220, 0.998), (0.845, -0.880, 1.052), bevel=0.0010)
    b.box((1.095, -1.220, 0.998), (1.107, -0.880, 1.052), bevel=0.0010)
    finish(PREFIX + "box_column_gussets", b, M_STEEL)

    # ---- 立柱正面铭牌 + 线缆夹 ----
    b = Builder()
    b.box((0.890, -1.2465, 1.300), (1.040, -1.2370, 1.342))
    finish(PREFIX + "box_column_plate", b, M_PLATE)
    b = Builder()
    b.box((0.892, -1.2470, 1.316), (1.038, -1.2400, 1.326))
    finish(PREFIX + "box_column_plate_bar", b, M_YELLOW)

    b = Builder()
    for cz in (1.190, 1.430):
        b.box((1.098, -1.100, cz - 0.012), (1.112, -1.020, cz + 0.012),
              bevel=0.0010)
    finish(PREFIX + "box_column_clamps", b, M_DARK2)

    # ---- 悬臂端盖 + 节点连接板 + 螺栓 ----
    b = Builder()
    b.box((0.576, -1.258, 1.622), (0.584, -0.842, 1.798), bevel=0.0012)
    finish(PREFIX + "box_arm_endcap", b, M_STEEL)

    b = Builder()
    b.box((0.820, -1.265, 1.600), (1.110, -1.252, 1.632), bevel=0.0010)
    b.box((0.820, -0.848, 1.600), (1.110, -0.835, 1.632), bevel=0.0010)
    finish(PREFIX + "box_arm_gussets", b, M_STEEL)

    b = Builder()
    for cx in (0.858, 0.998):
        for cy in (-1.264, -0.836):
            b.cyl((cx, cy, 1.616), 0.0065, 0.016, axis="Y", segments=6)
    finish(PREFIX + "box_arm_bolts", b, M_STEEL2)

    # ---- 悬臂下线槽（U 形）+ 波纹管 ----
    b = Builder()
    b.box((0.600, -1.126, 1.598), (1.060, -1.034, 1.606), bevel=0.0010)
    b.box((0.600, -1.126, 1.606), (1.060, -1.118, 1.626), bevel=0.0010)
    b.box((0.600, -1.042, 1.606), (1.060, -1.034, 1.626), bevel=0.0010)
    finish(PREFIX + "box_arm_tray", b, M_DARK2)

    b = Builder()
    pts = [(0.610, -1.080, 1.600), (0.610, -1.080, 1.380),
           (0.760, -1.080, 1.330), (0.960, -1.080, 1.330),
           (1.100, -1.080, 1.300)]
    for p, q in zip(pts[:-1], pts[1:]):
        b.rod(p, q, 0.011, segments=10)
    for p in pts[1:-1]:
        b.sphere(p, 0.011, segments=10)
    finish(PREFIX + "box_arm_conduit", b, M_DARK2)

    # ---- 悬臂末端传感器 ----
    b = Builder()
    b.box((0.562, -1.108, 1.660), (0.586, -1.020, 1.712), bevel=0.0012)
    finish(PREFIX + "box_arm_sensor", b, M_PLATE)
    b = Builder()
    b.box((0.560, -1.080, 1.668), (0.564, -1.048, 1.700))
    finish(PREFIX + "box_arm_sensor_lens", b, M_GREEN)

    # ---- 两侧 U 形提手 ----
    for side, sx in (("l", 0.360), ("r", 1.140)):
        b = Builder()
        off = -0.038 if side == "l" else 0.038
        p0 = Vector((sx, -1.250, 0.720))
        p1 = Vector((sx + off, -1.250, 0.720))
        p2 = Vector((sx + off, -1.050, 0.720))
        p3 = Vector((sx, -1.050, 0.720))
        b.rod(p0, p1, 0.008, segments=10)
        b.rod(p1, p2, 0.008, segments=10)
        b.rod(p2, p3, 0.008, segments=10)
        b.sphere(p1, 0.008, segments=10)
        b.sphere(p2, 0.008, segments=10)
        b.cyl((sx - (0.002 if side == "l" else -0.002), -1.250, 0.720),
              0.017, 0.008, axis="X", segments=16)
        b.cyl((sx - (0.002 if side == "l" else -0.002), -1.050, 0.720),
              0.017, 0.008, axis="X", segments=16)
        finish(PREFIX + "box_handle_" + side, b, M_STEEL)

    # ---- 正面铭牌 + 警示标 ----
    b = Builder()
    b.box((0.975, -1.3695, 0.805), (1.105, -1.3580, 0.858))
    finish(PREFIX + "box_nameplate", b, M_PLATE)
    b = Builder()
    b.box((0.980, -1.3700, 0.820), (1.100, -1.3630, 0.832))
    finish(PREFIX + "box_nameplate_bar", b, M_YELLOW)

    b = Builder()
    b.box((0.430, -1.3675, 0.790), (0.510, -1.3580, 0.870))
    finish(PREFIX + "box_warn_label", b, M_YELLOW)
    b = Builder()
    b.box((0.446, -1.3680, 0.818), (0.494, -1.3630, 0.828))
    finish(PREFIX + "box_warn_bar", b, M_PLATE)


# ==========================================================================
# 右：白色双门工作台 + 斜屏
# 框架 x1.52~2.42 / y-1.36~-0.76 / z0.03~0.89
# 门板 x1.57~1.96 / 2.00~2.39，y-1.37~-1.35，z0.08~0.87
# 台面 x1.50~2.44 / y-1.34~-0.78 / z0.88~0.93
# ==========================================================================
def build_bench_group():
    # ---- 门缝深色底衬（两扇）----
    b = Builder()
    b.box((1.565, -1.3745, 0.074), (1.957, -1.3680, 0.874))
    b.box((1.999, -1.3745, 0.074), (2.395, -1.3680, 0.874))
    finish(PREFIX + "bench_door_seam", b, M_BLACK)

    # ---- 凸面门板（内缩 5 mm，四周露缝）----
    b = Builder()
    b.box((1.571, -1.3825, 0.081), (1.951, -1.3660, 0.867),
          bevel=0.0015, segments=2)
    b.box((2.005, -1.3825, 0.081), (2.385, -1.3660, 0.867),
          bevel=0.0015, segments=2)
    finish(PREFIX + "bench_doors", b, M_BENCHD)

    # ---- 门板水平压槽（每扇一道）----
    b = Builder()
    b.box((1.590, -1.3835, 0.512), (1.932, -1.3800, 0.522))
    b.box((2.024, -1.3835, 0.512), (2.366, -1.3800, 0.522))
    finish(PREFIX + "bench_door_grooves", b, M_DARK2)

    # ---- 中央锁柱 + 锁芯 ----
    b = Builder()
    b.box((1.956, -1.3790, 0.075), (2.004, -1.3680, 0.873),
          bevel=0.0012)
    finish(PREFIX + "bench_center_post", b, M_DARK2)
    b = Builder()
    for cz in (0.560, 0.300):
        b.cyl((1.980, -1.3815, cz), 0.013, 0.010, axis="Y", segments=18)
    finish(PREFIX + "bench_locks", b, M_STEEL2)

    # ---- 铰链 ×6（左门 3、右门 3）----
    b = Builder()
    for cx, sx in ((1.571, -1), (2.385, 1)):
        for cz in (0.180, 0.480, 0.780):
            # 门侧叶片
            b.box((cx - 0.009, -1.3865, cz - 0.033),
                  (cx + 0.009, -1.3805, cz + 0.033), bevel=0.0008)
            # 柜侧叶片（嵌入框架 3 mm）
            x_in = cx + sx * 0.020
            b.box((min(x_in, cx), -1.3740, cz - 0.033),
                  (max(x_in, cx), -1.3570, cz + 0.033), bevel=0.0008)
            # 轴
            b.cyl((cx, -1.3810, cz), 0.0045, 0.078, axis="Z", segments=10)
    finish(PREFIX + "bench_hinges", b, M_STEEL)

    # ---- U 形立式拉手 ×2 ----
    b = Builder()
    for cx in (1.928, 2.028):
        y0, y1 = -1.382, -1.408
        p0 = Vector((cx, y0, 0.305))
        p1 = Vector((cx, y1, 0.305))
        p2 = Vector((cx, y1, 0.615))
        p3 = Vector((cx, y0, 0.615))
        b.rod(p0, p1, 0.009, segments=10)
        b.rod(p1, p2, 0.009, segments=10)
        b.rod(p2, p3, 0.009, segments=10)
        b.sphere(p1, 0.009, segments=10)
        b.sphere(p2, 0.009, segments=10)
        b.cyl((cx, -1.3805, 0.305), 0.016, 0.007, axis="Y", segments=14)
        b.cyl((cx, -1.3805, 0.615), 0.016, 0.007, axis="Y", segments=14)
    finish(PREFIX + "bench_handles", b, M_STEEL)

    # ---- 三面踢脚 ----
    b = Builder()
    b.box((1.540, -1.3655, 0.004), (2.400, -1.3520, 0.056), bevel=0.0012)
    b.box((1.514, -1.356, 0.004), (1.528, -0.770, 0.056), bevel=0.0012)
    b.box((2.412, -1.356, 0.004), (2.426, -0.770, 0.056), bevel=0.0012)
    finish(PREFIX + "bench_kick_plinth", b, M_DARK2)

    # ---- 可调地脚 ×4 ----
    b = Builder()
    for cx in (1.540, 2.400):
        for cy in (-1.340, -0.780):
            b.cyl((cx, cy, 0.004), 0.015, 0.008, axis="Z", segments=18)   # 底盘
            b.cyl((cx, cy, 0.030), 0.011, 0.048, axis="Z", segments=12)   # 螺杆
            b.cyl((cx, cy, 0.026), 0.006, 0.006, axis="Z", segments=6)    # 六角
            b.cyl((cx, cy, 0.038), 0.017, 0.008, axis="Z", segments=12)   # 锁母
    finish(PREFIX + "bench_feet", b, M_STEEL2)

    # ---- 右侧散热百叶 ----
    b = Builder()
    b.box((2.4260, -1.262, 0.280), (2.4330, -0.938, 0.770))
    finish(PREFIX + "bench_louver_recess", b, M_DARK2)
    b = Builder()
    for i in range(6):
        cz = 0.320 + i * 0.070
        b.box((2.4300, -1.250, cz), (2.4395, -0.950, cz + 0.030), bevel=0.0010)
    finish(PREFIX + "bench_louver_slats", b, M_TOP)

    # ---- 背部格兰 + 波纹管 ----
    b = Builder()
    for cx in (1.690, 1.890):
        b.cyl((cx, -0.7740, 0.560), 0.012, 0.016, axis="Y", segments=16)
    finish(PREFIX + "bench_back_glands", b, M_DARK2)
    b = Builder()
    for cx in (1.690, 1.890):
        pts = [(cx, -0.778, 0.555), (cx, -0.780, 0.470),
               (cx, -0.780, 0.180), (cx + 0.090, -0.780, 0.090)]
        for p, q in zip(pts[:-1], pts[1:]):
            b.rod(p, q, 0.009, segments=8)
        for p in pts[1:-1]:
            b.sphere(p, 0.009, segments=8)
    finish(PREFIX + "bench_back_conduit", b, M_DARK2)

    # ---- 台面前挡边 / 后挡水 / 下折边 ----
    b = Builder()
    b.box((1.518, -1.3455, 0.905), (2.422, -1.3335, 0.938),
          bevel=0.0015, segments=2)
    finish(PREFIX + "bench_top_edge_front", b, M_WHITE)
    b = Builder()
    b.box((1.518, -0.7860, 0.905), (2.422, -0.7750, 0.940),
          bevel=0.0015, segments=2)
    finish(PREFIX + "bench_top_edge_back", b, M_WHITE)
    b = Builder()
    b.box((1.496, -1.342, 0.874), (2.444, -0.778, 0.884), bevel=0.0010)
    finish(PREFIX + "bench_top_fold", b, M_TOP)

    # ---- 斜屏玻璃（内缩 10 mm，贴屏面 2 mm）----
    c = SCREEN_C + SCREEN_N * 0.002
    b = Builder()
    b.box_rotx(c, (0.438, 0.004, 0.488), -math.degrees(TH), bevel=0.0008)
    finish(PREFIX + "bench_screen_glass", b, M_BLACK)

    # ---- 屏幕品牌条（贴在玻璃上）----
    c = SCREEN_C + SCREEN_U * 0.232 + SCREEN_N * 0.005
    b = Builder()
    b.box_rotx(c, (0.300, 0.006, 0.026), -math.degrees(TH), bevel=0.0008)
    finish(PREFIX + "bench_screen_brand", b, M_DARK2)
    c = SCREEN_C + SCREEN_U * 0.232 + SCREEN_N * 0.0085
    b = Builder()
    b.box_rotx(c, (0.120, 0.003, 0.008), -math.degrees(TH))
    finish(PREFIX + "bench_screen_brand_bar", b, M_YELLOW)

    # ---- 屏幕后盖 ----
    c = SCREEN_C - SCREEN_N * 0.026
    b = Builder()
    b.box_rotx(c, (0.402, 0.050, 0.478), -math.degrees(TH), bevel=0.0015)
    finish(PREFIX + "bench_screen_rear", b, M_DARK2)

    # ---- 按钮站：条 + 急停 + 2 绿钮 + 钥匙 ----
    bar_c = SCREEN_C - SCREEN_U * 0.292 + SCREEN_N * 0.010
    b = Builder()
    b.box_rotx(bar_c, (0.350, 0.014, 0.038), -math.degrees(TH), bevel=0.0010)
    finish(PREFIX + "bench_button_bar", b, M_BLACK)

    def npos(lx, dlz=0.0, dn=0.0):
        return (SCREEN_C + Vector((lx, 0, 0)) + SCREEN_U * dlz + SCREEN_N * dn)

    b = Builder()
    p = npos(-0.118, -0.292, 0.014)
    b.rod(p - SCREEN_N * 0.004, p + SCREEN_N * 0.010, 0.016, segments=18)
    finish(PREFIX + "bench_estop_base", b, M_YELLOW)
    b = Builder()
    b.rod(p + SCREEN_N * 0.008, p + SCREEN_N * 0.018, 0.006, segments=14)
    b.rod(p + SCREEN_N * 0.016, p + SCREEN_N * 0.024, 0.014, segments=18)
    finish(PREFIX + "bench_estop", b, M_RED)

    b = Builder()
    for lx in (-0.030, 0.040):
        p = npos(lx, -0.292, 0.014)
        b.rod(p - SCREEN_N * 0.003, p + SCREEN_N * 0.006, 0.0085, segments=14)
    finish(PREFIX + "bench_buttons", b, M_GREEN)

    b = Builder()
    p = npos(0.116, -0.292, 0.014)
    b.rod(p - SCREEN_N * 0.003, p + SCREEN_N * 0.007, 0.010, segments=14)
    b.box_rotx(tuple(p + SCREEN_N * 0.0075), (0.003, 0.004, 0.010),
               -math.degrees(TH))
    finish(PREFIX + "bench_key_switch", b, M_STEEL2)

    # ---- 屏幕线缆：屏底 -> 台面 -> 背板格兰 ----
    b = Builder()
    pts = [tuple(npos(0.0, -0.288, 0.010)),
           (1.970, -1.250, 0.940),
           (1.970, -1.000, 0.940),
           (1.970, -0.800, 0.935),
           (1.970, -0.802, 0.560),
           (1.970, -0.779, 0.558)]
    for p, q in zip(pts[:-1], pts[1:]):
        b.rod(p, q, 0.008, segments=8)
    for p in pts[1:-1]:
        b.sphere(p, 0.008, segments=8)
    finish(PREFIX + "bench_screen_cable", b, M_DARK2)

    # ---- 铭牌（右门右上角）----
    b = Builder()
    b.box((2.270, -1.3845, 0.782), (2.372, -1.3805, 0.828))
    finish(PREFIX + "bench_nameplate", b, M_PLATE)
    b = Builder()
    b.box((2.274, -1.3850, 0.788), (2.368, -1.3815, 0.808))
    finish(PREFIX + "bench_nameplate_bar", b, M_YELLOW)


def main():
    print("=== refine VISION station: %d objects before ===" % len(bpy.data.objects))
    cleanup()
    build_box_group()
    build_bench_group()
    n = sum(1 for o in bpy.data.objects if o.name.startswith(PREFIX))
    tris = sum(len(o.data.polygons) for o in bpy.data.objects
               if o.name.startswith(PREFIX) and o.type == "MESH")
    print("=== done: %d detail objects, %d faces, scene total %d objects / %d mesh ==="
          % (n, tris, len(bpy.data.objects),
             sum(1 for o in bpy.data.objects if o.type == "MESH")))


if __name__ == "__main__":
    main()
