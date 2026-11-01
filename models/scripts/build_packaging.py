# -*- coding: utf-8 -*-
"""LINE_001 包装段（接在 CCD 分拣台 +x 后）。

参考：D:/QQdowload/设备1.docx
    image6  立式自动包装机（小零件，袋装）
    image8  小型自动胶带封箱机
    image9  自动检重秤
    image10 流水线成品收料台（铝型材、双层）

链路：
    VISION_001 右面 z 0.08~0.32 出料口
      → OUTFEED_001 出料带（z=0.20，带面 0.75）
      → CHECKWEIGH_001 检重秤
      → PACKER_001 立式袋装机（侧向爬坡进料）
      → SEALER_001 胶带封箱机
      → TABLE_001 成品收料台

出料带在 z=+0.20 侧移绕过主输送机末端电机（电机在 z=0、顶 0.795），
主带尾 x 0.61~0.70 用一根弯曲导料辊把料片引到出料带。

只建进 Blender，不导出 GLB。每台设备建完同步 models/layout.json。

用法（活场景）：
    python blender_bridge.py codefile build_packaging.py
"""
import bpy
import bmesh
import importlib
import json
import math
import os
import sys

from mathutils import Matrix, Vector

HERE = r"C:\dev\chizhouxueyuan25jike2ban2\models\scripts"
LAYOUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\layout.json"
sys.path.insert(0, HERE)
import build_factory as BF  # noqa: E402
importlib.reload(BF)

Z0 = 0.20          # 包装线中心横向位置
BELT_Y = 0.75      # 带面/辊面高


# --------------------------------------------------------------------------
# 材质（复用已有规范名）
# --------------------------------------------------------------------------

def _principled(material):
    for n in material.node_tree.nodes:
        if n.bl_idname == "ShaderNodeBsdfPrincipled":
            return n
    return None


def _sock(node, identifier):
    for s in node.inputs:
        if s.identifier == identifier:
            return s.default_value
    return None


def M(hex_str, metalness, roughness, **kw):
    alpha = kw.get("alpha", 1.0)
    name = f"mat_{hex_str.lstrip('#')}_{metalness:.2f}_{roughness:.2f}_1.00"
    ex = bpy.data.materials.get(name)
    if ex is not None and ex.use_nodes:
        bsdf = _principled(ex)
        if bsdf is not None:
            want = BF.hex_to_linear_rgba(hex_str, alpha)
            col = _sock(bsdf, "Base Color")
            ok = (col is not None
                  and all(abs(col[i] - want[i]) < 2e-4 for i in range(3))
                  and abs(_sock(bsdf, "Metallic") - metalness) < 2e-3
                  and abs(_sock(bsdf, "Roughness") - roughness) < 2e-3
                  and abs(_sock(bsdf, "Alpha") - alpha) < 2e-3)
            if ok:
                return ex
    return BF.mat(hex_str, metalness, roughness, **kw)


M_ALU    = M("#c2c6cb", 0.85, 0.34, surface="metal")
M_STEEL  = M("#c9ced2", 0.85, 0.28, surface="metal")
M_STEEL2 = M("#b5c2c6", 0.80, 0.25, surface="metal")
M_DARK   = M("#1e2226", 0.55, 0.38, surface="metal")
M_DARK2  = M("#2c3136", 0.45, 0.45, surface="dark")
M_BLACK  = M("#16191c", 0.30, 0.55, surface="dark")
M_RUBBER = M("#1c1e20", 0.05, 0.72, surface="rubber")
M_BELT   = M("#2e7350", 0.00, 0.78, surface="rubber")
M_WHITE  = M("#e9eae7", 0.10, 0.50, surface="painted")
M_GLASS  = M("#cfe0ea", 0.02, 0.08, alpha=0.16, surface="glass")
# 成型视窗筒单独一种“sight”材质：对象名 PACKER_001__sight_*，
# 验证渲染隐藏 __glass_ 机罩时不会把视窗筒一起藏掉。
M_SIGHT  = M("#d6e6ee", 0.02, 0.08, alpha=0.12, surface="sight")
M_FILM   = M("#dfe7ea", 0.00, 0.12, alpha=0.28, surface="glass")
M_TAPE   = M("#b99a6b", 0.20, 0.55, surface="painted")
M_CARD   = M("#b58e63", 0.05, 0.70, surface="plain")
M_BLUE   = M("#2a5fa8", 0.15, 0.45, surface="painted")
M_GRAY   = M("#6f7780", 0.35, 0.50, surface="painted")
M_RED    = M("#c0392b", 0.10, 0.26, surface="glass")
M_AMBER  = M("#d68910", 0.10, 0.26, surface="glass")
M_GREEN  = M("#1e8449", 0.10, 0.26, surface="glass")
M_SCREEN = M("#0d1317", 0.00, 0.06, surface="glass",
             emission="#12303f", emission_strength=0.5,
             coat=1.0, coat_rough=0.02)
M_SAFE   = M("#e3b341", 0.10, 0.55, surface="painted")
M_TEFLON = M("#e8e6df", 0.00, 0.30, surface="plain")


# --------------------------------------------------------------------------
# 通用
# --------------------------------------------------------------------------

def foot(a, x, z, top_y=0.020, pad_r=0.030):
    stem = top_y - 0.014
    if stem > 0.002:
        a.put(BF.geom_cyl(0.006, stem, [x, 0.014 + stem / 2.0, z],
                          axis="y", segments=10), M_STEEL2)
    a.put(BF.geom_cyl(pad_r, 0.014, [x, 0.007, z], axis="y",
                      segments=16), M_RUBBER)


def belt_mesh(a, cx, cy, cz, length, width, name="belt"):
    """独立绿色带面网格，前端按名字做 UV 滚动。"""
    g = BF.geom_box([length, 0.002, width], [0, 0, 0], bevel=0.0)
    BF._standalone_mesh(name, g, M_BELT, a.code, a.root, [cx, cy, cz])


def bolt(a, x, y, z, axis="z", r=0.006, L=0.010, mat=None):
    """小螺栓/锁母：长度方向要至少压进相邻实体 1 mm。"""
    a.put(BF.geom_cyl(r, L, [x, y, z], axis=axis, segments=8),
          mat or M_STEEL2)


def plate(a, size, pos, mat, bevel=0.0):
    """薄板细节（铭牌、压条、护罩、门缝）。尺寸/位置均为 js 坐标。"""
    a.put(BF.geom_box(size, pos, bevel=bevel), mat)


def hollow_shell(a, p0, p1, r0, r1, wall, mat, segments=24,
                 cap0=True, cap1=True):
    """沿 js 线段 p0->p1 的空心锥/管壳（壁厚 wall，两端环形端面）。

    原来的 BF.geom_cyl 是 cap_ends=True 的实心圆柱，产品进不去；
    PACKER 的进料斗/立管/顶斗/成型筒必须用真正的中空通道。
    """
    p0 = Vector(p0)
    p1 = Vector(p1)
    d = p1 - p0
    length = d.length
    if length < 1e-6:
        return
    d.normalize()
    ref = Vector((0.0, 1.0, 0.0)) if abs(d.y) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = d.cross(ref)
    if u.length < 1e-6:
        u = d.cross(Vector((0.0, 0.0, 1.0)))
    u.normalize()
    v = d.cross(u).normalized()

    bm = bmesh.new()
    ri0 = max(r0 - wall, 0.0015)
    ri1 = max(r1 - wall, 0.0015)

    def ring(center, radius):
        vs = []
        for i in range(segments):
            ang = 2.0 * math.pi * i / segments
            vs.append(bm.verts.new(center + u * (math.cos(ang) * radius)
                                   + v * (math.sin(ang) * radius)))
        return vs

    o0, o1 = ring(p0, r0), ring(p1, r1)
    i0, i1 = ring(p0, ri0), ring(p1, ri1)
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new((o0[i], o0[j], o1[j], o1[i]))          # 外壁
        bm.faces.new((i1[i], i1[j], i0[j], i0[i]))          # 内壁
        if cap0:
            bm.faces.new((o0[j], o0[i], i0[i], i0[j]))      # p0 端环
        if cap1:
            bm.faces.new((o1[i], o1[j], i1[j], i1[i]))      # p1 端环
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    BF.to_bl_verts(bm)
    a.put(bm, mat)


