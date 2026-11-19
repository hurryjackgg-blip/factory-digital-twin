# -*- coding: utf-8 -*-
"""PROPS_002 / 室内消火栓箱 —— 用真实尺寸的程序化模型替换场景里的 6 面粗糙红盒子。

旧件（Hall | 机电消防与照明，共 2294 面）：
  消火栓箱体(6) / 消防箱玻璃门(6) / 消防盘芯(26) / 消防标识(1070) / 消防软管喷枪(26)，
  东西墙各一组（东侧多一个 消防卷盘.001）。

新件 FIRE_HYDRANT_001/002：950 x 700 x 240 明装单栓箱（SN65 消火栓 + 消防软管卷盘），
  米、真实几何倒角、纯 PBR 基础色、中文标识用 SimHei 转网格（不打贴图）。
幂等：根空物体 props_hydrant_rev 判重（rev 变化时先拆上一版）；
  旧件全部进「Archive | 旧道具（可删）」，可逐件恢复。
不保存 .blend、不导出 GLB。

跑法：
  & C:\\dev\\chizhouxueyuan25jike2ban2\\models\\scripts\\bridge_pwsh.ps1 codefile `
      C:\\dev\\chizhouxueyuan25jike2ban2\\models\\scripts\\props_fire_hydrant.py
"""
import bpy
import bmesh
import math
import traceback
from mathutils import Vector, Matrix, Euler

REV = 5
DRY_RUN = False          # True = 只建模 + 打印，不归档旧件

# ---------------------------------------------------------------- 尺寸（米，真实产品尺寸）
W, D, H = 0.700, 0.220, 0.950     # 箱体外宽 / 进深 / 高
T = 0.004                          # 钢板厚
FW, FD = 0.050, 0.024              # 前脸框宽 / 框深
Y_BACK = 5.842                     # 箱体背面贴墙（窗台前沿 y=5.840，留 2 mm）
Z_BASE = 0.570                     # 箱体底面标高（沿用旧件，安装高度不变）
INSTANCES = [(-10.0, "FIRE_HYDRANT_001"), (8.0, "FIRE_HYDRANT_002")]
TARGET_COLL = "Hall | 机电消防与照明"
ARCHIVE = "Archive | 旧道具（可删）"
OLD_NAMES = ["消火栓箱体", "消火栓箱体.001",
             "消防箱玻璃门", "消防箱玻璃门.001",
             "消防盘芯", "消防盘芯.001",
             "消防标识", "消防标识.001",
             "消防软管喷枪", "消防软管喷枪.001",
             "消防卷盘.001"]

M_RED, M_WHITE, M_STEEL = "厂房 · 消防红", "厂房 · 瓷白", "厂房 · 镀锌及不锈钢"
M_DARK, M_GLASS, M_RUBBER = "厂房 · 深灰金属", "厂房 · 窗玻璃", "厂房 · 橡胶"
M_CLEAR = "道具 · 消火栓箱玻璃"
FONT_PATH = r"C:\Windows\Fonts\simhei.ttf"

DEG = math.radians


def get_mat(name):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def ensure_clear_glass():
    """专用清洁玻璃：建筑的「厂房 · 窗玻璃」是 alpha 0.26 + 青色调，会把箱内设备洗成一片蓝；
    这里新建低反射高透的道具玻璃（纯 PBR 基础色，无贴图）。"""
    m = get_mat(M_CLEAR)
    m.use_nodes = True
    bsdf = None
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            bsdf = n
            break
    if bsdf is not None:
        bsdf.inputs['Base Color'].default_value = (0.78, 0.82, 0.84, 1.0)
        bsdf.inputs['Alpha'].default_value = 0.045
        bsdf.inputs['Roughness'].default_value = 0.025
        bsdf.inputs['Metallic'].default_value = 0.0
    for attr, val in (("blend_method", 'HASHED'), ("surface_render_method", 'DITHERED'),
                      ("use_transparent_shadow", True), ("use_backface_culling", False)):
        try:
            setattr(m, attr, val)
        except Exception:
            pass
    return m


