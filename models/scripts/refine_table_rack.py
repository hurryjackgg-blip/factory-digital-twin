# -*- coding: utf-8 -*-
"""TABLE_001 成品收料台（产线最后这个架子）精细化，去乐高感。

用户口径（2026-11-01 第十三轮）：
    「对最后这个架子进行精细化建模，减少乐高感」

实测基线（活场景，Blender 5.2.2）：
- 根：TABLE_001（x7.05~8.62 / y-0.52~0.27 / z0~1.57）；
  `metal_c2c6cb` = 4 根 40×40 立柱 + 12 根 35×35 横梁，全部是 22 面方管；
  `metal_b5c2c6` = 地脚板/皮带托架/下托板/导边/中层板/端挡/灯杆；
  `painted_e9eae7` = 白色控制箱 + 顶层 30 mm 厚存放板；
  `painted_e3b341` = 2 根 30×30 黄色护栏 + 警示牌 + 黄色端挡；
  `rubber_1c1e20` = 4 个 60×60 地脚垫。

本脚本（幂等，可复跑）：
1. `metal_c2c6cb` 原位重建为**四面 T 型槽铝挤压型材**（立柱 40、横梁 35，
   带倒角 + 槽腔深色），保留全部原 bbox；顶部加黑色塑料端盖；
   —— 这是去乐高感的主体，方管换成真实型材截面。
2. `metal_b5c2c6` 原位重建：
   - 4 组可调地脚（橡胶垫 + 钢底板 + 螺纹杆 + 六角锁母）；
   - 下托板 / 中层板改为 3 mm 折边托盘 + 下翻边 + 加强筋 + 压筋；
   - 6 组折弯皮带托架（带橡胶垫，托住 belt）；
   - 2 条连续皮带导边（折边，取代 8 个乐高小方块）；
   - 端挡、状态灯立柱、灯座法兰。
3. `rubber_1c1e20` 重建为 4 个地脚垫 + 6 条皮带耐磨垫。
4. `painted_e9eae7` 原位重建：
   - 顶层存放板改为 3 mm 折边托盘（30 mm 裙边 + 加强筋 + 压筋）；
   - 控制箱改为倒角箱体 + 内凹门板（门缝/暗色背衬）+ 门铰链/锁扣/
     按钮底板/屏幕边框/黄色铭牌 + 电缆格兰。
5. `painted_e3b341` 删除 2 根旧护栏，新建倒角护栏（`detail_tb_guard_rail`）
   + 端部夹块 + 中部立柱。
6. 紧固件：20 颗框架内六角螺栓（+深色六角窝）、导边/托架/夹块螺栓、
   台板铆钉。
7. 线缆：控制箱底部格兰 → 沿左前腿下行线管 → 地面法兰，3 个抱箍。

不保存 .blend、不导出 GLB、不动 PRESS_001。
"""
import bpy
import bmesh
import math
from mathutils import Matrix, Vector

ROOT = "TABLE_001"
PREFIX = "TABLE_001__detail_tb_"

M_FRAME = "mat_c2c6cb_0.85_0.34_1.00"     # 铝型材
M_STEEL = "mat_b5c2c6_0.80_0.25_1.00"     # 钣金/钢件
M_DECK = "mat_899095_0.25_0.55_1.00"      # 台板拉丝不锈钢（本轮新增，比型材深一档）
M_DARK = "mat_1e2226_0.55_0.38_1.00"      # 槽腔
M_TRIM = "mat_16191c_0.30_0.55_1.00"      # 黑色塑料/橡胶件
M_RUBBER = "mat_1c1e20_0.05_0.72_1.00"    # 橡胶
M_WHITE = "mat_e9eae7_0.10_0.50_1.00"     # 白漆
M_YELLOW = "mat_e3b341_0.10_0.55_1.00"    # 黄色

LEGS = [(7.10, 0.00), (8.60, 0.00), (7.10, -0.50), (8.60, -0.50)]
LEVELS = [(0.6825, 0.7175), (1.1325, 1.1675), (1.5225, 1.5575)]
BELT_SUPPORTS = [7.16 + 0.26 * i for i in range(6)]   # 7.16..8.46


# --------------------------------------------------------------------------
# 基础
# --------------------------------------------------------------------------
def get_mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        raise RuntimeError("缺少材质 %s" % name)
    return m