def clear_asset(code):
    kill = set()
    root = bpy.data.objects.get(code)
    if root is not None:
        kill.add(root)
        kill.update(root.children_recursive)
    for o in list(bpy.data.objects):
        if o.name.startswith(code + "__"):
            kill.add(o)
    for o in list(kill):
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.context.view_layer.update()


def find_child(root, base):
    for o in root.children:
        if o.name == base:
            return o
        if o.name.startswith(base + ".") and o.name[len(base) + 1:].isdigit():
            return o
    return None


def rnd(v):
    v = round(v, 4)
    return 0.0 if abs(v) < 5e-5 else v


def sync_layout(code, display, dtype, components, moves, reference):
    bpy.context.view_layer.update()
    root = bpy.data.objects.get(code)
    if root is None:
        return
    xs, ys, zs = [], [], []
    for o in root.children_recursive:
        if o.type != "MESH":
            continue
        for c in o.bound_box:
            v = o.matrix_world @ Vector(c)
            xs.append(v.x)
            ys.append(v.z)
            zs.append(-v.y)
    if not xs:
        return
    with open(LAYOUT, "r", encoding="utf-8") as f:
        doc = json.load(f)
    dev = doc.setdefault("devices", {}).setdefault(code, {})
    dev["file"] = f"{code}.glb"
    dev["deviceType"] = dtype
    dev["displayName"] = display
    dev["rootTransform"] = {"position": [0, 0, 0],
                            "rotation": [0, 0, 0, 1],
                            "scale": [1, 1, 1]}
    dev["bbox"] = {
        "min": [rnd(min(xs)), rnd(min(ys)), rnd(min(zs))],
        "size": [rnd(max(xs) - min(xs)), rnd(max(ys) - min(ys)),
                 rnd(max(zs) - min(zs))],
    }
    dev["components"] = dict(components)
    nodes = []
    for spec in moves:
        base = spec["node"]
        o = find_child(root, base)
        if o is None:
            continue
        d = dict(spec)
        if o.name != base:
            d["blenderNode"] = o.name
        nodes.append(d)
    dev["movableNodes"] = nodes
    dev["reference"] = reference
    dev["state"] = "blender-only"
    dev["pendingExport"] = True
    dev["exportNote"] = "本轮只建入 Blender，未导出 GLB。"
    dev["buildStage"] = "packaging"
    with open(LAYOUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"### layout 已更新 {code} bbox={dev['bbox']}")


def build(code, display, dtype, fn, components, moves, reference):
    clear_asset(code)
    a = BF.Asset(code, dtype)
    fn(a)
    a.finalize()
    bpy.context.view_layer.update()
    sync_layout(code, display, dtype, components, moves, reference)
    made = [o for o in bpy.data.objects if o.name.startswith(code + "__")]
    print(f"### {code} 建好：网格 {len(made)} 个")


# --------------------------------------------------------------------------
# 地板延伸（包装段；环境对象，不属于设备）
# --------------------------------------------------------------------------

def extend_floor():
    old = bpy.data.objects.get("PACK_FLOOR")
    if old is not None:
        me = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    ground = bpy.data.objects.get("ground")
    mat = None
    if ground and ground.data.materials:
        mat = ground.data.materials[0]
    bm = BF.geom_box([5.90, 0.002, 6.80], [6.05, -0.001, 0.0], bevel=0.0)
    me = bpy.data.meshes.new("PACK_FLOOR")
    bm.to_mesh(me)
    bm.free()
    if mat is not None:
        me.materials.append(mat)
    ob = bpy.data.objects.new("PACK_FLOOR", me)
    bpy.context.scene.collection.objects.link(ob)
    print("### 包装段地面已延伸 x 3.10~9.00")


# --------------------------------------------------------------------------
# OUTFEED_001 —— 出料带 + 带尾弯曲导料辊
# --------------------------------------------------------------------------

def build_outfeed(a):
    x0, x1 = 0.63, 2.60
    # 机架 35×35 铝型材
    for zz in (0.14, 0.26):
        a.put(BF.geom_profile(x1 - x0, [(x0 + x1) / 2, 0.700, zz],
                              axis="x", size=0.035), M_ALU)
        for xx in (1.00, 2.00):
            a.put(BF.geom_profile(0.680, [xx, 0.360, zz], axis="y",
                                  size=0.035), M_ALU)
            foot(a, xx, zz, 0.020)
    for xx in (x0 + 0.02, x1 - 0.02):
        a.put(BF.geom_profile(0.155, [xx, 0.700, Z0], axis="z",
                              size=0.035), M_ALU)

    # 带面 + 滚筒 + 侧挡边
    belt_mesh(a, (x0 + x1) / 2, 0.749, Z0, x1 - x0, 0.14)
    for xx in (0.65, 0.90, 1.20, 1.55, 1.90, 2.25, 2.57):
        a.put(BF.geom_cyl(0.030, 0.16, [xx, 0.720, Z0], axis="z",
                          segments=18), M_STEEL2)
    # 内/外挡边；挡边与机架之间加四组托架
    a.put(BF.geom_box([1.92, 0.015, 0.020], [1.64, 0.7575, 0.12],
                      bevel=0.001), M_STEEL2)
    a.put(BF.geom_box([1.97, 0.015, 0.020], [1.615, 0.7575, 0.28],
                      bevel=0.001), M_STEEL2)
    for xx in (1.00, 2.00):
        for zz in (0.12, 0.28):
            a.put(BF.geom_box([0.040, 0.050, 0.040], [xx, 0.735, zz],
                              bevel=0.0), M_STEEL2)

    # 带尾弯曲导料辊：从带边 z=0 引到出料带 z=0.13
    # y 0.760 -> 0.763：整根抬高 3 mm。产品顶面 0.7521，导管底面 0.753，
    # 留 0.9 mm 间隙，跨设备三角面相交清零；支架/销轴仍与辊端咬合。
    pts = [(0.620, 0.763, 0.000), (0.640, 0.763, 0.040),
           (0.660, 0.763, 0.080), (0.680, 0.763, 0.120),
           (0.700, 0.763, 0.130)]
    a.put(BF.geom_cable(pts, 0.010, segments=8), M_STEEL)
    # 导料辊支架：从出料带机架伸到辊端
    a.put(BF.geom_box([0.020, 0.020, 0.060], [0.700, 0.735, 0.115],
                      bevel=0.0), M_ALU)
    a.put(BF.geom_cyl(0.006, 0.045, [0.700, 0.752, 0.120], axis="y",
                      segments=8), M_STEEL2)

    # 驱动小电机 + 安装立柱 + 状态灯
    a.put(BF.geom_box([0.120, 0.100, 0.100], [2.50, 0.560, 0.33],
                      bevel=0.0015), M_GRAY)
    a.put(BF.geom_cyl(0.045, 0.090, [2.44, 0.560, 0.33], axis="x",
                      segments=16), M_GRAY)
    a.put(BF.geom_box([0.140, 0.020, 0.180], [2.50, 0.700, 0.28],
                      bevel=0.001), M_ALU)
    a.put(BF.geom_box([0.060, 0.140, 0.060], [2.50, 0.630, 0.28],
                      bevel=0.001), M_ALU)
    BF.status_light(a, [2.50, 0.615, 0.33])

    # ---- 真实感细节（2026-10-26） ----
    # 侧挡边托架加密
    for xx in (0.85, 1.35, 1.85, 2.35):
        for zz in (0.12, 0.28):
            plate(a, [0.040, 0.050, 0.040], [xx, 0.735, zz], M_STEEL2)
    # 滚筒两端轴承座
    for xx in (0.65, 0.90, 1.20, 1.55, 1.90, 2.25, 2.57):
        for zz in (0.14, 0.26):
            plate(a, [0.055, 0.055, 0.030], [xx, 0.720, zz], M_GRAY)
    # 驱动端防护罩（顶板 + 两侧板，压进电机安装座）
    plate(a, [0.240, 0.003, 0.200], [2.50, 0.640, 0.33], M_STEEL2)
    plate(a, [0.003, 0.200, 0.140], [2.62, 0.560, 0.33], M_STEEL2)
    plate(a, [0.003, 0.200, 0.140], [2.38, 0.560, 0.33], M_STEEL2)
    # 小控制盒 + 托架 + 三只按钮 + 短电缆
    plate(a, [0.100, 0.120, 0.100], [2.52, 0.600, 0.44], M_STEEL)
    plate(a, [0.060, 0.080, 0.140], [2.55, 0.680, 0.33], M_STEEL2)
    for k, dx in enumerate((-0.030, 0.0, 0.030)):
        bolt(a, 2.52 + dx, 0.600, 0.490, axis="z", r=0.008, L=0.014,
             mat=(M_GREEN, M_RED, M_AMBER)[k])
    a.put(BF.geom_cable([[2.52, 0.600, 0.420], [2.49, 0.615, 0.390],
                         [2.48, 0.625, 0.350], [2.45, 0.626, 0.340]],
                        0.008, segments=8), M_BLACK)
    # 短电缆槽 + 托架 + 线缆（只放在 x>1.75，避开分拣台内部）
    plate(a, [0.700, 0.003, 0.060], [2.100, 0.620, 0.34], M_STEEL2)
    plate(a, [0.700, 0.030, 0.003], [2.100, 0.635, 0.31], M_STEEL2)
    plate(a, [0.700, 0.030, 0.003], [2.100, 0.635, 0.37], M_STEEL2)
    for xx in (1.85, 2.35):
        plate(a, [0.040, 0.100, 0.100], [xx, 0.675, 0.30], M_STEEL2)
    a.put(BF.geom_cable([[2.42, 0.626, 0.340], [2.20, 0.626, 0.340],
                         [1.98, 0.626, 0.340], [1.78, 0.626, 0.340]],
                        0.008, segments=8), M_BLACK)
    # 安全警示标签（黄底黑条）
    plate(a, [0.120, 0.060, 0.003], [1.90, 0.700, 0.2775], M_SAFE)
    plate(a, [0.030, 0.060, 0.0035], [1.90, 0.700, 0.2795], M_BLACK)
    # 地脚锁母
    for xx in (1.00, 2.00):
        for zz in (0.14, 0.26):
            bolt(a, xx, 0.017, zz, axis="y", r=0.018, L=0.006, mat=M_STEEL2)
    # 皮带接头
    for xx in (1.00, 2.00):
        plate(a, [0.008, 0.004, 0.130], [xx, 0.750, 0.20], M_DARK)
    # 型材端盖
    for xx in (0.65, 2.58):
        for zz in (0.1225, 0.2775):
            plate(a, [0.037, 0.037, 0.003], [xx, 0.700, zz], M_BLACK)


