# -*- coding: utf-8 -*-
"""急停立柱（×2）+ HMI 操作台 精细化重建 — 幂等，可重跑。

【为什么重做】旧件全是"乐高"：
  · 55×55 方管立柱 + 90×66 方盒 + 一个 Ø50 球 = 「急停」的全部信息；
  · 操作台是 70×70 方管 + 一块 360×100×280 的平板 + 一片贴在板面上的玻璃字；
  · 两件的柱底都停在 z=0.02，下面什么都没有 —— 悬在地坪上方 20 mm，没有落地感；
  · 没有底座/法兰/螺栓/焊缝、没有线缆来源、没有标识、没有元件护圈、屏没有边框与内凹，
    材质上只有两种纯色，所以一眼就是积木。

【新件：按真实设备做法重画】
A. 急停立柱（ESTOP_POST_001/002，共用一份 mesh）
   Ø170 车削倒角法兰（4×M10 膨胀螺栓 + 螺母垫圈 + 柱脚环焊缝 + 4 片三角加强筋，落地 z=0.001）
    → Ø48 钢管柱（安全黄），柱身 z 0.42~0.55 挂「急停按钮 / EMERGENCY STOP」白底红字标识牌
      （两道不锈钢抱箍 + 4 铆钉 + 2 颗压紧螺栓）
    → 柱顶铸铝按钮盒（石墨喷粉 84×70×90，倒角 + 后盖板 + 4×M4 + 底部 2 个 M16 格兰头 1 用 1 堵）
      ＋ 前面板 Ø62 黄色警示盘 → Ø41 黑色护座 → Ø40 红色蘑菇头（车削球冠 + 顶面 STOP 白字）
    → Ø15 黑色波纹护管从格兰头下引，3 个不锈钢 P 型卡箍贴柱固定 → 落地接线盒（盖板 + 4 螺钉）
B. HMI 操作台（HMI_STAND_001）
   Ø200 车削底座（4×M12 膨胀螺栓 + 环焊缝 + 4 片加强筋）
    → Ø62 下段立柱 + 剖分式抱箍（双耳板 + M8 穿螺栓 + 螺母）＋ Ø49 上段套管（可调高）
    → 转座：车削顶盘 + 双耳板 + Ø10 销轴 + 开口销 + 140×130 安装板
    → 前开口钣金箱体 352×100×340（后板 + 4 侧板 + 折弯倒角）+ 后盖板（4 颗螺钉）+ 底部 2 个格兰头
    → 4.5 mm 厚拉丝不锈钢前框（4 条边条，内倒角，4 角 M4 埋头螺钉）
    → 屏幕模块：黑色铝边框（屏面内凹 7.5 mm）+ 深色屏底 + 屏显内容
      （HYDRAULIC CELL / AUTO 标题 + PRESSURE·FLOW·TEMP 三行读数 + 分隔线 + CYCLE 状态条）
    → 元件排：绿启动钮 / 黑钥匙开关（滚花）/ 运行灯 / 报警灯 / 红急停（Ø30 + 黄警示盘）+ 中文标签
    → 「HMI-1000」铭牌 + 2 根波纹护管（3 道卡箍束在立柱背面）→ 落地接线盒

【坐标约定】各自局部坐标系，原点 = 立柱轴线在地坪的投影，z=0 为地坪面，-y 朝通道（正面）。
  root 空物体放在 (cx, cy, 0)；子件局部坐标即本坐标系，不带旋转/缩放。

【只动这些东西】新建 ESTOP · * / HMI · * 对象 + ESTOP_POST_00x / HMI_STAND_001 根空物体；
旧件（安全 · 急停* / 操作台 · *）一律 OLD_ 前缀 + 隐藏 + 收进「Archive | 旧道具（可删）」。
本脚本不保存 .blend。
"""
import bpy
import bmesh
import math
import traceback
from mathutils import Vector, Matrix, Euler

REV = 5
DEG = math.radians
FONT_PATH = r"C:\Windows\Fonts\simhei.ttf"

TARGET_COLL = "Supplement | 工艺与安全设施 · 补建"
ARCHIVE = "Archive | 旧道具（可删）"
OLD_PREFIXES = ("安全 · 急停", "操作台 · ")
OWN_PREFIXES = ("ESTOP · ", "HMI · ", "ESTOP_POST_", "HMI_STAND_")

ESTOP_SITES = [(-2.55, -0.98, "ESTOP_POST_001"), (0.98, -0.98, "ESTOP_POST_002")]
HMI_SITE = (-0.38, -1.20, "HMI_STAND_001")

# ---------------------------------------------------------------- 材质（沿用场景既有词汇）
M_YEL = "补建 · 安全黄"         # 立柱 / 警示盘
M_YEL2 = "厂房 · 安全黄"         # 报警灯（略浅）
M_RED = "补建 · 急停红"          # 蘑菇头
M_GREY = "补建 · 石墨喷涂"       # 按钮盒 / 底座 / 箱体 / 边框 / 印字
M_SST = "补建 · 拉丝不锈钢"      # 法兰螺栓 / 抱箍 / 前框 / 销轴
M_WHITE = "厂房 · 瓷白"          # 标识牌底 / 印字
M_RUBBER = "补建 · 耐油橡胶"     # 波纹护管
M_GREEN = "补建 · 运行灯"        # 启动钮 / 运行灯
M_SCR_BG = "人机 · 屏底"         # 新：深色屏面
M_SCR_TX = "人机 · 屏显"         # 新：屏显浅青字

