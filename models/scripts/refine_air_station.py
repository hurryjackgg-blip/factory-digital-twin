# -*- coding: utf-8 -*-
"""气源处理装置（压缩空气过滤减压阀组）精细化重建 — 幂等，可重跑。

【为什么重做】
旧件是「0.25 × 0.45 平板 + 一个圆片压力表 + 一个光圆柱杯」，而且整块背板悬在
北窗玻璃前 0.29 m 的空中：背后没有可依附面，前面没有任何接头/支架/管线，
近看就是三块几何体 —— 这就是"乐高感"的来源。

【新件：管接式气源站】按真实车间做法重建，一切都有依附与来源：
  压缩空气环网 (z=3.55, y=5.65)
   → 焊接套管（鞍形三通 + 两道焊道）
   → Ø26 立管
   → 两道角钢卡箍支架（抱箍 + 耳板 + 紧固螺栓 + 横肢 + 竖肢 + 墙底板 + 膨胀螺栓，
      锚在门窗过梁墙面 y=5.88）
   → DN20 球阀（等径黄铜阀体 + 球腔凹槽 + 上下六角 + 阀盖 + 阀杆 + 红色板手柄）
   → 立管三通 + 黄铜支管 → 过滤减压阀组合
   → 铸铝阀体（两段式：阀座 + 调压头 + 侧面加强筋 + 铭牌 + 表座 + 进出气端面凸台）
     ＋ 顶部调节手轮（六角锁紧螺母 + 14 瓣滚花轮）
     ＋ Ø53 压力表（表壳 / 镀锌表圈 / 表盘 / 24 道刻度 + 3 道超压红刻度 /
        红色指针 + 指针轴座 / 镜片）
     ＋ 透明过滤杯（带壳厚）+ 镀锌杯护罩（4 竖条 + 上下箍）+ 杯内滤芯（3 道箍）
     ＋ 手动排水阀 + 排水嘴
   → Ø8 快插接头（螺纹端 + 六角 + 插口）
   → 蓝色 PU 用气软管（绕过窗台前沿，落到窗下墙的用气点支架）
   → 立管挂「压缩空气 AIR 0.7 MPa」标识牌（SimHei 转网格）

【坐标约定】站点局部坐标系，原点 = 立管轴线在地面的投影：
  x 沿墙（+x 向右），y 相对立管轴线（0 = 立管轴，-y = 朝房间，+y = 朝墙），z 标高（米）。
  root 空物体放在 (cx, PIPE_Y, 0)；子件局部坐标即本坐标系，不带旋转/缩放。
  三套站点共享同一份 mesh（linked duplicate），只有 root 的 x 不同。

【只动这些东西】新建 air_* 对象 + AIR_STATION_00x 根空物体；
旧件（气源安装背板 / 气源压力表 / 气源表盘 / 压力指针 / 气源支管 / 过滤减压阀杯）
一律 OLD_ 前缀 + 隐藏 + 收进「Archive | 旧道具（可删）」，可逐件恢复。
本脚本不保存 .blend。
"""
import bpy
import bmesh
import math
import traceback
from mathutils import Vector, Matrix, Euler

REV = 5
DEG = math.radians

# 阀组整体下移量：手轮顶面原本离窗横框(z=1.7775)只剩 8.5 mm，现场手伸不进去，整体沉 40 mm
DZ = -0.040

# ---------------------------------------------------------------- 场景常量（实测）
PIPE_Y = 5.65          # 立管轴线 y（与「压缩空气环网.001」同轴）
RING_Z = 3.55          # 环网标高
WALL_Y = 5.88          # 墙面室内面（门窗过梁 / 窗下墙）
RISER_R = 0.013        # Ø26 立管
RISER_BOT = 1.550 + DZ  # 立管下端（管帽底）
TEE_Z = 1.605 + DZ      # 立管三通标高 = 阀体进气口标高
BRACKET_Z = (3.140, 2.860)   # 两道卡箍（都在 z>2.70 的过梁实墙带内）

U_CX = 0.079           # 过滤减压阀组中心 x（相对立管轴）
U_CY = -0.018          # 过滤减压阀组中心 y（相对立管轴，朝房间一侧）
BODY_Z0, BODY_Z1 = 1.598 + DZ, 1.729 + DZ      # 阀体 z 区间（两段式）
FLANGE_Z0, FLANGE_Z1 = 1.572 + DZ, 1.598 + DZ  # 杯座法兰
BOWL_Z0, BOWL_H = 1.456 + DZ, 0.116            # 过滤杯
DRAIN_Z0 = 1.428 + DZ                          # 排水阀底
KNOB_Z0 = 1.729 + DZ                           # 手轮起
GAUGE_Z = 1.655 + DZ                           # 压力表中心标高（约等于旧件 1.62 的人眼高度）
OUT_Z = 1.635 + DZ                             # 出气口标高

GY_BODY = U_CY - 0.042               # 阀体前面
GY_BACK = GY_BODY - 0.0165           # 表壳背面
GY_MOUTH = GY_BACK - 0.0130          # 表壳口
GY_FLOOR = GY_BACK - 0.0040          # 表壳内底面
GY_DIAL = GY_FLOOR - 0.0014          # 表盘正面

STATIONS = [(-8.0, "AIR_STATION_001"), (-1.0, "AIR_STATION_002"), (7.0, "AIR_STATION_003")]
TARGET_COLL = "Hall | 机电消防与照明"
ARCHIVE = "Archive | 旧道具（可删）"
OLD_PREFIXES = ("气源安装背板", "气源压力表", "气源表盘", "压力指针", "气源支管", "过滤减压阀杯")