# --------------------------------------------------------------------------
# CHECKWEIGH_001 —— 双带检重秤
# --------------------------------------------------------------------------

def build_checkweigh(a):
    xa, xb = 2.60, 3.80
    # 机架 + 下层板 + 地脚
    for xx in (2.68, 3.74):
        for zz in (0.08, 0.32):
            a.put(BF.geom_profile(0.700, [xx, 0.360, zz], axis="y",
                                  size=0.035), M_STEEL)
            foot(a, xx, zz, 0.020)
    for zz in (0.08, 0.32):
        a.put(BF.geom_profile(xb - xa - 0.04, [3.20, 0.700, zz],
                              axis="x", size=0.035), M_STEEL)
    a.put(BF.geom_box([1.08, 0.020, 0.28], [3.20, 0.250, Z0],
                      bevel=0.001), M_STEEL2)
    # 带面托板：从机架接到带底
    a.put(BF.geom_box([1.06, 0.030, 0.26], [3.20, 0.725, Z0],
                      bevel=0.001), M_STEEL2)
    a.put(BF.geom_box([1.06, 0.008, 0.14], [3.20, 0.744, Z0],
                      bevel=0.0), M_STEEL2)

    # 两段绿色带面（独立 belt 网格）
    bm = bmesh.new()
    for xx, ln in ((2.90, 0.38), (3.34, 0.34)):
        g = BF.geom_box([ln, 0.002, 0.14], [xx, 0.749, Z0], bevel=0.0)
        tmp = bpy.data.meshes.new("_b")
        g.to_mesh(tmp)
        g.free()
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    BF._standalone_mesh("belt", bm, M_BELT, a.code, a.root, [0, 0, 0])

    # 称重平台 + 出料过渡板 + 侧挡边 + 立柱
    a.put(BF.geom_box([0.060, 0.010, 0.140], [3.11, 0.745, Z0],
                      bevel=0.0), M_STEEL)
    a.put(BF.geom_box([0.300, 0.003, 0.140], [3.71, 0.7485, Z0],
                      bevel=0.0), M_STEEL2)
    a.put(BF.geom_box([0.120, 0.003, 0.140], [2.66, 0.7485, Z0],
                      bevel=0.0), M_STEEL2)
    for zz in (0.08, 0.32):
        a.put(BF.geom_box([1.06, 0.015, 0.018], [3.22, 0.7575, zz],
                          bevel=0.001), M_STEEL2)
        for xx in (2.70, 3.74):
            a.put(BF.geom_box([0.020, 0.040, 0.020], [xx, 0.7325, zz],
                              bevel=0.0), M_STEEL2)

    # 中央立柱（在带后侧）+ 触摸屏
    a.put(BF.geom_box([0.200, 0.060, 0.200], [3.35, 0.725, 0.380],
                      bevel=0.001), M_STEEL2)
    a.put(BF.geom_box([0.220, 0.550, 0.200], [3.35, 1.020, 0.380],
                      bevel=0.002), M_STEEL)
    a.put(BF.geom_box([0.180, 0.135, 0.020], [3.35, 1.170, 0.276],
                      bevel=0.001), M_DARK2)
    a.put(BF.geom_box([0.165, 0.120, 0.004], [3.35, 1.170, 0.270],
                      bevel=0.0), M_SCREEN)
    a.put(BF.geom_cyl(0.012, 0.025, [3.46, 1.040, 0.270], axis="z",
                      segments=12), M_RED)
    BF.status_light(a, [3.35, 1.300, 0.380])

    # 剔除推杆 + 小废料盒（推杆/推板做成独立可动节点）
    rp = a.node("reject_pusher", a.code, [3.58, 0.735, 0.320])
    a.put(BF.geom_box([0.090, 0.100, 0.080], [0, 0, 0],
                      bevel=0.001), M_GRAY, node=rp)
    a.put(BF.geom_cyl(0.012, 0.090, [0, 0.040, -0.050], axis="z",
                      segments=12), M_BLUE, node=rp)
    a.put(BF.geom_box([0.070, 0.040, 0.006], [0, 0.040, -0.095],
                      bevel=0.0), M_BLUE, node=rp)
    a.put(BF.geom_box([0.200, 0.180, 0.140], [3.58, 0.090, 0.450],
                      bevel=0.001), M_GRAY)
    a.put(BF.geom_box([0.170, 0.004, 0.110], [3.58, 0.180, 0.450],
                      bevel=0.0), M_DARK2)

    # ---- 真实感细节（2026-10-26） ----
    # 称重传感器（藏在两段带之间的平台下）+ 信号线
    plate(a, [0.060, 0.046, 0.080], [3.11, 0.723, 0.20], M_STEEL2)
    plate(a, [0.080, 0.020, 0.100], [3.11, 0.710, 0.20], M_DARK)
    a.put(BF.geom_cable([[3.11, 0.72, 0.20], [3.20, 0.78, 0.26],
                         [3.30, 0.90, 0.31], [3.35, 1.00, 0.36]],
                        0.008, segments=8), M_BLACK)
    # 两段带端部驱动/张紧滚筒
    for xx in (2.72, 3.08, 3.18, 3.50):
        a.put(BF.geom_cyl(0.024, 0.16, [xx, 0.726, Z0], axis="z",
                          segments=18), M_STEEL2)
    # 入口/出口光电传感器 + 反射板
    for xx in (2.76, 3.64):
        plate(a, [0.020, 0.050, 0.020], [xx, 0.775, 0.32], M_STEEL2)
        a.put(BF.geom_cyl(0.009, 0.030, [xx, 0.790, 0.315], axis="z",
                          segments=10), M_DARK)
        bolt(a, xx, 0.790, 0.301, axis="z", r=0.006, L=0.006, mat=M_RED)
        # 反射板 + 对称小支架（压在 -z 侧挡边上）
        plate(a, [0.020, 0.050, 0.020], [xx, 0.775, 0.08], M_STEEL2)
        plate(a, [0.020, 0.030, 0.003], [xx, 0.790, 0.087], M_WHITE)
    # 剔除气缸缸体 + 安装座 + 气管 + 调压阀
    a.put(BF.geom_cyl(0.025, 0.080, [3.58, 0.775, 0.345], axis="z",
                      segments=14), M_STEEL2)
    plate(a, [0.050, 0.080, 0.120], [3.58, 0.740, 0.330], M_STEEL2)
    a.put(BF.geom_cable([[3.58, 0.780, 0.360], [3.52, 0.900, 0.390],
                         [3.44, 0.990, 0.360], [3.42, 1.000, 0.295]],
                        0.010, segments=8), M_BLUE)
    a.put(BF.geom_cyl(0.015, 0.030, [3.42, 1.000, 0.285], axis="z",
                      segments=12), M_BLUE)
    # 废料盒盖 + 标签
    plate(a, [0.210, 0.006, 0.150], [3.58, 0.181, 0.450], M_STEEL2)
    plate(a, [0.100, 0.060, 0.003], [3.58, 0.090, 0.520], M_SAFE)
    # 触摸屏下方按钮 + 铭牌
    for k, xx in enumerate((3.28, 3.35, 3.42)):
        bolt(a, xx, 1.050, 0.2795, axis="z", r=0.010, L=0.008,
             mat=(M_GREEN, M_RED, M_BLACK)[k])
    plate(a, [0.100, 0.025, 0.003], [3.29, 1.285, 0.2795], M_ALU)
    # HMI 下行电缆
    a.put(BF.geom_cable([[3.35, 0.900, 0.470], [3.30, 0.720, 0.400],
                         [3.26, 0.450, 0.340], [3.20, 0.255, 0.300]],
                        0.008, segments=8), M_BLACK)
    # 前侧封板 + 百叶
    plate(a, [1.080, 0.300, 0.003], [3.20, 0.450, 0.080], M_STEEL)
    for yy in (0.380, 0.440, 0.500):
        plate(a, [0.600, 0.008, 0.004], [3.20, yy, 0.0785], M_DARK)
    # 地脚锁母
    for xx in (2.68, 3.74):
        for zz in (0.08, 0.32):
            bolt(a, xx, 0.017, zz, axis="y", r=0.018, L=0.006, mat=M_STEEL2)


