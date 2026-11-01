# -*- coding: utf-8 -*-
"""铭牌压印线 —— 20 个 GLB 资产生成器（Blender 5.2 无头可跑）

v4：整条线按《设备选取.docx》（知识库）重建，**1:1 真实尺度**。
   之前 v1~v3 基于 ThreeScene.vue 的程序化布局（3 条线的大型通用设备：
   六轴机器人、视觉舱、码垛机、10.5m×2.25m 输送机），与实际产线不是一个东西。

真实产线规格（全部出自该文档）：
    输送机   皮带带宽 100mm，机长 1500mm（1/2 线）/ 1800mm（3 线）
    线速度   33 mm/s（由变频器把 0.1~0.5 m/s 降下来）
    电机     三相异步减速电机 0.25kW，减速比 1:30（SEW R17 类）
    上料     料仓式，容 300 片，**真空吸盘** Ø20mm
             （文档明确否掉振动盘：1.5mm 薄片会叠料翻面）
    压印     气动压印机 2 吨（1 线）/ 4 吨（2、3 线），行程 100/120mm
    打孔     气动冲孔 Ø3mm，1 吨（2、3 线）
    相机     海康 MV-CE050-10GC + 环形光源
    控制     西门子 S7-1200 + KTP700 触摸屏
    产品     ABS 铭牌 50×30×1.5mm（1线）/ 吊牌（2线）/ 大尺寸铭牌（3线）

用法：
    blender --background --factory-startup --python build_factory.py -- --all
    blender --background --factory-startup --python build_factory.py -- --line LINE_002
    blender --background --factory-startup --python build_factory.py -- --asset PRESS_001
    blender --background --factory-startup --python build_factory.py -- --check

前端硬契约（改了集成不上）：
  * 单位米；几何按 three.js 坐标书写 (x=输送方向, y=高度, z=横向)，
    出口映射为 Blender (x, -z, y)，再由 export_yup 转回 glTF Y-up。纯旋转、不镜像。
  * 根节点=空物体，名字=设备编号，TRS 恒为单位；模型自带整线坐标偏移，
    **前端加载时根节点必须放原点**，再叠加 position 会双重偏移
  * 根节点与全部子节点带 deviceCode，根节点另带 deviceType（export_extras）
  * 不烘焙任何动画（速度来自 MQTT 遥测，前端实时驱动）
  * 不用 Draco（前端没有 DRACOLoader）
  * 每个资产独立建场景后导出，避免 status_light 被加上 .001 后缀

Blender 中文界面适配：找节点用 bl_idname、找插槽遍历 node.inputs 比对
sock.identifier；不用 bpy.context.active_object；不用 transform_apply；
不调 read_factory_settings；倒角一律走 bmesh.ops.bevel。
"""

import bpy
import bmesh
import json
import math
import os
import struct
import sys
from collections import OrderedDict
from mathutils import Euler, Matrix, Vector

# --------------------------------------------------------------------------
# 真实尺度常量（米，1:1）—— 改这里就能整线缩放
# --------------------------------------------------------------------------

ASSET_VERSION = "4.0"
GENERATOR = "build_factory.py"
BEVEL = 0.0022          # 板件倒角。1.5mm 在渲染里几乎看不出来，棱太硬
SEGMENTS = 20

BELT_TOP = 0.75         # 带面高（站姿作业高度）
BELT_T = 0.002          # 带厚
PROFILE = 0.04          # 铝型材截面 40×40

# --------------------------------------------------------------------------
# 三条线的规格 —— **改这里就能整线区分**
# --------------------------------------------------------------------------
# plate = (长, 宽, 厚)，米。宽是横向（three.js 的 z）。
# 带宽、压印模具、各工位横向位置全部从 plate 和 belt_w 推导，是单一来源。
# 产品长边**必须小于步距**（1/2 线 59.4mm、3 线 79.2mm），否则相邻料片会叠。
LINE_SPEC = {
    "LINE_001": {"conv": 1.50, "belt_w": 0.10,
                 "plate": (0.050, 0.030, 0.0016), "heavy": False},
    "LINE_002": {"conv": 1.50, "belt_w": 0.10,
                 "plate": (0.062, 0.028, 0.0016), "heavy": True},
    "LINE_003": {"conv": 1.80, "belt_w": 0.14,
                 "plate": (0.068, 0.055, 0.0020), "heavy": True},
}

CONV_LEN = {k: v["conv"] for k, v in LINE_SPEC.items()}


def belt_w(line):
    return LINE_SPEC[line]["belt_w"]


def plate_js(line):
    """产品尺寸，three.js 空间 (长 x, 高 y=厚, 横向 z=宽)"""
    p = LINE_SPEC[line]["plate"]
    return (p[0], p[2], p[1])


def is_heavy(line):
    """4 吨压机（2、3 线）还是 2 吨（1 线）"""
    return LINE_SPEC[line]["heavy"]

# 各工位在整线 X 轴上的锚点（米）。工序：上料 → 压印 → 打孔 → 检测
# 剔料气缸相对检测工位的下游偏移（避开立柱所在的 x，见 build_vision）
EJECT_DX = 0.120
# 废品盒抬高：原来盒底直接坐在地上（0~0.115），不良品要从带面 0.7516
# 自由落体 0.742m 才掉得进去，而且看着像随手放在地上的塑料筐。
# 现在加型材支架抬到 0.320，动画的落料深度按 EJECT_BIN_FLOOR 反算。
EJECT_BIN_Y0 = 0.320          # 盒底（盒体下平面）离地高度
EJECT_BIN_FLOOR = EJECT_BIN_Y0 + 0.008   # 盒内底面 = 底板顶面


ANCHOR = {
    "FEEDER": None,     # 由上料端机长算出
    "PRESS": -0.30,
    "PUNCH": 0.12,
    "VISION": 0.42,
    "PLC_Z": -0.50,     # 控制柜放在线侧（0.40 深，-0.42 会只剩 28mm 就贴到压机）
}


# 取料门架导轨高度 + 吸盘唇口相对导轨中心的下降量（见 build_loader）。
# 这两个值 animate_lines 要用它**倒推下探量** —— 写死数字的话，
# 上料机一改构型，吸盘就会扎进皮带里（真的发生过：低了 35mm）。
RAIL_Y = BELT_TOP + 0.30
CUP_LIP_DROP = 0.1955      # 唇口相对导轨中心的下沉量（见 build_loader）
CUP_LIP_LOCAL = -CUP_LIP_DROP  # 唇口在 suction_head 节点局部坐标里的 y
SUCTION_CUP_BOTTOM = RAIL_Y - CUP_LIP_DROP


def feeder_x(line):
    return -(CONV_LEN[line] / 2.0 + 0.24)


def motor_x(line):
    return CONV_LEN[line] / 2.0 + 0.13


# --------------------------------------------------------------------------
# 实物配色 —— 全部从《设备数据.docx》里的实物参考图取色
# --------------------------------------------------------------------------
C_ALU = "#c2c6cb"        # 自然阳极氧化铝型材（照片里的银色机架）
C_BELT = "#2e7350"       # 绿色 PVC 输送带
C_RUBBER = "#1c1e20"     # 黑色橡胶：可调地脚、外皮
C_HOSE = "#2277cc"       # 蓝色聚氨酯气管
C_CUP = "#2a5fa8"        # 蓝色波纹硅胶吸盘（SMC ZPT20CN）
C_CHROME = "#d5d8dc"     # 镀铬导柱
C_STEEL_DK = "#3d4249"   # 模具钢 / 黑氧化件
C_CAB = "#c6cbcd"        # 控制柜浅灰（RAL7035）
C_PLC = "#485564"        # S7-1200 模块深灰
C_WIRE = "#2b4a7a"       # 柜内蓝色走线
C_ZINC = "#9aa2a8"       # 镀锌螺纹件

_HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.normpath(os.path.join(_HERE, "..", "gltf"))

# 三条线主配色（保留孪生既有视觉标识）
LINE_STYLE = {
    "LINE_001": {"frame": "#637780", "accent": "#1a7c78", "belt": "#26363b"},
    "LINE_002": {"frame": "#87949b", "accent": "#287aa1", "belt": "#34434a"},
    "LINE_003": {"frame": "#4d8b96", "accent": "#d08a2e", "belt": "#1d505b"},
}

STATUS_COLORS = {
    "RUNNING": "#1a7c78", "STOPPED": "#67787d", "FAULT": "#b92f3d",
    "ALARM": "#d08a2e", "INTERLOCK": "#6d5a9e", "MAINTENANCE": "#3d7bd9",
    "OFFLINE": "#4a5559",
}
STATUS_LIGHT_HEX = STATUS_COLORS["STOPPED"]

# 三条线。（文档只有 2 条，第 3 条为自拟的「大尺寸铭牌线」，
# 保留孪生原有的三线结构。）
LINE_ASSETS = {
    "LINE_001": ["FEEDER", "CONVEYOR", "MOTOR", "PRESS", "VISION", "PLC"],
    "LINE_002": ["FEEDER", "CONVEYOR", "MOTOR", "PRESS", "PUNCH", "VISION", "PLC"],
    "LINE_003": ["FEEDER", "CONVEYOR", "MOTOR", "PRESS", "PUNCH", "VISION", "PLC"],
}

# 当前只出 1 号线（用户 2026-10-14 决定：先按实物图把一条线做像）。
# 2、3 线的配置留在上面不动，以后要恢复只要把这行改回去。
LINES_ENABLED = ["LINE_001"]


def movable_nodes(dtype, line):
    """前端按名字找的可动节点。合并网格时**必须**排除在外，
    否则会被并进静态大网格，前端再也驱动不了。--check 会断言它们独立存在。"""
    return {
        "CONVEYOR": ["belt", "pulley_drive", "pulley_idle", "status_light"],
        "MOTOR": ["shaft", "status_light"],
        "FEEDER": ["suction_head", "lift_plate", "status_light"],
        "PRESS": ["press_head", "status_light"],
        "PUNCH": ["punch_head", "status_light"],
        "VISION": ["status_light"],
        "PLC": ["status_light"],
    }.get(dtype, ["status_light"])


CONTRACT_NODES = {
    "CONVEYOR": ["belt", "status_light"],
    "MOTOR": ["shaft", "status_light"],
    "FEEDER": ["suction_head", "status_light"],
    "PRESS": ["press_head", "status_light"],
    "PUNCH": ["punch_head", "status_light"],
    "VISION": ["ejector", "status_light"],
    "PLC": ["status_light"],
}


# --------------------------------------------------------------------------
# 坐标映射：three.js -> Blender
#   Blender(X,Y,Z) = three.js(x, -z, y)。纯旋转，det=+1，不镜像。
# --------------------------------------------------------------------------

def to_bl_point(v):
    return Vector((v[0], -v[2], v[1]))


def to_bl_verts(bm):
    for vert in bm.verts:
        vert.co = to_bl_point(vert.co)


def axis_rot(axis):
    if axis == "x":
        return Euler((0.0, math.pi / 2.0, 0.0)).to_matrix()
    if axis == "y":
        return Euler((-math.pi / 2.0, 0.0, 0.0)).to_matrix()
    if axis == "z":
        return Matrix.Identity(3)
    raise ValueError(f"未知轴向: {axis}")


# --------------------------------------------------------------------------
# 材质
# --------------------------------------------------------------------------

_mat_cache = {}


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), alpha)


def _set_input(node, identifier, value):
    for sock in node.inputs:
        if sock.identifier == identifier:
            sock.default_value = value
            return sock
    return None


def m_alu():
    """银色铝型材。照片里的机架全是自然阳极氧化，不是喷涂"""
    return mat(C_ALU, 0.85, 0.34, surface="metal")


def m_belt():
    return mat(C_BELT, 0.00, 0.78, surface="rubber")


def m_rubber():
    return mat(C_RUBBER, 0.05, 0.72, surface="rubber")


def m_chrome():
    """镀铬导柱：镜面反射"""
    return mat(C_CHROME, 1.00, 0.12, surface="metal")


def m_hose():
    return mat(C_HOSE, 0.10, 0.45, surface="painted")


def foot(asset, x, z, top_y, pad_r=0.030):
    """黑色可调地脚：镀锌螺纹杆 + 黑色圆盘。

    照片里输送机、上料机、压机用的全是这种 —— 原来做的"方形垫块 + 两颗螺栓"
    是凭空想的，实物不长那样。
    """
    pad_h = 0.014
    stem = top_y - pad_h
    if stem > 0.004:
        asset.put(geom_cyl(0.006, stem, [x, pad_h + stem / 2, z],
                           axis="y", segments=10), mat(C_ZINC, 0.85, 0.35,
                                                       surface="metal"))
    asset.put(geom_cyl(pad_r, pad_h, [x, pad_h / 2, z], axis="y",
                       segments=16), m_rubber())


def mat(hex_str, metalness=0.65, roughness=0.32, alpha=1.0, surface=None,
        emission=None, emission_strength=1.0, coat=0.0, coat_rough=0.03):
    """取/建材质。命名沿用 mat_<hex>_<metal:2f>_<rough:2f>_1.00。
    surface 记录表面类型，供 Phase 4 挂 PBR 贴图。"""
    key = (hex_str.lower(), round(metalness, 2), round(roughness, 2),
           round(alpha, 3), surface, emission, round(emission_strength, 2),
           round(coat, 2), round(coat_rough, 2))
    if key in _mat_cache:
        return _mat_cache[key]

    h = hex_str.lstrip("#")
    name = f"mat_{h}_{metalness:.2f}_{roughness:.2f}_1.00"
    material = bpy.data.materials.new(name)
    material.use_nodes = True

    bsdf = None
    for node in material.node_tree.nodes:
        if node.bl_idname == "ShaderNodeBsdfPrincipled":
            bsdf = node
            break
    if bsdf is None:
        raise RuntimeError(f"材质 {name} 里找不到 ShaderNodeBsdfPrincipled")

    _set_input(bsdf, "Base Color", hex_to_linear_rgba(hex_str, alpha))
    if emission:
        # 自发光：HMI 屏幕、状态灯这类"通电"的件必须有，否则就是一块死板的灰片
        _set_input(bsdf, "Emission Color", hex_to_linear_rgba(emission))
        _set_input(bsdf, "Emission Strength", emission_strength)
    if coat > 0.0:
        # 清漆层 —— 玻璃/亚克力面板的质感来源。没有它，再低的粗糙度也只是
        # "磨砂的深色塑料"，出不来屏幕上那种又黑又亮、高光锐利的感觉。
        _set_input(bsdf, "Coat Weight", coat)
        _set_input(bsdf, "Coat Roughness", coat_rough)
        _set_input(bsdf, "IOR", 1.52)
    _set_input(bsdf, "Metallic", metalness)
    _set_input(bsdf, "Roughness", roughness)
    if alpha < 1.0:
        _set_input(bsdf, "Alpha", alpha)
        for attr, val in (("blend_method", "BLEND"),
                          ("surface_render_method", "BLENDED")):
            if hasattr(material, attr):
                try:
                    setattr(material, attr, val)
                except (TypeError, AttributeError):
                    pass

    material["surface"] = surface or "plain"
    _mat_cache[key] = material
    return material


# --------------------------------------------------------------------------
# 几何生成（返回已定位的 bmesh，仍在 three.js 空间，由 to_bl_verts 搬运）
# --------------------------------------------------------------------------

def _bevel_bm(bm, amount):
    if amount and amount > 0:
        bmesh.ops.bevel(bm, geom=list(bm.verts) + list(bm.edges),
                        offset=amount, offset_type="OFFSET", segments=1,
                        profile=0.5, affect="EDGES")