# ---------------------------------------------------------------- 材质
M_TEAL = "厂房 · 设备青蓝"        # 立管/环网（既有）
M_STEEL = "厂房 · 镀锌及不锈钢"    # 支架/表圈/杯护罩/滤芯（既有）
M_RED = "厂房 · 消防红"           # 手柄/指针（既有）
M_WHITE = "厂房 · 瓷白"           # 标识牌（既有）
M_DARK = "厂房 · 深灰金属"         # 表壳（既有）
M_ALU = "机电 · 气源铸铝"          # 新
M_GRAPH = "机电 · 气源石墨件"       # 新
M_BRASS = "机电 · 气源黄铜"         # 新
M_TUBE = "机电 · 气源蓝管"          # 新
M_PC = "机电 · 气源杯玻璃"          # 新（透明聚碳酸酯）
M_DIAL = "机电 · 气源表盘"          # 新（高亮白表盘）

FONT_PATH = r"C:\Windows\Fonts\simhei.ttf"


def get_mat(name):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def _bsdf(m):
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            return n
    return None


def ensure_mats():
    """基础色纯 PBR，无贴图（与场景既有材质同一套规则）。"""
    specs = [
        (M_ALU, (0.615, 0.627, 0.648, 1.0), 0.72, 0.42),
        (M_GRAPH, (0.055, 0.058, 0.062, 1.0), 0.15, 0.44),
        (M_BRASS, (0.660, 0.565, 0.375, 1.0), 0.95, 0.36),
        (M_TUBE, (0.090, 0.300, 0.760, 1.0), 0.00, 0.30),
        (M_DIAL, (0.930, 0.925, 0.900, 1.0), 0.00, 0.34),
    ]
    for name, base, metal, rough in specs:
        m = get_mat(name)
        b = _bsdf(m)
        if b is not None:
            b.inputs['Base Color'].default_value = base
            b.inputs['Metallic'].default_value = metal
            b.inputs['Roughness'].default_value = rough
        try:
            m.diffuse_color = base
        except Exception:
            pass

    # 透明过滤杯：低反射聚碳酸酯（建筑玻璃 alpha 0.26 + 青色调会把内部洗蓝，不能借用）
    m = get_mat(M_PC)
    b = _bsdf(m)
    if b is not None:
        b.inputs['Base Color'].default_value = (0.815, 0.850, 0.870, 1.0)
        b.inputs['Alpha'].default_value = 0.260
        b.inputs['Roughness'].default_value = 0.070
        b.inputs['Metallic'].default_value = 0.0
    for attr, val in (("blend_method", 'HASHED'), ("surface_render_method", 'DITHERED'),
                      ("use_transparent_shadow", True), ("use_backface_culling", False)):
        try:
            setattr(m, attr, val)
        except Exception:
            pass