# --------------------------------------------------------------------------
# PACKER_001 —— 立式自动袋装机（image6）
# --------------------------------------------------------------------------

def build_packer(a):
    cx, cz = 4.55, Z0
    # 底座 + 下柜体
    a.put(BF.geom_box([1.10, 0.100, 0.900], [cx, 0.050, cz],
                      bevel=0.002), M_STEEL)
    for xx in (4.05, 5.05):
        for zz in (-0.20, 0.60):
            a.put(BF.geom_cyl(0.035, 0.060, [xx, 0.030, zz], axis="y",
                              segments=14), M_RUBBER)
    a.put(BF.geom_box([1.05, 0.750, 0.850], [cx, 0.475, cz],
                      bevel=0.002), M_STEEL)
    # 下柜玻璃门（前 -z）
    for xx in (4.30, 4.80):
        a.put(BF.geom_box([0.420, 0.540, 0.004], [xx, 0.520, -0.228],
                          bevel=0.0), M_GLASS)
        for yy in (0.250, 0.790):
            a.put(BF.geom_box([0.460, 0.040, 0.020], [xx, yy, -0.232],
                              bevel=0.001), M_STEEL2)
        for dx in (-0.210, 0.210):
            a.put(BF.geom_box([0.040, 0.540, 0.020], [xx + dx, 0.520, -0.232],
                              bevel=0.001), M_STEEL2)
        a.put(BF.geom_box([0.014, 0.100, 0.020], [xx + 0.16, 0.520, -0.235],
                          bevel=0.001), M_BLACK)

    # 上部框架 + 玻璃
    for xx in (4.06, 5.04):
        for zz in (-0.20, 0.60):
            a.put(BF.geom_profile(1.200, [xx, 1.450, zz], axis="y",
                                  size=0.030), M_STEEL)
    for yy in (0.860, 2.050):
        for zz in (-0.20, 0.60):
            a.put(BF.geom_profile(0.980, [cx, yy, zz], axis="x",
                                  size=0.030), M_STEEL)
        for xx in (4.06, 5.04):
            a.put(BF.geom_profile(0.800, [xx, yy, cz], axis="z",
                                  size=0.030), M_STEEL)
    # +z 侧整片玻璃
    a.put(BF.geom_box([1.000, 1.060, 0.003], [cx, 1.450, 0.607],
                      bevel=0.0), M_GLASS)
    # -z 侧玻璃：x 4.05~4.25、y 1.00~1.30 开走膜槽，膜卷 -> 导辊从这里进来
    a.put(BF.geom_box([1.000, 0.080, 0.003], [cx, 0.960, -0.207],
                      bevel=0.0), M_GLASS)               # 下片 y0.92~1.00
    a.put(BF.geom_box([1.000, 0.680, 0.003], [cx, 1.640, -0.207],
                      bevel=0.0), M_GLASS)               # 上片 y1.30~1.98
    a.put(BF.geom_box([0.800, 0.300, 0.003], [4.650, 1.150, -0.207],
                      bevel=0.0), M_GLASS)               # 槽右侧 x4.25~5.05
    # 走膜槽四边压条（3mm，压进玻璃/立柱）
    for sx, sy, px, py in ((0.220, 0.006, 4.150, 1.003),
                           (0.220, 0.006, 4.150, 1.297),
                           (0.006, 0.300, 4.247, 1.150),
                           (0.006, 0.300, 4.053, 1.150)):
        a.put(BF.geom_box([sx, sy, 0.006], [px, py, -0.209],
                          bevel=0.0), M_STEEL2)

    # ---- 成型视窗筒 + 领口：空心通道（2026-10-26） ----
    # 原 geom_cyl 是 cap_ends=True 的实心圆柱，产品/袋都在“实心钢柱”里。
    # 视窗筒：外 r0.09 / 壁 3mm，y 1.30~1.68，两端开口；袋在筒下方可见。
    hollow_shell(a, [cx, 1.30, cz], [cx, 1.68, cz], 0.090, 0.090,
                 0.003, M_SIGHT, segments=24)
    for yy in (1.304, 1.676):
        hollow_shell(a, [cx, yy - 0.004, cz], [cx, yy + 0.004, cz],
                     0.095, 0.095, 0.006, M_STEEL2, segments=24)
    # 领口：外 r0.20(y1.62) -> r0.10(y1.78)，壁 3mm；膜绕外面，产品走中心。
    hollow_shell(a, [cx, 1.62, cz], [cx, 1.78, cz], 0.200, 0.100,
                 0.003, M_STEEL2, segments=24)
    bj = a.node("bag_jaw", a.code, [cx, 1.200, cz])
    # 卧式钳口：两片钳板在 ±z 侧，沿 z 合拢（立式袋的袋口在水平面上）。
    # 原先是上下两片（±y），袋身会从下钳板中穿过去。
    a.put(BF.geom_box([0.240, 0.040, 0.025], [0, 0, 0.035],
                      bevel=0.001), M_STEEL, node=bj)
    a.put(BF.geom_box([0.240, 0.040, 0.025], [0, 0, -0.035],
                      bevel=0.001), M_STEEL, node=bj)
    for xx in (4.44, 4.66):
        # 气缸移到钳口两端：x 4.43~4.67，各与钳口搭接 26 mm
        a.put(BF.geom_cyl(0.016, 0.220, [xx, 1.150, cz], axis="y",
                          segments=12), M_STEEL2)
        # 钳口导杆：把气缸和两片钳板连起来，避免钳板悬空
        a.put(BF.geom_cyl(0.008, 0.100, [xx, 1.200, cz], axis="z",
                          segments=10), M_STEEL2)
        # 钳口立柱：从柜顶 y0.85 撑到气缸，避免整个钳口组悬空
        a.put(BF.geom_box([0.020, 0.300, 0.020], [xx, 1.000, cz],
                          bevel=0.0), M_STEEL2)

    # ---- 颈管 + 顶斗：空心、上下开口（2026-10-26） ----
    hollow_shell(a, [cx, 1.78, cz], [cx, 1.98, cz], 0.100, 0.100,
                 0.003, M_STEEL2, segments=20)
    hollow_shell(a, [cx, 1.98, cz], [cx, 2.18, cz], 0.100, 0.260,
                 0.003, M_STEEL2, segments=24)
    # 顶斗口环：中心开口，不是实心盖
    hollow_shell(a, [cx, 2.176, cz], [cx, 2.192, cz], 0.266, 0.266,
                 0.010, M_STEEL, segments=24)
    # 视窗筒下部 3 根支撑（柜顶 -> 筒下环），保证筒/领口/顶斗组不悬空
    for ang in (0.0, 2.0 * math.pi / 3.0, 4.0 * math.pi / 3.0):
        a.put(BF.geom_box([0.003, 0.460, 0.020],
                          [cx + 0.092 * math.cos(ang), 1.075,
                           cz + 0.092 * math.sin(ang)],
                          rot_js=(0, -ang, 0)), M_STEEL2)
    # 筒上环 -> 领口内壁的 3 根径向撑
    for ang in (0.0, 2.0 * math.pi / 3.0, 4.0 * math.pi / 3.0):
        a.put(BF.geom_box([0.065, 0.006, 0.020],
                          [cx + 0.125 * math.cos(ang), 1.680,
                           cz + 0.125 * math.sin(ang)],
                          rot_js=(0, -ang, 0)), M_STEEL2)

    # 膜卷（独立可动节点，位于 -z 侧）
    fl = a.node("film_roll", a.code, [4.10, 1.380, -0.300])
    a.put(BF.geom_cyl(0.180, 0.200, [0, 0, 0], axis="z",
                      segments=28), M_FILM, node=fl)
    a.put(BF.geom_cyl(0.030, 0.240, [0, 0, 0], axis="z",
                      segments=16), M_STEEL2, node=fl)
    # 膜卷支架 + 膜路
    a.put(BF.geom_box([0.060, 0.060, 0.260], [4.10, 1.380, -0.200],
                      bevel=0.001), M_STEEL)
    a.put(BF.geom_box([0.040, 1.000, 0.030], [4.10, 1.380, -0.380],
                      bevel=0.001), M_STEEL2)

    # 控制面板
    a.put(BF.geom_box([0.120, 0.300, 0.180], [5.09, 1.240, 0.550],
                      bevel=0.0015), M_STEEL)
    # 面板面 x=5.15；屏幕压进 2 mm、外露 2 mm（文档 5.148 会整块埋进面板）
    a.put(BF.geom_box([0.004, 0.180, 0.120], [5.150, 1.240, 0.550],
                      bevel=0.0), M_SCREEN)
    a.put(BF.geom_cyl(0.016, 0.025, [5.160, 1.100, 0.550], axis="x",
                      segments=12), M_RED)
    BF.status_light(a, [5.09, 1.385, 0.550])

    # 侧向爬坡进料：检重秤出口 → 侧料斗
    inc = BF.geom_box([0.360, 0.002, 0.100], [3.985, 0.875, cz],
                      rot_js=(0, 0, 0.64), bevel=0.0)
    BF._standalone_mesh("feed_belt", inc, M_BELT, a.code, a.root,
                        [0, 0, 0])
    for zz in (0.145, 0.255):
        a.put(BF.geom_box([0.360, 0.030, 0.006], [3.985, 0.905, zz],
                          rot_js=(0, 0, 0.64), bevel=0.0), M_STEEL2)
    # ---- 侧方斗 + 立管 + 转运管：真正中空，产品不再从筒壁穿入 ----
    # 侧方斗：3mm 板拼的开口斗（-x 开口接斜进料带）
    a.put(BF.geom_box([0.003, 0.180, 0.160], [4.160, 0.990, cz],
                      bevel=0.001), M_STEEL2)
    for zz in (0.120, 0.280):
        a.put(BF.geom_box([0.200, 0.180, 0.003], [4.060, 0.990, zz],
                          bevel=0.001), M_STEEL2)
    # 底板中间留 60mm 让立管穿过
    a.put(BF.geom_box([0.070, 0.003, 0.160], [3.995, 0.900, cz],
                      bevel=0.0), M_STEEL2)
    a.put(BF.geom_box([0.070, 0.003, 0.160], [4.125, 0.900, cz],
                      bevel=0.0), M_STEEL2)
    # 斗底法兰环：压住立管并和两块底板搭接
    hollow_shell(a, [4.060, 0.897, cz], [4.060, 0.903, cz],
                 0.040, 0.040, 0.005, M_STEEL2, segments=16)
    # 背板下支撑（接柜顶 y=0.85）
    a.put(BF.geom_box([0.020, 0.060, 0.160], [4.160, 0.875, cz],
                      bevel=0.0), M_STEEL2)
    # 斜进料带末端导料唇（压进侧方斗）
    a.put(BF.geom_box([0.060, 0.003, 0.120], [3.980, 0.985, cz],
                      bevel=0.0), M_STEEL2)
    # 立管：外 r0.035 / 壁 3mm，y 0.90~2.03，两端开口
    hollow_shell(a, [4.060, 0.900, cz], [4.060, 2.030, cz],
                 0.035, 0.035, 0.003, M_STEEL2, segments=16)
    # 转运管：x 4.06~4.50，y 2.03，外 r0.04 / 壁 3mm
    hollow_shell(a, [4.060, 2.030, cz], [4.500, 2.030, cz],
                 0.040, 0.040, 0.003, M_STEEL2, segments=16)
    # 立管/转运管在 (4.06, 2.03) 直接 T 形相交；两根管端都是环形开口，
    # 不再加实心拐角块，否则料片会在实心块里穿模。
    # 顶斗入口法兰
    hollow_shell(a, [4.460, 2.030, cz], [4.540, 2.030, cz],
                 0.050, 0.050, 0.010, M_STEEL, segments=16)

    # 袋装出料带
    belt_mesh(a, 5.22, 0.749, cz, 0.360, 0.12)
    for zz in (0.14, 0.26):
        a.put(BF.geom_box([0.300, 0.022, 0.016], [5.22, 0.761, zz],
                          bevel=0.001), M_STEEL2)

    # 真空泵 + 底座 + 软管
    a.put(BF.geom_box([0.240, 0.100, 0.220], [3.72, 0.050, -0.550],
                      bevel=0.001), M_STEEL2)
    a.put(BF.geom_box([0.200, 0.300, 0.180], [3.72, 0.250, -0.550],
                      bevel=0.002), M_BLUE)
    a.put(BF.geom_cyl(0.060, 0.200, [3.72, 0.440, -0.550], axis="y",
                      segments=16), M_GRAY)
    a.put(BF.geom_cable([[3.72, 0.330, -0.460],
                         [3.85, 0.560, -0.420],
                         [4.05, 0.760, -0.300],
                         [4.15, 0.880, -0.220]], 0.012, segments=8),
          M_BLUE)

    # ---- 真实感细节（2026-10-26） ----
    # 膜卷端法兰 + 螺栓（随 film_roll 一起转）
    for zz in (0.101, -0.101):
        a.put(BF.geom_cyl(0.190, 0.006, [0, 0, zz], axis="z",
                          segments=28), M_STEEL2, node=fl)
        for dx, dy in ((0.160, 0.0), (-0.160, 0.0),
                       (0.0, 0.160), (0.0, -0.160)):
            a.put(BF.geom_cyl(0.008, 0.010, [dx, dy, zz + 0.003],
                              axis="z", segments=8), M_BLACK, node=fl)
    # 膜路张力臂 + 两只导辊
    plate(a, [0.020, 0.260, 0.020], [4.10, 1.245, -0.190], M_STEEL2)
    a.put(BF.geom_cyl(0.030, 0.200, [4.10, 1.115, -0.190], axis="z",
                      segments=20), M_STEEL2)
    plate(a, [0.050, 0.040, 0.100], [4.060, 1.620, -0.180], M_STEEL2)
    a.put(BF.geom_cyl(0.030, 0.200, [4.10, 1.620, -0.160], axis="z",
                      segments=20), M_STEEL2)
    plate(a, [0.040, 0.300, 0.040], [4.250, 1.900, -0.180], M_STEEL2)
    a.put(BF.geom_cyl(0.030, 0.200, [4.25, 1.750, -0.160], axis="z",
                      segments=20), M_STEEL2)
    # 封口钳齿纹 + 特氟龙压条（随 bag_jaw 沿 z 合拢）
    for s in (1, -1):
        a.put(BF.geom_box([0.220, 0.130, 0.006], [0, 0, s * 0.0215],
                          bevel=0.0), M_TEFLON, node=bj)
        for k in range(8):
            xx = -0.084 + k * 0.024
            a.put(BF.geom_box([0.012, 0.120, 0.014], [xx, 0, s * 0.030],
                              bevel=0.0), M_STEEL2, node=bj)
    # 纵封条 + 特氟龙面 + 供气/信号线
    plate(a, [0.020, 0.500, 0.020], [4.55, 1.400, 0.292], M_STEEL2)
    plate(a, [0.006, 0.480, 0.020], [4.55, 1.400, 0.302], M_TEFLON)
    a.put(BF.geom_cable([[4.55, 1.650, 0.300], [4.55, 1.900, 0.450],
                         [4.55, 2.050, 0.600]], 0.008, segments=8), M_BLACK)
    # 下柜门铰链 + 锁扣 + 联锁开关
    for xx in (4.09, 5.01):
        for yy in (0.350, 0.700):
            plate(a, [0.020, 0.060, 0.020], [xx, yy, -0.242], M_STEEL2)
    for xx in (4.46, 4.96):
        plate(a, [0.030, 0.080, 0.020], [xx, 0.520, -0.242], M_STEEL2)
    for xx in (4.06, 5.04):
        plate(a, [0.030, 0.040, 0.030], [xx, 0.820, -0.200], M_STEEL2)
        bolt(a, xx, 0.820, -0.214, axis="z", r=0.006, L=0.006, mat=M_RED)
    # 控制面板按钮 + 急停 + 铭牌/安全标签/门缝
    for k, zz in enumerate((0.500, 0.550, 0.600)):
        bolt(a, 5.152, 1.100, zz, axis="x", r=0.008, L=0.008,
             mat=(M_GREEN, M_RED, M_AMBER)[k])
    bolt(a, 5.152, 1.360, 0.550, axis="x", r=0.014, L=0.012, mat=M_RED)
    plate(a, [0.200, 0.030, 0.004], [4.55, 0.820, -0.225], M_ALU)
    plate(a, [0.004, 0.100, 0.080], [5.075, 0.650, 0.100], M_SAFE)
    plate(a, [0.900, 0.006, 0.006], [4.55, 0.800, -0.2255], M_DARK)
    # 真空表 + 阀门 + 地脚锁母
    a.put(BF.geom_cyl(0.030, 0.020, [3.825, 0.350, -0.550], axis="x",
                      segments=16), M_STEEL2)
    bolt(a, 3.835, 0.350, -0.550, axis="x", r=0.026, L=0.004, mat=M_WHITE)
    a.put(BF.geom_cyl(0.018, 0.010, [3.625, 0.360, -0.550], axis="x",
                      segments=12), M_STEEL2)
    bolt(a, 3.617, 0.360, -0.550, axis="x", r=0.025, L=0.010, mat=M_RED)
    for xx in (4.05, 5.05):
        for zz in (-0.20, 0.60):
            bolt(a, xx, 0.058, zz, axis="y", r=0.020, L=0.008, mat=M_STEEL2)


