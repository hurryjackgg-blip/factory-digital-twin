# -*- coding: utf-8 -*-
"""厂房框架柱精细化建模 v2（8 根柱，柱网 x=-12/-6/0/6，y=±6）

v1（2026-11-15）只在当次会话生效，2026-11-19 从 autosave 恢复的基线里
框架柱仍是 8 顶点单位立方体 + object scale (0.38,0.38,5.5)，所以重做并加强。

v2 相对 v1 的增量（都在几何层，不加修改器、不烘焙、不加贴图）：
  1. 柱身四角抹角 15→20 mm
  2. 每个面正中开一道贯通竖向明缝（模板拼缝）：宽 14 mm、深 4 mm
  3. 柱身每 1.5 m 一道水平模板缝（z=1.5 / 3.0）：一圈内缩 3 mm、高 14 mm
  4. 柱帽保留斜肩放大（4.60→5.01 到 0.46），起坡处凹缝保留
  5. 承台顶边倒角 25→30 mm、竖棱 12→15 mm
  6. 柱角防护 实心盒 → 8 mm 空心护套（带上下翻边），四棱 10 mm 倒角
  7. 柱角警示带 单面贴片 → 四面环绕的方管箍（外凸 2 mm）

约定：
  - 单位米、Z-up；网格按真实尺寸建在局部坐标，原点在构件底面中心
  - 物体 scale 归 1、rotation 归 0，只改 location.z 落位
  - 类型内共享 mesh；只换 o.data，不动原来被梁/次梁共用的 mesh
  - 幂等：mesh 名带 _精细v2；重跑先清掉没人用的旧 v2 mesh
  - 不保存 .blend、不导出 GLB

用法（经桥）：
    & bridge_pwsh.ps1 codefile <repo>\\models\\scripts\\refine_hall_columns_v2.py
"""
import bpy
import bmesh
import json
import traceback

SUFFIX = "_精细v2"
GROUP = ("框架柱", "柱脚承台", "柱角防护", "柱角警示带")

# ---- 柱身 ----
COL_HALF = 0.19
COL_H = 5.50
CHAM_V = 0.020          # 四角抹角
GROOVE_D = 0.004        # 竖向明缝深
GROOVE_W = 0.014        # 竖向明缝宽
HSEAM_Z = (1.10, 2.20, 3.30, 4.40)  # 水平模板缝标高（模板分格 1.1 m）
HSEAM_H = 0.012         # 水平缝高
HSEAM_IN = 0.0025       # 水平缝内缩

# ---- 柱帽 ----
CAP_Z0 = 4.55
CAP_NOTCH = 0.014
CAP_Z1 = 5.01
CAP_HALF = 0.26
CAP_CHAM = 0.025

# ---- 柱脚承台 ----
PL_HALF = 0.31
PL_H = 0.24
PL_CHAM_TOP = 0.030
PL_CHAM_V = 0.015

# ---- 柱角防护 ----
GD_OUT = 0.2025
GD_T = 0.008
GD_H = 0.85
GD_CHAM_V = 0.010
GD_IN = GD_OUT - GD_T
GD_TOPCH = 0.004
GD_LIP = 0.2175          # 顶部外翻帽檐外半宽
GD_LIP_Z = 0.80          # 帽檐起坡高度

# ---- 柱角警示带 ----
BD_OUT = GD_OUT + 0.002
BD_IN = GD_OUT
BD_H = 0.06
BD_CHAM = 0.006
BD_Z = (0.12, 0.32, 0.52)   # 相对护套底的高度


def prof_plain(hw, ch):
    """倒角方环 8 点，自上视逆时针。"""
    return [
        ( hw - ch,  hw), ( hw,  hw - ch), ( hw, -hw + ch), ( hw - ch, -hw),
        (-hw + ch, -hw), (-hw, -hw + ch), (-hw,  hw - ch), (-hw + ch,  hw),
    ]


def _face_pts(axis, sign, hw, c, gd, gw, reverse):
    """一个侧面上的 6 个点的 other 轴坐标与内缩量。"""
    half = gw / 2.0
    ts = [c, half, half, -half, -half, -c]
    ins = [0.0, 0.0, gd, gd, 0.0, 0.0]
    if reverse:
        ts = ts[::-1]
        ins = ins[::-1]
    out = []
    for t, i in zip(ts, ins):
        shell = sign * (hw - i)
        out.append((shell, t) if axis == 'x' else (t, shell))
    return out