# ---------------------------------------------------------------- 部件容器
class Part(object):
    """一个部件 = 一个 bmesh = 一个 mesh 对象；材质按名字登记，面索引按顶点反查。

    注意：bmesh.ops.bevel 之后不能靠面索引切片打材质（会复用释放的槽位），
    所以倒角一律传 material=idx。
    """

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []

    def _mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    # ---- 长方体（可倒角 / 可绕 Z 转） ---------------------------------
    def box(self, c, s, mat, bevel=0.0, seg=2, rot=(0.0, 0.0, 0.0)):
        bm = self.bm
        M = (Matrix.Translation(Vector(c)) @
             Euler((DEG(rot[0]), DEG(rot[1]), DEG(rot[2])), 'XYZ').to_matrix().to_4x4() @
             Matrix.Diagonal(Vector((s[0], s[1], s[2], 1.0))))
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=M)
        idx = self._mi(mat)
        faces = {f for v in ret["verts"] for f in v.link_faces}
        for f in faces:
            f.material_index = idx
            f.smooth = False
        if bevel > 0.0:
            edges = set()
            for f in faces:
                edges.update(f.edges)
            bmesh.ops.bevel(bm, geom=list(edges), offset=bevel, segments=seg,
                            affect='EDGES', clamp_overlap=True, profile=0.5,
                            material=idx)
        return self

    # ---- 圆柱 / 圆台 / 六角 -------------------------------------------------
    def cyl(self, c, r, depth, mat, axis='Z', seg=24, r2=None, smooth=True):
        bm = self.bm
        M = Matrix.Translation(Vector(c))
        if axis == 'Y':
            M = M @ Matrix.Rotation(DEG(90), 4, 'X')
        elif axis == 'X':
            M = M @ Matrix.Rotation(DEG(90), 4, 'Y')
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                                    radius1=r, radius2=(r if r2 is None else r2),
                                    depth=depth, matrix=M)
        idx = self._mi(mat)
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = idx
                f.smooth = smooth and len(f.verts) <= 4
        return self

    def hexnut(self, c, r, depth, mat, axis='Z'):
        return self.cyl(c, r, depth, mat, axis=axis, seg=6, smooth=False)

    # ---- 圆环（焊道 / 滤芯箍 / 杯护罩箍 / 标识牌箍带） ----------------------
    def ring(self, c, R, r, mat, axis='Z', maj=24, mn=8, smooth=True):
        bm = self.bm
        M = Matrix.Translation(Vector(c))
        if axis == 'Y':
            M = M @ Matrix.Rotation(DEG(90), 4, 'X')
        elif axis == 'X':
            M = M @ Matrix.Rotation(DEG(90), 4, 'Y')
        rows = []
        for i in range(maj):
            a = 2.0 * math.pi * i / maj
            row = []
            for j in range(mn):
                b = 2.0 * math.pi * j / mn
                rr = R + r * math.cos(b)
                row.append(bm.verts.new(M @ Vector((rr * math.cos(a), rr * math.sin(a),
                                                    r * math.sin(b)))))
            rows.append(row)
        made = []
        for i in range(maj):
            i2 = (i + 1) % maj
            for j in range(mn):
                j2 = (j + 1) % mn
                made.append(bm.faces.new((rows[i][j], rows[i2][j], rows[i2][j2], rows[i][j2])))
        idx = self._mi(mat)
        for f in made:
            f.material_index = idx
            f.smooth = smooth
        return self

    # ---- 回转体（车削）：prof = [(半径, 轴向偏移), ...]，偏移从小到大 --------
    def lathe(self, prof, mat, center, axis='Z', segs=24, smooth=True, flutes=None,
              cap_start=True, cap_end=True):
        """flutes=(瓣数, 深度m)：沿圆周做径向起伏（滚花手轮 / 滚花阀杆）。

        cap_start/cap_end：首末环半径 >0 时是否补端面。开口环（如表圈）必须置 False，
        否则会在环口盖出一张圆盘，把表盘挡住。
        """
        bm = self.bm
        C = Vector(center)

        def place(r, h, a):
            u = r * math.cos(a)
            v = r * math.sin(a)
            if axis == 'Z':
                return C + Vector((u, v, h))
            if axis == 'Y':
                return C + Vector((u, h, v))
            return C + Vector((h, u, v))

        rings = []
        for (r, h) in prof:
            if r <= 1e-7:
                rings.append([bm.verts.new(place(0.0, h, 0.0))])
                continue
            row = []
            for j in range(segs):
                a = 2.0 * math.pi * j / segs
                rr = r
                if flutes is not None:
                    n, amp = flutes
                    rr = r + amp * math.cos(n * a)
                row.append(bm.verts.new(place(rr, h, a)))
            rings.append(row)

        faces = []
        for i in range(len(rings) - 1):
            A, B = rings[i], rings[i + 1]
            if len(A) == 1 and len(B) == 1:
                continue
            if len(A) == 1:
                for j in range(segs):
                    faces.append(bm.faces.new((A[0], B[j], B[(j + 1) % segs])))
            elif len(B) == 1:
                for j in range(segs):
                    faces.append(bm.faces.new((A[j], A[(j + 1) % segs], B[0])))
            else:
                for j in range(segs):
                    j2 = (j + 1) % segs
                    faces.append(bm.faces.new((A[j], A[j2], B[j2], B[j])))
        if cap_start and len(rings[0]) > 1:
            faces.append(bm.faces.new(list(reversed(rings[0]))))
        if cap_end and len(rings[-1]) > 1:
            faces.append(bm.faces.new(rings[-1]))

        idx = self._mi(mat)
        for f in faces:
            f.material_index = idx
            f.smooth = smooth and len(f.verts) <= 4
        return self

    # ---- 沿折线扫掠的软管（平行传输标架，转角自然） -------------------------
    def tube(self, pts, r, mat, segs=12, smooth=True):
        bm = self.bm
        P = [Vector(p) for p in pts]
        n = len(P)
        tg = []
        for i in range(n):
            if i == 0:
                t = P[1] - P[0]
            elif i == n - 1:
                t = P[-1] - P[-2]
            else:
                t = (P[i + 1] - P[i]).normalized() + (P[i] - P[i - 1]).normalized()
            if t.length < 1e-9:
                t = Vector((0.0, 0.0, 1.0))
            tg.append(t.normalized())

        ref = Vector((1.0, 0.0, 0.0))
        if abs(ref.dot(tg[0])) > 0.9:
            ref = Vector((0.0, 0.0, 1.0))
        ref = (ref - tg[0] * ref.dot(tg[0])).normalized()

        rings = []
        for i in range(n):
            t = tg[i]
            if i > 0:
                ax = tg[i - 1].cross(t)
                if ax.length > 1e-9:
                    ref = Matrix.Rotation(tg[i - 1].angle(t), 3, ax.normalized()) @ ref
            ref = ref - t * ref.dot(t)
            if ref.length < 1e-9:
                ref = Vector((0.0, 0.0, 1.0))
            ref.normalize()
            nrm = t.cross(ref).normalized()
            row = []
            for j in range(segs):
                a = 2.0 * math.pi * j / segs
                row.append(bm.verts.new(P[i] + ref * (r * math.cos(a)) + nrm * (r * math.sin(a))))
            rings.append(row)

        faces = []
        for i in range(n - 1):
            A, B = rings[i], rings[i + 1]
            for j in range(segs):
                j2 = (j + 1) % segs
                faces.append(bm.faces.new((A[j], A[j2], B[j2], B[j])))
        faces.append(bm.faces.new(list(reversed(rings[0]))))
        faces.append(bm.faces.new(rings[-1]))
        idx = self._mi(mat)
        for f in faces:
            f.material_index = idx
            f.smooth = smooth
        return self

    # ---- 落库 --------------------------------------------------------------
    def finish(self, coll, root):
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        me = bpy.data.meshes.new(self.name)
        for mn in self.mats:
            me.materials.append(get_mat(mn))
        bm.to_mesh(me)
        bm.free()
        self.bm = None
        ob = bpy.data.objects.new(self.name, me)
        coll.objects.link(ob)
        ob.parent = root
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.location = (0.0, 0.0, 0.0)
        ob.rotation_euler = (0.0, 0.0, 0.0)
        ob.scale = (1.0, 1.0, 1.0)
        ob["asset"] = "air_station_%d" % REV
        return ob


