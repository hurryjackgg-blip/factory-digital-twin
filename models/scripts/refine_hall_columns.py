# -*- coding: utf-8 -*-
"""厂房框架柱精细化建模 v1（18 根，柱网 x=-12..30 / y=±6）

改什么（粗盒子 → 有构造的构件，全部自建几何，不加修改器）：
  1. 框架柱   0.38² × 5.5 的 6 面盒子 → 四角 15 mm 倒角 + 柱帽（4.60→5.01 斜肩放大到 0.46，起坡处留凹缝）
  2. 柱脚承台 0.62² × 0.24 盒子 → 顶边 25 mm 倒角 + 竖棱 12 mm 倒角
  3. 柱角防护 0.405² 实心盒子 → 8 mm 厚空心护套 + 8 mm 顶沿 + 竖棱 10 mm 倒角
              座底从 z=0.125（陷在承台里）抬到 z=0.24（承台顶面），高度仍 0.85
  4. 柱角警示带 单面 5 mm 贴片 → 四面环绕的箍带（原实现只有前一个面有）

约定：
  - 单位米，Z-up；网格按真实尺寸建在局部坐标，物体 scale 归 1、原点落构件底部
  - 网格按类型共享（1 个 mesh 给 18 / 18 / 18 / 54 个物体用）
  - 物体名、所在集合、自定义属性（Equipment_ID / Hall_Layer / Hide_In_Cutaway / Facility_Shell）保留
  - 幂等：新网格名带 _精细v1，重跑时先重建再把旧的无用网格清掉
  - 不保存 .blend、不导出 GLB

用法：经桥执行
    & bridge_pwsh.ps1 codefile <repo>\\models\\scripts\\refine_hall_columns.py
"""
import bpy
import bmesh
from mathutils import Vector

SUFFIX = "_精细v1"
GROUP = ("框架柱", "柱脚承台", "柱角防护", "柱角警示带")

# ---- 尺寸参数（米，调形只改这里） ----
COL_HALF = 0.19          # 柱身半宽（0.38/2）
COL_H = 5.50
CHAM_V = 0.015           # 柱身四角倒角
CAP_Z0 = 4.60            # 柱帽起坡
CAP_Z1 = 5.01            # 柱帽到顶（横梁梁底）
CAP_HALF = 0.23          # 柱帽半宽（0.46）
CAP_CHAM = 0.020

PL_HALF = 0.31           # 承台半宽（0.62/2）
PL_H = 0.24
PL_CHAM_TOP = 0.025
PL_CHAM_V = 0.012

GD_OUT = 0.2025          # 护套外半宽（0.405/2）
GD_T = 0.008             # 板厚
GD_H = 0.85
GD_CHAM_V = 0.010
GD_IN = GD_OUT - GD_T

BD_OUT = GD_OUT + 0.002  # 警示带比护套外凸 2 mm
BD_H = 0.09
BD_CHAM = 0.008


def profile(hw, ch):
    """倒角方环的 8 个 (x, y)，自上视逆时针。"""
    return [
        ( hw - ch,  hw), ( hw,  hw - ch), ( hw, -hw + ch), ( hw - ch, -hw),
        (-hw + ch, -hw), (-hw, -hw + ch), (-hw,  hw - ch), (-hw + ch,  hw),
    ]


def rings_to_mesh_data(rings, closed=False):
    """rings: [(z, hw, ch), ...]；closed=True 时末环再连回首环（管状闭合体）。"""
    verts, faces, ridx = [], [], []
    for (z, hw, ch) in rings:
        idx = []
        for (x, y) in profile(hw, ch):
            idx.append(len(verts))
            verts.append((x, y, z))
        ridx.append(idx)
    pairs = list(zip(ridx, ridx[1:]))
    if closed:
        pairs.append((ridx[-1], ridx[0]))
    for a, b in pairs:
        for i in range(8):
            j = (i + 1) % 8
            faces.append([a[i], a[j], b[j], b[i]])
    if not closed:
        faces.append(list(reversed(ridx[0])))
        faces.append(list(ridx[-1]))
    return verts, faces


def new_mesh(name, rings, mat, closed=False):
    verts, faces = rings_to_mesh_data(rings, closed)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate(verbose=False)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    me.materials.clear()
    me.materials.append(mat)
    me["Hall_Refine"] = "columns" + SUFFIX
    return me


def base_name(o):
    head, _, tail = o.name.rpartition('.')
    return head if (head and tail.isdigit()) else o.name


def collect():
    out = {k: [] for k in GROUP}
    for o in bpy.data.objects:
        b = base_name(o)
        if b in GROUP and o.type == 'MESH':
            out[b].append(o)
    for k in out:
        out[k].sort(key=lambda x: x.name)
    return out