# --------------------------------------------------------------------------
# SEALER_001 —— 小型自动胶带封箱机（image8）
# --------------------------------------------------------------------------

def build_sealer(a):
    x0, x1 = 5.45, 6.85
    # 辊筒输送台
    for i in range(10):
        a.put(BF.geom_cyl(0.030, 0.40, [x0 + 0.05 + i * 0.150, 0.720, Z0],
                          axis="z", segments=18), M_STEEL2)
    a.put(BF.geom_box([0.080, 0.003, 0.140], [5.440, 0.7485, Z0],
                      bevel=0.0), M_STEEL)
    for zz in (0.00, 0.40):
        a.put(BF.geom_profile(x1 - x0, [(x0 + x1) / 2, 0.700, zz],
                              axis="x", size=0.035), M_STEEL)
    for xx in (5.55, 6.75):
        for zz in (0.02, 0.38):
            a.put(BF.geom_profile(0.680, [xx, 0.360, zz], axis="y",
                                  size=0.035), M_STEEL)
            foot(a, xx, zz, 0.020)
    # 白色侧板 + 螺栓
    a.put(BF.geom_box([0.900, 0.620, 0.030], [5.85, 0.430, -0.004],
                      bevel=0.002), M_WHITE)
    for dx in (-0.30, 0.0, 0.30):
        for dy in (-0.20, 0.0, 0.20):
            a.put(BF.geom_cyl(0.006, 0.010, [5.85 + dx, 0.430 + dy, -0.022],
                              axis="z", segments=8), M_STEEL2)
    # 两台驱动电机
    for zz in (0.05, 0.35):
        a.put(BF.geom_cyl(0.060, 0.180, [5.46, 0.450, zz], axis="x",
                          segments=18), M_GRAY)
        a.put(BF.geom_box([0.120, 0.120, 0.120], [5.52, 0.450, zz],
                          bevel=0.0015), M_GRAY)
    a.put(BF.geom_box([0.200, 0.200, 0.400], [5.52, 0.520, 0.190],
                      bevel=0.0015), M_STEEL2)
    # 胶带卷 ×2（前卷为 film_roll 可动节点）
    for k, xx in enumerate((5.95, 6.35)):
        a.put(BF.geom_profile(0.480, [xx, 0.940, 0.02], axis="y",
                              size=0.030), M_STEEL)
        if k == 0:
            fl = a.node("film_roll", a.code, [xx, 1.100, 0.02])
            a.put(BF.geom_cyl(0.090, 0.060, [0, 0, 0], axis="z",
                              segments=24), M_TAPE, node=fl)
            a.put(BF.geom_cyl(0.020, 0.080, [0, 0, 0], axis="z",
                              segments=12), M_STEEL2, node=fl)
        else:
            a.put(BF.geom_cyl(0.090, 0.060, [xx, 1.100, 0.02], axis="z",
                              segments=24), M_TAPE)
            a.put(BF.geom_cyl(0.020, 0.080, [xx, 1.100, 0.02], axis="z",
                              segments=12), M_STEEL2)
        # 顶封头：支撑臂从卷柱(z0.02)伸到 z0.20，竖直气缸 + 可动封头
        a.put(BF.geom_box([0.040, 0.040, 0.180], [xx, 1.170, 0.110],
                          bevel=0.001), M_STEEL)
        a.put(BF.geom_cyl(0.016, 0.300, [xx, 1.045, 0.200], axis="y",
                          segments=12), M_STEEL2)
        hd = a.node("seal_head_1" if k == 0 else "seal_head_2",
                    a.code, [xx, 0.975, 0.200])
        a.put(BF.geom_box([0.080, 0.030, 0.060], [0, 0, 0],
                          bevel=0.001), M_STEEL, node=hd)
        a.put(BF.geom_box([0.070, 0.006, 0.050], [0, -0.018, 0],
                          bevel=0.0), M_TEFLON, node=hd)
        # 固定加热/冷却块
        a.put(BF.geom_box([0.060, 0.030, 0.050], [xx, 1.060, 0.200],
                          bevel=0.001), M_STEEL2)
        # Teflon 带路导轮
        for yy, zz in ((1.080, 0.060), (1.080, 0.200), (1.040, 0.260)):
            a.put(BF.geom_cyl(0.020, 0.020, [xx, yy, zz], axis="z",
                              segments=12), M_GRAY)
        # 回程导轮支托（接固定块，避免悬空）
        a.put(BF.geom_box([0.020, 0.020, 0.060], [xx, 1.055, 0.245],
                          bevel=0.0), M_STEEL2)
    # 控制盒立柱 + 黄色护罩 + 控制盒
    a.put(BF.geom_profile(0.300, [6.62, 0.850, 0.430], axis="y",
                          size=0.030), M_STEEL)
    a.put(BF.geom_box([0.030, 0.200, 0.180], [6.52, 0.960, 0.400],
                      bevel=0.001), M_AMBER)
    a.put(BF.geom_box([0.200, 0.200, 0.160], [6.62, 1.000, 0.430],
                      bevel=0.001), M_DARK2)
    for dz in (-0.05, 0.0, 0.05):
        a.put(BF.geom_cyl(0.012, 0.020, [6.72, 1.020, 0.430 + dz],
                          axis="x", segments=10), M_GREEN)
    BF.status_light(a, [6.62, 1.095, 0.430])
    # 到成品台的过渡板（从最后一根辊筒伸到 table 带）
    a.put(BF.geom_box([0.240, 0.003, 0.140], [6.980, 0.7485, Z0],
                      bevel=0.0), M_STEEL)

    # ---- 真实感细节（2026-10-26） ----
    # 10 根辊筒的轴承端盖
    for i in range(10):
        xx = 5.50 + i * 0.150
        for zz in (0.005, 0.395):
            a.put(BF.geom_cyl(0.035, 0.010, [xx, 0.720, zz], axis="z",
                              segments=14), M_STEEL2)
    # 两侧驱动带：外侧保留立柱/护栏，绿色带内移到 z0.183/0.217 夹住扁袋
    for xx in (5.55, 6.75):
        for zz in (0.05, 0.35):
            plate(a, [0.030, 0.220, 0.030], [xx, 0.800, zz], M_STEEL)
            plate(a, [0.050, 0.040, 0.070],
                  [xx, 0.705, zz + (0.020 if zz > 0.2 else -0.020)],
                  M_STEEL2)
        for zz in (0.05, 0.35, 0.183, 0.217):
            for yy in (0.745, 0.855):
                a.put(BF.geom_cyl(0.040, 0.020, [xx, yy, zz], axis="z",
                                  segments=16), M_GRAY)
        for yy in (0.745, 0.855):
            # 外侧带轮 -> 内侧带轮的传动轴
            a.put(BF.geom_cyl(0.008, 0.133, [xx, yy, 0.1165], axis="z",
                              segments=12), M_STEEL2)
            a.put(BF.geom_cyl(0.008, 0.133, [xx, yy, 0.2835], axis="z",
                              segments=12), M_STEEL2)
    for zz in (0.05, 0.35):
        # 外侧黄色护栏（张紧轮已随外侧带一起去掉）
        plate(a, [1.200, 0.030, 0.030], [6.15, 0.900, zz], M_SAFE)
    for zz in (0.183, 0.217):
        # 内侧绿色驱动带（与 0.03 厚扁袋接触）
        plate(a, [1.200, 0.100, 0.003], [6.15, 0.800, zz], M_BELT)
        a.put(BF.geom_cyl(0.030, 0.020, [6.15, 0.800, zz], axis="z",
                          segments=16), M_GRAY)
    # 带回程导轮（z=0.02 侧；实带路在 DEMO_ANIM 里）
    for xx in (5.95, 6.35):
        a.put(BF.geom_cyl(0.020, 0.040, [xx, 0.900, 0.02], axis="z",
                          segments=14), M_STEEL2)
        plate(a, [0.030, 0.050, 0.003], [xx, 0.900, 0.035], M_STEEL2)
    # 控制盒急停/铭牌 + 下行电缆
    bolt(a, 6.722, 1.060, 0.430, axis="x", r=0.014, L=0.012, mat=M_RED)
    plate(a, [0.003, 0.060, 0.030], [6.722, 1.020, 0.480], M_ALU)
    a.put(BF.geom_cable([[6.62, 0.950, 0.420], [6.62, 0.800, 0.430],
                         [6.62, 0.720, 0.430]], 0.008, segments=8),
          M_BLACK)
    # 白色侧板上的警示标签
    plate(a, [0.120, 0.060, 0.004], [5.85, 0.430, -0.019], M_SAFE)
    plate(a, [0.030, 0.060, 0.0035], [5.85, 0.430, -0.0215], M_BLACK)
    # 地脚锁母
    for xx in (5.55, 6.75):
        for zz in (0.02, 0.38):
            bolt(a, xx, 0.017, zz, axis="y", r=0.018, L=0.006, mat=M_STEEL2)