def text_mesh(bm, body, size, loc_xyz, res=2, extrude=0.0008):
    """SimHei → 网格，正面朝 -Y（房间方向），合并进 bm；返回面数。"""
    vf = bpy.data.fonts.get("SimHei Regular") or bpy.data.fonts.load(FONT_PATH)
    cu = bpy.data.curves.new("TMP_AIR_TEXT", 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.resolution_u = res
    cu.font = vf
    tmp = bpy.data.objects.new("TMP_AIR_TEXT", cu)
    bpy.context.scene.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg), depsgraph=dg)
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.curves.remove(cu)
    me.transform(Matrix.Rotation(DEG(90), 4, 'X'))   # 法线 → -Y，字向上 → +Z
    vs = [v.co for v in me.vertices]
    mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    off = Vector((loc_xyz[0] - (mn.x + mx.x) / 2.0,
                  loc_xyz[1] - mn.y,
                  loc_xyz[2] - (mn.z + mx.z) / 2.0))
    me.transform(Matrix.Translation(off))
    n = len(me.polygons)
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    return n


# ================================================================ 部件（局部坐标）

def build_riser():
    """环网接管 + Ø26 立管 + 下端管帽 + 立管三通。"""
    p = Part("air_riser")
    # 鞍形套管（套在环网 Ø54 上）+ 两侧焊道
    p.cyl((0.0, 0.0, RING_Z), 0.0195, 0.1100, M_TEAL, axis='X', seg=24)
    for dx in (0.0555, -0.0555):
        p.ring((dx, 0.0, RING_Z), 0.0192, 0.0022, M_TEAL, axis='X', maj=24, mn=6)
    # 立管
    p.cyl((0.0, 0.0, (RISER_BOT + RING_Z) * 0.5), RISER_R, RING_Z - RISER_BOT, M_TEAL, seg=24)
    # 管帽（短颈 + 六角帽，比"圆头蘑菇"更像钢管件）
    p.cyl((0.0, 0.0, RISER_BOT + 0.0040), 0.0148, 0.0080, M_TEAL, seg=20)
    p.hexnut((0.0, 0.0, RISER_BOT + 0.0140), 0.0172, 0.0120, M_TEAL)
    # 立管三通（加粗体，上下端面藏在立管内）
    p.lathe([(0.0182, 0.0000), (0.0194, 0.0040), (0.0194, 0.0320), (0.0182, 0.0360)],
            M_TEAL, (0.0, 0.0, TEE_Z - 0.0180), segs=24)
    return p


def build_bracket(name, cz):
    """角钢卡箍支架：抱箍 + 耳板 + 紧固螺栓 + 横肢 + 竖肢 + 墙底板 + 膨胀螺栓。"""
    p = Part(name)
    # 抱箍（空心环，壁厚 ~5 mm）
    p.lathe([(0.0131, -0.0180), (0.0214, -0.0186), (0.0232, -0.0140),
             (0.0232, 0.0140), (0.0214, 0.0186), (0.0131, 0.0180)],
            M_STEEL, (0.0, 0.0, cz), segs=24)
    # 耳板（朝房间 -y）
    p.box((0.0, -0.0225, cz), (0.0340, 0.0250, 0.0270), M_STEEL, bevel=0.0016)
    # 紧固螺栓 + 螺母
    p.cyl((0.0, -0.0370, cz), 0.0050, 0.0230, M_STEEL, axis='Y', seg=12)
    p.hexnut((0.0, -0.0480, cz), 0.0084, 0.0072, M_STEEL, axis='Y')
    # 角钢横肢（立管 → 墙）
    p.box((0.0, 0.1215, cz - 0.0212), (0.0400, 0.2170, 0.0055), M_STEEL)
    # 角钢竖肢（贴墙）
    p.box((0.0, 0.2274, cz + 0.0060), (0.0400, 0.0055, 0.0560), M_STEEL)
    # 墙底板
    p.box((0.0, 0.2270, cz - 0.0180), (0.0780, 0.0080, 0.1080), M_STEEL, bevel=0.0012)
    # 两颗膨胀螺栓
    for dz in (-0.0300, 0.0300):
        p.hexnut((0.0, 0.2210, cz + dz), 0.0074, 0.0062, M_STEEL, axis='Y')
        p.cyl((0.0, 0.2170, cz + dz), 0.0044, 0.0050, M_STEEL, axis='Y', seg=12)
    return p