def ensure_deck_material():
    """台板用拉丝不锈钢：中灰基色，metallic 0.25 / roughness 0.55。"""
    m = bpy.data.materials.get(M_DECK)
    if m is not None:
        return m
    m = get_mat(M_STEEL).copy()
    m.name = M_DECK
    if m.use_nodes:
        for nd in m.node_tree.nodes:
            if nd.bl_idname == "ShaderNodeBsdfPrincipled":
                try:
                    nd.inputs["Base Color"].default_value = (0.250, 0.280, 0.300, 1.0)
                    nd.inputs["Metallic"].default_value = 0.25
                    nd.inputs["Roughness"].default_value = 0.55
                except Exception:
                    pass
    return m


def axis_quat(axis):
    d = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}[axis]
    return d.to_track_quat("Z", "Y").to_matrix().to_4x4()


class Builder:
    def __init__(self):
        self.bm = bmesh.new()

    def box(self, lo, hi, bevel=0.0, segments=2):
        bm = self.bm
        ret = bmesh.ops.create_cube(bm, size=1.0)
        verts = ret["verts"]
        dx, dy, dz = hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]
        cx, cy, cz = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2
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

    def cyl(self, center, radius, depth, axis="Z", segments=24, bevel=0.0):
        bm = self.bm
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                                    segments=segments, radius1=radius,
                                    radius2=radius, depth=depth)
        verts = ret["verts"]
        rot = Matrix.Identity(4)
        if axis == "X":
            rot = Matrix.Rotation(math.radians(90.0), 4, "Y")
        elif axis == "Y":
            rot = Matrix.Rotation(math.radians(-90.0), 4, "X")
        bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ rot, verts=verts)
        if bevel > 0.0:
            edges = set()
            for v in verts:
                for e in v.link_edges:
                    edges.add(e)
            bmesh.ops.bevel(bm, geom=list(edges), offset=bevel, segments=2,
                            affect="EDGES", clamp_overlap=True, profile=0.5)
        return self

    def cone(self, center, r_big, r_small, depth, axis="Z", segments=12):
        """沿 axis 的圆台；-axis 端为 r_big，+axis 端为 r_small。"""
        bm = self.bm
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                                    segments=segments, radius1=r_big,
                                    radius2=r_small, depth=depth)
        verts = ret["verts"]
        rot = Matrix.Identity(4)
        if axis == "X":
            rot = Matrix.Rotation(math.radians(90.0), 4, "Y")
        elif axis == "Y":
            rot = Matrix.Rotation(math.radians(-90.0), 4, "X")
        bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ rot, verts=verts)
        return self

    def hex_nut(self, center, radius, depth, axis="Z"):
        return self.cyl(center, radius, depth, axis=axis, segments=6)


def bm_to_object(name, bm, mat_names, parent=ROOT):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for mn in mat_names:
        me.materials.append(get_mat(mn))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    par = bpy.data.objects[parent]
    ob.parent = par
    ob.matrix_parent_inverse = par.matrix_world.inverted()
    ob["deviceCode"] = parent
    return ob


def replace_mesh(ob, bm, mat_names):
    """原位替换对象网格；原网格另存为 TB_ORIG_* 数据块（不进场景）。"""
    bname = "TB_ORIG_" + ob.name
    if bname not in bpy.data.meshes:
        cp = ob.data.copy()
        cp.name = bname
        cp.use_fake_user = True
    old = ob.data
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(ob.name + "_refined")
    bm.to_mesh(me)
    bm.free()
    for mn in mat_names:
        me.materials.append(get_mat(mn))
    ob.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    print("  replaced mesh:", ob.name, "faces", len(me.polygons), "verts", len(me.vertices))


# --------------------------------------------------------------------------
# 1. T 型槽铝型材
# --------------------------------------------------------------------------
def profile_points(a, ch, so, hu, d1, d2):
    """单侧截面点（+X 面），含槽口/倒角；flags[i] 表示点 i->i+1 属槽腔。"""
    pts = [
        (a, -a + ch),
        (a, -so),
        (a - d1, -so),
        (a - d1, -hu),
        (a - d2, -hu),
        (a - d2, hu),
        (a - d1, hu),
        (a - d1, so),
        (a, so),
        (a, a - ch),
    ]
    flags = [False, False, True, True, True, True, True, False, False, False]
    out_p, out_f = [], []
    for k in range(4):
        for (x, y), f in zip(pts, flags):
            for _ in range(k):
                x, y = -y, x
            out_p.append((x, y))
            out_f.append(f)
    return out_p, out_f