def geom_box(size, pos, rot_js=None, bevel=BEVEL):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel and min(size) > bevel * 4:
        _bevel_bm(bm, bevel)
    if rot_js:
        bmesh.ops.rotate(bm, cent=(0, 0, 0),
                         matrix=Euler(rot_js).to_matrix(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(pos), verts=bm.verts)
    to_bl_verts(bm)
    return bm


# 40×40 T 型槽铝型材的截面轮廓（半宽 a，槽半宽 g，槽深 d）。
# 顶点按逆时针走一圈：每个面「直边 → 内折进槽 → 槽底 → 折出 → 直边」。
T_SLOT_LOOP = (
    (1, 1), (1, 0.30), (0.70, 0.30), (0.70, -0.30), (1, -0.30), (1, -1),
    (0.30, -1), (0.30, -0.70), (-0.30, -0.70), (-0.30, -1), (-1, -1),
    (-1, -0.30), (-0.70, -0.30), (-0.70, 0.30), (-1, 0.30), (-1, 1),
    (-0.30, 1), (-0.30, 0.70), (0.30, 0.70), (0.30, 1),
)


def geom_profile(length, pos, axis="y", size=PROFILE, rot_js=None):
    """40×40 铝型材（四面 T 型槽挤出件）。

    照片里所有机架、立柱、横梁都是这种型材。之前用光板方块代替，
    远看就是"纸盒搭的" —— T 型槽是它最认得出的特征。
    槽半宽 = 0.30×半宽 ≈ 6mm，槽深 0.30×半宽 ≈ 6mm，和实物比例一致。
    """
    a = size / 2.0
    bm = bmesh.new()
    h = length / 2.0
    loop = [(px * a, py * a) for px, py in T_SLOT_LOOP]
    lo = [bm.verts.new((px, py, -h)) for px, py in loop]
    hi = [bm.verts.new((px, py, h)) for px, py in loop]
    n = len(loop)
    bm.faces.new(lo)
    bm.faces.new(list(reversed(hi)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    r = axis_rot(axis)
    if rot_js:
        r = Euler(rot_js).to_matrix() @ r
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=r, verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(pos), verts=bm.verts)
    to_bl_verts(bm)
    return bm


def geom_cyl(radius, depth, pos, axis="y", segments=SEGMENTS, radius2=None,
             rot_js=None, bevel=0.0):
    bm = bmesh.new()
    r_top = radius if radius2 is None else radius2
    kwargs = dict(cap_ends=True, cap_tris=False, segments=segments,
                  radius1=radius, radius2=r_top, depth=depth)
    try:
        bmesh.ops.create_cone(bm, **kwargs)
    except TypeError:
        kwargs["diameter1"] = kwargs.pop("radius1")
        kwargs["diameter2"] = kwargs.pop("radius2")
        bmesh.ops.create_cone(bm, **kwargs)
    if bevel:
        _bevel_bm(bm, bevel)
    r = axis_rot(axis)
    if rot_js:
        r = Euler(rot_js).to_matrix() @ r
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=r, verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(pos), verts=bm.verts)
    to_bl_verts(bm)
    return bm


def geom_cable(points, radius, segments=8, arc=None):
    """连续管道（线缆/气管）。

    原来用一堆小圆柱拼，段间距 27mm 而直径只有 12mm —— 相邻段根本不相交，
    出来的是**虚线**，不是线缆，而且每段都是独立连通块（悬空检测会全报）。
    现在沿折线生成一圈圈顶点再桥接，是一个真正连通的管状网格。
    arc 参数保留只为兼容旧调用，已不使用。
    """
    import math as _m
    bm = bmesh.new()
    # **折线先去重**：相邻控制点靠得太近（<0.15mm）时，相邻两个环的顶点会
    # 重合，下面桥接那圈 bm.faces.new 会抛 ValueError 被 except 吞掉 ——
    # 结果是管子断成一圈一圈的独立环，每圈都成了"悬空块"（实测飘了 526 个）。
    pts = []
    for q in points:
        v = Vector(q)
        if not pts or (v - pts[-1]).length > 1.5e-4:
            pts.append(v)
    if len(pts) < 2:
        to_bl_verts(bm)
        return bm
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            d = pts[1] - pts[0]
        elif i == len(pts) - 1:
            d = pts[-1] - pts[-2]
        else:
            d = pts[i + 1] - pts[i - 1]
        if d.length < 1e-9:
            d = Vector((0, 0, 1))
        d = d.normalized()
        up = Vector((0, 0, 1))
        if abs(d.dot(up)) > 0.9:
            up = Vector((1, 0, 0))
        ax = d.cross(up).normalized()
        ay = d.cross(ax).normalized()
        ring = []
        for k in range(segments):
            a = 2 * _m.pi * k / segments
            ring.append(bm.verts.new(p + ax * (_m.cos(a) * radius)
                                     + ay * (_m.sin(a) * radius)))
        rings.append(ring)
    bm.verts.ensure_lookup_table()
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(segments):
            k2 = (k + 1) % segments
            try:
                bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
            except ValueError:
                pass
    for ring in (rings[0], rings[-1]):
        try:
            bm.faces.new(ring)
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    to_bl_verts(bm)
    return bm


# --------------------------------------------------------------------------
# Asset：节点树 + 按材质分桶合并
# --------------------------------------------------------------------------

class Asset:
    def __init__(self, code, dtype):
        self.code = code
        self.dtype = dtype
        self.root = bpy.data.objects.new(code, None)
        bpy.context.scene.collection.objects.link(self.root)
        self.root["deviceCode"] = code
        self.root["deviceType"] = dtype
        self.root["assetVersion"] = ASSET_VERSION
        self.root["generator"] = GENERATOR

        self.nodes = {code: self.root}
        self._buckets = {self.root: OrderedDict()}

    def node(self, name, parent, pos, rot_js=None):
        obj = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = to_bl_point(pos)
        obj.parent = self.nodes[parent]
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj["deviceCode"] = self.code
        if rot_js:
            obj.rotation_mode = "QUATERNION"
            obj.rotation_quaternion = _bl_quat_from_js_euler(rot_js)
        self.nodes[name] = obj
        self._buckets[obj] = OrderedDict()
        return obj

    def put(self, geom, material, node=None):
        node = node or self.root
        buckets = self._buckets[node]
        tmp_mesh = bpy.data.meshes.new("_bucket")
        geom.to_mesh(tmp_mesh)
        geom.free()
        entry = buckets.get(material.name)
        if entry is None:
            entry = (bmesh.new(), material)
            buckets[material.name] = entry
        entry[0].from_mesh(tmp_mesh)
        bpy.data.meshes.remove(tmp_mesh)

    def put_all(self, geoms, material, node=None):
        for g in geoms:
            self.put(g, material, node=node)

    def finalize(self):
        made = []
        used = set()
        for node_obj, buckets in self._buckets.items():
            for mat_name, (bm, material) in buckets.items():
                surface = material.get("surface", "static")
                parts = material.name.split("_")
                hexbit = parts[1] if len(parts) > 1 else "x"
                base = self.code if node_obj is self.root else node_obj.name
                name = f"{base}__{surface}_{hexbit}"
                n = 1
                while name in used:
                    n += 1
                    name = f"{base}__{surface}_{hexbit}{n}"
                used.add(name)

                mesh = bpy.data.meshes.new(name)
                bm.to_mesh(mesh)
                bm.free()
                autosmooth(mesh)
                mesh.materials.append(material)
                obj = bpy.data.objects.new(name, mesh)
                bpy.context.scene.collection.objects.link(obj)
                obj.parent = node_obj
                obj.matrix_parent_inverse = Matrix.Identity(4)
                obj["deviceCode"] = self.code
                made.append(obj)
        return made


def _bl_quat_from_js_euler(rotation_js):
    r_js = Euler(rotation_js).to_matrix()
    m = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
    return (m @ r_js @ m.transposed()).to_quaternion()


def wipe_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.curves):
        for block in list(coll):
            if block.users == 0:
                coll.remove(block)
    _mat_cache.clear()


def autosmooth(mesh, angle=math.radians(35.0)):
    """按夹角自动平滑着色。

    全平直着色下，20 段的圆柱（滚筒、气缸、吸盘、气管）一圈圈多边形棱面
    全露出来，这就是"棱角太突兀"的主因。按相邻面夹角标记锐边之后：
    曲面（圆柱侧面、倒角）光滑过渡，真正的棱（板边、型材角）保持锐利 ——
    和实物照片的观感一致。
    """
    bm = bmesh.new()
    bm.from_mesh(mesh)
    for e in bm.edges:
        lf = e.link_faces
        e.smooth = (len(lf) == 2 and lf[0].normal.angle(lf[1].normal, 0.0) <= angle)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(mesh)
    bm.free()


def _standalone_mesh(name, bm, material, code, parent, pos_js):
    """建独立网格对象（可动节点用，不参与合并）"""
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    autosmooth(mesh)
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = to_bl_point(pos_js)
    obj.parent = parent
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj["deviceCode"] = code
    return obj


# --------------------------------------------------------------------------
# 导出
# --------------------------------------------------------------------------

def export_glb(root, path):
    for obj in bpy.data.objects:
        obj.select_set(False)
    root.select_set(True)
    for child in root.children_recursive:
        child.select_set(True)
    bpy.context.view_layer.objects.active = root

    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True,
        export_yup=True, export_extras=True, export_apply=True,
        export_materials="EXPORT", export_cameras=False, export_lights=False,
    )
    return os.path.getsize(path)


# --------------------------------------------------------------------------
# 通用零件
# --------------------------------------------------------------------------

def status_light(asset, pos_js, size=(0.030, 0.012, 0.020)):
    """状态指示灯。必须独立节点 —— 前端按名字找它并按七色重染。"""
    _standalone_mesh("status_light",
                     geom_box(list(size), [0, 0, 0], bevel=0.0),
                     mat(STATUS_LIGHT_HEX, 0.20, 0.40, surface="emissive"),
                     asset.code, asset.root, pos_js)


def bolt(asset, pos, r=0.004, h=0.008, material=None, axis="y"):
    asset.put(geom_cyl(r, h, pos, axis=axis, segments=8),
              material or mat("#8d9aa0", 0.85, 0.30, surface="metal"))


def nameplate(asset, pos_js, size, material):
    w, h, t = size
    asset.put(geom_box([w, h, t], pos_js, bevel=0.0008), material)


# --------------------------------------------------------------------------
# 资产构建器（全部 1:1 真实尺度）
# --------------------------------------------------------------------------

def build_conveyor(line):
    """皮带输送机。带宽 100mm，机长 1500/1800mm。"""
    st = LINE_STYLE[line]
    a = Asset(f"CONVEYOR_{line[-3:]}", "CONVEYOR")
    L = CONV_LEN[line]
    half = L / 2.0
    bw = belt_w(line)                 # 带宽按线（1/2 线 100mm，3 线 140mm）
    zf = bw / 2.0
    z_rail = zf + PROFILE / 2.0       # 型材中心 z

    # 照片里机架是自然阳极氧化铝（银），皮带是绿色 PVC
    frame = m_alu()
    belt_mat = m_belt()
    steel = mat("#8d9aa0", 0.85, 0.30, surface="metal")
    dark = mat("#27383e", 0.40, 0.60, surface="dark")

    # ---- 自下而上逐层堆叠，每层都**真的坐在下一层顶面上** ----
    # 之前支腿顶在 0.620 而侧梁底在 0.675，整框架空在腿上空 55mm；
    # 托板、导条也各悬各的。下面每个高度都是从零件尺寸倒推的，不留缝。
    FOOT_H = 0.045                  # 可调地脚总高（圆盘 0.014 + 可见螺纹杆）
    RAIL_LO = 0.675                 # 侧梁底
    RAIL_HI = RAIL_LO + PROFILE     # 0.715 侧梁顶
    # 托板顶面比皮带底面**低 0.5mm**：原来两者正好相等，两个面贴死在
    # 同一高度，渲染逐像素争深度就会闪。0.5mm 在画面里看不出来。
    BED_HI = BELT_TOP - BELT_T - 0.0005
    leg_h = RAIL_LO - FOOT_H        # 支腿净高，顶到侧梁底

    # 支腿 + 地脚
    for x in (-half + 0.12, half - 0.12):
        for z in (-z_rail, z_rail):
            a.put(geom_profile(leg_h, [x, FOOT_H + leg_h / 2, z],
                               axis="y"), frame)
            foot(a, x, z, FOOT_H)

    # 侧梁（直接坐在支腿顶上）
    for z in (-z_rail, z_rail):
        a.put(geom_box([L, PROFILE, PROFILE], [0, (RAIL_LO + RAIL_HI) / 2, z]),
              frame)
    # 横撑（嵌在两根侧梁之间，与侧梁有重叠才算连上）
    for x in (-half + 0.12, 0.0, half - 0.12):
        a.put(geom_profile(2 * z_rail + PROFILE,
                           [x, (RAIL_LO + RAIL_HI) / 2 - 0.010, 0],
                           axis="z"), frame)

    # 托板（滑床）：填满侧梁内侧并高出侧梁顶，皮带直接坐在它上面
    a.put(geom_box([L - 0.15, BED_HI - RAIL_LO, bw + 0.026],
                   [0, (RAIL_LO + BED_HI) / 2, 0], bevel=0.0008), steel)
    # 回程带（吊在托板下面，贴在托板底）
    a.put(geom_box([L - 0.20, BELT_T, bw],
                   [0, RAIL_LO - BELT_T / 2 - 0.0005, 0], bevel=0.0), belt_mat)

    # 承载带（可动节点：前端可做纹理滚动）—— 底面正好压在托板顶上
    _standalone_mesh("belt",
                     geom_box([L - 0.05, BELT_T, bw], [0, 0, 0], bevel=0.0),
                     belt_mat, a.code, a.root, [0.0, BELT_TOP - BELT_T / 2, 0.0])

    # 驱动/从动滚筒：跨在侧梁上（与侧梁有实体重叠）
    for name, x in (("pulley_drive", half - 0.045),
                    ("pulley_idle", -(half - 0.045))):
        nd = a.node(name, a.code, [x, BELT_TOP - 0.026, 0])
        a.put(geom_cyl(0.026, bw + 0.016, [0, 0, 0], axis="z", segments=20),
              steel, node=nd)
        # 端面法兰 + 螺栓：滚筒是光滑圆柱，只让它自转在画面上看不出来，
        # 必须有不随轴对称的特征
        for sgn in (-1, 1):
            zf = sgn * (bw / 2 + 0.009)
            a.put(geom_cyl(0.031, 0.005, [0, 0, zf], axis="z", segments=20),
                  steel, node=nd)
            for i in range(4):
                ang = i * math.pi / 2
                a.put(geom_cyl(0.0035, 0.005,
                               [0.021 * math.cos(ang), 0.021 * math.sin(ang),
                                zf + sgn * 0.004],
                               axis="z", segments=8), steel, node=nd)

    # 端部护罩：照片里皮带两端的滚筒外面套着黑色端盖
    for x in (-(half - 0.045), half - 0.045):
        for z in (-(zf + 0.010), zf + 0.010):
            a.put(geom_box([0.062, 0.070, 0.008], [x, BELT_TOP - 0.030, z],
                           bevel=0.002), m_rubber())

    # 侧向导条：底面 = 托板顶，落在托板宽度内（原来悬在带旁 z=±0.056）
    for z in (-(zf + 0.006), zf + 0.006):
        a.put(geom_box([L - 0.08, 0.012, 0.004], [0, BED_HI + 0.006, z],
                       bevel=0.0), frame)

    # 线槽 + 气管
    a.put(geom_box([L - 0.10, 0.016, 0.026], [0, BELT_TOP - 0.115, -z_rail - 0.03],
                   bevel=0.001), dark)
    a.put(geom_cable([[0, BELT_TOP - 0.12, -0.10],
                      [-L / 4, BELT_TOP - 0.15, -0.11],
                      [L / 4, BELT_TOP - 0.15, -0.11],
                      [half - 0.1, BELT_TOP - 0.12, -0.10]], 0.006),
          mat("#2b3238", 0.20, 0.70, surface="rubber"))

    nameplate(a, [-half + 0.18, BELT_TOP - 0.055, z_rail + PROFILE / 2 - 0.002],
              [0.060, 0.030, 0.002],
              mat("#e8eef0", 0.60, 0.35, surface="metal"))
    warn = mat("#d84b53", 0.30, 0.50, surface="painted")
    a.put(geom_box([0.070, 0.020, 0.002], [0.10, BELT_TOP - 0.030,
                                           z_rail + PROFILE / 2 - 0.002],
                   bevel=0.0), warn)
    status_light(a, [half - 0.10, RAIL_HI + 0.006, z_rail])
    return a