def build_valve():
    """DN20 球阀（黄铜）+ 三通支管 + 表接头 + 排水阀 + 各处黄铜接头。"""
    p = Part("air_valve")
    zc = 1.9700 + DZ
    # 阀体（等径直筒 + 中部球腔凹槽 + 两端倒角，比"鼓形"更像球阀）
    p.lathe([(0.0170, -0.0720), (0.0252, -0.0680), (0.0264, -0.0620),
             (0.0264, -0.0100), (0.0242, -0.0060), (0.0242, 0.0060),
             (0.0264, 0.0100), (0.0264, 0.0560), (0.0252, 0.0600), (0.0170, 0.0640)],
            M_BRASS, (0.0, 0.0, zc), segs=24)
    # 阀盖（朝墙 +y，阀杆在另一侧）
    p.hexnut((0.0, 0.0300, zc), 0.0160, 0.0140, M_BRASS, axis='Y')
    # 上下六角
    p.hexnut((0.0, 0.0, 1.8925 + DZ), 0.0194, 0.0160, M_BRASS)
    p.hexnut((0.0, 0.0, 2.0385 + DZ), 0.0194, 0.0160, M_BRASS)
    # 阀杆 + 杆帽（朝房间）
    p.cyl((0.0, -0.0400, zc), 0.0062, 0.0360, M_BRASS, axis='Y', seg=14)
    p.cyl((0.0, -0.0582, zc), 0.0100, 0.0125, M_BRASS, axis='Y', seg=14)
    # 三通 → 阀体的进气支管（黄铜短节 + 六角）
    p.cyl((0.0285, 0.0, TEE_Z), 0.0112, 0.0210, M_BRASS, axis='X', seg=16)
    p.hexnut((0.0400, 0.0, TEE_Z), 0.0150, 0.0090, M_BRASS, axis='X')
    # 压力表表接头（阀体前面 → 表壳）
    p.cyl((U_CX, GY_BODY - 0.0053, GAUGE_Z), 0.0085, 0.0106, M_BRASS, axis='Y', seg=14)
    p.hexnut((U_CX, GY_BODY - 0.0125, GAUGE_Z), 0.0118, 0.0076, M_BRASS, axis='Y')
    # 过滤杯下方手动排水阀
    p.lathe([(0.0112, 0.0000), (0.0112, 0.0090), (0.0092, 0.0135)],
            M_BRASS, (U_CX, U_CY, DRAIN_Z0 + 0.0090), segs=16)
    p.cyl((U_CX, U_CY, DRAIN_Z0 - 0.0005), 0.0044, 0.0130, M_BRASS, seg=12)      # 排水嘴
    p.cyl((U_CX, U_CY - 0.0165, DRAIN_Z0 + 0.0145), 0.0076, 0.0130, M_BRASS,
          axis='Y', seg=14)                                                      # 排水旋钮
    # 出气 Ø8 快插接头
    xo = U_CX + 0.0350
    p.cyl((xo + 0.0060, U_CY, OUT_Z), 0.0085, 0.0120, M_BRASS, axis='X', seg=16)
    p.hexnut((xo + 0.0170, U_CY, OUT_Z), 0.0126, 0.0080, M_BRASS, axis='X')
    p.cyl((xo + 0.0320, U_CY, OUT_Z), 0.0072, 0.0220, M_BRASS, axis='X', seg=16)
    # 墙面用气点的 Ø8 快插直角接头（软管末端插进这里）
    p.cyl((0.1940, 0.2055, 0.7680), 0.0112, 0.0410, M_BRASS, axis='Y', seg=16)
    p.hexnut((0.1940, 0.1930, 0.7680), 0.0135, 0.0090, M_BRASS, axis='Y')
    p.cyl((0.1940, 0.1848, 0.7680), 0.0093, 0.0050, M_TEAL, axis='Y', seg=16)
    return p


def build_lever():
    """球阀板手柄（红色），绕阀杆中心转 -28°，近景可见。"""
    p = Part("air_lever")
    th = DEG(-28.0)
    d = Vector((math.cos(th), math.sin(th), 0.0))
    p0 = Vector((0.0, -0.0600, 1.9700 + DZ))
    L = 0.0980
    c = p0 + d * (L * 0.5)
    p.box((c.x, c.y, c.z), (L, 0.0140, 0.0060), M_RED, bevel=0.0012, rot=(0.0, 0.0, -28.0))
    e = p0 + d * (L - 0.0035)
    p.cyl((e.x, e.y, e.z), 0.0100, 0.0075, M_RED, seg=16)
    return p


def build_body():
    """铸铝阀体：阀座（下段）+ 调压头（上段，形成台阶线）+ 杯座法兰 + 表座 +
    进出气端面凸台 + 侧面竖向加强筋 + 铭牌 + 顶部 4 颗内六角。"""
    p = Part("air_body")
    # 下段阀座
    p.box((U_CX, U_CY, (BODY_Z0 + 1.6600 + DZ) * 0.5),
          (0.0700, 0.0840, 1.6600 + DZ - BODY_Z0), M_ALU, bevel=0.0050, seg=2)
    # 上段调压头（小一号，产生台阶）
    p.box((U_CX, U_CY, (1.6600 + DZ + BODY_Z1) * 0.5),
          (0.0620, 0.0760, BODY_Z1 - 1.6600 - DZ), M_ALU, bevel=0.0040, seg=2)
    # 杯座法兰
    p.box((U_CX, U_CY, (FLANGE_Z0 + FLANGE_Z1) * 0.5),
          (0.0680, 0.0800, FLANGE_Z1 - FLANGE_Z0), M_ALU, bevel=0.0035, seg=2)
    # 表座
    p.cyl((U_CX, GY_BODY - 0.0005, GAUGE_Z), 0.0176, 0.0110, M_ALU, axis='Y', seg=20)
    # 进出气端面凸台
    p.cyl((U_CX - 0.0350 - 0.0030, U_CY, TEE_Z), 0.0142, 0.0090, M_ALU, axis='X', seg=18)
    p.cyl((U_CX + 0.0350 + 0.0030, U_CY, OUT_Z), 0.0142, 0.0090, M_ALU, axis='X', seg=18)
    # 侧面竖向加强筋（只看侧面，不挡正面）
    for sx in (-1.0, 1.0):
        p.box((U_CX + sx * (0.0350 + 0.0010), U_CY, 1.6300),
              (0.0030, 0.0620, 0.0540), M_ALU, bevel=0.0010)
    # 铭牌（阀座正面下沿）
    p.box((U_CX, GY_BODY - 0.0008, 1.6190), (0.0440, 0.0018, 0.0150), M_STEEL, bevel=0.0008)
    # 顶部 4 颗内六角
    for dx in (-0.0200, 0.0200):
        for dy in (-0.0250, 0.0250):
            p.hexnut((U_CX + dx, U_CY + dy, 1.7322 + DZ), 0.0042, 0.0046, M_ALU)
    return p