def add_profile(bm, bbox):
    x0, x1, y0, y1, z0, z1 = bbox
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    dims = [dx, dy, dz]
    ai = max(range(3), key=lambda i: dims[i])
    axis = "XYZ"[ai]
    length = dims[ai]
    cross = [d for i, d in enumerate(dims) if i != ai]
    if abs(cross[0] - cross[1]) > 1e-5:
        raise RuntimeError("型材截面不是方形: %s" % (bbox,))
    cross = cross[0]
    if abs(cross - 0.040) < 0.002:
        a, ch, so, hu, d1, d2 = 0.0200, 0.0015, 0.0038, 0.0055, 0.0020, 0.0088
    elif abs(cross - 0.035) < 0.002:
        a, ch, so, hu, d1, d2 = 0.0175, 0.0012, 0.0032, 0.0048, 0.0018, 0.0078
    else:
        raise RuntimeError("未知型材截面 %.4f" % cross)

    pts, flags = profile_points(a, ch, so, hu, d1, d2)
    n = len(pts)
    lo = [bm.verts.new((x, y, -length / 2)) for (x, y) in pts]
    hi = [bm.verts.new((x, y, length / 2)) for (x, y) in pts]
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        f.material_index = 1 if flags[i] else 0
    cap0 = bm.faces.new(tuple(reversed(lo)))
    cap1 = bm.faces.new(tuple(hi))
    cap0.material_index = 0
    cap1.material_index = 0

    center = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    m = Matrix.Translation(center) @ axis_quat(axis)
    bmesh.ops.transform(bm, matrix=m, verts=lo + hi)


def build_frame():
    print("[1] T-slot aluminium frame")
    bm = bmesh.new()
    boxes = []
    for cx, cy in LEGS:
        boxes.append((cx - 0.020, cx + 0.020, cy - 0.020, cy + 0.020, 0.020, 1.570))
    for z0, z1 in LEVELS:
        boxes.append((7.100, 8.600, -0.0175, 0.0175, z0, z1))     # 长梁 y=0
        boxes.append((7.100, 8.600, -0.5175, -0.4825, z0, z1))    # 长梁 y=-0.5
        boxes.append((7.0825, 7.1175, -0.500, 0.000, z0, z1))     # 短梁 x=7.1
        boxes.append((8.5825, 8.6175, -0.500, 0.000, z0, z1))     # 短梁 x=8.6
    for bb in boxes:
        add_profile(bm, bb)
    # 截面端盖是 40 边凹多边形：三角化，保证渲染 / BVH / 导出三角化一致
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    print("  profiles:", len(boxes))
    replace_mesh(bpy.data.objects["TABLE_001__metal_c2c6cb"], bm, [M_FRAME, M_DARK])


# --------------------------------------------------------------------------
# 2. 钢件：地脚 / 托板 / 托架 / 导边 / 中层板 / 端挡 / 灯柱
# --------------------------------------------------------------------------
def build_steel():
    print("[2] steel parts")
    b = Builder()

    # ---- 可调地脚（橡胶垫在 rubber 对象）
    for cx, cy in LEGS:
        b.cyl((cx, cy, 0.0050), 0.029, 0.0080, "Z", 32)        # 底板 z0.001..0.009
        b.cyl((cx, cy, 0.0090), 0.017, 0.0030, "Z", 32)        # 垫圈 z0.0075..0.0105
        b.cyl((cx, cy, 0.0093), 0.014, 0.0065, "Z", 24)        # 凸台 z0.006..0.0125
        b.cyl((cx, cy, 0.0330), 0.0075, 0.0540, "Z", 16)       # 螺纹杆 z0.006..0.060
        b.hex_nut((cx, cy, 0.0143), 0.016, 0.0105, "Z")        # 锁母 z0.009..0.0195

    # ---- 6 组折弯皮带托架 + 耐磨垫（垫在 rubber）
    for cx in BELT_SUPPORTS:
        b.box((cx - 0.030, -0.280, 0.7440), (cx + 0.030, -0.120, 0.7465), 0.0005, 2)
        b.box((cx - 0.030, -0.280, 0.7000), (cx - 0.027, -0.120, 0.7465), 0.0005, 2)
        b.box((cx + 0.027, -0.280, 0.7000), (cx + 0.030, -0.120, 0.7465), 0.0005, 2)

    # ---- 连续皮带导边（取代 8 个方块），折边 18 mm 压向皮带
    for (ya, yb, fa, fb) in [(-0.290, -0.270, -0.289, -0.270),
                             (-0.130, -0.110, -0.130, -0.111)]:
        b.box((7.100, ya, 0.7385), (8.600, yb, 0.7650), 0.0006, 2)
        b.box((7.100, fa, 0.7630), (8.600, fb, 0.7650), 0.0005, 2)

    # ---- 端挡 / 状态灯立柱
    b.box((8.585, -0.500, 0.7800), (8.615, 0.000, 0.8200), 0.0010, 2)
    b.box((7.1486, 0.108, 1.1700), (7.1714, 0.132, 1.4200), 0.0005, 2)

    # ---- 状态灯立柱底座法兰（坐在控制箱顶 z1.175）
    b.cyl((7.160, 0.120, 1.1755), 0.023, 0.0110, "Z", 24, bevel=0.0008)

    replace_mesh(bpy.data.objects["TABLE_001__metal_b5c2c6"], b.bm, [M_STEEL])