def build_motor(line):
    """三相异步减速电机 0.25kW，减速比 1:30。装于驱动端。"""
    st = LINE_STYLE[line]
    a = Asset(f"MOTOR_{line[-3:]}", "MOTOR")
    x0 = motor_x(line)
    y0 = BELT_TOP - 0.115

    # 照片里是深蓝灰色的减速电机（SEW/Nord 那类厂色），不是线色喷涂
    body = mat("#3d495c", 0.42, 0.42, surface="painted")
    gear = mat("#333e4d", 0.45, 0.50, surface="painted")
    shaft_mat = mat("#b6c2c6", 0.80, 0.25, surface="metal")
    stand_mat = m_alu()                      # 支座是银铝型材
    bolt_mat = mat("#8d9aa0", 0.85, 0.30, surface="metal")
    belt_mat = m_rubber()                    # 传动带用黑橡胶色

    half = CONV_LEN[line] / 2.0
    pulley_x = half - 0.045                      # 与输送机驱动滚筒同轴
    y0 = BELT_TOP - 0.026                        # 电机中心线 = 驱动滚筒轴心

    # 支座：地脚板 → 立柱 → 安装板，每层顶面就是上一层的底面（原来立柱顶在
    # 0.605、安装板底在 0.629，中间空 24mm，电机整个悬在柱子上方）
    FOOT_H = 0.010
    plate_bot = y0 - 0.051               # 安装板底面
    plate_hi = plate_bot + 0.012         # 安装板顶面
    # 底板坐在地脚**顶面**上（0.014），原来它底面在 y=0，
    # 和四个地脚底盘贴死在同一个高度，8046mm² 的大面在闪
    a.put(geom_box([0.130, 0.020, 0.130], [x0 + 0.020, 0.024, 0],
                   bevel=0.0015), stand_mat)
    for dx in (-0.045, 0.045):
        for dz in (-0.045, 0.045):
            foot(a, x0 + 0.020 + dx, dz, 0.0)
    a.put(geom_box([0.130, FOOT_H - 0.014, 0.130],
                   [x0 + 0.020, 0.014 + (FOOT_H - 0.014) / 2, 0],
                   bevel=0.0015), stand_mat)
    a.put(geom_box([0.075, plate_bot - FOOT_H, 0.075],
                   [x0 + 0.020, (plate_bot + FOOT_H) / 2, 0],
                   bevel=0.0015), stand_mat)
    a.put(geom_box([0.170, plate_hi - plate_bot, 0.110],
                   [x0 + 0.020, (plate_bot + plate_hi) / 2, 0],
                   bevel=0.0015), stand_mat)

    # 减速箱 + 电机本体（带散热筋）+ 风罩
    a.put(geom_box([0.085, 0.090, 0.085], [x0 + 0.020, y0, 0], bevel=0.002), gear)
    a.put(geom_cyl(0.038, 0.105, [x0 + 0.105, y0, 0], axis="x", segments=20),
          body)
    for i in range(-2, 3):
        a.put(geom_cyl(0.044, 0.005, [x0 + 0.105 + i * 0.020, y0, 0],
                       axis="x", segments=20), body)
    a.put(geom_box([0.045, 0.030, 0.040], [x0 + 0.105, y0 + 0.048, 0],
                   bevel=0.0015), gear)

    # 后端风扇护罩：纵向格栅条围成的壳体 + 顶端圆环 + 3 根辐条。
    # 原来后端是一块**实心圆盘**，把风扇整个堵死 —— 电机外壳本身不转是对的，
    # 能让人看出"它在转"的只有风扇，所以护罩必须是透空的。
    # 辐条取 **3 根**（不是 4 根）：桨叶是 4 片，3 vs 4 永远错开，
    # 否则转起来两者重合，看不出是谁在动。
    cage_x = x0 + 0.1665
    for k in range(8):
        th = k * math.pi / 4
        a.put(geom_box([0.019, 0.010, 0.008],
                       [cage_x, y0 + 0.038 * math.cos(th),
                        0.038 * math.sin(th)], rot_js=(th, 0, 0),
                       bevel=0.0), gear)
    cowl_x = x0 + 0.176
    # 圆心是**电机轴线 y0**，不是地面 y=0
    ring = [[cowl_x, y0 + 0.040 * math.cos(i * math.pi / 8),
             0.040 * math.sin(i * math.pi / 8)] for i in range(16)]
    # 圆环不再加辐条：格栅条本身就是从机身连上来的支撑，
    # 再叠 3 根辐条只会和桨叶、格栅条糊成一片
    a.put(geom_cable(ring + [ring[0]], 0.0035), gear)

    # 转子（可动节点）：前端输出轴 + 带轮，后端冷却风扇，同一根轴上的东西挂一起
    sh = a.node("shaft", a.code, [x0 - 0.028, y0, 0])
    a.put(geom_cyl(0.008, 0.036, [0, 0, 0], axis="x", segments=14),
          shaft_mat, node=sh)
    # 轴上的键：光滑圆柱绕自身轴自转在画面上和静止一模一样，必须有不随轴对称的特征
    a.put(geom_box([0.028, 0.005, 0.004], [0, 0.008, 0], bevel=0.0),
          shaft_mat, node=sh)
    # 电机带轮 + 端面螺栓（转起来螺栓绕圈走，一眼能看出来）
    a.put(geom_cyl(0.024, 0.012, [-0.026, 0, 0], axis="x", segments=18),
          shaft_mat, node=sh)
    for i in range(4):
        ang = i * math.pi / 2
        a.put(geom_cyl(0.0035, 0.005,
                       [-0.033, 0.017 * math.cos(ang), 0.017 * math.sin(ang)],
                       axis="x", segments=8), shaft_mat, node=sh)
    # 后端冷却风扇（4 片桨叶）：局部 x 0.196 = 世界 x0+0.168，
    # 退在护罩壳里面，和顶端的护圈隔着 8mm，不会共面打架
    a.put(geom_box([0.006, 0.070, 0.009], [0.196, 0, 0], bevel=0.0),
          shaft_mat, node=sh)
    a.put(geom_box([0.006, 0.009, 0.070], [0.196, 0, 0], bevel=0.0),
          shaft_mat, node=sh)
    a.put(geom_cyl(0.009, 0.052, [0.184, 0, 0], axis="x", segments=12),
          shaft_mat, node=sh)

    # 传动带接到输送机驱动滚筒
    a.put(geom_box([abs(pulley_x - (x0 - 0.050)) + 0.02, 0.046, 0.008],
                   [(pulley_x + x0 - 0.050) / 2, y0, 0], bevel=0.0), belt_mat)

    for dx in (-0.042, 0.042):
        bolt(a, [x0 + 0.020 + dx, 0.011, 0], 0.004, 0.008, bolt_mat)
    # 电机动力电缆：**另一端必须落回设备**。原来终点在 (0.94, 0.075, 0.075)
    # 的空中，离地 75mm 什么都没有，看着就是根断线。
    # **必须贴着支座立柱走**。原来是斜着从电机直接拉到接线盒，中途整段
    # 悬在空中 —— 0.6m 长、8mm 粗的一根黑管，远看就是一根来路不明的黑斜杆。
    # 真实电机电缆是顺着支架扎带固定的。
    a.put(geom_cable([[x0 + 0.105, y0 + 0.070, 0.020],
                      [x0 + 0.078, y0 - 0.030, 0.046],
                      [x0 + 0.072, 0.430, 0.048],
                      [x0 + 0.052, 0.245, 0.048],
                      [x0 + 0.020, 0.196, 0.040]], 0.004),
          mat("#2b3238", 0.20, 0.70, surface="rubber"))
    # ---- 固定线卡：光把电缆贴上去还是"放"在那，看着突兀 ----
    # 真实电机电缆每隔一段用鞍形线卡 + 螺钉固定在支架上，这里照做。
    # 卡子横跨"立柱 -> 电缆"，两端都搭在实体上（立柱内 / 电缆外）。
    for cly in (y0 - 0.032, 0.430, 0.348, 0.266):
        a.put(geom_box([0.034, 0.013, 0.030], [x0 + 0.066, cly, 0.046],
                       bevel=0.0015), bolt_mat)
        a.put(geom_cyl(0.0035, 0.026, [x0 + 0.066, cly, 0.046],
                       axis="z", segments=8), bolt_mat)
    # 支座上的接线盒（电缆终点落在这里）
    a.put(geom_box([0.046, 0.058, 0.038], [x0 + 0.020, 0.190, 0.046],
                   bevel=0.0015), gear)
    nameplate(a, [x0 + 0.020, y0 + 0.010, 0.0415], [0.040, 0.016, 0.002],
              mat("#e8eef0", 0.60, 0.35, surface="metal"))
    status_light(a, [x0 + 0.105, y0 + 0.063 + 0.006, 0])
    return a


def build_loader(line):
    """料仓式上料机：料仓 + 真空吸盘取料。

    构型按《设备数据.docx》实物参考图（图 2）：封闭铝框机柜 → 开放式
    双壁料匣 → 上方铝型材横梁 → 竖直气缸 + 蓝色波纹吸盘取料头。
    文档明确否掉振动盘（1.5mm 薄片会叠料翻面），所以是料仓 + 真空吸盘。
    """
    a = Asset(f"FEEDER_{line[-3:]}", "FEEDER")
    x0 = feeder_x(line)
    bw = belt_w(line)
    pj = plate_js(line)               # (长, 厚, 宽)

    alu = m_alu()
    panel = mat("#d4d8da", 0.25, 0.50, surface="painted")   # 机柜浅色面板
    dark = mat("#2b3339", 0.35, 0.55, surface="dark")
    rubber = m_rubber()
    hose = m_hose()
    cup_mat = mat(C_CUP, 0.15, 0.42, surface="painted")     # 蓝色波纹吸盘
    chrome = m_chrome()
    stack_mat = m_rubber()                                  # 黑色 ABS 薄片料垛

    # ---- 底部封闭机柜（照片里料仓下面是一整个柜子，不是四条光腿）----
    CAB_W, CAB_D = 0.42, 0.26
    CAB_TOP = 0.545
    FOOT_H = 0.045
    cab_h = CAB_TOP - FOOT_H
    for dx in (-(CAB_W / 2 - PROFILE / 2), CAB_W / 2 - PROFILE / 2):
        for dz in (-(CAB_D / 2 - PROFILE / 2), CAB_D / 2 - PROFILE / 2):
            a.put(geom_profile(cab_h, [x0 + dx, FOOT_H + cab_h / 2, dz],
                               axis="y"), alu)
            foot(a, x0 + dx, dz, FOOT_H)
    # 上下横框
    for dy in (FOOT_H + PROFILE / 2, CAB_TOP - PROFILE / 2):
        a.put(geom_box([CAB_W, PROFILE, CAB_D], [x0, dy, 0], bevel=0.0), alu)
    # 侧面 / 背面封板（正面留门）
    # 高度必须和柜门一致（cab_h-0.07，压在上下横框内边上各 5mm）。
    # 原来这里是 cab_h-0.10，比门还矮 10mm —— **四个面的板上下都有缝**，
    # 从侧后方看四面板和横框之间是一条透光的缝。
    for dz in (-(CAB_D / 2 - 0.008), CAB_D / 2 - 0.008):
        a.put(geom_box([CAB_W - 0.06, cab_h - 0.07, 0.008],
                       [x0, FOOT_H + cab_h / 2, dz], bevel=0.0), panel)
    a.put(geom_box([0.008, cab_h - 0.07, CAB_D - 0.06],
                   [x0 + CAB_W / 2 - 0.008, FOOT_H + cab_h / 2, 0],
                   bevel=0.0), panel)
    # 柜门 + 黑色拉手
    # 门宽/门高三处都踩过坑，记下来：
    #   * 门宽 CAB_D-0.012：立柱外表面在 z=±0.13。取 0.248（±0.124）——比立柱
    #     内侧面插进去 34mm（搭接远大于 1mm 容差，不会被判悬空），又比柜体
    #     轮廓缩进 6mm。既不能取 CAB_D+0.02（**比柜子宽出 10mm，门从立柱里
    #     穿出去**，就是"穿模"），也不能正好取 CAB_D（门侧面和立柱外表面共面，
    #     会闪烁）。
    #   * 门高 cab_h-0.07（0.43，y 0.080~0.510）：上下横框内边在 0.085/0.505，
    #     压在框上各 5mm 有实际接触。原来 cab_h-0.12 只到 0.105~0.485，
    #     **上下各留 20mm 空档能直接看进柜子**，就是那道"缝隙"。
    a.put(geom_box([0.010, cab_h - 0.07, CAB_D - 0.012],
                   [x0 - CAB_W / 2 + 0.010, FOOT_H + cab_h / 2, 0],
                   bevel=0.001), panel)
    a.put(geom_box([0.014, 0.070, 0.014],
                   [x0 - CAB_W / 2 + 0.002, FOOT_H + cab_h * 0.52, CAB_D / 2 - 0.055],
                   bevel=0.002), rubber)

    # ---- 台面（铝板），料仓和门架都坐在它上面 ----
    TABLE_Y = CAB_TOP + 0.008
    a.put(geom_box([CAB_W + 0.02, 0.016, CAB_D + 0.02], [x0, TABLE_Y - 0.008, 0],
                   bevel=0.001), alu)

    # ---- 料仓：**开放式双壁料匣** ----
    # 照片里能直接看见整叠薄片，所以是三面围板 + 正面开口，不是封死的箱子。
    MAG_TOP = BELT_TOP + 0.045        # 料垛顶面 = 取料高度（吸盘行程才短）
    MAG_DEPTH = MAG_TOP - TABLE_Y     # 料垛厚
    mag_ix = pj[0] / 2 + 0.008        # 内腔半长
    mag_iz = pj[2] / 2 + 0.008        # 内腔半宽
    wall_t = 0.006
    wall_h = MAG_DEPTH + 0.050
    for sz in (-(mag_iz + wall_t / 2), mag_iz + wall_t / 2):
        a.put(geom_box([2 * mag_ix + 2 * wall_t, wall_h, wall_t],
                       [x0, TABLE_Y + wall_h / 2, sz], bevel=0.001), alu)
    # 后壁（-x 侧）+ 侧挡（-z 侧），+z / +x 开口
    a.put(geom_box([wall_t, wall_h, 2 * mag_iz + 2 * wall_t],
                   [x0 - mag_ix - wall_t / 2, TABLE_Y + wall_h / 2, 0],
                   bevel=0.001), alu)
    # ---- 顶升板 + 料垛：**必须挂在同一个节点上** ----
    # 原来料垛是静态几何、顶升板单独上升，结果板子一层层从料垛里穿上去。
    # 物理上就是板子把整叠料顶着一起走，所以两个都得挂在这个节点下。
    LIFT_Y = TABLE_Y + 0.006
    lift = a.node("lift_plate", a.code, [x0, LIFT_Y, 0])
    a.put(geom_box([pj[0] * 1.06, 0.012, pj[2] * 1.06], [0, 0, 0], bevel=0.0),
          alu, node=lift)
    stack_h = MAG_TOP - (LIFT_Y + 0.006)
    a.put(geom_box([pj[0] * 1.04, stack_h, pj[2] * 1.04],
                   [0, 0.006 + stack_h / 2, 0], bevel=0.0),
          stack_mat, node=lift)

    # ---- 取料门架：铝型材横梁 + 滑座 ----
    rail_y = RAIL_Y
    col_xs = (x0 - 0.110, x0 + 0.150)
    for cx in col_xs:
        a.put(geom_profile(rail_y - TABLE_Y,
                           [cx, TABLE_Y + (rail_y - TABLE_Y) / 2, 0],
                           axis="y"), alu)
    arm_z0, arm_z1 = -(bw / 2 + 0.075), bw / 2 + 0.075
    a.put(geom_box([0.58, PROFILE, PROFILE], [x0 + 0.100, rail_y, 0],
                   bevel=0.001), alu)
    a.put(geom_box([0.54, 0.008, 0.012], [x0 + 0.100, rail_y - 0.026, 0],
                   bevel=0.0), mat("#8d9aa0", 0.85, 0.30, surface="metal"))

    # ---- 取料头（可动节点）：竖直气缸 + 活塞杆 + 蓝色波纹吸盘 ----
    sh = a.node("suction_head", a.code, [x0, rail_y, 0])
    a.put(geom_box([0.070, 0.052, 0.062], [0, 0, 0], bevel=0.0015),
          alu, node=sh)                                   # 滑座
    a.put(geom_cyl(0.024, 0.090, [0, -0.066, 0], axis="y", segments=18),
          alu, node=sh)                                   # 气缸体
    a.put(geom_cyl(0.027, 0.010, [0, -0.026, 0], axis="y", segments=18),
          dark, node=sh)                                  # 缸盖
    a.put(geom_cyl(0.008, 0.066, [0, -0.130, 0], axis="y", segments=16),
          chrome, node=sh)                                # 活塞杆
    # 吸盘座要**套住活塞杆末端**（-0.163 起），不要端面对端面顶死：
    # 两者的底面原来都在 -0.163，完全共面，转视角就闪
    a.put(geom_cyl(0.012, 0.016, [0, -0.158, 0], axis="y", segments=14),
          mat("#8d9aa0", 0.85, 0.30, surface="metal"), node=sh)   # 吸盘座
    # 波纹吸盘：两节波纹（照片里最显眼的蓝色件）
    for dy, r in ((-0.170, 0.016), (-0.184, 0.019)):
        a.put(geom_cyl(r, 0.012, [0, dy, 0], axis="y", segments=18),
              cup_mat, node=sh)
    a.put(geom_cyl(0.021, 0.005, [0, -0.193, 0], axis="y", segments=18),
          cup_mat, node=sh)                               # 唇口

    # ---- 真空发生器 + 蓝色气管回环 ----
    vg_x = x0 + 0.150
    a.put(geom_box([0.026, 0.048, 0.026], [vg_x, rail_y + 0.052, 0.02],
                   bevel=0.0015), dark)
    a.put(geom_cable([[vg_x, rail_y + 0.052, 0.02],
                      [x0 + 0.10, rail_y + 0.14, 0.10],
                      [x0 + 0.02, rail_y + 0.13, 0.07],
                      [x0, rail_y + 0.005, 0.02]], 0.0045), hose)
    a.put(geom_cable([[vg_x, rail_y + 0.052, 0.02],
                      [x0 + 0.10, rail_y + 0.10, -0.09],
                      [x0 + 0.02, rail_y + 0.09, -0.06],
                      [x0, rail_y + 0.005, -0.02]], 0.0045), hose)

    status_light(a, [x0 + 0.150, rail_y + PROFILE / 2 + 0.006, 0])
    return a