def build_knob():
    """调节手轮：六角锁紧螺母 + 14 瓣滚花轮 + 顶盖盘。"""
    p = Part("air_knob")
    p.hexnut((U_CX, U_CY, KNOB_Z0 + 0.0050), 0.0172, 0.0094, M_GRAPH)
    p.lathe([(0.0120, 0.0000), (0.0190, 0.0030), (0.0196, 0.0135), (0.0190, 0.0250),
             (0.0162, 0.0296), (0.0098, 0.0310), (0.0000, 0.0310)],
            M_GRAPH, (U_CX, U_CY, KNOB_Z0 + 0.0088), segs=42, flutes=(14, 0.0013))
    return p


def build_bowl():
    """透明过滤杯（带壳厚）+ 压力表镜片（同一材质）。"""
    p = Part("air_bowl")
    p.lathe([(0.0000, 0.0000), (0.0140, 0.0016), (0.0212, 0.0050), (0.0236, 0.0115),
             (0.0242, 0.0200), (0.0242, BOWL_H - 0.0100), (0.0238, BOWL_H - 0.0045),
             (0.0222, BOWL_H), (0.0210, BOWL_H - 0.0015), (0.0210, 0.0160),
             (0.0130, 0.0100), (0.0000, 0.0080)],
            M_PC, (U_CX, U_CY, BOWL_Z0), segs=20)
    # 压力表镜片（Ø42，装在表圈内侧）
    p.cyl((U_CX, GY_MOUTH + 0.0020, GAUGE_Z), 0.0212, 0.0013, M_PC, axis='Y', seg=24)
    return p


def build_bowl_guard():
    """镀锌杯护罩：4 根竖条 + 上下两道箍（车间气源件标配，也把透明杯的轮廓描出来）。"""
    p = Part("air_bowl_guard")
    h = BOWL_H - 0.0140
    zc = BOWL_Z0 + 0.0070 + h * 0.5
    for i in range(4):
        a = DEG(45.0 + 90.0 * i)
        cx = U_CX + 0.0252 * math.cos(a)
        cy = U_CY + 0.0252 * math.sin(a)
        p.box((cx, cy, zc), (0.0050, 0.0028, h), M_STEEL,
              bevel=0.0006, rot=(0.0, 0.0, math.degrees(a)))
    for dz in (0.0070, BOWL_H - 0.0070):
        p.ring((U_CX, U_CY, BOWL_Z0 + dz), 0.0252, 0.0022, M_STEEL, axis='Z', maj=24, mn=6)
    return p


def build_element():
    """杯内滤芯（烧结滤芯观感）+ 3 道箍。"""
    p = Part("air_element")
    p.lathe([(0.0000, 0.0000), (0.0135, 0.0008), (0.0150, 0.0035),
             (0.0150, 0.0720), (0.0135, 0.0750), (0.0000, 0.0760)],
            M_STEEL, (U_CX, U_CY, BOWL_Z0 + 0.0180), segs=18)
    for hh in (0.0190, 0.0380, 0.0570):
        p.ring((U_CX, U_CY, BOWL_Z0 + 0.0180 + hh), 0.0152, 0.0016, M_STEEL, axis='Z',
               maj=18, mn=6)
    return p


def build_gauge_can():
    """Ø53 压力表表壳（深灰金属，杯形，内壁下凹托住表盘）。"""
    p = Part("air_gauge_can")
    p.lathe([(0.0212, 0.0000), (0.0256, -0.0022), (0.0263, -0.0090), (0.0256, -0.0124),
             (0.0232, -0.0130), (0.0216, -0.0130), (0.0216, -0.0040), (0.0000, -0.0040)],
            M_DARK, (U_CX, GY_BACK, GAUGE_Z), axis='Y', segs=28)
    return p


def build_gauge_bezel():
    """镀锌表圈：L 形环，扣住杯口并压住镜片。"""
    p = Part("air_gauge_bezel")
    p.lathe([(0.0212, 0.0004), (0.0268, 0.0006), (0.0268, -0.0046),
             (0.0226, -0.0058), (0.0208, -0.0052), (0.0208, -0.0020)],
            M_STEEL, (U_CX, GY_MOUTH, GAUGE_Z), axis='Y', segs=28,
            cap_start=False, cap_end=False)
    return p


def build_gauge_dial():
    """高亮白表盘。"""
    p = Part("air_gauge_dial")
    p.cyl((U_CX, GY_DIAL + 0.0007, GAUGE_Z), 0.0212, 0.0014, M_DIAL, axis='Y', seg=28)
    return p