# --------------------------------------------------------------------------
# 2b. 台板（独立对象 + 哑光不锈钢）：下托板 / 中层存放板
# --------------------------------------------------------------------------
def build_decks():
    print("[2b] sheet-metal decks")
    ensure_deck_material()
    b = Builder()

    # ---- 下托板：3 mm 折边托盘 + 30 mm 裙边 + 回边 + 3 道加强筋
    b.box((7.100, -0.500, 0.7370), (8.600, 0.000, 0.7400), 0.0006, 2)
    b.box((7.100, -0.500, 0.7100), (8.600, -0.497, 0.7400), 0.0005, 2)
    b.box((7.100, -0.003, 0.7100), (8.600, 0.000, 0.7400), 0.0005, 2)
    b.box((7.100, -0.497, 0.7100), (7.103, 0.000, 0.7400), 0.0005, 2)
    b.box((8.597, -0.497, 0.7100), (8.600, 0.000, 0.7400), 0.0005, 2)
    # 裙边底部回边
    b.box((7.100, -0.011, 0.7100), (8.600, 0.000, 0.7120), 0.0004, 2)
    b.box((7.100, -0.500, 0.7100), (8.600, -0.489, 0.7120), 0.0004, 2)
    b.box((7.100, -0.489, 0.7100), (7.111, 0.000, 0.7120), 0.0004, 2)
    b.box((8.589, -0.489, 0.7100), (8.600, 0.000, 0.7120), 0.0004, 2)
    for cx in (7.35, 7.85, 8.35):
        b.box((cx - 0.015, -0.490, 0.7140), (cx + 0.015, -0.010, 0.7380), 0.0005, 2)
    # 下托板两侧压筋
    for yy in (-0.075, -0.425):
        b.box((7.150, yy - 0.009, 0.7390), (8.550, yy + 0.009, 0.7430), 0.0010, 3)

    # ---- 中层存放板：3 mm 折边托盘 + 40 mm 上翻边 + 回边 + 3 道加强筋 + 压筋
    b.box((7.080, -0.500, 1.1510), (8.620, 0.000, 1.1540), 0.0006, 2)
    b.box((7.080, -0.0015, 1.1510), (8.620, 0.0015, 1.1900), 0.0004, 2)
    b.box((7.080, -0.5015, 1.1510), (8.620, -0.4985, 1.1900), 0.0004, 2)
    # 立边顶部回边（向板内折 10 mm）
    b.box((7.080, -0.0100, 1.1880), (8.620, 0.0000, 1.1900), 0.0004, 2)
    b.box((7.080, -0.5000, 1.1880), (8.620, -0.4900, 1.1900), 0.0004, 2)
    for cx in (7.35, 7.85, 8.35):
        b.box((cx - 0.015, -0.490, 1.1150), (cx + 0.015, -0.010, 1.1520), 0.0004, 2)
    # 纵向压筋（4 mm 高，打断大面积反光）
    for yy in (-0.125, -0.250, -0.375):
        b.box((7.120, yy - 0.011, 1.1530), (8.580, yy + 0.011, 1.1580), 0.0012, 3)

    bm_to_object(PREFIX + "decks", b.bm, [M_DECK])


# --------------------------------------------------------------------------
# 3. 橡胶件
# --------------------------------------------------------------------------
def build_rubber():
    print("[3] rubber")
    b = Builder()
    for cx, cy in LEGS:
        b.cyl((cx, cy, 0.0015), 0.030, 0.0030, "Z", 32)
    for cx in BELT_SUPPORTS:
        b.box((cx - 0.020, -0.260, 0.7455), (cx + 0.020, -0.140, 0.7480), 0.0003, 2)
    replace_mesh(bpy.data.objects["TABLE_001__rubber_1c1e20"], b.bm, [M_RUBBER])