class Part(object):
    """一个部件 = 一个 bmesh = 一个 mesh 对象；材质按名字登记，顺序写进 mesh.materials。

    注意：面索引切片在 bevel 之后不可靠（bevel 会复用槽位），所以一律按顶点反查面。
    """

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []

    # ---- internals -------------------------------------------------
    def _mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    # ---- primitives ------------------------------------------------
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
            # 倒角面直接继承本件材质（material=idx），不依赖面索引顺序
            bmesh.ops.bevel(bm, geom=list(edges), offset=bevel, segments=seg,
                            affect='EDGES', clamp_overlap=True, profile=0.5,
                            material=idx)
        return self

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

    def ring(self, c, R, r, mat, axis='Y', maj=24, mn=8, smooth=True):
        """圆环（卷盘胶管 / 轮缘 / 手轮外圈）"""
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

    # ---- finish ----------------------------------------------------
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
        return ob


def text_mesh(bm, body, size, loc_xyz, res=5, extrude=0.0015):
    """SimHei 中文 → 网格，正面朝 -Y（房间方向），合并进 bm。"""
    vf = bpy.data.fonts.get("SimHei Regular") or bpy.data.fonts.load(FONT_PATH)
    cu = bpy.data.curves.new("TMP_HYD_TEXT", 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.resolution_u = res
    cu.font = vf
    tmp = bpy.data.objects.new("TMP_HYD_TEXT", cu)
    bpy.context.scene.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg), depsgraph=dg)
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.curves.remove(cu)
    # 文字默认躺在 XY 平面、法线 +Z；绕 X 转 +90° → 法线 -Y、字向上为 +Z
    me.transform(Matrix.Rotation(DEG(90), 4, 'X'))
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


# ---------------------------------------------------------------- 部件建模（局部坐标）
# 局部原点：箱体背面与底面基准；x 居中，y: 0（靠墙）→ -D（朝房间），z: 0..H
def build_cabinet():
    p = Part("hydrant_cabinet")
    # 背板 / 侧板 / 顶板 / 底板
    p.box((0.0, -T / 2, H / 2), (W, T, H), M_RED)
    p.box((-(W / 2 - T / 2), -D / 2, H / 2), (T, D, H), M_RED)
    p.box(((W / 2 - T / 2), -D / 2, H / 2), (T, D, H), M_RED)
    p.box((0.0, -D / 2, H - T / 2), (W - 2 * T, D, T), M_RED)
    p.box((0.0, -D / 2, T / 2), (W - 2 * T, D, T), M_RED)
    # 前脸框（开口 x ±(W/2-FW)=±0.30，z 0.05..0.90），外沿 2 mm 倒角
    fy = -D + FD / 2
    p.box((0.0, fy, H - FW / 2), (W, FD, FW), M_RED, bevel=0.002, seg=2)
    p.box((0.0, fy, FW / 2), (W, FD, FW), M_RED, bevel=0.002, seg=2)
    p.box((-(W / 2 - FW / 2), fy, H / 2), (FW, FD, H - 2 * FW), M_RED, bevel=0.002, seg=2)
    p.box(((W / 2 - FW / 2), fy, H / 2), (FW, FD, H - 2 * FW), M_RED, bevel=0.002, seg=2)
    # 内衬白板（让玻璃后面的内腔不发黑）
    p.box((0.0, -T - 0.001, H / 2), (W - 2 * T - 0.006, 0.002, H - 2 * T - 0.006), M_WHITE)
    # 底部两个挂架（明装箱挂墙用，露出箱底 3 cm）
    for sx in (-0.22, 0.22):
        p.box((sx, -0.055, -0.015), (0.060, 0.110, 0.030), M_DARK, bevel=0.0015)
    # 铭牌底板（玻璃前方，白字压在上面）
    p.box((0.0, -0.1932, 0.780), (0.360, 0.0035, 0.100), M_RED, bevel=0.0015)
    return p