# ---------------------------------------------------------------- 急停立柱尺寸（米）
FL_R = 0.085
FL_T = 0.0105
COL_R = 0.024
COL_TOP = 0.985
BOX_C = (0.0, 0.0, 1.030)
BOX_S = (0.084, 0.070, 0.090)
BOX_FACE = BOX_C[1] - BOX_S[1] / 2.0
BOX_BOT = BOX_C[2] - BOX_S[2] / 2.0
SIGN_Z0, SIGN_Z1 = 0.4205, 0.5505
SIGN_Y = -0.0288
JBOX_Y = 0.100

# ---------------------------------------------------------------- HMI 尺寸（米）
HMI_BASE_T = 0.015
HMI_LOW_R = 0.031
HMI_UP_R = 0.0245
PANEL_Z0, PANEL_Z1 = 0.966, 1.306
PANEL_X = 0.176                  # 半宽（352）
PANEL_Y = 0.050                  # 半深（100）
BOX_FRONT = -PANEL_Y             # 箱体前面（开口）
FRAME_FRONT = -0.0545            # 前框前面（凸出箱体 4.5 mm）
WIN_X, WIN_Z0, WIN_Z1 = 0.146, 1.122, 1.286      # 前框内窗
SCR_X, SCR_Z0, SCR_Z1 = 0.133, 1.132, 1.276      # 屏可视区
SCF_Y = -0.0505                  # 屏幕铝框前面（比前框低 4 mm）
SCB_Y = -0.0345                  # 屏幕铝框后面
SCR_FACE = -0.0460               # 屏面 y（比铝框前面低 4.5 mm，再深就吃阴影）
LIFT = 0.0005                    # 屏显内容离屏面的抬升（防共面 z-fighting）
HMI_JBOX_Y = 0.095
PANEL_ZC = (PANEL_Z0 + PANEL_Z1) / 2.0


# ---------------------------------------------------------------- 材质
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
        (M_SCR_BG, (0.008, 0.014, 0.020, 1.0), 0.15, 0.060),
        (M_SCR_TX, (0.620, 0.940, 1.000, 1.0), 0.00, 0.120),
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


# ---------------------------------------------------------------- 部件容器
class Part(object):
    """一个部件 = 一个 bmesh = 一个 mesh 对象；材质按名字登记，面按引用反查。"""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []

    def _mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def paint(self, faces, mat):
        idx = self._mi(mat)
        for f in faces:
            f.material_index = idx
            f.smooth = False

    # ---- 长方体（可倒角） ---------------------------------------------------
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

    # ---- 圆环 --------------------------------------------------------------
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

    # ---- 回转体（车削）：prof = [(半径, 轴向偏移), ...] ---------------------
    def lathe(self, prof, mat, center, axis='Z', segs=24, smooth=True, flutes=None,
              cap_start=True, cap_end=True):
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
            # 只给四边形环带打平滑；收口到轴心的三角扇保持平面，
            # 否则球冠/按钮面上会出现放射状"星芒"高光（实测）
            f.material_index = idx
            f.smooth = smooth and len(f.verts) == 4
        return self

    # ---- 沿折线扫掠的护管 ---------------------------------------------------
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

    # ---- 多边形拉伸（加强筋）------------------------------------------------
    def prism(self, pts2d, off, thick, mat, plane='XZ', bevel=0.0, seg=2):
        bm = self.bm

        def P(u, v, d):
            if plane == 'XZ':
                return Vector((u, off + d, v))
            if plane == 'XY':
                return Vector((u, v, off + d))
            return Vector((off + d, u, v))

        A = [bm.verts.new(P(u, v, 0.0)) for (u, v) in pts2d]
        B = [bm.verts.new(P(u, v, thick)) for (u, v) in pts2d]
        faces = [bm.faces.new(A), bm.faces.new(list(reversed(B)))]
        n = len(A)
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new((A[i], A[j], B[j], B[i])))
        idx = self._mi(mat)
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

    # ---- 文字（可多色）----------------------------------------------------
    def text(self, body, size, loc, mat, res=2, extrude=0.0006, align='CENTER'):
        faces = text_mesh(self.bm, body, size, loc, res=res, extrude=extrude, align=align)
        self.paint(faces, mat)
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
        ob["asset"] = "estop_hmi_v%d" % REV
        return ob