def build_press(line):
    """气动压印机（四柱式）—— 1 号线核心工位。

    构型按《设备数据.docx》实物参考图：4 条落地支柱 + 砧座底板 +
    4 根镀铬导柱 + 顶板 + 顶部拉杆气缸，右侧挂气源处理三联件。
    1 号线额定压印力 2 吨，行程 100mm，浅压印 0.2~0.3mm。
    """
    a = Asset(f"PRESS_{line[-3:]}", "PRESS")
    x0 = ANCHOR["PRESS"]
    heavy = is_heavy(line)
    bw = belt_w(line)
    pj = plate_js(line)               # (长, 厚, 宽)

    alu = m_alu()
    chrome = m_chrome()
    dark = mat("#26303a", 0.40, 0.50, surface="dark")
    blk = m_rubber()
    die_mat = mat(C_STEEL_DK, 0.85, 0.35, surface="dark")   # Cr12MoV 模具
    brass = mat("#a08048", 0.80, 0.35, surface="metal")     # 导套（铜基）
    hose = m_hose()

    # ---- 主要高度（全部由零件尺寸倒推，每层顶面就是上一层的底面）----
    FOOT_H = 0.045                    # 黑色可调地脚
    BOLSTER_LO = 0.700                # 砧座底板底面
    BOLSTER_T = 0.018
    BOLSTER_HI = BOLSTER_LO + BOLSTER_T
    TOP_T = 0.020
    TOP_HI = BELT_TOP + (0.58 if heavy else 0.50)
    TOP_LO = TOP_HI - TOP_T

    z_post = bw / 2.0 + 0.095         # 落地支柱横向位置（在输送机外侧）
    x_post = 0.085                    # 支柱 x 方向偏置
    z_col = bw / 2.0 + 0.055          # 导柱横向位置
    x_col = 0.055
    COL_R = 0.0170                    # 镀铬导柱 Ø34（照片里很粗，是显眼特征）

    # ---- 落地支柱 + 可调地脚 ----
    for dx in (-x_post, x_post):
        for z in (-z_post, z_post):
            a.put(geom_profile(BOLSTER_LO - FOOT_H,
                               [x0 + dx, FOOT_H + (BOLSTER_LO - FOOT_H) / 2, z],
                               axis="y"), alu)
            foot(a, x0 + dx, z, FOOT_H)
    # 支柱之间的横撑（照片里下三分之一处有一道）
    # ---- 下段做成**箱式刚性框** ----
    # 照片里 4 根立柱之间有多道横梁连成箱体；之前只有 0.30 处一道，
    # 4 根光杆直通顶板 —— 那是"脚手架"，不是压机。
    for dy in (0.175, 0.350, 0.525):
        for z in (-z_post, z_post):
            a.put(geom_profile(2 * x_post + PROFILE, [x0, dy, z], axis="x"), alu)
        for dx in (-x_post, x_post):
            a.put(geom_profile(2 * z_post + PROFILE, [x0 + dx, dy, 0],
                               axis="z"), alu)

    # ---- 砧座底板：跨过输送机，4 根导柱坐在它上面 ----
    a.put(geom_box([2 * x_post + PROFILE + 0.03, BOLSTER_T,
                    2 * z_post + PROFILE + 0.03],
                   [x0, (BOLSTER_LO + BOLSTER_HI) / 2, 0], bevel=0.001), alu)

    # ---- 4 根镀铬导柱（从砧座顶面直到顶板底面）----
    for dx in (-x_col, x_col):
        for z in (-z_col, z_col):
            # 导柱两端**各插进板里 1mm**。原来正好顶在砧座顶面(0.718)和
            # 顶板底面(1.230)上 —— 端面和板面完全共面且紧贴，转视角时
            # 深度排序来回翻，铬和铝交替出现，就是"材质疯狂闪烁"。
            a.put(geom_cyl(COL_R, TOP_LO - BOLSTER_HI + 0.002,
                           [x0 + dx, (BOLSTER_HI + TOP_LO) / 2, z],
                           axis="y", segments=24), chrome)

    # ---- 顶板 ----
    a.put(geom_box([2 * x_post + PROFILE + 0.03, TOP_T,
                    2 * z_post + PROFILE + 0.03],
                   [x0, (TOP_LO + TOP_HI) / 2, 0], bevel=0.001), alu)

    # ---- 角件（角码）：照片里框架**每个接头处都有黑色角件**，
    #      这是最显眼的特征之一，之前完全没有 ----
    br = mat("#1f2429", 0.35, 0.55, surface="dark")
    for dx in (-x_post, x_post):
        for z in (-z_post, z_post):
            sx = 1.0 if dx > 0 else -1.0
            sz = 1.0 if z > 0 else -1.0
            for py in (TOP_LO - 0.004, BOLSTER_HI + 0.004):
                # **必须挪到立柱的外侧角、并且缩窄**。原来 74mm 见方、居中在立柱上，
                # 会横跨到导柱（立柱 ±0.085、导柱 ±0.055，只差 30mm），
                # 两者在导柱顶面那一层正好共面 —— 渲染逐像素争深度就闪。
                a.put(geom_box([0.038, 0.008, 0.038],
                               [x0 + dx + sx * 0.028, py, z + sz * 0.028],
                               bevel=0.001), br)

    # ---- 气缸安装座：照片里是**一块厚实的黑色机加工座**（有厚度、四角有沉孔），
    #      不是一块贴上去的薄黑板。之前只做 14mm 厚、170 见方，看着像瓷砖。
    MOUNT_T = 0.036
    a.put(geom_box([0.192, MOUNT_T, 0.196], [x0, TOP_HI + MOUNT_T / 2, 0],
                   bevel=0.002), blk)
    # 座面上一圈安装螺栓
    for dz in (-0.078, 0.078):
        for dx2 in (-0.078, 0.078):
            a.put(geom_cyl(0.006, 0.008, [x0 + dx2, TOP_HI + MOUNT_T + 0.004, dz],
                           axis="y", segments=8),
                  mat("#8d9aa0", 0.85, 0.30, surface="metal"))
    # 座上左侧两个小气阀（照片里那对银体黑帽）
    for dz in (-0.032, 0.032):
        a.put(geom_cyl(0.013, 0.058, [x0 - 0.070, TOP_HI + MOUNT_T + 0.029, dz],
                       axis="y", segments=14), mat("#8d9aa0", 0.85, 0.30,
                                                   surface="metal"))
        a.put(geom_cyl(0.015, 0.013, [x0 - 0.070, TOP_HI + MOUNT_T + 0.064, dz],
                       axis="y", segments=14), dark)

    # ---- 顶部气缸：**拉杆式**（缸体 + 4 根拉杆 + 黑色端盖）----
    cyl_r = 0.052 if heavy else 0.046
    cyl_h = 0.230 if heavy else 0.190
    cyl_lo = TOP_HI + MOUNT_T     # 坐在黑色机加工座顶面
    cyl_hi = cyl_lo + cyl_h
    a.put(geom_cyl(cyl_r, cyl_h, [x0, (cyl_lo + cyl_hi) / 2, 0],
                   axis="y", segments=24), alu)
    a.put(geom_cyl(cyl_r + 0.006, 0.030, [x0, cyl_lo + 0.015, 0],
                   axis="y", segments=24), blk)          # 下端盖
    a.put(geom_cyl(cyl_r + 0.006, 0.030, [x0, cyl_hi - 0.015, 0],
                   axis="y", segments=24), blk)          # 上端盖
    for i in range(4):
        ang = math.pi / 4 + i * math.pi / 2
        # 拉杆顶端的螺母（照片里四根拉杆顶上都有）
        a.put(geom_cyl(0.008, 0.010,
                       [x0 + (cyl_r + 0.008) * math.cos(ang),
                        cyl_hi + 0.018,
                        (cyl_r + 0.008) * math.sin(ang)],
                       axis="y", segments=6),
              mat("#8d9aa0", 0.85, 0.30, surface="metal"))
        a.put(geom_cyl(0.005, cyl_h + 0.030,
                       [x0 + (cyl_r + 0.008) * math.cos(ang),
                        (cyl_lo + cyl_hi) / 2,
                        (cyl_r + 0.008) * math.sin(ang)],
                       axis="y", segments=10), mat("#8d9aa0", 0.85, 0.30,
                                                  surface="metal"))
    # 缸体上的进排气口
    for z in (-cyl_r, cyl_r):
        a.put(geom_cyl(0.008, 0.022, [x0, cyl_lo + cyl_h * 0.22, z],
                       axis="z", segments=10), mat("#8d9aa0", 0.85, 0.30,
                                                  surface="metal"))

    # ---- 压印头（可动节点）：滑块 + 导套 + 上模仁 ----
    # 滑块静止高度倒推：上模在行程最底端要压入工件 0.25mm（1 号线浅压印 0.2~0.3mm）。
    # 与 animate_lines.PRESS_STROKE=0.030 是一对，改一个必须改另一个。
    ph = a.node("press_head", a.code, [x0, BELT_TOP + 0.0754, 0])
    pl_h = 0.026
    a.put(geom_box([2 * x_col + 0.10, pl_h, 2 * z_col + 0.10], [0, 0, 0],
                   bevel=0.0015), alu, node=ph)          # 滑块
    for dx in (-x_col, x_col):
        for z in (-z_col, z_col):
            a.put(geom_cyl(COL_R + 0.006, 0.036, [dx, 0, z], axis="y",
                           segments=16), brass, node=ph)  # 导套
    # 活塞杆：必须一路插进气缸里，否则滑块是凭空浮着的
    # 活塞杆长度 = **从滑块顶面到气缸底再插进去 60mm**。
    # 原来误把"离地高度"当成了长度，杆子长到 1.24m 顶出 2m 高。
    ph_y = BOLSTER_HI + 0.085
    rod_lo = pl_h / 2 - 0.001        # 插进滑块 1mm，端面顶死会共面闪烁
    rod_hi = cyl_lo - ph_y + 0.060
    a.put(geom_cyl(0.014, rod_hi - rod_lo, [0, (rod_lo + rod_hi) / 2, 0],
                   axis="y", segments=14), chrome, node=ph)
    # 上模仁：尺寸从产品推导，模仁必须盖住工件
    a.put(geom_box([pj[0] * 0.95, 0.030, pj[2] * 0.95], [0, -pl_h / 2 - 0.016, 0],
                   bevel=0.001), die_mat, node=ph)

    # ---- 下模（砧座上的模座）：顶面与带面齐平 ----
    # 下模顶面抬 0.5mm，别和皮带顶面(0.750)贴死
    a.put(geom_box([pj[0] + 0.060, 0.056, pj[2] + 0.060],
                   [x0, BELT_TOP - 0.0275, 0], bevel=0.0015), die_mat)
    a.put(geom_box([pj[0] + 0.010, 0.006, pj[2] + 0.010],
                   [x0, BELT_TOP + 0.001 - 0.003, 0], bevel=0.0), brass)

    # ---- 气源处理三联件（照片里挂在右侧支柱上）----
    frl_x = x0 + x_post + PROFILE / 2 + 0.030
    frl_z = z_post
    a.put(geom_box([0.030, 0.010, 0.030], [x0 + x_post + 0.035, 0.86, frl_z],
                   bevel=0.001), alu)                    # 支架
    a.put(geom_cyl(0.021, 0.105, [frl_x, 0.905, frl_z], axis="y", segments=16),
          alu)                                       # 调压阀体
    a.put(geom_cyl(0.024, 0.070, [frl_x, 0.815, frl_z], axis="y", segments=16),
          mat("#9fc6d8", 0.05, 0.15, alpha=0.45, surface="glass"))   # 滤杯
    a.put(geom_cyl(0.012, 0.016, [frl_x - 0.004, 0.968, frl_z], axis="z",
                   segments=14), dark)                   # 压力表
    # 三联件是**高低两件一组**（照片里下面还挂着一个小的）
    a.put(geom_cyl(0.015, 0.040, [frl_x + 0.004, 0.712, frl_z], axis="y",
                   segments=14), alu)
    a.put(geom_cyl(0.017, 0.030, [frl_x + 0.004, 0.668, frl_z], axis="y",
                   segments=14), mat("#9fc6d8", 0.05, 0.15, alpha=0.45,
                                     surface="glass"))
    # 连接杆要**一路接到下面的滤杯顶面**（0.683），中间不能留缝
    a.put(geom_box([0.022, 0.192, 0.022], [frl_x + 0.004, 0.779, frl_z],
                   bevel=0.001), alu)
    # 蓝色气管：气缸 → 阀组，绕一圈（照片里是明显的弧形回环）
    # 气管**贴着机架侧边走线**（照片里就是这样）。
    # 原来从气缸斜着横穿到三联件，虽然逐三角求交查不出相交（是从机体前面
    # 经过），但画面上就是"插进机器里"，看着很乱。
    x_duct = x0 + 0.098
    a.put(geom_cable([[x0 + 0.020, cyl_lo + cyl_h * 0.80, cyl_r * 0.7],
                      [x0 + 0.060, cyl_lo + cyl_h * 0.86, cyl_r + 0.030],
                      [x_duct, cyl_lo + cyl_h * 0.82, frl_z],
                      [x_duct, 1.06, frl_z],
                      [x_duct, 0.965, frl_z],
                      [frl_x, 0.945, frl_z]], 0.0045), hose)
    a.put(geom_cable([[x0 + 0.020, cyl_lo + cyl_h * 0.16, -cyl_r * 0.7],
                      [x0 + 0.062, cyl_lo + cyl_h * 0.10, -cyl_r - 0.030],
                      [x_duct, cyl_lo + cyl_h * 0.06, -frl_z],
                      [x_duct, 0.98, -frl_z],
                      [x_duct, 0.895, -frl_z],
                      [frl_x, 0.875, frl_z]], 0.0045), hose)

    # ---- 安全防护罩：正面挡板，横跨两根前支柱 ----
    glass = mat("#9fd6dd", 0.05, 0.15, alpha=0.30, surface="glass")
    a.put(geom_box([2 * x_post + 0.10, 0.16, 0.005],
                   [x0, BELT_TOP + 0.135, z_post + 0.022], bevel=0.0), glass)
    # 警示标牌
    a.put(geom_box([0.070, 0.022, 0.002], [x0 - 0.03, 0.875,
                                           z_post + 0.024], bevel=0.0),
          mat("#e2aa2b", 0.35, 0.45, surface="painted"))
    nameplate(a, [x0 + 0.045, 0.850, z_post + 0.024], [0.050, 0.018, 0.002],
              mat("#e8eef0", 0.60, 0.35, surface="metal"))
    status_light(a, [x0, cyl_hi + 0.006, 0])
    return a