def build_door():
    p = Part("hydrant_door")
    z0, z1 = 0.052, 0.898          # 门扇外形
    dy, th = -0.187, 0.018         # 门厚（嵌在前脸框里侧）
    bw = 0.030                     # 门框铝型材宽
    p.box((0.0, dy, z1 - bw / 2), (0.596, th, bw), M_STEEL, bevel=0.0015)
    p.box((0.0, dy, z0 + bw / 2), (0.596, th, bw), M_STEEL, bevel=0.0015)
    p.box((-(0.298 - bw / 2), dy, (z0 + z1) / 2), (bw, th, (z1 - z0) - 2 * bw), M_STEEL, bevel=0.0015)
    p.box(((0.298 - bw / 2), dy, (z0 + z1) / 2), (bw, th, (z1 - z0) - 2 * bw), M_STEEL, bevel=0.0015)
    # 5 mm 钢化玻璃（道具专用清洁玻璃）
    p.box((0.0, -0.188, (z0 + z1) / 2), (0.536, 0.006, (z1 - z0) - 2 * bw), M_CLEAR)
    # 执手 + 锁芯
    p.box((0.283, -0.204, 0.500), (0.020, 0.016, 0.110), M_STEEL, bevel=0.002)
    p.cyl((0.283, -0.203, 0.360), 0.011, 0.014, M_DARK, axis='Y', seg=16)
    # 合页 x2
    for hz in (0.200, 0.760):
        p.cyl((-0.296, -0.196, hz), 0.009, 0.060, M_STEEL, axis='Z', seg=14)
    return p


def build_reel():
    """消防软管卷盘：实心后盘面（贴箱内） + 前辐条轮缘（朝房间，露出盘绕的胶管）+ 轴/挂板

    局部 -y 才是朝房间的方向：后盘面 y 最小绝对值，前轮缘 y 最大绝对值。
    """
    p = Part("hydrant_reel")
    cx, cz = -0.145, 0.520
    p.cyl((cx, -0.072, cz), 0.150, 0.012, M_RED, axis='Y', seg=32)         # 后盘面（实心）
    for hy in (-0.092, -0.108, -0.124):                                    # 3 圈盘绕胶管
        p.ring((cx, hy, cz), 0.112, 0.0115, M_RUBBER, axis='Y', maj=22, mn=7)
    p.ring((cx, -0.140, cz), 0.145, 0.010, M_RED, axis='Y', maj=28, mn=8)  # 前轮缘
    for k in range(6):                                                     # 6 根辐条
        p.box((cx, -0.140, cz), (0.268, 0.014, 0.020), M_RED, rot=(0.0, 60.0 * k, 0.0))
    p.cyl((cx, -0.106, cz), 0.032, 0.080, M_DARK, axis='Y', seg=20)        # 卷盘轴
    p.cyl((cx, -0.150, cz), 0.040, 0.014, M_DARK, axis='Y', seg=20)        # 轴端盖
    p.box((cx, -0.036, cz), (0.060, 0.064, 0.060), M_DARK, bevel=0.002)    # 挂板
    return p