def prof_grooved(hw, ch):
    """带竖向明缝的 24 点截面：+x → -y → -x → +y（逆时针）。"""
    c = hw - ch
    pts = []
    pts += _face_pts('x',  1, hw, c, GROOVE_D, GROOVE_W, False)
    pts += _face_pts('y', -1, hw, c, GROOVE_D, GROOVE_W, False)
    pts += _face_pts('x', -1, hw, c, GROOVE_D, GROOVE_W, True)
    pts += _face_pts('y',  1, hw, c, GROOVE_D, GROOVE_W, True)
    return pts


def loft(rings, profile, mats, cap=True, closed=False, name=None):
    """rings: [(z, hw, ch), ...] 升序。cap=True 用中心扇封两端。"""
    verts, faces, ringidx = [], [], []
    for (z, hw, ch) in rings:
        idx = []
        for (x, y) in profile(hw, ch):
            idx.append(len(verts))
            verts.append((x, y, z))
        ringidx.append(idx)
    n = len(ringidx[0])
    pairs = list(zip(ringidx, ringidx[1:]))
    if closed:
        pairs.append((ringidx[-1], ringidx[0]))
    for a, b in pairs:
        for i in range(n):
            j = (i + 1) % n
            faces.append([a[i], a[j], b[j], b[i]])
    if cap and not closed:
        for ridx, z, flip in ((ringidx[0], rings[0][0], True),
                              (ringidx[-1], rings[-1][0], False)):
            cidx = len(verts)
            verts.append((0.0, 0.0, z))
            for i in range(n):
                j = (i + 1) % n
                faces.append([cidx, ridx[j], ridx[i]] if flip else [cidx, ridx[i], ridx[j]])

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
    for m in mats:
        me.materials.append(m)
    me["Hall_Refine"] = "columns" + SUFFIX
    return me


def col_rings():
    r = [(0.0, COL_HALF, CHAM_V),
         (PL_H, COL_HALF, CHAM_V)]
    for z in HSEAM_Z:
        z0 = z - HSEAM_H / 2.0
        z1 = z + HSEAM_H / 2.0
        r.append((z0, COL_HALF, CHAM_V))
        r.append((z0, COL_HALF - HSEAM_IN, CHAM_V))
        r.append((z1, COL_HALF - HSEAM_IN, CHAM_V))
        r.append((z1, COL_HALF, CHAM_V))
    r += [
        (CAP_Z0, COL_HALF, CHAM_V),
        (CAP_Z0 + CAP_NOTCH, COL_HALF + 0.004, CHAM_V),
        (CAP_Z1 - 0.010, CAP_HALF, CAP_CHAM),
        (CAP_Z1, 0.210, CAP_CHAM),
        (CAP_Z1 + 0.010, COL_HALF, CHAM_V),
        (COL_H, COL_HALF, CHAM_V),
    ]
    return r


def base_name(o):
    head, _, tail = o.name.rpartition('.')
    return head if (head and tail.isdigit()) else o.name


def collect():
    out = {k: [] for k in GROUP}
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.users_scene == 0:
            continue
        b = base_name(o)
        if b in GROUP:
            out[b].append(o)
    for k in out:
        out[k].sort(key=lambda x: x.name)
    return out


def wcenter(o):
    bb = [o.matrix_world @ v.co for v in o.data.vertices]
    xs = [v.x for v in bb]; ys = [v.y for v in bb]
    return round((min(xs) + max(xs)) / 2, 3), round((min(ys) + max(ys)) / 2, 3)


def place(o, mesh, cx, cy, z):
    o.data = mesh
    o.location = (cx, cy, z)
    o.rotation_mode = 'XYZ'
    o.rotation_euler = (0.0, 0.0, 0.0)
    o.scale = (1.0, 1.0, 1.0)


def purge_old():
    for me in list(bpy.data.meshes):
        if SUFFIX in me.name and me.users == 0:
            bpy.data.meshes.remove(me)


