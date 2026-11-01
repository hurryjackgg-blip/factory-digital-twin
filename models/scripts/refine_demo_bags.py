"""refine_demo_bags.py —— 把演示包装袋从 8 顶点方盒升级为立式袋形态。

目标（用户口径：对此工件进行精细化建模，减少乐高感）：
  DEMO_bag_0 / DEMO_bag_1 及其子件
    - 主袋身：圆角轮廓 + 底部收窄 + 顶部收口 + 两道横向折痕
    - 袋口：顶部做开口凹槽（前后膜片 + 深色内衬）
    - 标签：圆角卡片 + 白色描边（双材质槽）
    - 底封 / 顶封：端部圆角 + 上下压纹锯齿边

硬约束：
  - 不改变对象名、父子关系、对象变换、任何动画关键帧；
  - 不改共享材质定义，只调整对象自身的材质槽；
  - 外廓仍控制在 0.070 x 0.030 x 0.180 m 内（顶封/底封仍在原位）；
  - 幂等：重复运行只重建网格数据。

在活场景中运行（Blender 5.2.2）：
  exec(compile(open(r"C:\\dev\\chizhouxueyuan25jike2ban2\\models\\scripts\\refine_demo_bags.py",
                    encoding="utf-8").read(), "refine_demo_bags.py", "exec"))
"""

import math

import bmesh
import bpy
from mathutils import Vector

# ---------------------------------------------------------------- materials
MAT_WHITE = bpy.data.materials.get("mat_e9eae7_0.10_0.50_1.00")
MAT_BLUE = bpy.data.materials.get("mat_2a5fa8_0.15_0.45_1.00")
MAT_DARK = bpy.data.materials.get("mat_16191c_0.30_0.55_1.00")
for _m in (MAT_WHITE, MAT_BLUE, MAT_DARK):
    if _m is None:
        raise RuntimeError("缺少材质: %s" % _m)

# 封边压合带材质（浅灰白，与 bag 共享的白色区分开；幂等创建）
SEAM_MAT_NAME = "mat_cfd1c7_0.05_0.55_1.00"
MAT_SEAM = bpy.data.materials.get(SEAM_MAT_NAME)
if MAT_SEAM is None:
    MAT_SEAM = bpy.data.materials.new(SEAM_MAT_NAME)
    MAT_SEAM.use_nodes = True
    _bsdf = next(n for n in MAT_SEAM.node_tree.nodes
                 if n.bl_idname == "ShaderNodeBsdfPrincipled")
    for _s in _bsdf.inputs:
        if _s.identifier == "Base Color":
            _s.default_value = (0.775, 0.795, 0.745, 1.0)
        elif _s.identifier == "Metallic":
            _s.default_value = 0.05
        elif _s.identifier == "Roughness":
            _s.default_value = 0.55
        elif _s.identifier == "Alpha":
            _s.default_value = 1.0
    MAT_SEAM.diffuse_color = (0.775, 0.795, 0.745, 1.0)
    MAT_SEAM.metallic = 0.05
    MAT_SEAM.roughness = 0.55

# 袋身外廓（局部坐标，对象原点在袋子中心）
# (z, width_x, depth_y, corner_radius)
BAG_LEVELS = [
    (-0.0900, 0.0635, 0.0170, 0.0032),
    (-0.0865, 0.0665, 0.0210, 0.0038),
    (-0.0780, 0.0682, 0.0250, 0.0045),
    (-0.0650, 0.0692, 0.0280, 0.0050),
    (-0.0500, 0.0698, 0.0298, 0.0054),
    (-0.0330, 0.0700, 0.0309, 0.0057),   # 折痕凸起
    (-0.0180, 0.0700, 0.0303, 0.0057),
    (0.0000, 0.0700, 0.0310, 0.0059),
    (0.0180, 0.0700, 0.0303, 0.0057),
    (0.0330, 0.0700, 0.0309, 0.0057),    # 折痕凸起
    (0.0480, 0.0699, 0.0290, 0.0053),
    (0.0600, 0.0696, 0.0256, 0.0048),
    (0.0690, 0.0693, 0.0205, 0.0041),
    (0.0760, 0.0691, 0.0155, 0.0033),
    (0.0820, 0.0693, 0.0115, 0.0026),
    (0.0870, 0.0697, 0.0092, 0.0019),
    (0.0900, 0.0700, 0.0085, 0.0016),
]