# --------------------------------------------------------------------------
# TABLE_001 —— 成品收料台（image10）
# --------------------------------------------------------------------------

def build_table(a):
    x0, x1 = 7.05, 8.65
    for xx in (7.10, 8.60):
        for zz in (0.00, 0.50):
            a.put(BF.geom_profile(1.550, [xx, 0.795, zz], axis="y",
                                  size=0.040), M_ALU)
            foot(a, xx, zz, 0.020)
    for yy in (0.700, 1.150, 1.540):
        for zz in (0.00, 0.50):
            a.put(BF.geom_profile(x1 - x0 - 0.10, [(x0 + x1) / 2, yy, zz],
                                  axis="x", size=0.035), M_ALU)
        for xx in (7.10, 8.60):
            a.put(BF.geom_profile(0.500, [xx, yy, 0.25], axis="z",
                                  size=0.035), M_ALU)

    # 下层成品输送带
    belt_mesh(a, (x0 + x1) / 2, 0.749, Z0, 1.50, 0.14)
    a.put(BF.geom_box([1.50, 0.030, 0.50], [7.85, 0.725, 0.25],
                      bevel=0.001), M_STEEL2)
    for zz in (0.12, 0.28):
        a.put(BF.geom_box([1.50, 0.015, 0.020], [7.85, 0.746, zz],
                          bevel=0.001), M_STEEL2)
    for xx in (7.20, 7.75, 8.30, 8.55):
        a.put(BF.geom_cyl(0.030, 0.16, [xx, 0.720, Z0], axis="z",
                          segments=18), M_STEEL2)
    # 上层存放架 + 纸箱
    a.put(BF.geom_box([1.54, 0.004, 0.50], [7.85, 1.152, 0.25],
                      bevel=0.0), M_STEEL2)
    for xx in (7.45, 7.85, 8.25):
        a.put(BF.geom_box([0.25, 0.22, 0.20], [xx, 1.260, 0.25],
                          bevel=0.001), M_CARD)
        a.put(BF.geom_box([0.20, 0.004, 0.015], [xx, 1.368, 0.25],
                          bevel=0.0), M_TAPE)
        # 纸箱正面的白色标签 + 顶面封口缝
        plate(a, [0.100, 0.080, 0.004], [xx, 1.250, 0.350], M_WHITE)
        plate(a, [0.240, 0.003, 0.003], [xx, 1.369, 0.250], M_DARK)
    # 顶部灯架
    a.put(BF.geom_box([1.40, 0.030, 0.540], [7.85, 1.530, 0.25],
                      bevel=0.001), M_WHITE)
    # 控制箱（左侧）
    a.put(BF.geom_box([0.220, 0.450, 0.300], [7.16, 0.950, -0.120],
                      bevel=0.002), M_WHITE)
    for k, dz in enumerate((-0.08, 0.0, 0.08)):
        a.put(BF.geom_cyl(0.012, 0.020, [7.262, 1.060, -0.120 + dz],
                          axis="x", segments=10),
              (M_GREEN, M_RED, M_AMBER)[k])
    a.put(BF.geom_box([0.004, 0.120, 0.090], [7.270, 0.930, -0.120],
                      bevel=0.0), M_SCREEN)

    # ---- 真实感细节（2026-10-26） ----
    # 上层存放架前后压条 + 黄色护栏
    plate(a, [1.540, 0.040, 0.003], [7.85, 1.170, 0.000], M_STEEL2)
    plate(a, [1.540, 0.040, 0.003], [7.85, 1.170, 0.500], M_STEEL2)
    for zz in (0.000, 0.500):
        plate(a, [1.500, 0.030, 0.030], [7.85, 1.300, zz], M_SAFE)
    # 下层成品带侧挡边 + 托架 + 端部滚筒
    for zz in (0.12, 0.28):
        plate(a, [1.500, 0.015, 0.018], [7.85, 0.7575, zz], M_STEEL2)
        for xx in (7.20, 7.70, 8.20, 8.55):
            plate(a, [0.040, 0.050, 0.040], [xx, 0.735, zz], M_STEEL2)
    for xx in (7.12, 8.58):
        a.put(BF.geom_cyl(0.030, 0.16, [xx, 0.720, Z0], axis="z",
                          segments=18), M_STEEL2)
    # 末端横梁 + 黄色挡停板
    plate(a, [0.030, 0.040, 0.500], [8.600, 0.800, 0.250], M_STEEL2)
    plate(a, [0.020, 0.100, 0.140], [8.600, 0.850, 0.200], M_SAFE)
    # 状态灯立柱（原来藏在控制箱顶，抬高后可见）
    a.put(BF.geom_cyl(0.012, 0.250, [7.16, 1.295, -0.120], axis="y",
                      segments=10), M_STEEL2)
    BF.status_light(a, [7.16, 1.420, -0.120])
    # 控制箱铭牌 + 下行电缆
    plate(a, [0.004, 0.060, 0.030], [7.270, 0.950, -0.120], M_ALU)
    a.put(BF.geom_cable([[7.16, 0.900, -0.100], [7.13, 0.800, -0.050],
                         [7.10, 0.750, 0.000]], 0.008, segments=8),
          M_BLACK)
    # 机架警示标签 + 地脚锁母
    plate(a, [0.120, 0.060, 0.003], [7.85, 0.700, 0.5175], M_SAFE)
    for xx in (7.10, 8.60):
        for zz in (0.00, 0.50):
            bolt(a, xx, 0.017, zz, axis="y", r=0.018, L=0.006, mat=M_STEEL2)


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def main():
    extend_floor()

    build("OUTFEED_001", "包装段出料输送机", "CONVEYOR", build_outfeed,
          {"frame": "35×35 铝型材机架、可调地脚、七根滚筒、轴承座、型材端盖",
           "belt": "绿色 PVC 出料带，z=+0.20，带面 0.75，带接头",
           "transfer": "带尾弯曲导料辊 + 支架，把料片从主带侧移到 z=0.20",
           "drive": "输出端小减速电机 + 护罩 + 控制盒 + 短电缆槽 + 状态灯"},
          [{"node": "belt", "motion": "材质滚动/UV 偏移（几何不动）"},
           {"node": "status_light", "motion": "前端七色染色"}],
          "设备1.docx image2/image4 输送带形式")

    build("CHECKWEIGH_001", "在线自动检重秤", "CHECKWEIGH", build_checkweigh,
          {"frame": "不锈钢方管机架、下层板、可调地脚、前侧百叶封板",
           "belts": "进料/称重两段绿色带面 + 称重平台 + 端部张紧滚筒",
           "weighing": "平台下称重传感器 + 信号线",
           "sensors": "入口/出口光电传感器 + 反射板",
           "hmi": "中央立柱 + 触摸屏 + 三色按钮 + 红色急停 + 铭牌",
           "reject": "侧向气缸推杆（reject_pusher）+ 气管调压阀 + 带盖废料盒"},
          [{"node": "belt", "motion": "材质滚动/UV 偏移（几何不动）"},
           {"node": "reject_pusher", "motion": "剔除推杆伸缩", "axis": "z"},
           {"node": "status_light", "motion": "前端七色染色"}],
          "设备1.docx image9 小型流水线检重秤")

    build("PACKER_001", "立式自动包装机", "PACKER", build_packer,
          {"body": "不锈钢下柜 + 玻璃门（铰链/锁扣/联锁）+ 上部玻璃防护框",
           "former": "成型筒、领口、封口钳（齿纹/特氟龙）、纵封条、顶部料斗",
           "film": "侧置膜卷（端法兰/螺栓）+ 张力臂 + 两只导辊 + 膜路",
           "infeed": "侧向爬坡进料带 + 侧料斗",
           "outfeed": "袋装出料带",
           "pump": "真空泵 + 压力表 + 阀门 + 蓝色软管",
           "hmi": "控制面板（按钮/急停/铭牌）+ 状态灯 + 安全标签"},
          [{"node": "film_roll", "motion": "绕自身轴自转", "axis": "z"},
           {"node": "bag_jaw", "motion": "底封/切断钳，沿 z 合拢", "axis": "z"},
           {"node": "feed_belt", "motion": "材质滚动/UV 偏移"},
           {"node": "belt", "motion": "材质滚动/UV 偏移"},
           {"node": "status_light", "motion": "前端七色染色"}],
          "设备1.docx image6 立式自动包装机")

    build("SEALER_001", "小型自动胶带封箱机", "SEALER", build_sealer,
          {"rollers": "10 根镀锌辊筒 + 两端轴承盖",
           "frame": "方管机架 + 白色侧板 + 可调地脚",
           "drive": "两台驱动电机 + 左右侧驱动带（带轮/立柱/托架）",
           "tape": "两卷胶带 + 压头滚筒/刀口护板 + 胶带条；前卷为 film_roll",
           "guard": "黄色护栏/护罩 + 控制盒（急停/铭牌）+ 警示标签"},
          [{"node": "film_roll", "motion": "绕自身轴自转", "axis": "z"},
           {"node": "seal_head_1", "motion": "顶封头上下（热封）", "axis": "y"},
           {"node": "seal_head_2", "motion": "顶封头上下（冷却压合）", "axis": "y"},
           {"node": "status_light", "motion": "前端七色染色"}],
          "设备1.docx image8 小型自动胶带封箱机")

    build("TABLE_001", "流水线成品收料台", "TABLE", build_table,
          {"frame": "铝型材双层架体、可调地脚、端部横梁",
           "belt": "下层绿色成品输送带 + 侧挡边/托架/端部滚筒",
           "shelf": "上层金属存放板 + 三只纸箱（标签/封口缝）+ 黄色护栏",
           "light": "顶部灯架",
           "stop": "末端黄色挡停板",
           "control": "左侧控制箱 + 三色按钮 + 铭牌 + 状态灯立柱"},
          [{"node": "belt", "motion": "材质滚动/UV 偏移（几何不动）"},
           {"node": "status_light", "motion": "前端七色染色"}],
          "设备1.docx image10 流水线成品收料台")

    print("### 包装段建完：OUTFEED / CHECKWEIGH / PACKER / SEALER / TABLE")
    print("### 未导出 GLB（按用户要求）")


main()