def main():
    mats = {}
    for key in ("厂房 · 清水混凝土", "厂房 · 安全黄", "厂房 · 深灰金属"):
        m = bpy.data.materials.get(key)
        if m is None:
            raise RuntimeError("缺少材质: " + key)
        mats[key] = m

    T = collect()
    report = {k: len(v) for k, v in T.items()}
    if not T["框架柱"]:
        raise RuntimeError("没有找到 框架柱，停止")

    # 先记录落位中心
    cols = [(o,) + wcenter(o) for o in T["框架柱"]]
    plins = [(o,) + wcenter(o) for o in T["柱脚承台"]]
    guards = [(o,) + wcenter(o) for o in T["柱角防护"]]
    bands = {}
    for b in T["柱角警示带"]:
        cx, cy = wcenter(b)
        # 贴片贴在柱面外侧，取最近护套中心归属
        best, bd = None, 1e9
        for (_, gx, gy) in guards:
            d = ((gx - cx) ** 2 + (gy - cy) ** 2) ** 0.5
            if d < bd:
                best, bd = (gx, gy), d
        if best is None or bd > 1.0:
            raise RuntimeError("警示带找不到所属护套: " + b.name)
        bands.setdefault(best, []).append((round(b.location.z, 4), b))
    for key in bands:
        bands[key].sort(key=lambda r: r[0])

    # ---- 建网格 ----
    col_me = loft(col_rings(), prof_grooved, [mats["厂房 · 清水混凝土"]],
                  name="框架柱" + SUFFIX)
    pl_me = loft([(0.0, PL_HALF, PL_CHAM_V),
                  (PL_H - PL_CHAM_TOP, PL_HALF, PL_CHAM_V),
                  (PL_H, PL_HALF - PL_CHAM_TOP, PL_CHAM_V)],
                 prof_plain, [mats["厂房 · 清水混凝土"]], name="柱脚承台" + SUFFIX)
    gd_me = loft([(0.0, GD_OUT, GD_CHAM_V),
                  (GD_LIP_Z, GD_OUT, GD_CHAM_V),
                  (GD_H, GD_LIP, GD_CHAM_V),
                  (GD_H, GD_IN, GD_TOPCH),
                  (0.0, GD_IN, GD_TOPCH)],
                 prof_plain, [mats["厂房 · 安全黄"]], cap=False, closed=True,
                 name="柱角防护" + SUFFIX)
    bd_me = loft([(0.0, BD_OUT, BD_CHAM),
                  (BD_H, BD_OUT, BD_CHAM),
                  (BD_H, BD_IN, 0.0),
                  (0.0, BD_IN, 0.0)],
                 prof_plain, [mats["厂房 · 深灰金属"]], cap=False, closed=True,
                 name="柱角警示带" + SUFFIX)

    # ---- 落位 ----
    for (o, cx, cy) in cols:
        place(o, col_me, cx, cy, 0.0)
    for (o, cx, cy) in plins:
        place(o, pl_me, cx, cy, 0.0)
    for (o, cx, cy) in guards:
        place(o, gd_me, cx, cy, PL_H)

    band_z = set()
    for (cx, cy), rows in bands.items():
        for k, (_z, o) in enumerate(rows):
            z = round(PL_H + BD_Z[min(k, len(BD_Z) - 1)], 4)
            place(o, bd_me, cx, cy, z)
            band_z.add(z)

    bpy.context.view_layer.update()
    purge_old()

    # 重跑时旧 mesh 还占着标准名，新 mesh 会被自动加 .001，这里统一改回来
    for me, want in ((col_me, "框架柱" + SUFFIX),
                     (pl_me, "柱脚承台" + SUFFIX),
                     (gd_me, "柱角防护" + SUFFIX),
                     (bd_me, "柱角警示带" + SUFFIX)):
        if me.name != want:
            holder = bpy.data.meshes.get(want)
            if holder is not None and holder.users == 0:
                bpy.data.meshes.remove(holder)
            me.name = want

    stats = {
        "targets": report,
        "柱 mesh v/f": [len(col_me.vertices), len(col_me.polygons)],
        "承台 mesh v/f": [len(pl_me.vertices), len(pl_me.polygons)],
        "护套 mesh v/f": [len(gd_me.vertices), len(gd_me.polygons)],
        "警示带 mesh v/f": [len(bd_me.vertices), len(bd_me.polygons)],
        "柱世界尺寸": [],
        "警示带 z": sorted(band_z),
        "警示带分组": {str(k): len(v) for k, v in bands.items()},
    }
    for (o, cx, cy) in cols[:2]:
        co = [o.matrix_world @ v.co for v in o.data.vertices]
        stats["柱世界尺寸"].append([
            round(max(v.x for v in co) - min(v.x for v in co), 4),
            round(max(v.y for v in co) - min(v.y for v in co), 4),
            round(max(v.z for v in co) - min(v.z for v in co), 4)])
    print(json.dumps(stats, ensure_ascii=True))


try:
    main()
except Exception:
    print("ERR " + traceback.format_exc())