def build_punch(line):
    """气动打孔机：Ø3mm 冲孔，1 吨。2、3 线才有。"""
    st = LINE_STYLE[line]
    a = Asset(f"PUNCH_{line[-3:]}", "PUNCH")
    x0 = ANCHOR["PUNCH"]

    # 同压印机：门架用线色，否则三条线的打孔机是同一台
    frame = mat(st["accent"], 0.45, 0.46, surface="painted")
    accent = mat(st["accent"], 0.35, 0.45, surface="painted")
    mech = mat("#4a555c", 0.45, 0.50, surface="painted")
    steel = mat("#b5c2c6", 0.80, 0.25, surface="metal")
    dark = mat("#26303a", 0.40, 0.50, surface="dark")

    # 同样落地，跨在输送机外侧。横向位置跟着带宽走
    bw = belt_w(line)
    z_leg = bw / 2.0 + 0.085
    top_y = BELT_TOP + 0.33
    base_mat = mat("#40545b", 0.40, 0.60, surface="dark")

    for dx in (-0.046, 0.046):
        for z in (-z_leg, z_leg):
            a.put(geom_box([0.026, top_y, 0.026], [x0 + dx, top_y / 2, z]),
                  frame)
            a.put(geom_box([0.060, 0.012, 0.060], [x0 + dx, 0.006, z],
                           bevel=0.001), base_mat)
    a.put(geom_box([0.120, 0.030, 2 * z_leg + 0.026], [x0, top_y, 0],
                   bevel=0.0015), frame)

    # 气缸坐在顶梁顶面（top_y+0.015）上，电磁阀坐在梁上
    cyl_h = 0.095
    a.put(geom_cyl(0.026, cyl_h, [x0, top_y + 0.015 + cyl_h / 2, 0], axis="y",
                   segments=16), accent)
    a.put(geom_box([0.024, 0.036, 0.024], [x0 + 0.042, top_y, 0],
                   bevel=0.001), dark)

    # 冲头（可动节点）。冲针必须挂同一节点，否则冲下去时针留在原地。
    pu = a.node("punch_head", a.code, [x0, BELT_TOP + 0.075, 0])
    a.put(geom_cyl(0.006, 0.055, [0, 0, 0], axis="y", segments=14), steel, node=pu)
    a.put(geom_cyl(0.010, 0.28, [0, 0.167, 0], axis="y", segments=12),
          steel, node=pu)
    a.put(geom_cyl(0.003, 0.030, [0, -0.043, 0], axis="y", segments=10),
          steel, node=pu)
    # 凹模：顶面同样与带面齐平
    a.put(geom_box([0.040, 0.012, 0.030], [x0, BELT_TOP - 0.006, 0],
                   bevel=0.001), dark)

    a.put(geom_cable([[x0 + 0.045, top_y + 0.100, 0],
                      [x0 + 0.070, top_y + 0.02, 0.04],
                      [x0 + 0.075, BELT_TOP - 0.03, 0.07]], 0.003),
          mat("#2b3238", 0.20, 0.70, surface="rubber"))
    a.put(geom_box([0.072, 0.018, 0.002], [x0, BELT_TOP + 0.15,
                                           z_leg + 0.006], bevel=0.0),
          mat("#e2aa2b", 0.35, 0.45, surface="painted"))
    status_light(a, [x0, top_y + 0.015 + cyl_h + 0.006, 0])
    return a


def build_vision(line):
    """视觉检测：海康 MV-CE050-10GC 工业相机 + 环形光源，装在带上方。"""
    st = LINE_STYLE[line]
    a = Asset(f"VISION_{line[-3:]}", "VISION")
    x0 = ANCHOR["VISION"]

    # 照片里这类检测门架的立柱/悬臂都是银铝型材
    frame = m_alu()
    steel = mat("#b5c2c6", 0.80, 0.25, surface="metal")
    dark = mat("#26303a", 0.40, 0.50, surface="dark")
    lens_mat = mat("#3b6b7a", 0.30, 0.20, surface="glass")
    ring = mat("#f0b84d", 0.35, 0.45, surface="emissive")
    bolt_mat = mat("#8d9aa0", 0.85, 0.30, surface="metal")

    # 立柱落地（跨在输送机外侧），横臂伸到带正上方挂相机
    bw = belt_w(line)
    z_col = bw / 2.0 + 0.095      # 立柱横向位置跟着带宽走
    cam_y = BELT_TOP + 0.28
    base_mat = mat("#40545b", 0.40, 0.60, surface="dark")

    col_lo = 0.045 - 0.007
    a.put(geom_profile(cam_y + 0.055 - col_lo,
                       [x0, col_lo + (cam_y + 0.055 - col_lo) / 2, z_col],
                       axis="y"), frame)
    foot(a, x0, z_col, 0.045)
    a.put(geom_box([PROFILE, 0.014, PROFILE],
                   [x0, 0.045 - 0.007, z_col], bevel=0.001), base_mat)
    # 悬臂：**必须真的搭到立柱上**。跨度按两端位置算，别再写成"居中在 z=0 的
    # 一个长度" —— 那样横臂只伸到 ±0.079，离 z=0.145 的立柱差 46mm，整组相机悬空。
    arm_z0, arm_z1 = -0.045, z_col + 0.020
    a.put(geom_profile(arm_z1 - arm_z0,
                       [x0, cam_y + 0.025, (arm_z0 + arm_z1) / 2],
                       axis="z"), frame)
    # 斜撑：上端顶到立柱侧面，下端顶到悬臂底面，两端都落在实体上
    a.put(geom_profile(0.158, [x0, cam_y - 0.0575, z_col - 0.0675],
                       axis="y", size=0.024,
                       rot_js=(-0.65, 0.0, 0.0)), frame)

    # 相机（海康 MV-CE050 外形约 29×29×40mm）+ 镜头
    a.put(geom_box([0.029, 0.040, 0.029], [x0, cam_y - 0.005, 0],
                   bevel=0.0015), dark)
    a.put(geom_cyl(0.012, 0.028, [x0, cam_y - 0.038, 0], axis="y",
                   segments=16), lens_mat)
    # 环形光源
    a.put(geom_cyl(0.032, 0.010, [x0, cam_y - 0.062, 0], axis="y",
                   segments=20), ring)
    a.put(geom_cyl(0.014, 0.012, [x0, cam_y - 0.062, 0], axis="y",
                   segments=16), dark)
    # 相机线缆
    # 相机线缆：原来终点在带面上方 (-0.26, 0.77, 0.075) 的空中，是根断线。
    # 改成顺着悬臂走回立柱，落进柱侧的接线盒。
    a.put(geom_cable([[x0, cam_y + 0.015, 0.02],
                      [x0 + 0.020, cam_y + 0.030, 0.055],
                      [x0 + 0.026, cam_y - 0.030, z_col - 0.045],
                      [x0 + 0.026, cam_y - 0.120, z_col - 0.030],
                      [x0 + 0.026, cam_y - 0.150, z_col - 0.005]],
                     0.003), mat("#2b3238", 0.20, 0.70, surface="rubber"))
    a.put(geom_box([0.030, 0.050, 0.036], [x0 + 0.026, cam_y - 0.175,
                                           z_col - 0.005], bevel=0.0015), dark)

    # ---- 剔除机构：检测站的**执行端** ----
    # 放在检测工位下游 120mm。不能和立柱同一个 x，否则活塞杆会从立柱里穿过去。
    x_ej = x0 + EJECT_DX
    ej_y = BELT_TOP + 0.026            # 推板中心高：刚好推 1.5mm 的料片
    # 气缸整体外移：静止时推板必须**完全在带外**（带边 z=-bw/2）
    ej_z = -(bw / 2.0 + 0.086)         # 气缸在 -z 侧（立柱在 +z 侧）
    # 支座：从输送机侧梁伸出来托住缸体
    a.put(geom_box([0.055, 0.018, 0.115], [x_ej, BELT_TOP + 0.018, -0.088],
                   bevel=0.001), frame)
    a.put(geom_box([0.042, 0.070, 0.042], [x_ej, BELT_TOP + 0.045, ej_z],
                   bevel=0.001), frame)
    # 缸体要**长于行程**：行程 eject_stroke() 约 95mm（1 号线），
    # 原来缸体只有 70mm，杆一伸整根就拔出来了，看着就是"脱离结构"。
    CYL_L = 0.132
    a.put(geom_cyl(0.019, CYL_L, [x_ej, ej_y, ej_z], axis="z", segments=16), dark)
    # 后盖要**压进缸体**至少几毫米。原来放在 ej_z-0.039，和缸体只有 1mm 搭接，
    # 小于悬空检查的容差，被判成一整块独立的悬空件
    a.put(geom_cyl(0.022, 0.010, [x_ej, ej_y, ej_z - 0.062], axis="z",
                   segments=16), steel)
    # 推板（可动节点）：活塞杆 + 端板。静止时推板在带面外侧，伸出时横扫过带面
    ej = a.node("ejector", a.code, [x_ej, ej_y, ej_z])
    # 活塞杆**尾部深插到缸底附近**：伸出 95mm 之后尾端仍在缸筒内。
    # 杆尾静止在局部 -0.056（世界 -0.192），缸底在 -0.202 —— 留 10mm 余量。
    ROD_LO, ROD_HI = -0.056, 0.074
    a.put(geom_cyl(0.007, ROD_HI - ROD_LO, [0, 0, (ROD_LO + ROD_HI) / 2],
                   axis="z", segments=12), steel, node=ej)
    a.put(geom_box([0.055, 0.028, 0.006], [0, 0, ROD_HI + 0.003], bevel=0.001),
          steel, node=ej)

    # 废品盒：开口朝上，不良品被推出带面直接落进来。放在 +z 侧，
    # x 和立柱错开（盒 x 0.465~0.635，立柱 x 0.40~0.44），不会撞上。
    # 盒体不再坐在地上，改由**型材支架**托起（见下面）——原来盒底 0~0.115
    # 直接落地，既太低、看着也像随手放的塑料筐。
    bin_mat = mat("#40545b", 0.40, 0.60, surface="dark")
    stand_mat = mat("#9aa2a8", 0.70, 0.40, surface="metal")
    pad_mat = mat("#1c1e20", 0.10, 0.85, surface="rubber")
    # 从 0.100 挪到 0.114：原来和输送机的后地脚（Blender y -0.108~-0.032）
    # 有 8mm 穿插
    bz0, bz1 = bw / 2.0 + 0.064, bw / 2.0 + 0.160
    bh = 0.115
    Y0B = EJECT_BIN_Y0
    a.put(geom_box([0.170, 0.008, bz1 - bz0], [x_ej, Y0B + 0.004, (bz0 + bz1) / 2],
                   bevel=0.0), bin_mat)
    for zz in (bz0, bz1):
        a.put(geom_box([0.170, bh, 0.007], [x_ej, Y0B + bh / 2, zz],
                       bevel=0.0), bin_mat)
    for xx in (x_ej - 0.0815, x_ej + 0.0815):
        a.put(geom_box([0.007, bh, bz1 - bz0], [xx, Y0B + bh / 2, (bz0 + bz1) / 2],
                       bevel=0.0), bin_mat)

    # ---- 支架：四根 30×30 型材 + 上下两圈横撑 + 四个黑色可调地脚 ----
    # 立柱在 z 方向内缩 22mm（z 0.121 起），让开输送机后地脚（z 0.032~0.108）
    LEG = 0.030
    LEG_X = (x_ej - 0.062, x_ej + 0.062)
    LEG_Z = (bz0 + 0.022, bz1 - 0.022)
    # 顶面要**插进盒底板 2mm**。取 Y0B-0.006 的话顶面停在 0.314，
    # 而盒底板上表面在 0.320 —— 差 6mm 没接上，5 块盒板会全被判成悬空件。
    leg_h = Y0B + 0.002
    for lx in LEG_X:
        for lz in LEG_Z:
            a.put(geom_box([LEG, leg_h, LEG], [lx, leg_h / 2, lz],
                           bevel=0.0), stand_mat)
            a.put(geom_cyl(0.019, 0.010, [lx, 0.005, lz], axis="y",
                           segments=12), pad_mat)
    # 上下两圈横撑（上圈正好托住盒底）
    for ly in (leg_h - LEG / 2, leg_h * 0.42):
        for lz in LEG_Z:
            a.put(geom_box([0.124 + LEG, LEG, LEG], [x_ej, ly, lz],
                           bevel=0.0), stand_mat)
        for lx in LEG_X:
            a.put(geom_box([LEG, LEG, 0.062 + LEG], [lx, ly, (bz0 + bz1) / 2],
                           bevel=0.0), stand_mat)

    for dz in (-0.024, 0.024):
        bolt(a, [x0 + dz, 0.013, z_col], 0.004, 0.008, bolt_mat)
    nameplate(a, [x0, BELT_TOP + 0.10, z_col + 0.015], [0.044, 0.016, 0.002],
              mat("#e8eef0", 0.60, 0.35, surface="metal"))
    status_light(a, [x0, cam_y + 0.035, z_col])
    # ---- 三色报警灯（规格书 02 号：视觉分拣工位"配套三色报警灯"）----
    # 立柱顶实测在 (x 0.440, z -0.045, 高 1.075)；底座**咬进立柱 5mm**，
    # 否则整组灯是悬空的（第一次放在 (0.42, 0) 就飘了）
    al_x, al_z = 0.440, -0.045
    a.put(geom_cyl(0.017, 0.040, [al_x, 1.090, al_z], axis="y", segments=12),
          mat("#4a5057", 0.60, 0.40, surface="metal"))
    for i, hx in enumerate(("#c0392b", "#d68910", "#1e8449")):
        a.put(geom_cyl(0.030, 0.042, [al_x, 1.131 + 0.042 * i, al_z],
                       axis="y", segments=16),
              mat(hx, 0.10, 0.26, surface="glass"))
    a.put(geom_cyl(0.032, 0.012, [al_x, 1.238, al_z], axis="y", segments=16),
          mat("#3b4147", 0.50, 0.45, surface="dark"))

    return a