def build_valve():
    """SN65 室内消火栓：阀体 + 65 出水口 + 手轮(5 辐) + 压力表"""
    p = Part("hydrant_valve")
    vx, vy = 0.195, -0.115
    p.cyl((vx, vy, 0.415), 0.045, 0.120, M_RED, axis='Z', seg=24)        # 阀体
    p.cyl((vx, vy, 0.348), 0.058, 0.016, M_RED, axis='Z', seg=24)        # 底法兰
    p.cyl((vx, vy, 0.176), 0.036, 0.330, M_RED, axis='Z', seg=20)        # 进水立管
    p.cyl((vx, vy, 0.014), 0.052, 0.020, M_DARK, axis='Z', seg=20)       # 穿板法兰
    p.cyl((vx, vy, 0.475), 0.038, 0.010, M_RED, axis='Z', seg=24)        # 顶盖
    p.cyl((vx, -0.1435, 0.405), 0.036, 0.057, M_RED, axis='Y', seg=20)   # 出水口
    p.cyl((vx, -0.1645, 0.405), 0.045, 0.013, M_STEEL, axis='Y', seg=20)  # 65 接口
    p.cyl((vx, vy, 0.500), 0.010, 0.050, M_DARK, axis='Z', seg=12)       # 阀杆
    # 手轮
    p.ring((vx, vy, 0.532), 0.055, 0.008, M_RED, axis='Z', maj=24, mn=7)
    for k in range(5):
        p.box((vx, vy, 0.532), (0.100, 0.010, 0.007), M_RED, rot=(0.0, 0.0, 72.0 * k))
    p.cyl((vx, vy, 0.532), 0.016, 0.020, M_RED, axis='Z', seg=14)
    # 压力表（阀体侧面 → 表弯 → 表盘）
    p.cyl((0.220, -0.130, 0.450), 0.007, 0.050, M_DARK, axis='X', seg=10)
    p.cyl((0.245, -0.137, 0.450), 0.026, 0.014, M_DARK, axis='Y', seg=20)
    p.cyl((0.245, -0.146, 0.450), 0.021, 0.004, M_WHITE, axis='Y', seg=20)
    return p


def build_nozzle():
    """水枪：挂在卷盘正下方，接口 + 枪体 + 收缩枪口 + 两个卡箍"""
    p = Part("hydrant_nozzle")
    nx, ny = -0.145, -0.120
    p.cyl((nx, ny, 0.096), 0.020, 0.014, M_STEEL, axis='Z', seg=16)
    p.cyl((nx, ny, 0.160), 0.016, 0.114, M_STEEL, axis='Z', seg=16)
    p.cyl((nx, ny, 0.230), 0.016, 0.028, M_DARK, axis='Z', seg=16, r2=0.008)
    for cz_ in (0.135, 0.190):
        p.box((nx, ny + 0.020, cz_), (0.046, 0.044, 0.012), M_DARK, bevel=0.0015)
    return p


def build_sign():
    p = Part("hydrant_sign")
    n1 = text_mesh(p.bm, "消火栓", 0.062, (0.0, -0.1956, 0.800))
    n2 = text_mesh(p.bm, "119", 0.026, (0.0, -0.1956, 0.744))
    idx = p._mi(M_WHITE)
    for f in p.bm.faces:
        f.material_index = idx
    print("   sign text polys: %d + %d" % (n1, n2))
    return p


# ---------------------------------------------------------------- 归档 / 旧件清理
def get_archive():
    coll = bpy.data.collections.get(ARCHIVE)
    if coll is None:
        coll = bpy.data.collections.new(ARCHIVE)   # 故意不 link 到场景
    return coll


def archive_object(o, tag="replace_hydrant_2026-11-19"):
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
    """删掉上一版脚本建出来的对象（只认 hydrant_* / FIRE_HYDRANT_*，不碰场景其它东西）。"""
    doomed = [o for o in bpy.data.objects
              if o.name.startswith("hydrant_") or o.name in [r for _, r in INSTANCES]]
    for o in doomed:
        me = o.data if o.type == 'MESH' else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    for me in list(bpy.data.meshes):
        if me.users == 0 and me.name.startswith("hydrant_"):
            bpy.data.meshes.remove(me)
    if doomed:
        print("wiped previous build:", len(doomed), "objects")