def text_mesh(bm, body, size, loc_xyz, res=2, extrude=0.0006, align='CENTER'):
    """SimHei → 网格，正面朝 -Y，合并进 bm，返回新加的面列表（供按色上材质）。"""
    vf = bpy.data.fonts.get("SimHei Regular") or bpy.data.fonts.load(FONT_PATH)
    cu = bpy.data.curves.new("TMP_EH_TEXT", 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.resolution_u = res
    cu.font = vf
    tmp = bpy.data.objects.new("TMP_EH_TEXT", cu)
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
    if align == 'LEFT':
        ox = loc_xyz[0] - mn.x
    elif align == 'RIGHT':
        ox = loc_xyz[0] - mx.x
    else:
        ox = loc_xyz[0] - (mn.x + mx.x) / 2.0
    off = Vector((ox, loc_xyz[1] - mn.y, loc_xyz[2] - (mn.z + mx.z) / 2.0))
    me.transform(Matrix.Translation(off))
    before = set(f for f in bm.faces)
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    return [f for f in bm.faces if f not in before]


# ================================================================ A. 急停立柱

def es_flange():
    """Ø170 车削法兰 + 4×M10 膨胀螺栓（垫圈/螺母/外露螺杆）+ 柱脚环焊缝 + 4 片加强筋。"""
    p = Part("ESTOP · 底座法兰")
    p.lathe([(0.0, 0.0005), (FL_R - 0.0020, 0.0005), (FL_R, 0.0025),
             (FL_R, 0.0085), (FL_R - 0.0020, FL_T), (0.0, FL_T)],
            M_GREY, (0.0, 0.0, 0.0), segs=32)
    for ang in (45.0, 135.0, 225.0, 315.0):
        a = DEG(ang)
        bx, by = 0.0625 * math.cos(a), 0.0625 * math.sin(a)
        p.cyl((bx, by, 0.0116), 0.0115, 0.0022, M_SST, seg=16)
        p.hexnut((bx, by, 0.0166), 0.0095, 0.0078, M_SST)
        p.cyl((bx, by, 0.0155), 0.0050, 0.0120, M_SST, seg=12)
    p.ring((0.0, 0.0, 0.0112), COL_R + 0.0024, 0.0038, M_SST, maj=24, mn=6)
    for k in range(4):
        pts = [(COL_R + 0.0015, FL_T), (FL_R - 0.0080, FL_T), (COL_R + 0.0015, 0.0600)]
        if k == 0:
            p.prism(pts, -0.0025, 0.005, M_GREY, plane='XZ')
        elif k == 1:
            p.prism([(-u, v) for (u, v) in pts], -0.0025, 0.005, M_GREY, plane='XZ')
        elif k == 2:
            p.prism(pts, -0.0025, 0.005, M_GREY, plane='YZ')
        else:
            p.prism([(-u, v) for (u, v) in pts], -0.0025, 0.005, M_GREY, plane='YZ')
    return p


def es_column():
    """Ø48 钢管柱（安全黄）。"""
    p = Part("ESTOP · 立柱")
    p.cyl((0.0, 0.0, (FL_T + COL_TOP) / 2.0), COL_R, COL_TOP - FL_T, M_YEL, seg=24)
    for z in (0.5520, 0.4190):
        p.ring((0.0, 0.0, z), COL_R + 0.0012, 0.0016, M_YEL, maj=24, mn=6)
    return p


def es_sign():
    """柱身标识牌：白底 + 红字 + 两道抱箍 + 4 铆钉 + 2 压紧螺栓。"""
    p = Part("ESTOP · 柱身标识")
    ty = SIGN_Y - 0.0004          # 印字抬 0.4 mm，避免与牌面共面打架
    p.text("急停按钮", 0.0160, (0.0, ty, 0.5235), M_RED, res=2, extrude=0.0006)
    p.text("EMERGENCY", 0.0100, (0.0, ty, 0.4870), M_GREY, res=2, extrude=0.0005)
    p.text("STOP", 0.0100, (0.0, ty, 0.4730), M_GREY, res=2, extrude=0.0005)
    p.text("按压急停 · 旋转复位", 0.0072, (0.0, ty, 0.4430), M_GREY, res=2, extrude=0.0004)
    p.box((0.0, SIGN_Y + 0.0020, (SIGN_Z0 + SIGN_Z1) / 2.0),
          (0.0940, 0.0040, SIGN_Z1 - SIGN_Z0), M_WHITE, bevel=0.0015)
    for z in (SIGN_Z1 + 0.0080, SIGN_Z0 - 0.0080):
        p.ring((0.0, 0.0, z), COL_R + 0.0015, 0.0022, M_SST, maj=24, mn=6)
        p.hexnut((0.0, -0.0270, z), 0.0045, 0.0060, M_SST, axis='Y')
    for sx in (-0.0400, 0.0400):
        for sz in (SIGN_Z1 - 0.0165, SIGN_Z0 + 0.0165):
            p.cyl((sx, SIGN_Y + 0.0005, sz), 0.0025, 0.0012, M_SST, axis='Y', seg=10)
    return p


def es_box():
    """铸铝按钮盒：盒体 + 后盖板 + 4×M4 + 底部两个 M16 格兰头（一用一堵）。"""
    p = Part("ESTOP · 按钮盒")
    p.box(BOX_C, BOX_S, M_GREY, bevel=0.0025, seg=2)
    p.box((0.0, BOX_S[1] / 2.0 + 0.0030, BOX_C[2]), (0.0740, 0.0060, 0.0800),
          M_GREY, bevel=0.0012)
    for sx in (-0.0310, 0.0310):
        for sz in (-0.0330, 0.0330):
            p.cyl((sx, BOX_S[1] / 2.0 + 0.0066, BOX_C[2] + sz), 0.0035, 0.0032,
                  M_SST, axis='Y', seg=10)
            p.box((sx, BOX_S[1] / 2.0 + 0.0084, BOX_C[2] + sz),
                  (0.0055, 0.0008, 0.0012), M_GREY)
    # 格兰头 1（出线）
    p.hexnut((-0.0210, 0.0240, BOX_BOT + 0.0020), 0.0105, 0.0050, M_GREY)
    p.cyl((-0.0210, 0.0240, BOX_BOT - 0.0040), 0.0085, 0.0080, M_GREY, seg=16)
    # 格兰头 2（堵头）
    p.hexnut((0.0210, 0.0240, BOX_BOT + 0.0020), 0.0105, 0.0050, M_GREY)
    p.lathe([(0.0, 0.0), (0.0075, 0.0), (0.0075, 0.0045), (0.0055, 0.0075), (0.0, 0.0080)],
            M_GREY, (0.0210, 0.0240, BOX_BOT - 0.0080), segs=16)
    return p


def es_head():
    """黄警示盘 + 黑护座 + Ø40 红蘑菇（车削球冠，顶面 STOP 白字）。"""
    p = Part("ESTOP · 急停头")
    p.text("STOP", 0.0045, (0.0, BOX_FACE - 0.0275, BOX_C[2]), M_WHITE, res=2, extrude=0.0004)
    p.cyl((0.0, BOX_FACE - 0.0008, BOX_C[2]), 0.0310, 0.0016, M_YEL, axis='Y', seg=32)
    p.cyl((0.0, BOX_FACE - 0.0044, BOX_C[2]), 0.0205, 0.0072, M_GREY, axis='Y', seg=28)
    p.ring((0.0, BOX_FACE - 0.0084, BOX_C[2]), 0.0204, 0.0016, M_GREY, axis='Y', maj=28, mn=6)
    p.lathe([(0.0, -0.0190), (0.0070, -0.0188), (0.0130, -0.0186), (0.0166, -0.0180),
             (0.0190, -0.0172), (0.0198, -0.0162), (0.0200, -0.0150),
             (0.0200, -0.0095), (0.0105, -0.0050), (0.0105, 0.0)],
            M_RED, (0.0, BOX_FACE - 0.0085, BOX_C[2]), axis='Y', segs=28)
    return p


def es_cable():
    """Ø15 黑色波纹护管：按钮盒格兰头 → 贴柱背下行 → 落地接线盒，3 道 P 型卡箍。"""
    p = Part("ESTOP · 线缆")
    pts = [(-0.0210, 0.0240, BOX_BOT - 0.0080),
           (-0.0210, 0.0330, 0.9560),
           (-0.0150, 0.0420, 0.9100),
           (-0.0060, 0.0448, 0.8200),
           (0.0000, 0.0445, 0.6500),
           (0.0000, 0.0445, 0.4000),
           (0.0000, 0.0445, 0.1500),
           (0.0000, 0.0560, 0.0800),
           (0.0000, 0.0800, 0.0580),
           (0.0000, JBOX_Y, 0.0520)]
    p.tube(pts, 0.0075, M_RUBBER, segs=12)
    for z in (0.9100, 0.6200, 0.3100):
        p.box((0.0, 0.0340, z), (0.0140, 0.0300, 0.0090), M_SST, bevel=0.0008)
        p.cyl((0.0, 0.0470, z), 0.0038, 0.0035, M_SST, axis='Y', seg=10)
    return p


def es_jbox():
    """落地接线盒：盒体 + 盖板 + 4 颗螺钉 + 顶部进线接头。"""
    p = Part("ESTOP · 接线盒")
    p.box((0.0, JBOX_Y, 0.0235), (0.0620, 0.0620, 0.0450), M_GREY, bevel=0.0020)
    p.box((0.0, JBOX_Y, 0.0475), (0.0660, 0.0660, 0.0040), M_GREY, bevel=0.0012)
    for sx in (-0.0255, 0.0255):
        for sy in (-0.0255, 0.0255):
            p.cyl((sx, JBOX_Y + sy, 0.0498), 0.0030, 0.0022, M_SST, seg=10)
    p.cyl((0.0, JBOX_Y, 0.0510), 0.0105, 0.0070, M_GREY, seg=16)
    p.hexnut((0.0, JBOX_Y, 0.0550), 0.0125, 0.0050, M_GREY)
    return p


# ================================================================ B. HMI 操作台

def hmi_base():
    """Ø200 车削底座 + 4×M12 膨胀螺栓 + 环焊缝 + 4 片加强筋。"""
    p = Part("HMI · 底座")
    p.lathe([(0.0, 0.0010), (0.0960, 0.0010), (0.1000, 0.0050),
             (0.1000, 0.0110), (0.0960, HMI_BASE_T), (0.0, HMI_BASE_T)],
            M_GREY, (0.0, 0.0, 0.0), segs=40)
    for ang in (45.0, 135.0, 225.0, 315.0):
        a = DEG(ang)
        bx, by = 0.0740 * math.cos(a), 0.0740 * math.sin(a)
        p.cyl((bx, by, 0.0162), 0.0125, 0.0024, M_SST, seg=16)
        p.hexnut((bx, by, 0.0218), 0.0105, 0.0088, M_SST)
        p.cyl((bx, by, 0.0200), 0.0056, 0.0130, M_SST, seg=12)
    p.ring((0.0, 0.0, 0.0158), HMI_LOW_R + 0.0024, 0.0040, M_SST, maj=32, mn=6)
    for k in range(4):
        pts = [(HMI_LOW_R + 0.0015, HMI_BASE_T), (0.0900, HMI_BASE_T),
               (HMI_LOW_R + 0.0015, 0.0700)]
        if k == 0:
            p.prism(pts, -0.0028, 0.0056, M_GREY, plane='XZ')
        elif k == 1:
            p.prism([(-u, v) for (u, v) in pts], -0.0028, 0.0056, M_GREY, plane='XZ')
        elif k == 2:
            p.prism(pts, -0.0028, 0.0056, M_GREY, plane='YZ')
        else:
            p.prism([(-u, v) for (u, v) in pts], -0.0028, 0.0056, M_GREY, plane='YZ')
    return p


def hmi_column_low():
    """Ø62 下段立柱（石墨喷粉）。"""
    p = Part("HMI · 立柱下段")
    p.cyl((0.0, 0.0, (HMI_BASE_T + 0.690) / 2.0), HMI_LOW_R, 0.690 - HMI_BASE_T,
          M_GREY, seg=32)
    return p


def hmi_clamp():
    """剖分式抱箍：套环 + 双耳板 + M8 穿螺栓 + 螺母。"""
    p = Part("HMI · 抱箍")
    p.cyl((0.0, 0.0, 0.6750), HMI_LOW_R + 0.0035, 0.0420, M_SST, seg=32)
    p.ring((0.0, 0.0, 0.6505), HMI_LOW_R + 0.0035, 0.0018, M_SST, maj=32, mn=6)
    p.ring((0.0, 0.0, 0.6995), HMI_LOW_R + 0.0035, 0.0018, M_SST, maj=32, mn=6)
    for sx in (-0.0200, 0.0200):
        p.box((sx, -0.0385, 0.6750), (0.0150, 0.0160, 0.0440), M_SST, bevel=0.0012)
    p.cyl((0.0, -0.0462, 0.6750), 0.0040, 0.0860, M_SST, axis='X', seg=12)
    p.hexnut((0.0400, -0.0462, 0.6750), 0.0072, 0.0070, M_SST, axis='X')
    p.cyl((-0.0400, -0.0462, 0.6750), 0.0030, 0.0080, M_SST, axis='X', seg=10)
    return p


def hmi_column_up():
    """Ø49 上段套管（拉丝不锈钢）。"""
    p = Part("HMI · 立柱上段")
    p.cyl((0.0, 0.0, (0.6700 + 0.9300) / 2.0), HMI_UP_R, 0.9300 - 0.6700, M_SST, seg=28)
    return p


def hmi_head():
    """转座：车削顶盘 + 双耳板 + Ø10 销轴 + 开口销 + 140×130 安装板。"""
    p = Part("HMI · 转座")
    p.lathe([(0.0, 0.9300), (0.0430, 0.9300), (0.0450, 0.9325),
             (0.0450, 0.9420), (0.0430, 0.9445), (0.0, 0.9445)],
            M_GREY, (0.0, 0.0, 0.0), segs=32)
    for sx in (-0.0320, 0.0320):
        p.box((sx, 0.0, 0.9535), (0.0110, 0.0560, 0.0200), M_SST, bevel=0.0012)
    p.box((0.0, 0.0, 0.9605), (0.1400, 0.1300, 0.0100), M_SST, bevel=0.0020)
    p.cyl((0.0, 0.0, 0.9565), 0.0050, 0.0860, M_SST, axis='X', seg=14)
    p.box((0.0455, 0.0, 0.9565), (0.0040, 0.0120, 0.0032), M_SST)
    p.box((0.0475, 0.0, 0.9565), (0.0050, 0.0035, 0.0130), M_SST)
    return p


def hmi_shell():
    """前开口钣金箱体：后板 + 4 侧板（折弯倒角）+ 后盖板 + 底部 2 个格兰头。"""
    p = Part("HMI · 箱体")
    t = 0.008
    p.box((0.0, PANEL_Y - t / 2.0, PANEL_ZC), (PANEL_X * 2.0, t, PANEL_Z1 - PANEL_Z0),
          M_GREY, bevel=0.0015)
    for sx in (-1.0, 1.0):
        p.box((sx * (PANEL_X - t / 2.0), 0.0, PANEL_ZC), (t, PANEL_Y * 2.0,
                                                          PANEL_Z1 - PANEL_Z0),
              M_GREY, bevel=0.0015)
    for sz in (PANEL_Z0 + t / 2.0, PANEL_Z1 - t / 2.0):
        p.box((0.0, 0.0, sz), (PANEL_X * 2.0, PANEL_Y * 2.0, t), M_GREY, bevel=0.0015)
    p.box((0.0, PANEL_Y + 0.0030, PANEL_ZC), (0.3300, 0.0060, 0.3180),
          M_GREY, bevel=0.0012)
    for sx in (-0.1500, 0.1500):
        for sz in (-0.1450, 0.1450):
            p.cyl((sx, PANEL_Y + 0.0066, PANEL_ZC + sz), 0.0035, 0.0032,
                  M_SST, axis='Y', seg=10)
            p.box((sx, PANEL_Y + 0.0084, PANEL_ZC + sz), (0.0055, 0.0008, 0.0012), M_GREY)
    for sx in (-0.0900, 0.0900):
        p.hexnut((sx, 0.0380, PANEL_Z0 + 0.0020), 0.0105, 0.0050, M_GREY)
        p.cyl((sx, 0.0380, PANEL_Z0 - 0.0045), 0.0085, 0.0080, M_GREY, seg=16)
    return p


def hmi_bezel():
    """4.5 mm 拉丝不锈钢前框（4 条边条 + 4 角 M4 埋头螺钉）。"""
    p = Part("HMI · 前框")
    yc = (BOX_FRONT + FRAME_FRONT) / 2.0
    t = abs(FRAME_FRONT - BOX_FRONT)
    w = PANEL_X * 2.0
    p.box((0.0, yc, (WIN_Z1 + PANEL_Z1) / 2.0), (w, t, PANEL_Z1 - WIN_Z1),
          M_SST, bevel=0.0012, seg=2)
    p.box((0.0, yc, (PANEL_Z0 + WIN_Z0) / 2.0), (w, t, WIN_Z0 - PANEL_Z0),
          M_SST, bevel=0.0012, seg=2)
    for sx in (-1.0, 1.0):
        p.box((sx * (WIN_X + PANEL_X) / 2.0, yc, PANEL_ZC),
              (PANEL_X - WIN_X, t, WIN_Z1 - WIN_Z0), M_SST, bevel=0.0012, seg=2)
    for sx in (-(PANEL_X - 0.0160), PANEL_X - 0.0160):
        for sz in (PANEL_Z0 + 0.0160, PANEL_Z1 - 0.0160):
            p.cyl((sx, FRAME_FRONT - 0.0005, sz), 0.0038, 0.0016, M_SST, axis='Y', seg=12)
            p.box((sx, FRAME_FRONT - 0.0014, sz), (0.0060, 0.0006, 0.0016), M_GREY)
    return p


def hmi_screen():
    """屏幕模块：黑铝边框（4 条，屏面内凹 7.5 mm）+ 深色屏底。"""
    p = Part("HMI · 屏幕")
    yc = (SCF_Y + SCB_Y) / 2.0
    t = SCB_Y - SCF_Y
    p.box((0.0, yc, (SCR_Z1 + 1.2900) / 2.0), (0.2960, t, 1.2900 - SCR_Z1), M_GREY, bevel=0.0010)
    p.box((0.0, yc, (1.1180 + SCR_Z0) / 2.0), (0.2960, t, SCR_Z0 - 1.1180), M_GREY, bevel=0.0010)
    for sx in (-1.0, 1.0):
        p.box((sx * (SCR_X + 0.1480) / 2.0, yc, (SCR_Z0 + SCR_Z1) / 2.0),
              (0.1480 - SCR_X, t, SCR_Z1 - SCR_Z0), M_GREY, bevel=0.0010)
    p.box((0.0, SCR_FACE + 0.0040, (SCR_Z0 + SCR_Z1) / 2.0),
          (0.2800, 0.0080, 0.1500), M_SCR_BG)
    return p


def hmi_content():
    """屏显内容：标题 + 三行读数 + 状态条（浅青字 / 细线）。"""
    p = Part("HMI · 屏显内容")
    y = SCR_FACE - LIFT             # 字面（比屏面抬 0.5 mm）
    yl = SCR_FACE - LIFT - 0.0001   # 分隔线中心
    xl, xr = -0.1230, 0.1230
    p.text("HYDRAULIC CELL", 0.0095, (xl, y, 1.2500), M_SCR_TX, res=2, extrude=0.0004, align='LEFT')
    p.text("AUTO", 0.0080, (xr, y, 1.2500), M_SCR_TX, res=2, extrude=0.0004, align='RIGHT')
    p.box((0.0, yl, 1.2400), (0.2460, 0.0005, 0.0008), M_SCR_TX)
    rows = [("PRESSURE", "12.6 MPa", 1.2185), ("FLOW", "48.0 L/min", 1.1945),
            ("TEMP", "41.2 C", 1.1705)]
    for label, value, z in rows:
        p.text(label, 0.0070, (xl, y, z), M_SCR_TX, res=2, extrude=0.0004, align='LEFT')
        p.text(value, 0.0090, (xr, y, z), M_SCR_TX, res=2, extrude=0.0004, align='RIGHT')
    p.box((0.0, yl, 1.1560), (0.2460, 0.0005, 0.0008), M_SCR_TX)
    p.text("CYCLE 0128", 0.0070, (xl, y, 1.1460), M_SCR_TX, res=2, extrude=0.0004, align='LEFT')
    p.text("RUN  OK", 0.0070, (xr, y, 1.1460), M_SCR_TX, res=2, extrude=0.0004, align='RIGHT')
    p.box((0.0, yl, 1.1380), (0.2460, 0.0005, 0.0022), M_SCR_TX)
    return p


def hmi_buttons():
    """元件排：绿启动 / 钥匙开关 / 运行灯 / 报警灯 / 红急停 + 中文标签。

    按钮头一律「柱身 + 倒角截顶锥」而不是车削球冠：收口到轴心的三角扇即使打平滑，
    在浅球面上也会出现放射状星芒 / 碎瓣高光（实测两次），截顶锥的平顶是正多边形，
    着色正确且更像 XB5 的实心按钮。
    """
    p = Part("HMI · 按钮组")
    Z = 1.0620
    y0 = FRAME_FRONT
    # --- 绿色启动按钮 ---
    x = -0.1250
    p.cyl((x, y0 - 0.0020, Z), 0.0145, 0.0040, M_SST, axis='Y', seg=28)
    p.cyl((x, y0 - 0.0062, Z), 0.0110, 0.0044, M_GREEN, axis='Y', seg=28)
    p.cyl((x, y0 - 0.0096, Z), 0.0110, 0.0024, M_GREEN, axis='Y', seg=28, r2=0.0094)
    # --- 钥匙开关（滚花旋钮 + 倒角 + 钥匙槽）---
    x = -0.0580
    p.cyl((x, y0 - 0.0020, Z), 0.0145, 0.0040, M_SST, axis='Y', seg=28)
    p.lathe([(0.0115, 0.0), (0.0115, 0.0086)], M_GREY, (x, y0 - 0.0040, Z),
            axis='Y', segs=28, flutes=(12, 0.0006))
    p.cyl((x, y0 - 0.0136, Z), 0.0115, 0.0018, M_GREY, axis='Y', seg=28, r2=0.0098)
    p.box((x, y0 - 0.0151, Z), (0.0018, 0.0012, 0.0075), M_WHITE)
    # --- 运行灯 / 报警灯 ---
    for x, mat in ((0.0040, M_GREEN), (0.0450, M_YEL2)):
        p.cyl((x, y0 - 0.0020, Z), 0.0125, 0.0040, M_SST, axis='Y', seg=24)
        p.cyl((x, y0 - 0.0055, Z), 0.0105, 0.0030, M_GREY, axis='Y', seg=24)
        p.cyl((x, y0 - 0.0088, Z), 0.0098, 0.0036, mat, axis='Y', seg=24, r2=0.0072)
    # --- 红色急停（Ø30 + 黄警示盘）---
    x = 0.1250
    p.cyl((x, y0 - 0.0008, Z), 0.0195, 0.0016, M_YEL, axis='Y', seg=28)
    p.cyl((x, y0 - 0.0041, Z), 0.0150, 0.0050, M_GREY, axis='Y', seg=28)
    p.lathe([(0.0, -0.0170), (0.0060, -0.0168), (0.0100, -0.0166), (0.0130, -0.0160),
             (0.0146, -0.0152), (0.0150, -0.0140), (0.0150, -0.0128),
             (0.0150, -0.0082), (0.0080, -0.0044), (0.0080, 0.0)],
            M_RED, (x, y0 - 0.0066, Z), axis='Y', segs=28)
    for x, s in ((-0.1250, "启动"), (-0.0580, "钥匙"), (0.0040, "运行"),
                 (0.0450, "报警"), (0.1250, "急停")):
        p.text(s, 0.0068, (x, y0 - 0.0004, 1.0250), M_GREY, res=2, extrude=0.0004)
    return p


def hmi_nameplate():
    """型号字：刻在前框顶部窄边条上（比面板上再贴一块 5 mm 小铭牌更清楚）。"""
    p = Part("HMI · 铭牌")
    p.text("HMI-1000  ·  HYDRAULIC CELL", 0.0090, (0.0, FRAME_FRONT - 0.0004, 1.2960),
           M_GREY, res=2, extrude=0.0004, align='CENTER')
    return p


def hmi_cable():
    """2 根波纹护管：箱底格兰头 → 并拢贴立柱背面下行 → 落地接线盒，3 道不锈钢卡箍。"""
    p = Part("HMI · 线缆")
    for sx in (-0.0900, 0.0900):
        s = 1.0 if sx > 0 else -1.0
        pts = [(sx, 0.0380, PANEL_Z0 - 0.0085),
               (sx, 0.0400, 0.9400),
               (sx * 0.7800, 0.0415, 0.9050),
               (sx * 0.4500, 0.0415, 0.8600),
               (sx * 0.2200, 0.0392, 0.8000),
               (sx * 0.1800, 0.0388, 0.5000),
               (sx * 0.1600, 0.0388, 0.2000),
               (sx * 0.1200, 0.0450, 0.0900),
               (sx * 0.0600, 0.0700, 0.0560),
               (0.0, HMI_JBOX_Y - 0.0100, 0.0520)]
        p.tube(pts, 0.0072, M_RUBBER, segs=10)
    for z in (0.8400, 0.5500, 0.2500):
        p.box((0.0, 0.0330, z), (0.0620, 0.0300, 0.0075), M_SST, bevel=0.0008)
        for sx in (-0.0230, 0.0230):
            p.cyl((sx, 0.0465, z), 0.0032, 0.0035, M_SST, axis='Y', seg=10)
    return p


def hmi_jbox():
    """落地接线盒。"""
    p = Part("HMI · 接线盒")
    p.box((0.0, HMI_JBOX_Y, 0.0235), (0.0680, 0.0680, 0.0450), M_GREY, bevel=0.0020)
    p.box((0.0, HMI_JBOX_Y, 0.0475), (0.0720, 0.0720, 0.0040), M_GREY, bevel=0.0012)
    for sx in (-0.0280, 0.0280):
        for sy in (-0.0280, 0.0280):
            p.cyl((sx, HMI_JBOX_Y + sy, 0.0498), 0.0030, 0.0022, M_SST, seg=10)
    p.cyl((0.0, HMI_JBOX_Y, 0.0510), 0.0125, 0.0070, M_GREY, seg=16)
    p.hexnut((0.0, HMI_JBOX_Y, 0.0550), 0.0145, 0.0050, M_GREY)
    return p


ESTOP_BUILDERS = [es_flange, es_column, es_sign, es_box, es_head, es_cable, es_jbox]
HMI_BUILDERS = [hmi_base, hmi_column_low, hmi_clamp, hmi_column_up, hmi_head, hmi_shell,
                hmi_bezel, hmi_screen, hmi_content, hmi_buttons, hmi_nameplate,
                hmi_cable, hmi_jbox]


# ================================================================ 归档 / 清理 / 体检

def get_archive():
    coll = bpy.data.collections.get(ARCHIVE)
    if coll is None:
        coll = bpy.data.collections.new(ARCHIVE)
    if not coll.use_fake_user:
        coll.use_fake_user = True
    return coll


def archive_object(o, tag="replace_estop_hmi_2026-11-20"):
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
    doomed = [o for o in bpy.data.objects if o.name.startswith(OWN_PREFIXES)]
    for o in doomed:
        me = o.data if o.type == 'MESH' else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    for me in list(bpy.data.meshes):
        if me.users == 0 and me.name.startswith(("ESTOP · ", "HMI · ")):
            bpy.data.meshes.remove(me)
    if doomed:
        print("wiped previous build:", len(doomed), "objects")


def bbox_of(objs):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for v in o.data.vertices:
            q = o.matrix_world @ v.co
            for i in range(3):
                mn[i] = min(mn[i], q[i])
                mx[i] = max(mx[i], q[i])
    return mn, mx


def report(root_names):
    bpy.context.view_layer.update()
    for rn in root_names:
        root = bpy.data.objects.get(rn)
        if root is None:
            print("MISSING ROOT", rn)
            continue
        kids = [c for c in root.children if c.type == 'MESH']
        polys = sum(len(c.data.polygons) for c in kids)
        tris = 0
        for c in kids:
            for pl in c.data.polygons:
                tris += max(1, len(pl.vertices) - 2)
        mn, mx = bbox_of(kids)
        print("%s | parts=%d polys=%d tris=%d | x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f"
              % (rn, len(kids), polys, tris, mn.x, mx.x, mn.y, mx.y, mn.z, mx.z))
        if mn.z > 0.0016:
            print("   !! 悬空 %.1f mm" % (mn.z * 1000.0))
        for c in kids:
            print("     - %-22s p=%-6d %s" % (c.name, len(c.data.polygons),
                                              ",".join(m.name for m in c.data.materials)))


def main():
    root0 = bpy.data.objects.get(ESTOP_SITES[0][2])
    if root0 is not None and root0.get("estop_hmi_rev") == REV:
        print("SKIP: already at rev", REV)
        return

    coll = bpy.data.collections.get(TARGET_COLL)
    if coll is None:
        raise RuntimeError("collection missing: " + TARGET_COLL)

    olds = [o for o in bpy.data.objects if o.name.startswith(OLD_PREFIXES)]
    print("old objects: %d | polys: %d | animated: %s"
          % (len(olds), sum(len(o.data.polygons) for o in olds if o.type == 'MESH'),
             [o.name for o in olds if o.animation_data is not None]))

    wipe_previous()
    ensure_mats()

    # ---- 急停立柱（一套 mesh，两处实例） ----
    es_parts = [b() for b in ESTOP_BUILDERS]
    print("estop parts: %d | faces: %d"
          % (len(es_parts), sum(len(p.bm.faces) for p in es_parts)))
    made = []
    for idx, (cx, cy, root_name) in enumerate(ESTOP_SITES):
        root = bpy.data.objects.get(root_name)
        if root is None:
            root = bpy.data.objects.new(root_name, None)
            if hasattr(root, "empty_display_type"):
                root.empty_display_type = 'PLAIN_AXES'
                root.empty_display_size = 0.25
            coll.objects.link(root)
        root.location = (cx, cy, 0.0)
        root.rotation_euler = (0.0, 0.0, 0.0)
        root.scale = (1.0, 1.0, 1.0)
        root["estop_hmi_rev"] = REV
        root["deviceCode"] = root_name
        root["deviceType"] = "safety_estop_post"
        root["Prop_Type"] = "factory_estop_pillar"
        root["Asset_Origin"] = ("程序化建模（Blender bmesh，无外部素材）：Ø170 落地法兰 + 4×M10 膨胀螺栓 + "
                                "Ø48 钢管柱 + 柱身标识牌（双抱箍）+ 铸铝按钮盒（Ø40 蘑菇头 / 双格兰头）"
                                " + 波纹护管 + 落地接线盒")
        root["Source_File"] = "models/scripts/refine_estop_hmi.py"
        root["Mount"] = "落地法兰，4×M10 膨胀螺栓锚在环氧地坪 z=0"
        root["Height_m"] = 1.075
        root["Parts"] = " / ".join(p.name for p in es_parts)
        if idx == 0:
            for p in es_parts:
                made.append((p.name, p.finish(coll, root)))
            bpy.context.view_layer.update()
        else:
            for pname, ob0 in made:
                dup = ob0.copy()
                dup.name = ob0.name + ".001"
                dup.data = ob0.data
                coll.objects.link(dup)
                dup.parent = root
                dup.matrix_parent_inverse = Matrix.Identity(4)
                dup.location = (0.0, 0.0, 0.0)
                dup.rotation_euler = (0.0, 0.0, 0.0)
                dup.scale = (1.0, 1.0, 1.0)

    # ---- HMI 操作台 ----
    hmi_parts = [b() for b in HMI_BUILDERS]
    print("hmi parts: %d | faces: %d"
          % (len(hmi_parts), sum(len(p.bm.faces) for p in hmi_parts)))
    cx, cy, root_name = HMI_SITE
    root = bpy.data.objects.get(root_name)
    if root is None:
        root = bpy.data.objects.new(root_name, None)
        if hasattr(root, "empty_display_type"):
            root.empty_display_type = 'PLAIN_AXES'
            root.empty_display_size = 0.35
        coll.objects.link(root)
    root.location = (cx, cy, 0.0)
    root.rotation_euler = (0.0, 0.0, 0.0)
    root.scale = (1.0, 1.0, 1.0)
    root["estop_hmi_rev"] = REV
    root["deviceCode"] = root_name
    root["deviceType"] = "hmi_operator_station"
    root["Prop_Type"] = "factory_hmi_stand"
    root["Asset_Origin"] = ("程序化建模（Blender bmesh，无外部素材）：Ø200 落地底座 + 4×M12 膨胀螺栓 + "
                            "Ø62/Ø49 两段式立柱 + 剖分抱箍 + 销轴转座 + 352×100×340 钣金箱体 + "
                            "拉丝不锈钢前框 + 黑铝边框屏（内凹）+ 元件排（启动/钥匙/运行/报警/急停）")
    root["Source_File"] = "models/scripts/refine_estop_hmi.py"
    root["Mount"] = "落地底座，4×M12 膨胀螺栓锚在环氧地坪 z=0"
    root["Panel_Center_Z"] = PANEL_ZC
    root["Parts"] = " / ".join(p.name for p in hmi_parts)
    for p in hmi_parts:
        p.finish(coll, root)

    for o in olds:
        print("   archived:", archive_object(o))

    report([ESTOP_SITES[0][2], ESTOP_SITES[1][2], HMI_SITE[2]])


try:
    main()
except Exception:
    print("ERROR")
    print(traceback.format_exc())