def build_cabinet(line):
    """控制柜（落地式电柜）：S7-1200 + KTP700 触摸屏。

    按《电柜规格》+ 实拍照片整柜重做：外形从 0.42×0.80×0.28 涨到
    0.85×1.75×0.40（现场比例；规格书原值 1.35×2.45×0.72 是旧产线的尺寸）。
    **内部器件一律按规格书的 1:1 真实尺寸** —— S7-1200 CPU 就是 110×100×75mm、
    端子就是 6mm 宽，这些不随柜体缩放。

    与规格书有意偏离的三处，写在这里免得以后当成 bug：
      1. 规格说"安装板位于柜内后部、前表面距柜口 0.040"。0.040 装不下
         125mm 深的开关电源（柜门一关就穿门），改成从柜背内表面退 0.035。
      2. 规格只列 3 排器件（L4/L5/L6）。按 1.75m 柜高它们只占 0.49m，
         剩下 1.1m 全空 —— 正是上一轮被指出的"显得非常的空"。照照片
         （柜内是排满的）补了 2 排端子。器件型号与单体尺寸仍按规格。
      3. 端子数按柜宽排满（6mm 间距下 0.71m 可用宽度 ≈ 118 位/排）；
         规格给的 18/25 个只占 0.11/0.15m，排出来中间一大段是空的。

    几何仍按材质合并（Asset.put）。规格书【建模技法】担心的是
    "46 个端子 × 3 条线 × 3 个柜子 = 上千个独立网格"，本管线一台柜子只有
    二十来个网格（按材质分桶），文件更小，所以不需要共享 mesh datablock。
    """
    a = Asset(f"PLC_{line[-3:]}", "PLC")

    # ---- 线头自检的记账 ----
    # 每次 put 记下这个实体的包围盒（导线除外）；每根线建完登记它的两个端点。
    # 全部建完后逐个断言"端点落在某个实体里、或贴着它"。
    # 不用 Blender 侧反查 GLB：导线两端是封盖的，导出再导入后端头认不出来。
    boxes, wire_ends = [], []
    _put = a.put

    def _tracking_put(geom, material, node=None):
        vs = [v.co.copy() for v in geom.verts]
        if vs and material.name not in _WIRE_MATS:
            boxes.append((Vector((min(v.x for v in vs), min(v.y for v in vs),
                                  min(v.z for v in vs))),
                          Vector((max(v.x for v in vs), max(v.y for v in vs),
                                  max(v.z for v in vs)))))
        _put(geom, material, node)

    a.put = _tracking_put

    # ---- 配色：逐条取自规格书【配色】----
    cab      = mat("#d8dee0", 0.25, 0.48, surface="painted")   # 柜体浅灰白
    frame_m  = mat("#c9d0d2", 0.25, 0.50, surface="painted")   # 门框
    base_m   = mat("#3d4548", 0.35, 0.60, surface="dark")      # 底座深灰
    plate_m  = mat("#c8ced1", 0.20, 0.55, surface="painted")   # 安装板
    duct_m   = mat("#a8b2b6", 0.20, 0.58, surface="painted")   # 线槽
    plc_bd   = mat("#1e3a5f", 0.30, 0.50, surface="dark")      # PLC 深蓝本体
    plc_fc   = mat("#7a8489", 0.25, 0.45, surface="painted")   # PLC 浅灰面板
    psu_m    = mat("#e8eaeb", 0.30, 0.42, surface="painted")   # 开关电源银白
    grille_m = mat("#1a1a1a", 0.20, 0.70, surface="dark")      # 蜂窝格栅
    mcb_m    = mat("#e8e8e8", 0.15, 0.45, surface="painted")   # MCB 白
    mcb_h    = mat("#1a1a1a", 0.20, 0.50, surface="dark")      # MCB 手柄
    mcb_t    = mat("#2a5fd0", 0.20, 0.45, surface="painted")   # MCB 蓝端子
    relay_m  = mat("#2d5f9e", 0.25, 0.42, surface="painted")   # 继电器蓝
    relay_c  = mat("#cfe0ea", 0.10, 0.10, alpha=0.30, surface="glass")
    term_m   = mat("#b4bcc0", 0.20, 0.55, surface="painted")   # 端子灰
    label_m  = mat("#f0f2f3", 0.10, 0.55, surface="painted")   # 白标号条
    gnd_m    = mat("#c9d13a", 0.20, 0.50, surface="painted")   # 黄绿接地端子
    rail_m   = mat("#b8bcc0", 0.90, 0.28, surface="metal")     # 镀锌 DIN 导轨
    steel    = mat("#8d9aa0", 0.85, 0.30, surface="metal")
    lock_m   = mat("#b8c0c4", 0.85, 0.28, surface="metal")
    wire_b   = mat("#2a5fa8", 0.15, 0.55, surface="painted")
    wire_k   = mat("#1a1a1a", 0.15, 0.55, surface="painted")
    wire_r   = mat("#b03030", 0.15, 0.55, surface="painted")
    # 黄绿导线**故意和接地端子差一个色号**（#cbd441 vs #c9d13a）：材质是按
    # "surface+hex" 合并的，同色就会被并进同一个网格，线头检测拆不出导线。
    # 肉眼分辨不出，但两只桶分开了。
    wire_g   = mat("#cbd441", 0.15, 0.55, surface="painted")
    blk      = m_rubber()
    # HMI：规格给的屏面是浅灰 #a8b8be，和照片一致（照片里屏是浅色反光面）。
    # 屏幕质感仍全靠材质：低粗糙度 + coat 做玻璃高光，不贴任何界面几何片。
    screen   = mat("#a8b8be", 0.00, 0.030, surface="glass",
                   emission="#4a5a62", emission_strength=0.30,
                   coat=1.00, coat_rough=0.010)
    scr_bz   = mat("#1c1c1c", 0.25, 0.42, surface="dark")
    _WIRE_MATS = {wire_b.name, wire_r.name, wire_g.name, wire_k.name}
    tray_m = mat("#5c646a", 0.35, 0.55, surface="dark")     # 地面线槽

    # ------------------------------------------------------------------
    # 尺寸
    # ------------------------------------------------------------------
    # 尺寸由**器件倒推**，不是由旧产线倒推。
    # 上一版照 1.75m 高做，规格书的 3 排器件只占 0.49m，剩下 1.1m 全空，
    # 只能靠硬补端子去填 —— 方向错了。照片里柜内接近方正（内腔高宽比 ≈1.4），
    # 按内腔 0.59 × 0.86 取 0.62×1.05×0.34，三排正好排满。
    # 宽度 0.56 是**下限**：上排 CPU 0.110 + 两个扩展 0.070×2 + 断路器 0.045
    # + 电源 0.070 合计 0.413m，再窄元器件就伸到柜外去了。
    W, H, D = 0.56, 0.82, 0.26
    PLINTH, FOOT_H, T = 0.070, 0.020, 0.015
    x0, z0 = 0.0, ANCHOR["PLC_Z"]
    Y0, Y1 = PLINTH, H
    z_back, z_front = z0 + D / 2.0, z0 - D / 2.0
    PL_Z = z_back - T - 0.035                 # 安装板前表面
    DW, DH = 0.060, 0.080                     # 线槽截面：深 0.060 × 高 0.080
    X_LO, X_HI = -0.185, 0.245                # 元件可用宽度（左侧让开竖槽）

    # ------------------------------------------------------------------
    # L0 底座：折弯钢板围合 + 四角可调支脚
    # ------------------------------------------------------------------
    a.put(geom_box([W, PLINTH - FOOT_H, D],
                   [x0, FOOT_H + (PLINTH - FOOT_H) / 2, z0], bevel=0.002), base_m)
    for sx in (-1, 1):
        for sz in (-1, 1):
            fx, fz = x0 + sx * (W / 2 - 0.055), z0 + sz * (D / 2 - 0.055)
            a.put(geom_cyl(0.020, FOOT_H, [fx, FOOT_H / 2, fz],
                           axis="y", segments=16), blk)
            a.put(geom_cyl(0.012, 0.014, [fx, FOOT_H + 0.004, fz],
                           axis="y", segments=12), steel)
    for i in range(7):                                   # 正面通气孔
        a.put(geom_box([0.030, 0.018, 0.003],
                       [x0 - 0.195 + i * 0.065, 0.044, z_front], bevel=0.0), blk)

    # ------------------------------------------------------------------
    # L1 柜体：左右侧板 / 背板 / 顶板 / 底板 + 前门框（内收 0.020）
    # ------------------------------------------------------------------
    for sx in (-1, 1):
        a.put(geom_box([T, Y1 - Y0, D],
                       [x0 + sx * (W / 2 - T / 2), (Y0 + Y1) / 2, z0],
                       bevel=0.0), cab)
    a.put(geom_box([W, Y1 - Y0, T], [x0, (Y0 + Y1) / 2, z_back - T / 2],
                   bevel=0.0), cab)
    a.put(geom_box([W, T, D], [x0, Y1 - T / 2, z0], bevel=0.0), cab)
    a.put(geom_box([W, T, D], [x0, Y0 + T / 2, z0], bevel=0.0), cab)
    FW, FD = 0.020, 0.032
    a.put(geom_box([W, FW, FD], [x0, Y1 - FW / 2, z_front + FD / 2],
                   bevel=0.001), frame_m)
    a.put(geom_box([W, FW, FD], [x0, Y0 + FW / 2, z_front + FD / 2],
                   bevel=0.001), frame_m)
    for sx in (-1, 1):
        a.put(geom_box([FW, Y1 - Y0 - 2 * FW, FD],
                       [x0 + sx * (W / 2 - FW / 2), (Y0 + Y1) / 2, z_front + FD / 2],
                       bevel=0.001), frame_m)

    # ------------------------------------------------------------------
    # L2 安装板 + 四角 M8
    # ------------------------------------------------------------------
    a.put(geom_box([W - 0.05, Y1 - Y0 - 0.05, 0.003],
                   [x0, (Y0 + Y1) / 2, PL_Z + 0.0015], bevel=0.0), plate_m)
    # **安装板必须和柜壳连上**：板是内缩的（左右各留 10mm），四角 M8 也够不到
    # 侧板，整块板连同上面所有器件会是一个独立悬空件、把悬空数顶到几百。
    # 真实柜子是板用角撑拧在柜壳的安装梁上，这里照做。
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx = x0 + sx * (W / 2 - 0.045)
            by = (Y0 + Y1) / 2 + sy * ((Y1 - Y0) / 2 - 0.045)
            a.put(geom_cyl(0.009, 0.010, [bx, by, PL_Z - 0.003],
                           axis="z", segments=10), steel)
            a.put(geom_box([0.026, 0.030, 0.030],
                           [x0 + sx * (W / 2 - 0.020), by, PL_Z + 0.014],
                           bevel=0.0), plate_m)

    # ------------------------------------------------------------------
    # L3 走线槽：3 条横向（通长）+ 1 条左侧竖向，盖板带梳齿
    #
    # 薄板贴在面上时**厚度取 0.003、中心正好落在那个面上** —— 两面各搭
    # 1.5mm，大于悬空检测的 1mm 容差。取 0.0015 贴着放会全被判成悬空件。
    # ------------------------------------------------------------------
    GRIP = 0.002        # 贴面件往基体里咬进去的量

    def comb(x_lo, x_hi, y, zf):
        """槽正面加一排梳齿：齿宽 0.006、间距 0.010（规格值）。
        齿板厚 0.003、中心落在槽正面上 -> 两面各咬 1.5mm。"""
        n = max(1, int(round((x_hi - x_lo) / 0.010)))
        for i in range(n):
            a.put(geom_box([0.006, DH * 0.58, 0.003],
                           [x_lo + 0.005 + i * 0.010, y, zf], bevel=0.0), duct_m)

    def hduct(yc, dh=None, dw=None):
        dh = dh or DH
        dw = dw or DW
        L = X_HI - X_LO
        zc = PL_Z - dw / 2 + GRIP      # **背面咬进安装板 2mm**
        zf = zc - dw / 2
        a.put(geom_box([L, dh, dw], [(X_LO + X_HI) / 2, yc, zc],
                       bevel=0.0), duct_m)
        if dh == DH:
            comb(X_LO, X_HI, yc, zf)
        return zf

    # 三排器件的竖向排布：顶上留 0.050、各排之间 0.022~0.058 不等，
    # 最底 0.095~0.26 是进出线区（照片里最底下也空这么一截，约 17%）
    Y_TOP_DUCT, Y_MID_DUCT, Y_LOW_DUCT = 0.755, 0.505, 0.290
    hduct(Y_TOP_DUCT)
    hduct(Y_MID_DUCT)
    hduct(Y_LOW_DUCT)

    # 左侧竖向线槽（通高），盖板正面同样带梳齿
    VX = -W / 2 + T + 0.030                     # 槽中心，贴左内壁
    YV0, YV1 = 0.170, Y_TOP_DUCT + DH / 2
    zc_v = PL_Z - DW / 2 + GRIP        # 同样咬进安装板，否则整条竖槽是独立悬空件
    a.put(geom_box([0.060, YV1 - YV0, DW], [VX, (YV0 + YV1) / 2, zc_v],
                   bevel=0.0), duct_m)
    for i in range(max(1, int(round((YV1 - YV0) / 0.010)))):
        a.put(geom_box([0.052, 0.006, 0.003],
                       [VX, YV0 + 0.005 + i * 0.010, zc_v - DW / 2],
                       bevel=0.0), duct_m)

    # ------------------------------------------------------------------
    # 器件排布辅助
    # ------------------------------------------------------------------
    def rail(yc, x_lo=X_LO, x_hi=X_HI):
        a.put(geom_box([x_hi - x_lo, 0.008, 0.035],
                       [(x_lo + x_hi) / 2, yc, PL_Z - 0.010], bevel=0.0), rail_m)

    def term_row(yc, x_start, n, w=0.006, h=0.060, d=0.055, m=None,
                 targets=None, every=1):
        """targets 传入时，每隔 every 个端子记一个**接线点**（在端子体内），
        供后面走线把线头接进去。"""
        m = m or term_m
        n = max(1, n)
        for i in range(n):
            xx = x_start + w / 2 + i * w
            a.put(geom_box([w - 0.0009, h, d], [xx, yc, PL_Z - d / 2],
                           bevel=0.0), m)
            if targets is not None and i % every == 0:
                targets.append((xx, yc + h * 0.20, PL_Z - d / 2))
        L = n * w
        a.put(geom_box([L - 0.002, h * 0.20, 0.003],
                       [x_start + L / 2, yc + h * 0.30, PL_Z - d], bevel=0.0), label_m)
        return x_start + L

    # ------------------------------------------------------------------
    # L4 上排：PLC CPU + 2 扩展 + 小型断路器 + 开关电源 + 端子排
    # ------------------------------------------------------------------
    # 走线目标点：各排元件自己的接线位置。线头必须落在这些点上。
    W4, W5, W6 = [], [], []          # 元件上的接线点
    T5, T6 = [], []                  # 端子排上的接线点（单独放，走线要区分）
    D4, D5 = [], []                  # 元件**底部**出线点，接到下一层去

    R_L4 = 0.630
    rail(R_L4)
    cx = X_LO
    a.put(geom_box([0.110, 0.100, 0.075], [cx + 0.055, R_L4, PL_Z - 0.0375],
                   bevel=0.001), plc_bd)
    a.put(geom_box([0.100, 0.084, 0.003], [cx + 0.055, R_L4 + 0.004, PL_Z - 0.075],
                   bevel=0.0), plc_fc)
    for i in range(8):                                        # 顶部一排小端子
        t = [cx + 0.014 + i * 0.012, R_L4 + 0.053, PL_Z - 0.060]
        a.put(geom_box([0.007, 0.010, 0.012], t, bevel=0.0), mcb_t)
        W4.append(tuple(t))
    cx += 0.110
    for _ in range(2):                                        # PLC 扩展模块
        a.put(geom_box([0.070, 0.100, 0.075], [cx + 0.035, R_L4, PL_Z - 0.0375],
                       bevel=0.001), plc_bd)
        a.put(geom_box([0.062, 0.084, 0.003], [cx + 0.035, R_L4 + 0.004, PL_Z - 0.075],
                       bevel=0.0), plc_fc)
        for i in range(5):                                    # 扩展模块也有顶部端子
            t = [cx + 0.010 + i * 0.012, R_L4 + 0.053, PL_Z - 0.060]
            a.put(geom_box([0.007, 0.010, 0.012], t, bevel=0.0), mcb_t)
            W4.append(tuple(t))
        cx += 0.070
    cx += 0.012
    for _ in range(2):                                        # 小型断路器
        a.put(geom_box([0.045, 0.090, 0.075], [cx + 0.0225, R_L4, PL_Z - 0.0375],
                       bevel=0.001), mcb_m)
        a.put(geom_box([0.016, 0.026, 0.014], [cx + 0.0225, R_L4 + 0.018, PL_Z - 0.078],
                       bevel=0.0), mcb_h)
        W4.append((cx + 0.0225, R_L4 + 0.030, PL_Z - 0.0375))   # 断路器顶部进线
        cx += 0.045
    cx += 0.014
    a.put(geom_box([0.070, 0.125, 0.125], [cx + 0.035, R_L4, PL_Z - 0.0625],
                   bevel=0.001), psu_m)                       # 开关电源
    for r in range(4):                                        # 正面蜂窝格栅
        for c in range(3):
            a.put(geom_cyl(0.006, 0.003,
                           [cx + 0.014 + c * 0.021, R_L4 - 0.042 + r * 0.028,
                            PL_Z - 0.125], axis="z", segments=6), grille_m)
    W4.append((cx + 0.035, R_L4 + 0.045, PL_Z - 0.0625))       # 电源顶部
    # 上排元件的**底部**出线点：往下经中部线槽接到中排端子排
    D4.extend([(X_LO + 0.055, R_L4 - 0.045, PL_Z - 0.0375),
               (X_LO + 0.145, R_L4 - 0.045, PL_Z - 0.0375),
               (X_LO + 0.215, R_L4 - 0.045, PL_Z - 0.0375),
               (X_LO + 0.305, R_L4 - 0.040, PL_Z - 0.0375),
               (X_LO + 0.350, R_L4 - 0.040, PL_Z - 0.0375),
               (cx + 0.035, R_L4 - 0.058, PL_Z - 0.0625)])
    cx += 0.070 + 0.022
    term_row(R_L4, cx, int((X_HI - cx) / 0.006), targets=W4, every=1)

    # ------------------------------------------------------------------
    # L5 中排：微型断路器 4 + 小型继电器 5 + 接线端子排
    # ------------------------------------------------------------------
    R_L5 = 0.405
    rail(R_L5)
    cx = X_LO
    for _ in range(4):
        a.put(geom_box([0.018, 0.090, 0.070], [cx + 0.009, R_L5, PL_Z - 0.035],
                       bevel=0.0), mcb_m)
        a.put(geom_box([0.010, 0.022, 0.012], [cx + 0.009, R_L5 + 0.020, PL_Z - 0.072],
                       bevel=0.0), mcb_h)
        a.put(geom_box([0.018, 0.016, 0.070], [cx + 0.009, R_L5 - 0.037, PL_Z - 0.035],
                       bevel=0.0), mcb_t)
        W5.append((cx + 0.009, R_L5 + 0.032, PL_Z - 0.035))     # MCB 顶部进线
        D5.append((cx + 0.009, R_L5 - 0.040, PL_Z - 0.035))     # MCB 底部出线
        cx += 0.018
    cx += 0.010
    for _ in range(5):                                        # 继电器（蓝本体 + 透明罩）
        a.put(geom_box([0.012, 0.090, 0.068], [cx + 0.006, R_L5, PL_Z - 0.034],
                       bevel=0.0), relay_m)
        a.put(geom_box([0.012, 0.086, 0.062], [cx + 0.006, R_L5, PL_Z - 0.036],
                       bevel=0.0), relay_c)
        W5.append((cx + 0.006, R_L5 + 0.032, PL_Z - 0.034))     # 继电器线圈端子
        D5.append((cx + 0.006, R_L5 - 0.045, PL_Z - 0.034))     # 继电器底部出线
        cx += 0.012
    cx += 0.014
    cx = term_row(R_L5, cx, 40, targets=T5, every=2) + 0.020
    term_row(R_L5, cx, int((X_HI - cx) / 0.006), targets=T5, every=2)

    # ------------------------------------------------------------------
    # L6 下排：接地端子 3 + 普通端子；梳齿线槽覆盖其上
    # ------------------------------------------------------------------
    R_L6 = 0.215
    rail(R_L6)
    term_row(R_L6, X_LO, 3, w=0.010, h=0.055, d=0.060, m=gnd_m,
             targets=T6, every=1)
    term_row(R_L6, X_LO + 0.030, int((X_HI - X_LO - 0.030) / 0.006),
             h=0.055, d=0.060, targets=T6, every=3)

    # 补的两排端子（见 docstring 偏离说明 2）
    # 上一版在这里硬补了 3 排端子去填 1.75m 的柜高。柜体缩到 1.05 之后
    # 规格书的 L4/L5/L6 三排自己就排满了，补的全部撤掉。

    # ------------------------------------------------------------------
    # 走线：柜内蓝线为主，顶部掺主电源红/黑线（照照片）
    # ------------------------------------------------------------------
    zf = PL_Z - DW
    # ---- 走线：**每个线头都落在元件上** ----
    # 上一版终点写的是固定深度 `PL_Z-0.072`，和元件实际位置无关，
    # 整排线头都停在半空。现在按各排收集到的接线点逐一连过去。
    def wire(targets, duct_y, rad, red_every=0, green_every=0):
        for i, (tx, ty, tz) in enumerate(targets):
            col = wire_b
            if green_every and i % green_every == 0:
                col = wire_g
            elif red_every and i % red_every == 0:
                col = wire_r
            pts = [[tx, duct_y - 0.022, PL_Z - 0.030],
                   [tx, duct_y - 0.068, PL_Z - DW - 0.012],
                   [tx, ty, tz]]
            wire_ends.extend((pts[0], pts[-1]))
            a.put(geom_cable(pts, rad, segments=6), col)

    def drop(src, duct_y, dst, rad, col):
        """元件底部 -> **线槽里横穿** -> 下层端子排。

        横向那一段的 z 取在线槽体内（PL_Z-DW/2），所以是**藏在线槽里的**，
        画面上只看到"从元件下来一根、从线槽出去一根"—— 和真实柜子一样，
        线槽里的横向走线本来是看不见的。
        """
        n = min(len(src), len(dst))
        for i in range(n):
            a_ = src[i * len(src) // n]
            b_ = dst[i * len(dst) // n]
            pts = [list(a_),
                   [a_[0], duct_y, PL_Z - DW / 2],
                   [b_[0], duct_y, PL_Z - DW / 2],
                   list(b_)]
            wire_ends.extend((pts[0], pts[-1]))
            a.put(geom_cable(pts, rad, segments=6), col)

    wire(W4, Y_TOP_DUCT, 0.0030, red_every=4)      # 顶部线槽 -> 上排元件
    wire(W5, Y_MID_DUCT, 0.0028)                   # 中部线槽 -> 中排元件
    wire(T5, Y_MID_DUCT, 0.0026, green_every=9)    # 中部线槽 -> 中排端子排
    wire(T6, Y_LOW_DUCT, 0.0026, green_every=7)    # 下部线槽 -> 下排端子排
    drop(D4, Y_MID_DUCT, T5, 0.0026, wire_b)       # 上排元件 -> 中部线槽 -> 中排端子排
    drop(D5, Y_LOW_DUCT, T6, 0.0026, wire_b)       # 中排元件 -> 下部线槽 -> 下排端子排

    # 竖向线槽里的主干线：顶部线槽 -> 竖槽通高 -> 最下一排端子。
    # 两端都落在实体里（线槽内 / 接地端子体内），不是悬空的。
    trunk = [[VX, Y_TOP_DUCT - 0.030, PL_Z - 0.030],
             [VX, Y_MID_DUCT - 0.020, PL_Z - 0.030],
             [VX, Y_LOW_DUCT - 0.020, PL_Z - 0.030],
             [X_LO + 0.008, R_L6, PL_Z - 0.030]]
    wire_ends.extend((trunk[0], trunk[-1]))
    a.put(geom_cable(trunk, 0.006, segments=6), wire_b)

    # ------------------------------------------------------------------
    # L7 柜门（开着）+ 铰链 + HMI + 门锁 + 三点锁杆
    # ------------------------------------------------------------------
    th = math.radians(-100.0)
    c, sn = math.cos(th), math.sin(th)
    hx, hy, hz = x0 - W / 2.0, (Y0 + Y1) / 2.0, z_front
    dw, dh2, dt = W - 0.020, (Y1 - Y0) - 0.060, 0.020

    def door_pos(lx, ly, lz):
        """门板局部坐标 -> 世界坐标。局部原点在铰链，门往 -x 展开、外表面朝 -z。"""
        return (hx + lx * c + lz * sn, hy + ly, hz - lx * sn + lz * c)

    a.put(geom_box([dw, dh2, dt], door_pos(-dw / 2, 0, 0), rot_js=(0, th, 0),
                   bevel=0.002), cab)
    # 门内周一圈深灰密封条：照片里很明显的一圈，也是让门不像"纸片"的关键
    # **中心落在门内表面上**（局部 z = dt/2），两面各搭 3mm。写成 dt/2+0.003
    # 是"贴着面放"，搭接量 0，靠悬空检测的容差蒙混过关。
    for ly in (-dh2 / 2 + 0.018, dh2 / 2 - 0.018):
        a.put(geom_box([dw - 0.030, 0.026, 0.006], door_pos(-dw / 2, ly, dt / 2),
                       rot_js=(0, th, 0), bevel=0.0), blk)
    for lx in (-0.020, -dw + 0.020):
        a.put(geom_box([0.026, dh2 - 0.030, 0.006], door_pos(lx, 0, dt / 2),
                       rot_js=(0, th, 0), bevel=0.0), blk)
    for ly in (-dh2 * 0.36, dh2 * 0.36):        # 铰链（缺了整扇门会被判悬空）
        a.put(geom_box([0.026, 0.100, 0.030], door_pos(0.0, ly, 0.006),
                       rot_js=(0, th, 0), bevel=0.0015), steel)
    # HMI 触摸屏 0.200 × 0.150 × 0.030
    hmi_lx, hmi_ly = -dw * 0.44, dh2 * 0.26
    a.put(geom_box([0.200, 0.150, 0.030], door_pos(hmi_lx, hmi_ly, -dt / 2 - 0.015),
                   rot_js=(0, th, 0), bevel=0.002), scr_bz)
    a.put(geom_box([0.170, 0.118, 0.003], door_pos(hmi_lx, hmi_ly, -dt / 2 - 0.031),
                   rot_js=(0, th, 0), bevel=0.0), screen)
    # 门锁：旋转手柄 + 钥匙孔
    lk_lx, lk_ly = -dw * 0.88, 0.010
    a.put(geom_cyl(0.024, 0.014, door_pos(lk_lx, lk_ly, -dt / 2 - 0.007),
                   axis="z", segments=16, rot_js=(0, th, 0)), lock_m)
    a.put(geom_box([0.052, 0.016, 0.014], door_pos(lk_lx, lk_ly, -dt / 2 - 0.019),
                   rot_js=(0, th, 0), bevel=0.002), lock_m)
    a.put(geom_cyl(0.005, 0.008, door_pos(lk_lx, lk_ly - 0.030, -dt / 2 - 0.006),
                   axis="z", segments=8, rot_js=(0, th, 0)), blk)
    # 门内侧三点锁杆：竖杆通高 + 上下两个锁点（门绕 y 转，竖杆不必跟转）
    a.put(geom_cyl(0.004, dh2 * 0.92, door_pos(lk_lx, 0, dt / 2 + 0.010),
                   axis="y", segments=8), steel)
    for ly in (-dh2 * 0.46, dh2 * 0.46):
        a.put(geom_box([0.014, 0.030, 0.026], door_pos(lk_lx, ly, dt / 2 + 0.010),
                       rot_js=(0, th, 0), bevel=0.0), steel)
    # 柜门接地线：从门内侧引到柜体侧壁。两端都是**插进实体里**的
    # （门板内 / 侧壁内），门开合时不会拉断 —— 真实柜子都有这一根。
    gnd_pts = [list(door_pos(-0.075, dh2 * 0.10, dt / 2)),
               [hx + 0.040, hy + dh2 * 0.10 + 0.030, z_front + 0.070],
               [-(W / 2 - T / 2), hy + dh2 * 0.10 - 0.060, z_front + 0.040]]
    wire_ends.extend((gnd_pts[0], gnd_pts[-1]))
    a.put(geom_cable(gnd_pts, 0.003, segments=6), wire_g)

    # ------------------------------------------------------------------
    # L8 底部进出线：8 个黑色锥形电缆引入件 + 6 根出线
    # ------------------------------------------------------------------
    for i in range(8):
        gx = x0 - 0.210 + i * 0.060
        a.put(geom_cyl(0.016, 0.030, [gx, FOOT_H + 0.006, z_front - 0.008],
                       axis="z", radius2=0.011, segments=12), blk)
        a.put(geom_cyl(0.019, 0.010, [gx, FOOT_H + 0.006, z_front - 0.004],
                       axis="z", segments=12), steel)
    # 电缆必须**从接头的正下方**出来：接头 8 个间距 0.070、电缆 6 根，
    # 各排各的间距的话 x 会差 20~35mm，电缆就成了悬空的独立件（实测飘 3 根）。
    # 6 根出线：从接头下来，弯进**地面线槽**里，线头收在槽内。
    # 上一版是弯到地面上就断，6 个线头直接瘫在地上。
    TRAY_W, TRAY_H = 0.068, 0.032
    TRAY_Z = z_front - 0.235
    a.put(geom_box([0.400, TRAY_H, TRAY_W], [x0, TRAY_H / 2, TRAY_Z],
                   bevel=0.001), tray_m)
    a.put(geom_box([0.400, 0.005, TRAY_W + 0.012], [x0, TRAY_H, TRAY_Z],
                   bevel=0.001), tray_m)
    for i in range(6):
        gx = x0 - 0.210 + (i + 1) * 0.060        # 取接头 1~6 号
        cab_pts = [[gx, 0.030, z_front - 0.010],
                   [gx, 0.014, z_front - 0.075],
                   [gx, 0.030, TRAY_Z + 0.020],
                   [gx, 0.018, TRAY_Z - 0.006]]
        wire_ends.append(cab_pts[0])        # 起点落在电缆引入件里
        wire_ends.append(cab_pts[-1])       # 终点落在地面线槽内
        a.put(geom_cable(cab_pts, 0.006, segments=6), wire_k)

    # ------------------------------------------------------------------
    # 铭牌 + 状态灯 + 柜顶出线
    # ------------------------------------------------------------------
    nameplate(a, [x0 + 0.195, Y0 + FW / 2, z_front], [0.075, 0.024, 0.004],
              mat("#e8eef0", 0.60, 0.35, surface="metal"))
    status_light(a, [x0 - 0.195, Y1 + 0.007, z0], (0.036, 0.014, 0.024))
    # 立管必须立在柜**侧面**：立在后背会卡进柜子与压机之间那道缝，
    # 电缆还得穿一次后板（上一轮就是这个问题）
    PIPE_X, PIPE_Z = x0 + W / 2 + 0.040, z0 - 0.10
    a.put(geom_cyl(0.018, 0.560, [PIPE_X, 0.300, PIPE_Z], axis="y", segments=14),
          mat("#c9ced1", 0.30, 0.50, surface="painted"))
    a.put(geom_cable([[x0 + 0.24, Y1 - 0.010, z0 - 0.10],
                      [x0 + 0.24, Y1 + 0.012, z0 - 0.10],
                      [PIPE_X, Y1 + 0.012, PIPE_Z],
                      [PIPE_X, 0.545, PIPE_Z]], 0.005, segments=6), blk)

    # ---- 线头自检 ----
    # 出线电缆是**故意**离开柜子躺到地面上的（规格书 L8），y < 0.03 豁免。
    def gap(p):
        # p 是 three.js 坐标；boxes 里的顶点经过 to_bl_verts 已是 Blender 坐标
        # (x, -z, y)。不换算的话两边差着整整一个坐标系（实测每个都报 479mm）。
        p = (p[0], -p[2], p[1])
        best = 9.9
        for lo, hi in boxes:
            dx = max(lo.x - p[0], 0.0, p[0] - hi.x)
            dy = max(lo.y - p[1], 0.0, p[1] - hi.y)
            dz = max(lo.z - p[2], 0.0, p[2] - hi.z)
            best = min(best, (dx * dx + dy * dy + dz * dz) ** 0.5)
        return best

    loose = [(p, gap(p)) for p in wire_ends
             if p[1] > 0.020 and gap(p) > 0.005]
    if loose:
        print(f"[!] {a.code} 线头 {len(wire_ends)} 个，其中 {len(loose)} 个没接上：")
        for p, g in loose:
            print(f"      ({p[0]:+.3f}, {p[1]:.3f}, {p[2]:+.3f}) 离最近实体 {g*1000:.0f}mm")
    else:
        print(f"[OK] {a.code} 线头 {len(wire_ends)} 个全部落在实体上")

    # ---- 西门子 SITOP 24V/20A 导轨式 UPS（规格书 08 号："安装在电控柜侧边"）----
    up_x = -(W / 2.0) - 0.004
    a.put(geom_box([0.008, 0.210, 0.016], [up_x, Y0 + 0.42, z0], bevel=0.0), rail_m)
    a.put(geom_box([0.050, 0.125, 0.090], [up_x - 0.025, Y0 + 0.42, z0],
                   bevel=0.002), psu_m)
    for r in range(3):
        for c in range(2):
            a.put(geom_cyl(0.006, 0.004,
                           [up_x - 0.050, Y0 + 0.385 + r * 0.032,
                            z0 - 0.020 + c * 0.040], axis="x", segments=6),
                  grille_m)
    for c in range(3):
        a.put(geom_box([0.016, 0.014, 0.014],
                       [up_x - 0.025, Y0 + 0.4825, z0 - 0.026 + c * 0.026],
                       bevel=0.0), mcb_t)

    return a



BUILDERS = {
    "CONVEYOR": build_conveyor,
    "MOTOR": build_motor,
    "FEEDER": build_loader,
    "PRESS": build_press,
    "PUNCH": build_punch,
    "VISION": build_vision,
    "PLC": build_cabinet,
}


# --------------------------------------------------------------------------
# 校验：--check 直接解 GLB，不依赖 Blender
# --------------------------------------------------------------------------

# 世界包围盒期望（glTF 空间，米）。基准是**文档规格**，不是"看起来对"。
EXPECT_BBOX_TOL = 0.045
EXPECT_BBOX = {
    # 输送机：机长严格 1500/1800mm（文档规格），带面高 750mm。
    # 宽 0.223 = 带宽 0.10 + 两侧 40×40 型材 + 侧向导条
    ("CONVEYOR", "LINE_001"): {"size": [1.500, 0.791, 0.223], "min": [-0.750, 0.000, -0.115]},
    ("CONVEYOR", "LINE_002"): {"size": [1.500, 0.791, 0.223], "min": [-0.750, 0.000, -0.115]},
    # 3 线带宽 140mm（1、2 线 100mm），所以整机横向宽 0.260 而不是 0.223
    ("CONVEYOR", "LINE_003"): {"size": [1.800, 0.791, 0.260], "min": [-0.900, 0.000, -0.133]},
    # 减速电机：落地支座，中心线与驱动滚筒同高
    ("MOTOR", "LINE_001"): {"size": [0.367, 0.799, 0.144], "min": [0.695, 0.000, -0.065]},
    ("MOTOR", "LINE_002"): {"size": [0.367, 0.799, 0.144], "min": [0.695, 0.000, -0.065]},
    ("MOTOR", "LINE_003"): {"size": [0.367, 0.799, 0.144], "min": [0.845, 0.000, -0.065]},
    # 料仓上料机：落地门架，横移导轨只比取料面高 0.30m ——
    # 导轨抬高会让吸盘行程变成半米，视觉上就是"悬空取放"
    # 按实物参考图重做：底部封闭机柜 + 开放式双壁料匣 + 蓝色波纹吸盘
    ("FEEDER", "LINE_001"): {"size": [0.610, 1.194, 0.280], "min": [-1.210, 0.000, -0.140]},
    ("FEEDER", "LINE_002"): {"size": [0.580, 1.091, 0.225], "min": [-1.135, 0.000, -0.110]},
    ("FEEDER", "LINE_003"): {"size": [0.580, 1.091, 0.260], "min": [-1.330, 0.000, -0.130]},
    # 压印机：**落地**门式机架，跨在输送机外侧（±0.181 > 输送机半宽 0.115）。
    # 2 吨(L1)/4 吨(L2\L3) —— 4 吨气缸更大，所以更高
    # 四柱式压机（按实物参考图重做）+ 右侧气源处理三联件 + 蓝色气管
    ("PRESS", "LINE_001"): {"size": [0.294, 1.455, 0.360], "min": [-0.435, 0.000, -0.180]},
    ("PRESS", "LINE_002"): {"size": [0.196, 1.471, 0.362], "min": [-0.398, 0.000, -0.181]},
    ("PRESS", "LINE_003"): {"size": [0.216, 1.450, 0.402], "min": [-0.398, 0.000, -0.201]},
    # 打孔机 / 相机立柱同样落地。3 线门架更宽（立柱在 ±(带宽/2+0.085)）
    ("PUNCH", "LINE_002"): {"size": [0.154, 1.202, 0.330], "min": [0.044, 0.000, -0.165]},
    ("PUNCH", "LINE_003"): {"size": [0.154, 1.202, 0.370], "min": [0.044, 0.000, -0.185]},
    # 相机立柱 + 剔料气缸（工位下游 120mm）+ 废品盒。
    # X 从原来的 0.083 涨到 0.245，就是气缸和废品盒撑出来的。
    # 剔料气缸外移并加长（行程 95mm 必须短于缸体，否则活塞杆会整根拔出）
        # 高度 1.085 -> 1.271：按《设备图册》02 号补了三色报警灯（立柱顶上三段灯罩）
    ("VISION", "LINE_001"): {"size": [0.245, 1.271, 0.416], "min": [0.380, 0.000, -0.226]},
    ("VISION", "LINE_002"): {"size": [0.245, 1.085, 0.361], "min": [0.380, 0.000, -0.162]},
    ("VISION", "LINE_003"): {"size": [0.245, 1.085, 0.409], "min": [0.380, 0.000, -0.175]},
    # 控制柜：0.42 宽 × 0.887 高（含地脚与柜顶出线）× 0.348 深（含柜门凸出）
    # 按实物参考图重做：柜门开着，所以 Z 从 0.348 涨到 0.417（门翻出来的部分）
    # 控制柜：按《电柜规格》整体重做（0.85×1.75×0.40 落地式电柜）。
    # X 0.930 = 柜宽 0.85 + 铰链 + 柜侧立管；Z 1.219 = 柜深 0.40 + 门开 100° 甩出 0.82。
    # 控制柜：0.62×1.05×0.34 落地电柜（尺寸由器件倒推，见 build_cabinet）。
    # X 0.700 = 柜宽 0.62 + 铰链 + 柜侧立管；Z 0.932 = 柜深 0.34 + 门开 100° 甩出 0.60。
    # 控制柜：0.56×0.98×0.30 落地电柜（尺寸由器件倒推，见 build_cabinet）。
    ("PLC", "LINE_001"): {"size": [0.640, 0.837, 0.793], "min": [-0.303, 0.000, -1.163]},
}

_EXPECT_PULLEY = {
    "LINE_001": {"half": 0.705, "y": 0.724, "d": 0.052},
    "LINE_002": {"half": 0.705, "y": 0.724, "d": 0.052},
    "LINE_003": {"half": 0.855, "y": 0.724, "d": 0.052},
}

# 每资产体积上限（MB）。真实尺度的小设备不该有大文件。
SIZE_BUDGET_MB = {"*": 3.0}


def read_glb(path):
    with open(path, "rb") as fh:
        data = fh.read()
    magic, _ver, total = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF":
        raise ValueError(f"{path}: 不是 GLB")
    off, chunks = 12, {}
    while off < total:
        clen, ctype = struct.unpack_from("<II", data, off)
        chunks[ctype] = data[off + 8: off + 8 + clen]
        off += 8 + clen + (-clen % 4)
    return json.loads(chunks[0x4E4F534A].decode("utf-8"))


def _mat4_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)]
            for i in range(4)]