# ---------------------------------------------------------------- main
def main():
    root0 = bpy.data.objects.get(INSTANCES[0][1])
    if root0 is not None and root0.get("props_hydrant_rev") == REV:
        print("SKIP: already at rev", REV)
        return
    wipe_previous()

    coll = bpy.data.collections.get(TARGET_COLL)
    if coll is None:
        raise RuntimeError("collection missing: " + TARGET_COLL)

    # 旧件先量一遍（文档要留数据）
    old_polys = 0
    for nm in OLD_NAMES:
        o = bpy.data.objects.get(nm)
        if o is not None and o.type == 'MESH':
            old_polys += len(o.data.polygons)
    print("old hydrant polys:", old_polys)

    # ---- 建模（局部坐标）----
    ensure_clear_glass()
    builders = [build_cabinet, build_door, build_reel, build_valve, build_nozzle, build_sign]
    parts = [b() for b in builders]
    print("new parts: %d | faces: %d" % (len(parts), sum(len(p.bm.faces) for p in parts)))

    created = []
    for idx, (cx, root_name) in enumerate(INSTANCES):
        root = bpy.data.objects.get(root_name)
        if root is None:
            root = bpy.data.objects.new(root_name, None)
            root.empty_display_type = 'PLAIN_AXES'
            root.empty_display_size = 0.35
            coll.objects.link(root)
        root.location = (cx, Y_BACK, Z_BASE)
        root.rotation_euler = (0.0, 0.0, 0.0)
        root.scale = (1.0, 1.0, 1.0)
        root["props_hydrant_rev"] = REV
        root["Prop_Type"] = "fire_hydrant_cabinet"
        root["Asset_Origin"] = ("程序化建模（Blender bmesh，无外部素材）：室内消火栓箱 "
                                "950x700x240 明装单栓，SN65 消火栓 + Ø300 消防软管卷盘；"
                                "标识文字 SimHei 转网格，无贴图")
        root["Source_File"] = "models/scripts/props_fire_hydrant.py"
        root["Cabinet_W_m"], root["Cabinet_D_m"], root["Cabinet_H_m"] = W, D, H
        root["Install_Z_m"] = Z_BASE
        root["Parts"] = ("hydrant_cabinet / hydrant_door / hydrant_reel / "
                         "hydrant_valve / hydrant_nozzle / hydrant_sign")
        if idx == 0:
            for p in parts:
                created.append((p.name, p.finish(coll, root)))
            bpy.context.view_layer.update()
        else:
            for pname, ob0 in created:
                dup = ob0.copy()                      # 共享 mesh data
                dup.name = ob0.name + ".001"
                dup.data = ob0.data
                coll.objects.link(dup)
                dup.parent = root
                dup.matrix_parent_inverse = Matrix.Identity(4)
                dup.location = (0.0, 0.0, 0.0)
                dup.rotation_euler = (0.0, 0.0, 0.0)
                dup.scale = (1.0, 1.0, 1.0)

    # ---- 归档旧件 ----
    if not DRY_RUN:
        for nm in OLD_NAMES:
            o = bpy.data.objects.get(nm)
            if o is not None:
                print("   archived:", archive_object(o))
    else:
        print("   DRY_RUN: 旧件未归档")

    # ---- 体检 ----
    bpy.context.view_layer.update()
    for cx, root_name in INSTANCES:
        root = bpy.data.objects.get(root_name)
        mn = Vector((1e9, 1e9, 1e9))
        mx = Vector((-1e9, -1e9, -1e9))
        polys = 0
        for ch in root.children:
            if ch.type != 'MESH':
                continue
            polys += len(ch.data.polygons)
            for v in ch.data.vertices:
                q = ch.matrix_world @ v.co
                for i in range(3):
                    mn[i] = min(mn[i], q[i])
                    mx[i] = max(mx[i], q[i])
        print("%s | parts=%d polys=%d | world x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f "
              "| size=(%.3f, %.3f, %.3f)"
              % (root_name, len(root.children), polys, mn.x, mx.x, mn.y, mx.y, mn.z, mx.z,
                 mx.x - mn.x, mx.y - mn.y, mx.z - mn.z))
        print("    coll:", [c.name for c in root.users_collection],
              "| parts coll:", [c.name for c in root.children[0].users_collection])
    print("old parts left in scene:", [n for n in OLD_NAMES if bpy.data.objects.get(n) is not None])


try:
    main()
except Exception:
    print("ERROR")
    print(traceback.format_exc())
print("DONE_PROPS_FIRE_HYDRANT_REV", REV)