# --------------------------------------------------------------------------
# 4. 白色件：顶层存放板 + 控制箱
# --------------------------------------------------------------------------
def build_white():
    print("[4] white: top deck + control box")
    b = Builder()

    # ---- 顶层存放板：3 mm 折边托盘 + 30 mm 裙边 + 2 道加强筋 + 压筋
    b.box((7.150, -0.520, 1.5420), (8.550, 0.020, 1.5450), 0.0006, 2)
    b.box((7.150, -0.520, 1.5150), (8.550, -0.517, 1.5450), 0.0005, 2)
    b.box((7.150, 0.017, 1.5150), (8.550, 0.020, 1.5450), 0.0005, 2)
    b.box((7.150, -0.517, 1.5150), (7.153, 0.017, 1.5450), 0.0005, 2)
    b.box((8.547, -0.517, 1.5150), (8.550, 0.017, 1.5450), 0.0005, 2)
    # 裙边底部回边
    b.box((7.150, 0.012, 1.5150), (8.550, 0.020, 1.5170), 0.0004, 2)
    b.box((7.150, -0.520, 1.5150), (8.550, -0.512, 1.5170), 0.0004, 2)
    b.box((7.150, -0.512, 1.5150), (7.158, 0.012, 1.5170), 0.0004, 2)
    b.box((8.542, -0.512, 1.5150), (8.550, 0.012, 1.5170), 0.0004, 2)
    for cx in (7.45, 8.25):
        b.box((cx - 0.015, -0.500, 1.5250), (cx + 0.015, 0.000, 1.5430), 0.0004, 2)
    # 纵向压筋
    for yy in (-0.190, -0.320):
        b.box((7.180, yy - 0.011, 1.5440), (8.520, yy + 0.011, 1.5470), 0.0010, 3)

    # ---- 控制箱箱体：倒角；前面（+x）留 14 mm 深门洞
    b.box((7.050, -0.030, 0.725), (7.256, 0.270, 1.175), 0.0030, 3)
    # 门框（前脸 x7.252~7.270，包住 7.256 箱体 4 mm）
    b.box((7.252, -0.030, 0.725), (7.270, 0.010, 1.175), 0.0010, 2)
    b.box((7.252, 0.250, 0.725), (7.270, 0.270, 1.175), 0.0010, 2)
    b.box((7.252, 0.010, 0.725), (7.270, 0.250, 0.760), 0.0010, 2)
    b.box((7.252, 0.010, 1.140), (7.270, 0.250, 1.175), 0.0010, 2)
    # 内凹门板（面 x7.267，比门框低 3 mm；四周 2 mm 门缝）
    b.box((7.258, 0.012, 0.762), (7.267, 0.248, 1.138), 0.0015, 3)

    replace_mesh(bpy.data.objects["TABLE_001__painted_e9eae7"], b.bm, [M_WHITE])