def _node_matrix(node):
    if "matrix" in node:
        m = node["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    out = [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]
    if "scale" in node:
        s = node["scale"]
        out = _mat4_mul([[s[0], 0, 0, 0], [0, s[1], 0, 0],
                         [0, 0, s[2], 0], [0, 0, 0, 1]], out)
    if "rotation" in node:
        x, y, z, w = node["rotation"]
        r = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 0],
             [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 0],
             [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), 0],
             [0, 0, 0, 1]]
        out = _mat4_mul(r, out)
    if "translation" in node:
        t = node["translation"]
        out = _mat4_mul([[1, 0, 0, t[0]], [0, 1, 0, t[1]],
                         [0, 0, 1, t[2]], [0, 0, 0, 1]], out)
    return out


def world_bbox(g):
    nodes = g.get("nodes", [])
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []):
            parent[c] = i
    tops = [i for i in range(len(nodes)) if i not in parent]
    lo = [float("inf")] * 3
    hi = [float("-inf")] * 3
    stack = [(t, [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)])
             for t in tops]
    while stack:
        idx, pm = stack.pop()
        node = nodes[idx]
        m = _mat4_mul(pm, _node_matrix(node))
        if "mesh" in node:
            for prim in g["meshes"][node["mesh"]].get("primitives", []):
                acc = g["accessors"][prim["attributes"]["POSITION"]]
                a_lo, a_hi = acc.get("min"), acc.get("max")
                if not a_lo:
                    continue
                for bx in (0, 1):
                    for by in (0, 1):
                        for bz in (0, 1):
                            p = [a_hi[0] if bx else a_lo[0],
                                 a_hi[1] if by else a_lo[1],
                                 a_hi[2] if bz else a_lo[2], 1.0]
                            w = [sum(m[r][k] * p[k] for k in range(4))
                                 for r in range(3)]
                            for d in range(3):
                                lo[d] = min(lo[d], w[d])
                                hi[d] = max(hi[d], w[d])
        for c in node.get("children", []):
            stack.append((c, m))
    if lo[0] == float("inf"):
        return None, None
    return lo, hi