# 袋口内圈（顶部开口）
MOUTH_A = (0.0696, 0.0070, 0.0016, 0.0884)   # 顶面白环 -> 内壁起点
MOUTH_B = (0.0696, 0.0018, 0.0008, 0.0860)   # 内壁终点（深色缝隙，口深 2.4 mm；封口后被顶封条盖住）


def rounded_rect_pts(w, h, r, seg=4):
    """x-y 平面上的圆角矩形点环（逆时针），含左右两侧中点（共 4*seg+2 点）。"""
    r = min(r, w * 0.49, h * 0.49)
    hx, hy = w * 0.5 - r, h * 0.5 - r
    pts = []
    corners = [
        (hx, -hy, -90.0),   # 右下
        (hx, hy, 0.0),      # 右上
        (-hx, hy, 90.0),    # 左上
        (-hx, -hy, 180.0),  # 左下
    ]
    for idx, (cx, cy, a0) in enumerate(corners):
        for i in range(seg):
            a = math.radians(a0 + 90.0 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        if idx == 0:
            pts.append((w * 0.5, 0.0))       # 右侧中点
        if idx == 2:
            pts.append((-w * 0.5, 0.0))      # 左侧中点
    return pts


def _ring(bm, pts2d, z):
    return [bm.verts.new((x, y, z)) for x, y in pts2d]


def _bridge(bm, ring_a, ring_b, mat=0, smooth=True):
    n = len(ring_a)
    for i in range(n):
        v1, v2 = ring_a[i], ring_a[(i + 1) % n]
        v3, v4 = ring_b[(i + 1) % n], ring_b[i]
        f = bm.faces.new((v1, v2, v3, v4))
        f.material_index = mat
        f.smooth = smooth


def build_bag_body():
    """立式袋主体：圆角轮廓 + 顶部开口凹槽。返回 bmesh。"""
    bm = bmesh.new()

    rings = []
    for z, w, d, r in BAG_LEVELS:
        rings.append(_ring(bm, rounded_rect_pts(w, d, r, seg=4), z))

    for ra, rb in zip(rings, rings[1:]):
        _bridge(bm, ra, rb, mat=0, smooth=True)

    # 底部封闭
    f = bm.faces.new(list(reversed(rings[0])))
    f.material_index = 0
    f.smooth = True

    # 顶部开口：外圈 -> A（白色顶面）-> B（深色内壁）-> 中央缝隙
    wa, da, ra_, za = MOUTH_A
    wb, db, rb_, zb = MOUTH_B
    ring_a = _ring(bm, rounded_rect_pts(wa, da, ra_, seg=4), za)
    ring_b = _ring(bm, rounded_rect_pts(wb, db, rb_, seg=4), zb)
    _bridge(bm, rings[-1], ring_a, mat=0, smooth=True)
    _bridge(bm, ring_a, ring_b, mat=1, smooth=False)

    f = bm.faces.new(ring_b)
    f.material_index = 1
    f.smooth = False

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def build_label(sign):
    """标签：白底圆角卡片 + 蓝色圆角贴片。sign=+1 正面(+y)，-1 背面(-y)。"""
    bm = bmesh.new()

    def plate(w, h, r, y0, y1, mat, smooth=False):
        pts = rounded_rect_pts(w, h, r, seg=4)
        ra = [bm.verts.new((x, y0, z)) for x, z in pts]
        rb = [bm.verts.new((x, y1, z)) for x, z in pts]
        _bridge(bm, ra, rb, mat=mat, smooth=smooth)
        fa = bm.faces.new(list(reversed(ra)))
        fb = bm.faces.new(rb)
        fa.material_index = mat
        fb.material_index = mat
        fa.smooth = smooth
        fb.smooth = smooth

    # 白色底板（槽 1）
    t0 = 0.0013
    plate(0.0520, 0.0420, 0.0042, -sign * t0, sign * t0, mat=1)
    # 蓝色面片（槽 0），贴在外表面
    t1 = 0.0011
    plate(0.0476, 0.0376, 0.0034, sign * t0, sign * (t0 + t1), mat=0)

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def build_seam():
    """封边条：端部圆角 + 上下压纹锯齿边。局部中心在对象原点。"""
    bm = bmesh.new()

    half_w = 0.0350
    y_half0 = 0.0032
    z_half0 = 0.0036
    rr = 0.0026          # 端部圆角半径
    amp = 0.00028        # 压纹深度
    period = 0.0060      # 压纹节距

    nseg = 26
    xs = [-half_w + 2.0 * half_w * i / nseg for i in range(nseg + 1)]

    rings = []
    for x in xs:
        ax = abs(x)
        if ax > half_w - rr:
            t = min(1.0, (ax - (half_w - rr)) / rr)
            f = math.sqrt(max(0.0, 1.0 - t * t))
            f = max(f, 0.06)
        else:
            f = 1.0
        y_half = y_half0 * f
        z_half = z_half0 * f
        press = 0.0
        if f > 0.5:
            press = 0.5 + 0.5 * math.cos(2.0 * math.pi * x / period)
            press = press ** 1.4
        z_top = z_half - amp * press
        z_bot = -z_half + amp * press * 0.55
        pts = [
            (x, y_half, z_bot),
            (x, y_half, z_top),
            (x, -y_half, z_top),
            (x, -y_half, z_bot),
        ]
        rings.append([bm.verts.new(p) for p in pts])

    for ra, rb in zip(rings, rings[1:]):
        _bridge(bm, ra, rb, mat=0, smooth=False)

    for cap, rev in ((rings[0], True), (rings[-1], False)):
        try:
            f = bm.faces.new(list(reversed(cap)) if rev else cap)
            f.material_index = 0
            f.smooth = False
        except ValueError:
            pass

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def replace_mesh(obj, bm, materials):
    """把 bm 写进 obj.data，保留 mesh 数据块名称，重设材质槽。"""
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    me = obj.data
    name = me.name
    # 必须先建立材质槽再写网格：materials.clear() 会把已有面的 material_index 归零
    me.materials.clear()
    for m in materials:
        me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    me.name = name
    me.update()


def main():
    sc = bpy.context.scene
    f0 = sc.frame_current
    if bpy.context.screen and bpy.context.screen.is_animation_playing:
        bpy.ops.screen.animation_cancel(restore_frame=False)

    changed = []
    for idx in (0, 1):
        bag = bpy.data.objects.get("DEMO_bag_%d" % idx)
        if bag is None:
            print("!! 缺少 DEMO_bag_%d" % idx)
            continue

        replace_mesh(bag, build_bag_body(), [MAT_WHITE, MAT_DARK])

        for side, suffix in ((1, ""), (-1, "_back")):
            lab = bpy.data.objects.get("DEMO_bag_label%s_%d" % (suffix, idx))
            if lab is not None:
                replace_mesh(lab, build_label(side), [MAT_BLUE, MAT_WHITE])
            else:
                print("!! 缺少标签 DEMO_bag_label%s_%d" % (suffix, idx))

        for child in ("DEMO_bag_seam_%d", "DEMO_bag_top_seam_%d"):
            nm = child % idx
            o = bpy.data.objects.get(nm)
            if o is not None:
                replace_mesh(o, build_seam(), [MAT_SEAM])
            else:
                print("!! 缺少封边 %s" % nm)

        changed.append(bag.name)

    # 自检输出
    print("### 精细化完成:", changed)
    for idx in (0, 1):
        bag = bpy.data.objects.get("DEMO_bag_%d" % idx)
        if not bag:
            continue
        mw = bag.matrix_world
        pts = [mw @ Vector(c) for c in bag.bound_box]
        mn = [min(p[i] for p in pts) for i in range(3)]
        mx = [max(p[i] for p in pts) for i in range(3)]
        print("  %s verts=%d polys=%d mats=%s" % (
            bag.name, len(bag.data.vertices), len(bag.data.polygons),
            [m.name if m else None for m in bag.data.materials]))
        print("     wbbox=%s..%s" % (tuple(round(v, 4) for v in mn),
                                     tuple(round(v, 4) for v in mx)))

    sc.frame_set(f0)
    bpy.context.view_layer.update()


main()