def build_gauge_marks():
    """24 道刻度（每 3 道加长），直接印在表盘面上（石墨）。"""
    p = Part("air_gauge_marks")
    y = GY_DIAL - 0.0005
    for i in range(24):
        a = 2.0 * math.pi * i / 24 + math.pi / 2.0
        long_tick = (i % 3 == 0)
        L = 0.0056 if long_tick else 0.0032
        R = 0.0172
        cx = U_CX + R * math.cos(a)
        cz = GAUGE_Z + R * math.sin(a)
        p.box((cx, y, cz), (0.0017 if long_tick else 0.0013, 0.0005, L),
              M_GRAPH, rot=(0.0, 90.0 - math.degrees(a), 0.0))
    return p


def build_gauge_needle():
    """红色指针 + 指针轴座 + 3 道超压红刻度。"""
    p = Part("air_gauge_needle")
    y = GY_DIAL - 0.0012
    a = DEG(58.0)
    c = Vector((U_CX + 0.0078 * math.cos(a), y, GAUGE_Z + 0.0078 * math.sin(a)))
    p.box((c.x, c.y, c.z), (0.0022, 0.0007, 0.0156), M_RED,
          rot=(0.0, 90.0 - math.degrees(a), 0.0))
    p.cyl((U_CX, y + 0.0004, GAUGE_Z), 0.0036, 0.0030, M_RED, axis='Y', seg=14)
    for k in (0, 1, 2):
        aa = DEG(70.0) + DEG(9.0) * k
        R = 0.0172
        cx = U_CX + R * math.cos(aa)
        cz = GAUGE_Z + R * math.sin(aa)
        p.box((cx, y + 0.0002, cz), (0.0013, 0.0005, 0.0032), M_RED,
              rot=(0.0, 90.0 - math.degrees(aa), 0.0))
    return p


def build_tube():
    """蓝色 PU 用气软管：从快插出口绕过窗台前沿，落到窗下墙的用气点。"""
    p = Part("air_tube")
    pts = [
        (U_CX + 0.0350 + 0.0430, U_CY, OUT_Z),
        (0.1900, -0.0155, OUT_Z - 0.0020),
        (0.2070, -0.0095, OUT_Z - 0.0220),
        (0.2120, -0.0015, OUT_Z - 0.0780),
        (0.2095, 0.0190, 1.3300),
        (0.2035, 0.0740, 1.1400),
        (0.1980, 0.1390, 0.9500),
        (0.1960, 0.1710, 0.8420),
        (0.1950, 0.1800, 0.8000),
        (0.1945, 0.1900, 0.7750),
        (0.1940, 0.2010, 0.7680),
    ]
    p.tube(pts, 0.0042, M_TUBE, segs=12)
    return p


def build_tube_end():
    """墙面用气点：底板 + 托架 + 卡箍（镀锌）。"""
    p = Part("air_tube_end")
    p.box((0.1940, 0.2270, 0.7620), (0.0560, 0.0080, 0.0620), M_STEEL, bevel=0.0012)
    p.box((0.1940, 0.2100, 0.7300), (0.0300, 0.0340, 0.0080), M_STEEL)
    p.cyl((0.1940, 0.2210, 0.7440), 0.0060, 0.0300, M_STEEL, axis='Y', seg=12)
    for dz in (-0.0200, 0.0200):
        p.hexnut((0.1940, 0.2205, 0.7620 + dz), 0.0068, 0.0058, M_STEEL, axis='Y')
    return p


def build_tag():
    """立管上的「压缩空气 AIR 0.7 MPa」标识牌：文字 + 瓷白底板 + 两道箍带。"""
    p = Part("air_tag")
    # 文字先加 → 材质索引 0 = 石墨
    text_mesh(p.bm, "压缩空气", 0.0205, (0.0, -0.0200, 2.4160), res=2, extrude=0.0008)
    text_mesh(p.bm, "AIR 0.7 MPa", 0.0100, (0.0, -0.0200, 2.3930), res=2, extrude=0.0006)
    p.box((0.0, -0.0168, 2.4120), (0.1080, 0.0036, 0.0680), M_WHITE, bevel=0.0012)
    for dz in (0.0250, -0.0250):
        p.ring((0.0, 0.0, 2.4120 + dz), 0.0152, 0.0018, M_STEEL, axis='Z', maj=18, mn=6)
        p.box((0.0, -0.0120, 2.4120 + dz), (0.0660, 0.0060, 0.0075), M_STEEL)
    return p


BUILDERS = [
    build_riser,
    lambda: build_bracket("air_bracket_a", BRACKET_Z[0]),
    lambda: build_bracket("air_bracket_b", BRACKET_Z[1]),
    build_valve,
    build_lever,
    build_body,
    build_knob,
    build_bowl,
    build_bowl_guard,
    build_element,
    build_gauge_can,
    build_gauge_bezel,
    build_gauge_dial,
    build_gauge_marks,
    build_gauge_needle,
    build_tube,
    build_tube_end,
    build_tag,
]


# ================================================================ 归档 / 清理 / 体检

def get_archive():
    coll = bpy.data.collections.get(ARCHIVE)
    if coll is None:
        coll = bpy.data.collections.new(ARCHIVE)   # 故意不 link 到场景
    if not coll.use_fake_user:
        coll.use_fake_user = True                  # 不 link 场景的集合，不加假用户存盘会被丢弃
    return coll