def center_xy(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    cx = sum(v.x for v in bb) / 8.0
    cy = sum(v.y for v in bb) / 8.0
    zmin = min(v.z for v in bb)
    return round(cx, 3), round(cy, 3), round(zmin, 3)


def purge_orphan_refined():
    for me in list(bpy.data.meshes):
        if SUFFIX in me.name and me.users == 0:
            bpy.data.meshes.remove(me)


def build():
    mats = {}
    for key in ("厂房 · 清水混凝土", "厂房 · 安全黄", "厂房 · 深灰金属"):
        m = bpy.data.materials.get(key)
        if m is None:
            raise RuntimeError("缺少材质: " + key)
        mats[key] = m

    T = collect()
    for k in GROUP:
        print("TARGET %s = %d" % (k, len(T[k])))
    if len(T["框架柱"]) == 0:
        raise RuntimeError("没有找到 框架柱，停止")

    # 先把每根柱、护套、箍带的现位置读出来（改数据之前）
    cols = []
    for c in T["框架柱"]:
        cx, cy, zmin = center_xy(c)
        cols.append({"obj": c, "cx": cx, "cy": cy})

    plinths = []
    for p in T["柱脚承台"]:
        cx, cy, zmin = center_xy(p)
        plinths.append({"obj": p, "cx": cx, "cy": cy})

    guards = []
    for g in T["柱角防护"]:
        cx, cy, zmin = center_xy(g)
        guards.append({"obj": g, "cx": cx, "cy": cy, "old_z0": zmin})

    bands = []
    for b in T["柱角警示带"]:
        cx, cy, zmin = center_xy(b)
        # 箍带原来贴在柱面外侧，x/y 会偏 0.2 m 左右，按最近护套归属
        best, bestd = None, 1e9
        for g in guards:
            d = ((g["cx"] - cx) ** 2 + (g["cy"] - cy) ** 2) ** 0.5
            if d < bestd:
                best, bestd = g, d
        if best is None or bestd > 1.0:
            raise RuntimeError("箍带找不到所属护套: " + b.name)
        bands.append({"obj": b, "rel": round(zmin - best["old_z0"], 4),
                      "cx": best["cx"], "cy": best["cy"]})

    # ---- 建网格 ----
    col_mesh = new_mesh("框架柱" + SUFFIX, [
        (0.0, COL_HALF, CHAM_V),
        (PL_H, COL_HALF, CHAM_V),
        (CAP_Z0, COL_HALF, CHAM_V),
        (CAP_Z0 + 0.012, COL_HALF + 0.004, CHAM_V),      # 起坡处留一道凹缝
        (CAP_Z1 - 0.01, CAP_HALF, CAP_CHAM),
        (CAP_Z1, 0.21, CAP_CHAM),                        # 梁底以上收肩（不让柱帽凸出梁顶）
        (CAP_Z1 + 0.01, COL_HALF, CHAM_V),
        (COL_H, COL_HALF, CHAM_V),
    ], mats["厂房 · 清水混凝土"])

    pl_mesh = new_mesh("柱脚承台" + SUFFIX, [
        (0.0, PL_HALF, PL_CHAM_V),
        (PL_H - PL_CHAM_TOP, PL_HALF, PL_CHAM_V),
        (PL_H, PL_HALF - PL_CHAM_TOP, PL_CHAM_V),
    ], mats["厂房 · 清水混凝土"])

    gd_mesh = new_mesh("柱角防护" + SUFFIX, [
        (0.0, GD_OUT, GD_CHAM_V),                        # 外壁底
        (GD_H, GD_OUT, GD_CHAM_V),                       # 外壁顶
        (GD_H, GD_IN, 0.004),                            # 顶沿（8 mm 宽）
        (0.0, GD_IN, 0.004),                             # 内壁底
    ], mats["厂房 · 安全黄"], closed=True)               # 闭合 → 底沿自动补齐

    bd_mesh = new_mesh("柱角警示带" + SUFFIX, [
        (0.0, BD_OUT, BD_CHAM),
        (BD_H, BD_OUT, BD_CHAM),
    ], mats["厂房 · 深灰金属"])

    # ---- 应用（保留物体本身，只换数据与变换） ----
    for c in cols:
        o = c["obj"]
        o.data = col_mesh
        o.location = (c["cx"], c["cy"], 0.0)
        o.rotation_mode = 'XYZ'
        o.rotation_euler = (0.0, 0.0, 0.0)
        o.scale = (1.0, 1.0, 1.0)

    for p in plinths:
        o = p["obj"]
        o.data = pl_mesh
        o.location = (p["cx"], p["cy"], 0.0)
        o.rotation_euler = (0.0, 0.0, 0.0)
        o.scale = (1.0, 1.0, 1.0)

    for g in guards:
        o = g["obj"]
        o.data = gd_mesh
        o.location = (g["cx"], g["cy"], PL_H)
        o.rotation_euler = (0.0, 0.0, 0.0)
        o.scale = (1.0, 1.0, 1.0)

    for b in bands:
        o = b["obj"]
        o.data = bd_mesh
        o.location = (b["cx"], b["cy"], round(PL_H + b["rel"], 4))
        o.rotation_euler = (0.0, 0.0, 0.0)
        o.scale = (1.0, 1.0, 1.0)

    bpy.context.view_layer.update()
    purge_orphan_refined()
    print("BUILD OK | 柱=%d 承台=%d 护套=%d 箍带=%d | 顶点 柱=%d 承台=%d 护套=%d 箍带=%d | 面 柱=%d 护套=%d" % (
        len(cols), len(plinths), len(guards), len(bands),
        len(col_mesh.vertices), len(pl_mesh.vertices), len(gd_mesh.vertices), len(bd_mesh.vertices),
        len(col_mesh.polygons), len(gd_mesh.polygons)))
    print("BANDS " + ", ".join("%s@z%.3f" % (b["obj"].name, b["obj"].location.z) for b in bands[:6]))


build()