def check_glb(path, expect_type=None, expect_line=None):
    problems = []
    name = os.path.basename(path)
    stem = os.path.splitext(name)[0]
    try:
        g = read_glb(path)
    except Exception as exc:                      # noqa: BLE001
        return [f"无法解析: {exc}"], {}

    if g.get("extensionsRequired"):
        problems.append(f"出现必需扩展 {g['extensionsRequired']}（尤其不能有 Draco）")

    nodes = g.get("nodes", [])
    if not nodes:
        return problems + ["场景里没有节点"], {}

    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []):
            parent[c] = i
    roots = [i for i in range(len(nodes)) if i not in parent]
    if len(roots) != 1:
        problems.append(f"根节点数 = {len(roots)}，应为 1")

    root = nodes[roots[0]] if roots else {}
    if root.get("name") != stem:
        problems.append(f"根节点名 {root.get('name')!r} != 文件名 {stem!r}")
    ex = root.get("extras") or {}
    if ex.get("deviceCode") != stem:
        problems.append(f"根 extras.deviceCode = {ex.get('deviceCode')!r} != {stem!r}")
    if not ex.get("deviceType"):
        problems.append("根 extras 缺 deviceType")
    if ex.get("assetVersion") != ASSET_VERSION:
        problems.append(f"assetVersion = {ex.get('assetVersion')!r}，期望 {ASSET_VERSION}")
    for attr in ("translation", "rotation", "scale"):
        if attr in root:
            problems.append(f"根节点带 {attr}，应为单位变换")

    missing = [n.get("name") for n in nodes
               if not isinstance(n.get("extras"), dict)
               or n["extras"].get("deviceCode") != stem]
    if missing:
        problems.append(f"{len(missing)} 个节点 deviceCode 不对，例如 {missing[:4]}")

    suffixed = [n.get("name") for n in nodes
                if isinstance(n.get("name"), str)
                and len(n["name"]) > 4 and n["name"][-4] == "."
                and n["name"][-3:].isdigit()]
    if suffixed:
        problems.append(f"{len(suffixed)} 个节点名带 .NNN 后缀，例如 {suffixed[:4]}")

    names = [n.get("name") for n in nodes]
    dtype = expect_type or ex.get("deviceType") or stem.rsplit("_", 1)[0]
    line = expect_line or f"LINE_{stem[-3:]}"

    for key in CONTRACT_NODES.get(dtype, []):
        if key not in names:
            problems.append(f"缺少契约节点 {key!r}")
    for key in movable_nodes(dtype, line):
        if key not in names:
            problems.append(f"可动节点 {key!r} 丢失（可能被并进静态网格了）")
    if names.count("status_light") != 1:
        problems.append(f"status_light 出现 {names.count('status_light')} 次，应为 1")

    lo, hi = world_bbox(g)
    if lo:
        size = [hi[i] - lo[i] for i in range(3)]
        exp_box = (EXPECT_BBOX.get((dtype, line))
                   or EXPECT_BBOX.get((dtype, "*")))
        if exp_box is None:
            problems.append(f"没有 {dtype} 的包围盒期望值，无法校验几何")
        else:
            for i, axis in enumerate("XYZ"):
                if abs(size[i] - exp_box["size"][i]) > EXPECT_BBOX_TOL:
                    problems.append(f"尺寸 {axis} = {size[i]:.3f} m，期望 "
                                    f"{exp_box['size'][i]:.3f}（容差 {EXPECT_BBOX_TOL}）")
                if abs(lo[i] - exp_box["min"][i]) > EXPECT_BBOX_TOL:
                    problems.append(f"包围盒 min {axis} = {lo[i]:.3f} m，期望 "
                                    f"{exp_box['min'][i]:.3f}（容差 {EXPECT_BBOX_TOL}）")

    # 输送机专项：机长严格 1.5/1.8，带宽 0.1
    if dtype == "CONVEYOR":
        exp = _EXPECT_PULLEY.get(line, _EXPECT_PULLEY["LINE_001"])
        for pname, sign in (("pulley_drive", 1), ("pulley_idle", -1)):
            pn = next((n for n in nodes if n.get("name") == pname), None)
            if pn is None:
                problems.append(f"缺少滚筒 {pname}")
                continue
            t = pn.get("translation") or [0, 0, 0]
            if abs(t[0] - sign * exp["half"]) > 0.02:
                problems.append(f"{pname} x = {t[0]:.3f}，期望 {sign * exp['half']:.3f}")
            if abs(t[1] - exp["y"]) > 0.02:
                problems.append(f"{pname} y = {t[1]:.3f}，期望 {exp['y']:.3f}")
            if pn.get("rotation"):
                problems.append(f"{pname} 带旋转，应为单位旋转（轴向烘进网格）")
        belt = next((n for n in nodes if n.get("name") == "belt"), None)
        if belt:
            acc = g["accessors"][g["meshes"][belt["mesh"]]["primitives"][0]
                                 ["attributes"]["POSITION"]]
            local = [acc["max"][i] - acc["min"][i] for i in range(3)]
            want_w = belt_w(line)
            if abs(local[2] - want_w) > 0.006:
                problems.append(
                    f"皮带 glTF 局部 Z 宽 {local[2]:.4f}，应为带宽 {want_w:.3f}")

    budget = SIZE_BUDGET_MB.get(dtype) or SIZE_BUDGET_MB["*"]
    size_mb = os.path.getsize(path) / 1024 / 1024
    if size_mb > budget:
        problems.append(f"体积 {size_mb:.2f} MB 超出预算 {budget} MB")

    summary = {
        "file": name, "size_mb": round(size_mb, 3), "nodes": len(nodes),
        "materials": len(g.get("materials", [])),
        "images": len(g.get("images", [])),
        "type": dtype,
        "bbox_size": [round(hi[i] - lo[i], 3) for i in range(3)] if lo else None,
        "bbox_min": [round(v, 3) for v in lo] if lo else None,
    }
    return problems, summary


def run_check(out_dir, only=None):
    print(f"\n{'=' * 76}\n校验目录: {out_dir}\n{'=' * 76}")
    if not os.path.isdir(out_dir):
        print(f"目录不存在: {out_dir}")
        return 1
    files = sorted(f for f in os.listdir(out_dir) if f.lower().endswith(".glb"))
    if only:
        files = [f for f in files if os.path.splitext(f)[0] in only]
    if not files:
        print("没有 GLB 文件")
        return 1

    bad = 0
    total = 0.0
    for f in files:
        path = os.path.join(out_dir, f)
        problems, s = check_glb(path)
        total += s.get("size_mb", 0.0)
        status = "通过" if not problems else f"不通过({len(problems)})"
        print(f"\n[{status}] {s.get('file')}  {s.get('size_mb')} MB  "
              f"节点{s.get('nodes')}  材质{s.get('materials')}  {s.get('type')}")
        if s.get("bbox_size"):
            print(f"        尺寸(XYZ)={s['bbox_size']}  min={s['bbox_min']}")
        for p in problems:
            print(f"        ! {p}")
        bad += bool(problems)

    print(f"\n{'=' * 76}")
    print(f"共 {len(files)} 个文件，{len(files) - bad} 个通过，{bad} 个不通过，"
          f"合计 {total:.2f} MB")
    return 1 if bad else 0


# --------------------------------------------------------------------------
# 入口
# --------------------------------------------------------------------------

def generate(assets, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    ok, fail = [], []
    for line, dtype in assets:
        code = f"{dtype}_{line[-3:]}"
        builder = BUILDERS.get(dtype)
        if builder is None:
            print(f"  跳过未知类型 {dtype}")
            continue
        try:
            wipe_scene()
            asset = builder(line)
            made = asset.finalize()
            path = os.path.join(out_dir, f"{code}.glb")
            size = export_glb(asset.root, path)
            print(f"  [OK]   {code:<16} {size / 1024:8.1f} KB  合并网格 {len(made):2d} 个")
            ok.append(code)
        except Exception as exc:                  # noqa: BLE001
            import traceback
            print(f"  [FAIL] {code:<16} {exc}")
            traceback.print_exc()
            fail.append(code)
    return ok, fail


def prune_stale(out_dir, keep):
    """删掉输出目录里不属于当前资产清单的 .glb。

    没有这一步，改了设备清单后旧文件会留在目录里（前端遍历就会拿到
    根本不存在的设备）。--all 才做，--line/--asset 不动别人的文件。
    """
    removed = []
    if not os.path.isdir(out_dir):
        return removed
    for f in sorted(os.listdir(out_dir)):
        if not f.lower().endswith(".glb"):
            continue
        if os.path.splitext(f)[0] not in keep:
            os.remove(os.path.join(out_dir, f))
            removed.append(f)
    return removed


def parse_args(argv):
    opts = {"mode": None, "line": None, "asset": None, "out": DEFAULT_OUT}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--all":
            opts["mode"] = "all"
        elif a == "--check":
            opts["mode"] = "check"
        elif a == "--line":
            i += 1
            opts["mode"] = "line"
            opts["line"] = argv[i].upper()
        elif a == "--asset":
            i += 1
            opts["mode"] = "asset"
            opts["asset"] = argv[i].upper()
        elif a == "--out":
            i += 1
            opts["out"] = argv[i]
        i += 1
    return opts


def main():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    opts = parse_args(argv)

    if opts["mode"] is None:
        print(__doc__)
        print("请给一个模式：--all / --line LINE_00N / --asset CODE / --check")
        return

    if opts["mode"] == "check":
        only = {opts["asset"]} if opts["asset"] else None
        sys.exit(run_check(opts["out"], only))

    if opts["mode"] == "all":
        # 只出 LINES_ENABLED 里的线（现在是 1 号线）
        assets = [(line, t) for line in LINES_ENABLED for t in LINE_ASSETS[line]]
    elif opts["mode"] == "line":
        if opts["line"] not in LINE_ASSETS:
            print(f"未知产线 {opts['line']}，可选 {sorted(LINE_ASSETS)}")
            return
        assets = [(opts["line"], t) for t in LINE_ASSETS[opts["line"]]]
    else:
        target = opts["asset"]
        assets = [(line, t) for line, types in LINE_ASSETS.items()
                  for t in types if f"{t}_{line[-3:]}" == target]
        if not assets:
            print(f"未知资产 {target}")
            return

    if opts["mode"] == "all":
        keep = {f"{t}_{line[-3:]}" for line in LINES_ENABLED
                for t in LINE_ASSETS[line]}
        removed = prune_stale(opts["out"], keep)
        if removed:
            print(f"清理 {len(removed)} 个过期资产（不在当前设备清单里）:")
            for f in removed:
                print(f"   - {f}")
            print()

    print(f"输出目录: {opts['out']}")
    print(f"待生成 {len(assets)} 个资产（1:1 真实尺度）\n")
    ok, fail = generate(assets, opts["out"])
    print(f"\n完成：成功 {len(ok)}，失败 {len(fail)}")
    if fail:
        print(f"失败清单: {fail}")
        sys.exit(1)
    run_check(opts["out"], only=set(ok))


if __name__ == "__main__":
    main()