# --------------------------------------------------------------------------
# 5. 黄色护栏
# --------------------------------------------------------------------------
def _islands_faces(bm):
    bm.faces.ensure_lookup_table()
    seen = set()
    out = []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack = [f]
        comp = []
        seen.add(f.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in seen:
                        seen.add(nf.index)
                        stack.append(nf)
        out.append(comp)
    return out


def remove_islands(ob, pred, label):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    targets = []
    for comp in _islands_faces(bm):
        pts = [v.co for f in comp for v in f.verts]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        if pred(mn, mx):
            targets.extend(comp)
    if targets:
        bmesh.ops.delete(bm, geom=targets, context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.to_mesh(ob.data)
        ob.data.update()
    bm.free()
    print("  removed islands from %s [%s]" % (ob.name, label))


def build_guard_rails():
    print("[5] yellow guard rails")
    ob = bpy.data.objects["TABLE_001__painted_e3b341"]

    def is_rail(mn, mx):
        d = mx - mn
        c = (mn + mx) / 2
        return (abs(d.x - 1.500) < 0.01 and abs(d.y - 0.030) < 0.005
                and abs(d.z - 0.030) < 0.005 and 1.28 < c.z < 1.32)

    remove_islands(ob, is_rail, "old square guard rails")

    b = Builder()
    for yc in (0.0, -0.500):
        b.box((7.100, yc - 0.015, 1.2850), (8.600, yc + 0.015, 1.3150),
              0.0032, 3)
    bm_to_object(PREFIX + "guard_rail", b.bm, [M_YELLOW])


# --------------------------------------------------------------------------
# 6. 蓝本：护栏夹块 / 中部立柱
# --------------------------------------------------------------------------
def build_rail_clamps():
    print("[6] rail clamps + mid posts")
    b = Builder()
    for yc in (0.0, -0.500):
        y_face = 0.015 if yc == 0.0 else -0.515
        for xc in (7.16, 8.54):
            if yc == 0.0:
                lo, hi = (xc - 0.025, y_face - 0.002, 1.276), (xc + 0.025, y_face + 0.006, 1.322)
            else:
                lo, hi = (xc - 0.025, y_face - 0.006, 1.276), (xc + 0.025, y_face + 0.002, 1.322)
            b.box(lo, hi, 0.0010, 2)
        # 中部圆管立柱 + 圆形底法兰
        b.cyl((7.850, yc, 1.2375), 0.008, 0.105, "Z", 16)
        b.cyl((7.850, yc, 1.1870), 0.016, 0.006, "Z", 20, bevel=0.0005)
    bm_to_object(PREFIX + "rail_clamps", b.bm, [M_STEEL])


# --------------------------------------------------------------------------
# 7. 控制箱门五金 / 屏幕框 / 按钮底板 / 铭牌
# --------------------------------------------------------------------------
def build_door_hw():
    print("[7] control box door hardware")
    b = Builder()

    # 铰链 ×2（-y 边）
    for zc in (0.860, 1.040):
        b.box((7.266, 0.002, zc - 0.015), (7.271, 0.012, zc + 0.015), 0.0004, 2)
        b.box((7.264, 0.010, zc - 0.015), (7.269, 0.024, zc + 0.015), 0.0004, 2)
        b.cyl((7.269, 0.006, zc), 0.0025, 0.050, "Z", 12)

    # 锁扣（+y 边）
    b.cyl((7.270, 0.238, 0.950), 0.011, 0.012, "X", 20)
    b.box((7.274, 0.224, 0.945), (7.280, 0.252, 0.955), 0.0006, 2)

    # 按钮底板
    b.box((7.2655, 0.018, 1.038), (7.2675, 0.222, 1.082), 0.0004, 2)

    # 屏幕边框（包住 glass_0d1317）
    b.box((7.2645, 0.062, 0.857), (7.2675, 0.075, 1.003), 0.0003, 2)
    b.box((7.2645, 0.165, 0.857), (7.2675, 0.178, 1.003), 0.0003, 2)
    b.box((7.2645, 0.075, 0.857), (7.2675, 0.165, 0.870), 0.0003, 2)
    b.box((7.2645, 0.075, 0.990), (7.2675, 0.165, 1.003), 0.0003, 2)

    bm_to_object(PREFIX + "door_hw", b.bm, [M_STEEL])

    # 黄色铭牌
    b = Builder()
    b.box((7.2655, 0.170, 1.100), (7.2685, 0.235, 1.122), 0.0003, 2)
    bm_to_object(PREFIX + "label", b.bm, [M_YELLOW])


def build_nameplate():
    print("[7b] front nameplate")
    b = Builder()
    b.box((7.602, 0.0175, 0.688), (7.698, 0.0205, 0.712), 0.0005, 2)
    bm_to_object(PREFIX + "nameplate", b.bm, [M_STEEL])


# --------------------------------------------------------------------------
# 8. 紧固件（螺栓 / 六角窝 / 铆钉）
# --------------------------------------------------------------------------
class Fasteners:
    def __init__(self):
        self.steel = Builder()
        self.dark = Builder()

    def bolt(self, pos, axis, head_r=0.0065, head_d=0.006, embed=0.0018,
             socket_r=0.0034):
        p = Vector(pos)
        ax = Vector(axis).normalized()
        hc = p + ax * (head_d / 2 - embed)
        self.steel.cyl(tuple(hc), head_r, head_d, self._axis_name(ax), 12)
        outer = p + ax * (head_d - embed + 0.0003)
        sc = outer - ax * 0.0009
        self.dark.cyl(tuple(sc), socket_r, 0.0018 + 0.0006, self._axis_name(ax), 6)

    def rivet(self, pos, axis, r=0.003, depth=0.0022, embed=0.0012):
        p = Vector(pos)
        ax = Vector(axis).normalized()
        c = p + ax * (depth / 2 - embed)
        self.steel.cone(tuple(c), r, r * 0.70, depth, self._axis_name(ax), 10)

    @staticmethod
    def _axis_name(v):
        v = Vector(v)
        ax = max(range(3), key=lambda i: abs(v[i]))
        if ax == 0:
            return "X"
        if ax == 1:
            return "Y"
        return "Z"


def build_fasteners():
    print("[8] fasteners")
    f = Fasteners()

    # 框架螺栓：下/中两层 8 颗 + 顶层短梁 4 颗
    for lvl, z in ((0, 0.700), (1, 1.150), (2, 1.540)):
        if lvl < 2:
            for x in (7.155, 8.545):
                f.bolt((x, 0.0175, z), (0, 1, 0))
                f.bolt((x, -0.5175, z), (0, -1, 0))
        for x in (7.1175, 8.6175):
            for y in (-0.060, -0.440):
                f.bolt((x, y, z), (1, 0, 0),
                       head_r=0.0060, head_d=0.0055)

    # 皮带导边螺栓
    for x in (7.260, 7.690, 8.120, 8.550):
        f.bolt((x, -0.290, 0.752), (0, -1, 0), head_r=0.0050, head_d=0.0050, embed=0.0012)
        f.bolt((x, -0.110, 0.752), (0, 1, 0), head_r=0.0050, head_d=0.0050, embed=0.0012)

    # 皮带托架侧螺栓
    for cx in BELT_SUPPORTS:
        f.bolt((cx - 0.030, -0.200, 0.725), (-1, 0, 0),
               head_r=0.0045, head_d=0.0050, embed=0.0012)
        f.bolt((cx + 0.030, -0.200, 0.725), (1, 0, 0),
               head_r=0.0045, head_d=0.0050, embed=0.0012)

    # 护栏夹块螺栓（打在夹块外表面）
    for yc in (0.0, -0.500):
        y_out = 0.021 if yc == 0.0 else -0.521
        for xc in (7.16, 8.54):
            f.bolt((xc - 0.014, y_out, 1.298), (0, 1 if yc == 0 else -1, 0),
                   head_r=0.0045, head_d=0.0050, embed=0.0012)
            f.bolt((xc + 0.014, y_out, 1.302), (0, 1 if yc == 0 else -1, 0),
                   head_r=0.0045, head_d=0.0050, embed=0.0012)

    # 线管抱箍螺栓
    for zc in (0.25, 0.45, 0.62):
        f.bolt((7.156, 0.000, zc), (1, 0, 0),
               head_r=0.0040, head_d=0.0045, embed=0.0011)
        f.bolt((7.156, 0.016, zc), (1, 0, 0),
               head_r=0.0040, head_d=0.0045, embed=0.0011)

    # 中层翻边铆钉
    for x in (7.250, 7.550, 7.850, 8.150, 8.450):
        f.rivet((x, 0.0015, 1.175), (0, 1, 0))
        f.rivet((x, -0.5015, 1.175), (0, -1, 0))

    # 顶层裙边铆钉
    for x in (7.300, 7.700, 8.100, 8.450):
        f.rivet((x, 0.020, 1.530), (0, 1, 0))
        f.rivet((x, -0.520, 1.530), (0, -1, 0))
    for y in (-0.350, -0.150):
        f.rivet((7.150, y, 1.530), (-1, 0, 0))
        f.rivet((8.550, y, 1.530), (1, 0, 0))

    # 下托板顶面螺钉
    for x in (7.300, 7.700, 8.100, 8.400):
        f.rivet((x, -0.020, 0.740), (0, 0, 1))
        f.rivet((x, -0.480, 0.740), (0, 0, 1))

    # 中层 / 顶层台板面板螺钉（打散大面积空白）
    for y in (-0.190, -0.310):
        for i in range(8):
            f.rivet((7.200 + 0.185 * i, y, 1.1540), (0, 0, 1))
    for y in (-0.090, -0.420):
        for i in range(6):
            f.rivet((7.250 + 0.240 * i, y, 1.5450), (0, 0, 1))

    # 前下横梁铭牌四角
    for x in (7.610, 7.690):
        for z in (0.694, 0.706):
            f.rivet((x, 0.0205, z), (0, 1, 0))

    # 控制箱门框四角
    for y in (0.020, 0.240):
        for z in (0.745, 1.155):
            f.rivet((7.270, y, z), (1, 0, 0))

    # 状态灯底座
    f.rivet((7.145, 0.120, 1.181), (0, 0, 1))
    f.rivet((7.175, 0.120, 1.181), (0, 0, 1))

    bm_to_object(PREFIX + "bolts", f.steel.bm, [M_STEEL])
    bm_to_object(PREFIX + "sockets", f.dark.bm, [M_DARK])


# --------------------------------------------------------------------------
# 9. 端盖 / 门缝背衬 / 电缆格兰 / 地面法兰 / 灯座胶圈
# --------------------------------------------------------------------------
def build_trim():
    print("[9] dark trim")
    b = Builder()
    # 立柱顶黑色端盖
    for cx, cy in LEGS:
        b.box((cx - 0.018, cy - 0.018, 1.5660),
              (cx + 0.018, cy + 0.018, 1.5705), 0.0012, 2)
    # 门缝背衬（被 2 mm 门缝露出）
    b.box((7.254, 0.008, 0.757), (7.260, 0.252, 1.143), 0.0003, 2)
    # 前下横梁铭牌底衬（深色边框）
    b.box((7.598, 0.0160, 0.684), (7.702, 0.0190, 0.716), 0.0003, 2)
    # 线管抱箍橡胶衬垫
    for zc in (0.25, 0.45, 0.62):
        b.cyl((7.148, 0.008, zc), 0.0115, 0.012, "Z", 20)
    # 电缆格兰 + 锁母（箱底）
    b.cyl((7.148, 0.008, 0.7185), 0.012, 0.013, "Z", 20)
    b.hex_nut((7.148, 0.008, 0.7220), 0.0155, 0.0060, "Z")
    # 地面法兰
    b.box((7.118, -0.022, 0.000), (7.178, 0.038, 0.008), 0.0008, 2)
    # 状态灯立柱胶圈
    b.cyl((7.160, 0.120, 1.1820), 0.014, 0.0060, "Z", 20)
    bm_to_object(PREFIX + "trim", b.bm, [M_TRIM])


# --------------------------------------------------------------------------
# 10. 线管 + 抱箍
# --------------------------------------------------------------------------
def build_conduit():
    print("[10] conduit")
    b = Builder()
    b.cyl((7.148, 0.008, 0.3635), 0.008, 0.7190, "Z", 16)
    for z in (0.070, 0.150, 0.230, 0.310, 0.390, 0.470, 0.550, 0.630):
        b.cyl((7.148, 0.008, z), 0.0095, 0.0035, "Z", 16)
    bm_to_object(PREFIX + "conduit", b.bm, [M_TRIM])

    b = Builder()
    for zc in (0.25, 0.45, 0.62):
        b.box((7.112, -0.008, zc - 0.008), (7.156, 0.024, zc + 0.008), 0.0008, 2)
    bm_to_object(PREFIX + "conduit_clamps", b.bm, [M_STEEL])


# --------------------------------------------------------------------------
# 11. 玻璃屏内移 3 mm（贴到新门板面）
# --------------------------------------------------------------------------
def shift_screen():
    print("[11] shift glass screen -3 mm in x")
    ob = bpy.data.objects["TABLE_001__glass_0d1317"]
    bname = "TB_ORIG_" + ob.name
    if bname not in bpy.data.meshes:
        cp = ob.data.copy()
        cp.name = bname
        cp.use_fake_user = True
    base = bpy.data.meshes[bname]
    for v, bv in zip(ob.data.vertices, base.vertices):
        v.co = bv.co + Vector((-0.003, 0.0, 0.0))
    ob.data.update()
    ob["tb_panel_shifted"] = True


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def cleanup_details():
    removed = 0
    for ob in list(bpy.data.objects):
        if ob.name.startswith(PREFIX):
            bpy.data.objects.remove(ob, do_unlink=True)
            removed += 1
    for me in list(bpy.data.meshes):
        if me.name.startswith(PREFIX) and me.users == 0:
            bpy.data.meshes.remove(me)
    for mat_name in ("mat_b5c2c6_0.80_0.42_1.00",
                     "mat_b5c2c6_0.60_0.55_1.00",
                     "mat_99a4a8_0.60_0.50_1.00"):
        old_mat = bpy.data.materials.get(mat_name)
        if old_mat is not None and old_mat.users == 0:
            bpy.data.materials.remove(old_mat)
    print("cleanup details:", removed)


def main():
    if bpy.context.mode != "OBJECT":
        print("ABORT: 当前不是物体模式（%s）。请先退出编辑/其他模式再运行。" % bpy.context.mode)
        return
    root = bpy.data.objects.get(ROOT)
    if root is None:
        print("ABORT: 缺少 %s" % ROOT)
        return
    print("=== TABLE_001 refine start ===")
    print("objects before:", len(bpy.data.objects))
    cleanup_details()
    build_frame()
    build_steel()
    build_decks()
    build_rubber()
    build_white()
    build_guard_rails()
    build_rail_clamps()
    build_door_hw()
    build_nameplate()
    build_fasteners()
    build_trim()
    build_conduit()
    shift_screen()

    bpy.context.view_layer.update()
    print("objects after:", len(bpy.data.objects))
    print("TABLE_001 children:", len(root.children_recursive))
    # 汇总新建对象 bbox
    for ob in sorted(bpy.data.objects, key=lambda o: o.name):
        if not ob.name.startswith(PREFIX):
            continue
        pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        print("  %-42s faces=%-5d bbox %.3f..%.3f / %.3f..%.3f / %.3f..%.3f"
              % (ob.name, len(ob.data.polygons), mn.x, mx.x, mn.y, mx.y, mn.z, mx.z))
    print("=== TABLE_001 refine done (not saved) ===")


main()