def archive_object(o, tag="replace_air_station_2026-11-19"):
    coll = get_archive()
    if not o.name.startswith("OLD_"):
        o["OLD_original_collections"] = [c.name for c in o.users_collection]
        o["OLD_archived_at"] = tag
        o["OLD_polys"] = len(o.data.polygons) if o.type == 'MESH' else 0
        o.name = "OLD_" + o.name
    o.hide_render = True
    o.hide_viewport = True
    for c in list(o.users_collection):
        c.objects.unlink(o)
    coll.objects.link(o)
    return o.name


def wipe_previous():
    """删掉上一版脚本建出来的对象（只认 air_* / AIR_STATION_*）。"""
    doomed = [o for o in bpy.data.objects
              if o.name.startswith("air_") or o.name.startswith("AIR_STATION_")]
    for o in doomed:
        me = o.data if o.type == 'MESH' else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    for me in list(bpy.data.meshes):
        if me.users == 0 and (me.name.startswith("air_") or me.name.startswith("AIR_STATION_")):
            bpy.data.meshes.remove(me)
    if doomed:
        print("wiped previous build:", len(doomed), "objects")


def old_objects():
    return [o for o in bpy.data.objects if o.name.startswith(OLD_PREFIXES)]


def main():
    root0 = bpy.data.objects.get(STATIONS[0][1])
    if root0 is not None and root0.get("air_station_rev") == REV:
        print("SKIP: already at rev", REV)
        return

    coll = bpy.data.collections.get(TARGET_COLL)
    if coll is None:
        raise RuntimeError("collection missing: " + TARGET_COLL)

    olds = old_objects()
    old_polys = sum(len(o.data.polygons) for o in olds if o.type == 'MESH')
    print("old air station objects: %d | polys: %d" % (len(olds), old_polys))

    wipe_previous()
    ensure_mats()

    parts = [b() for b in BUILDERS]
    print("new parts: %d | faces: %d" % (len(parts), sum(len(p.bm.faces) for p in parts)))

    created = []
    for idx, (cx, root_name) in enumerate(STATIONS):
        root = bpy.data.objects.get(root_name)
        if root is None:
            root = bpy.data.objects.new(root_name, None)
            if hasattr(root, "empty_display_type"):
                root.empty_display_type = 'PLAIN_AXES'
                root.empty_display_size = 0.30
            coll.objects.link(root)
        root.location = (cx, PIPE_Y, 0.0)
        root.rotation_euler = (0.0, 0.0, 0.0)
        root.scale = (1.0, 1.0, 1.0)
        root["air_station_rev"] = REV
        root["Prop_Type"] = "compressed_air_FRL_station"
        root["Asset_Origin"] = ("程序化建模（Blender bmesh，无外部素材）：管接式气源处理站 —— "
                               "Ø26 立管 + 角钢卡箍支架 + DN20 球阀 + 过滤减压阀组合"
                               "（两段式铸铝阀体 / Ø53 压力表 / 透明过滤杯 + 镀锌杯护罩 / "
                               "手动排水阀）+ Ø8 快插 + PU 软管 + 用气点支架")
        root["Source_File"] = "models/scripts/refine_air_station.py"
        root["Mount"] = "管接式：立管引自「压缩空气环网」(z=3.55)，两道角钢支架锚在墙面 y=5.88"
        root["Parts"] = " / ".join(p.name for p in parts)
        root["Gauge_D_m"] = 0.053
        root["Bowl_D_m"] = 0.048
        if idx == 0:
            for p in parts:
                created.append((p.name, p.finish(coll, root)))
            bpy.context.view_layer.update()
        else:
            for pname, ob0 in created:
                dup = ob0.copy()          # 共享 mesh data
                dup.name = ob0.name + (".001" if idx == 1 else ".002")
                dup.data = ob0.data
                coll.objects.link(dup)
                dup.parent = root
                dup.matrix_parent_inverse = Matrix.Identity(4)
                dup.location = (0.0, 0.0, 0.0)
                dup.rotation_euler = (0.0, 0.0, 0.0)
                dup.scale = (1.0, 1.0, 1.0)

    # ---- 归档旧件 ----
    for o in olds:
        print("   archived:", archive_object(o))

    # ---- 体检 ----
    bpy.context.view_layer.update()
    for cx, root_name in STATIONS:
        root = bpy.data.objects.get(root_name)
        if root is None:
            print("MISSING ROOT", root_name)
            continue
        mn = Vector((1e9, 1e9, 1e9))
        mx = Vector((-1e9, -1e9, -1e9))
        polys = 0
        tris = 0
        for ch in root.children:
            if ch.type != 'MESH':
                continue
            polys += len(ch.data.polygons)
            for pl in ch.data.polygons:
                tris += max(1, len(pl.vertices) - 2)
            for v in ch.data.vertices:
                q = ch.matrix_world @ v.co
                for i in range(3):
                    mn[i] = min(mn[i], q[i])
                    mx[i] = max(mx[i], q[i])
        print("%s | parts=%d polys=%d tris=%d | x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f "
              "| size=(%.3f, %.3f, %.3f)"
              % (root_name, len(root.children), polys, tris,
                 mn.x, mx.x, mn.y, mx.y, mn.z, mx.z,
                 mx.x - mn.x, mx.y - mn.y, mx.z - mn.z))
    print("old objects still visible:", [o.name for o in bpy.data.objects
                                        if o.name.startswith(OLD_PREFIXES)])


try:
    main()
except Exception:
    print("ERROR")
    print(traceback.format_exc())
print("DONE_REFINE_AIR_STATION_REV", REV)
