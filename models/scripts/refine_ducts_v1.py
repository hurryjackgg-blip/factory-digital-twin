# -*- coding: utf-8 -*-
"""厂房镀锌通风主风管精细化 v1（Hall | 机电消防与照明）

基线（2026-11-19 autosave）：
  镀锌通风主风管 ×2  8 顶点方盒 0.42(y)×0.32(z)×23.31(x)，y=±0.8，z 4.74..5.06
  风管连接法兰 ×54   8 顶点薄盒 0.46×0.36×0.025，材质 厂房 · 深灰金属
  送风支管 ×6        8 顶点盒 0.28×1.1×0.25
  送风散流器 ×6      平板 0.52×0.52×0.06
  全部材质 厂房 · 镀锌及不锈钢 = (0.38,0.48,0.52) 偏蓝灰，不像镀锌板

本脚本：
  1. 整体下移 60 mm（原风管顶 5.06 已穿过横向承重梁梁底 5.01）→ 新的 z 区间 4.68..5.00
     ，支管 / 散流器同步下移，相对关系不变
  2. 风管本体：8 顶点盒 → 带 3 mm 折角的长管，每 1.2 m 一道横向压筋（宽 20 深 3 mm），两端封头
  3. 法兰 54 个：实心薄盒 → 带 5 mm 倒角的方框（内孔让风管穿过），材质换成镀锌角钢
  4. 新增吊架（每根风管 1 个对象，挂在屋面次梁底）：15 组 Ø10 丝杆 + 角钢横担
  5. 支管：管身 + 两端法兰凸缘，一次成形成同 1 个 mesh
  6. 新建材质：厂房 · 镀锌钢板（0.72/0.75/0.77, metallic 0.90, rough 0.30）
                 厂房 · 镀锌角钢（0.60/0.63/0.65, metallic 0.85, rough 0.36）

约定：单位米、轴上世界对齐；只换 o.data / 材质 / location.z，对象名与集合不变；幂等（mesh 名带 _精细v1）。
不保存 .blend、不导出 GLB。

用法（经桥）：& bridge_pwsh.ps1 codefile <repo>\\models\\scripts\\refine_ducts_v1.py
"""
import bpy
import bmesh
import json
import traceback
from mathutils import Vector

SUFFIX = "_精细v1"

DUCT_HW = 0.21          # y 半宽
DUCT_HH = 0.16          # z 半高
DUCT_L = 23.31
DUCT_X0 = -11.5
Z_SHIFT = -0.06         # 整体下移
DUCT_CZ = 4.90 + Z_SHIFT    # 4.84

RIB_STEP = 1.20         # 压筋间隔
RIB_W = 0.060
RIB_D = 0.010           # 外凸量（折楞）
RIB_X0 = 1.10           # 第一道压筋相对风管起点的 x

CHAM = 0.003            # 折角
FLANGE_T = 0.030        # 法兰厚
FLANGE_GROW = 0.025     # 法兰外扩
FLANGE_CHAM = 0.006

HANGER_STEP = 1.50
HANGER_X0 = 1.00
ROD_R = 0.005
ROD_Y = 0.26
ROD_TOP = 5.35 - DUCT_CZ        # 局部 z
ROD_BOT = 4.62 - DUCT_CZ
TRAY_HW = 0.30
TRAY_T = 0.045
TRAY_W = 0.040


def rect_prof(hw, hh, ch):
    """带倒角的矩形截面 8 点（y, z），逆时针。"""
    return [
        ( hw - ch,  hh), ( hw,  hh - ch), ( hw, -hh + ch), ( hw - ch, -hh),
        (-hw + ch, -hh), (-hw, -hh + ch), (-hw,  hh - ch), (-hw + ch,  hh),
    ]


def circle_prof(r, n=8):
    import math
    return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n))
            for i in range(n)]


def loft_x(rings, prof, mats, cap=True, closed=False, name=None):
    """rings: [(x, *prof_args), ...] 升序；prof 返回 [(y,z), ...]。"""
    verts, faces, idxs = [], [], []
    for ring in rings:
        x = ring[0]
        pts = prof(*ring[1:])
        cur = []
        for (y, z) in pts:
            cur.append(len(verts))
            verts.append((x, y, z))
        idxs.append(cur)
    n = len(idxs[0])
    pairs = list(zip(idxs, idxs[1:]))
    if closed:
        pairs.append((idxs[-1], idxs[0]))
    for a, b in pairs:
        for i in range(n):
            j = (i + 1) % n
            faces.append([a[i], a[j], b[j], b[i]])
    if cap and not closed:
        for ridx, x, flip in ((idxs[0], rings[0][0], True), (idxs[-1], rings[-1][0], False)):
            c = len(verts)
            ysum = sum(verts[k][1] for k in ridx) / n
            zsum = sum(verts[k][2] for k in ridx) / n
            verts.append((x, ysum, zsum))
            for i in range(n):
                j = (i + 1) % n
                faces.append([c, ridx[j], ridx[i]] if flip else [c, ridx[i], ridx[j]])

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
    me["Hall_Refine"] = "ducts" + SUFFIX
    return me


def add_box(verts, faces, x0, x1, y0, y1, z0, z1):
    """轴向盒体，8 顶点 6 面。"""
    b = len(verts)
    pts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
           (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    verts.extend(pts)
    faces.extend([
        [b, b + 1, b + 2, b + 3], [b + 7, b + 6, b + 5, b + 4],
        [b, b + 4, b + 5, b + 1], [b + 1, b + 5, b + 6, b + 2],
        [b + 2, b + 6, b + 7, b + 3], [b + 3, b + 7, b + 4, b],
    ])


def ensure_material(name, color, metallic, rough):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = None
    for n in nt.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            bsdf = n
            break
    if bsdf is None:
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        out = None
        for n in nt.nodes:
            if n.type == 'OUTPUT_MATERIAL':
                out = n
                break
        if out is not None:
            nt.links.new(bsdf.outputs[0], out.inputs[0])
    bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    try:
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = rough
    except Exception:
        pass
    m.use_backface_culling = False
    return m


def build_duct_mesh(mat):
    rings = [(0.0, DUCT_HW, DUCT_HH, CHAM), (DUCT_L, DUCT_HW, DUCT_HH, CHAM)]
    k = 0
    while True:
        x = RIB_X0 + RIB_STEP * k
        if x > DUCT_L - RIB_X0:
            break
        half = RIB_W / 2
        slope = 0.012
        rings.append((x - half - slope, DUCT_HW, DUCT_HH, CHAM))
        rings.append((x - half, DUCT_HW + RIB_D, DUCT_HH + RIB_D, CHAM))
        rings.append((x + half, DUCT_HW + RIB_D, DUCT_HH + RIB_D, CHAM))
        rings.append((x + half + slope, DUCT_HW, DUCT_HH, CHAM))
        k += 1
    rings.sort(key=lambda r: r[0])
    return loft_x(rings, rect_prof, [mat], name="镀锌通风主风管" + SUFFIX)


def build_flange_mesh(mat):
    """方形法兰框：外框比风管大 FLANGE_GROW，内孔正好贴风管；四角各一颗法兰螺栓。"""
    hw_o = DUCT_HW + FLANGE_GROW
    hh_o = DUCT_HH + FLANGE_GROW
    rings = [
        (0.0, hw_o, hh_o, FLANGE_CHAM),
        (FLANGE_T, hw_o, hh_o, FLANGE_CHAM),
        (FLANGE_T, DUCT_HW, DUCT_HH, 0.001),
        (0.0, DUCT_HW, DUCT_HH, 0.001),
    ]
    me = loft_x(rings, rect_prof, [mat], cap=False, closed=True,
                name="风管连接法兰" + SUFFIX)

    # 四角螺栓头（沿 x 穿过法兰，两端各凸 6 mm）
    verts, faces = [], []
    for sy in (-1, 1):
        for sz in (-1, 1):
            cx = FLANGE_T / 2
            cy = sy * (hw_o - 0.018)
            cz = sz * (hh_o - 0.018)
            base = len(verts)
            for xi, x in ((0, -0.006), (1, FLANGE_T + 0.006)):
                for (dy, dz) in circle_prof(0.008):
                    verts.append((x, cy + dy, cz + dz))
            for i in range(8):
                j = (i + 1) % 8
                faces.append([base + i, base + j, base + 8 + j, base + 8 + i])
            faces.append([base + 7, base + 6, base + 5, base + 4])
            faces.append([base + 8, base + 9, base + 10, base + 11])

    if verts:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmv = [bm.verts.new(v) for v in verts]
        bm.verts.ensure_lookup_table()
        for f in faces:
            try:
                bm.faces.new([bmv[i] for i in f])
            except Exception:
                pass
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = False
    return me


def build_branch_mesh(mat, mat_fl):
    """支管：管身 + 两端法兰凸缘，沿 y 轴方向建（局部 y 为管轴）。"""
    hw = 0.14      # 半宽（局部 x）
    hh = 0.125     # 半高（局部 z）
    L = 1.10
    verts, faces = [], []

    def ring_at(y, hx, hz, ch):
        pts = []
        # 截面在 xz 平面
        base = [(hx - ch, hz), (hx, hz - ch), (hx, -hz + ch), (hx - ch, -hz),
                (-hx + ch, -hz), (-hx, -hz + ch), (-hx, hz - ch), (-hx + ch, hz)]
        return [(p[0], y, p[1]) for p in base]

    profiles = [
        (0.00, hw + 0.02, hh + 0.02, 0.004),
        (0.03, hw + 0.02, hh + 0.02, 0.004),
        (0.03, hw, hh, 0.003),
        (L - 0.03, hw, hh, 0.003),
        (L - 0.03, hw + 0.02, hh + 0.02, 0.004),
        (L, hw + 0.02, hh + 0.02, 0.004),
    ]
    idxs = []
    for (y, hx, hz, ch) in profiles:
        idx = []
        for p in ring_at(y, hx, hz, ch):
            idx.append(len(verts))
            verts.append(p)
        idxs.append(idx)
    n = 8
    for a, b in zip(idxs, idxs[1:]):
        for i in range(n):
            j = (i + 1) % n
            faces.append([a[i], a[j], b[j], b[i]])
    for ridx, flip in ((idxs[0], True), (idxs[-1], False)):
        c = len(verts)
        verts.append((0.0, sum(verts[k][1] for k in ridx) / n, 0.0))
        for i in range(n):
            j = (i + 1) % n
            faces.append([c, ridx[j], ridx[i]] if flip else [c, ridx[i], ridx[j]])

    me = bpy.data.meshes.new("送风支管" + SUFFIX)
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
    me["Hall_Refine"] = "ducts" + SUFFIX
    return me


def build_hanger_mesh(mat):
    """每 1.5 m 一组：两侧 Ø10 丝杆 + 角钢横担。局部坐标与风管一致。"""
    verts, faces = [], []
    x = HANGER_X0
    while x <= DUCT_L - HANGER_X0:
        for sy in (-ROD_Y, ROD_Y):
            ring = []
            base = len(verts)
            for zi, z in ((0, ROD_BOT), (1, ROD_TOP)):
                for p in circle_prof(ROD_R):
                    verts.append((x + p[0], sy + p[1], z))
            for i in range(8):
                j = (i + 1) % 8
                faces.append([base + i, base + j, base + 8 + j, base + 8 + i])
            faces.append([base + 7, base + 6, base + 5, base + 4])
            faces.append([base + 8, base + 9, base + 10, base + 11])
        add_box(verts, faces,
                x - TRAY_W / 2, x + TRAY_W / 2,
                -TRAY_HW, TRAY_HW,
                ROD_BOT, ROD_BOT + TRAY_T)
        # 托槽两侧竖边（U 形）
        for sy in (-TRAY_HW, TRAY_HW - 0.006):
            add_box(verts, faces,
                    x - TRAY_W / 2, x + TRAY_W / 2,
                    sy, sy + 0.006,
                    ROD_BOT + TRAY_T, ROD_BOT + TRAY_T + 0.045)
        x += HANGER_STEP
    me = bpy.data.meshes.new("镀锌通风主风管 · 吊架" + SUFFIX)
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
    me["Hall_Refine"] = "ducts" + SUFFIX
    return me


def sq_prof(hw, ch):
    """正方形截面 8 点（x, y），逆时针。"""
    return [(hw - ch, hw), (hw, hw - ch), (hw, -hw + ch), (hw - ch, -hw),
            (-hw + ch, -hw), (-hw, -hw + ch), (-hw, hw - ch), (-hw + ch, hw)]


def loft_z(rings, prof, mats, cap=True, name=None):
    """rings: [(z, hw, ch), ...] 升序，截面在 xy 平面。"""
    verts, faces, idxs = [], [], []
    for (z, hw, ch) in rings:
        idx = []
        for (x, y) in prof(hw, ch):
            idx.append(len(verts))
            verts.append((x, y, z))
        idxs.append(idx)
    n = len(idxs[0])
    for a, b in zip(idxs, idxs[1:]):
        for i in range(n):
            j = (i + 1) % n
            faces.append([a[i], a[j], b[j], b[i]])
    if cap:
        for ridx, z, flip in ((idxs[0], rings[0][0], True), (idxs[-1], rings[-1][0], False)):
            c = len(verts)
            verts.append((0.0, 0.0, z))
            for i in range(n):
                j = (i + 1) % n
                faces.append([c, ridx[j], ridx[i]] if flip else [c, ridx[i], ridx[j]])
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
    me.materials.append(mats)
    me["Hall_Refine"] = "ducts" + SUFFIX
    return me


def build_diffuser_mesh(mat):
    """方形散流器：外框 + 4 级台阶扩散锥，顶面贴支管底。"""
    rings = [
        (-0.060, 0.030, 0.008),
        (-0.052, 0.062, 0.008),
        (-0.045, 0.120, 0.010),
        (-0.035, 0.170, 0.010),
        (-0.020, 0.215, 0.010),
        (-0.020, 0.255, 0.020),
        (0.000, 0.258, 0.020),
    ]
    return loft_z(rings, sq_prof, mat, name="送风散流器" + SUFFIX)


def wn(o):
    return o.matrix_world.translation


def base_name(o):
    head, _, tail = o.name.rpartition('.')
    return head if (head and tail.isdigit()) else o.name


def main():
    mat_sheet = ensure_material("厂房 · 镀锌钢板", (0.72, 0.75, 0.77), 0.90, 0.30)
    mat_angle = ensure_material("厂房 · 镀锌角钢", (0.60, 0.63, 0.65), 0.85, 0.36)

    ducts, flanges, branches, diffusers = [], [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.users_scene == 0:
            continue
        b = base_name(o)
        if b == "镀锌通风主风管":
            ducts.append(o)
        elif b == "风管连接法兰":
            flanges.append(o)
        elif b == "送风支管":
            branches.append(o)
        elif b == "送风散流器":
            diffusers.append(o)

    if len(ducts) != 2:
        raise RuntimeError("主风管数量异常: %d" % len(ducts))

    dmesh = build_duct_mesh(mat_sheet)
    fmesh = build_flange_mesh(mat_angle)
    bmesh_branch = build_branch_mesh(mat_sheet, mat_angle)
    hmesh = build_hanger_mesh(mat_angle)
    diff_mesh = build_diffuser_mesh(mat_sheet)

    coll = bpy.data.collections.get("Hall | 机电消防与照明")

    # 风管：改数据 + 落位（原点放风管起点，y/z 取原中心）
    for o in ducts:
        cy = round(wn(o).y, 3)
        o.data = dmesh
        o.location = (DUCT_X0, cy, DUCT_CZ)
        o.rotation_euler = (0.0, 0.0, 0.0)
        o.scale = (1.0, 1.0, 1.0)

    # 吊架：每根风管一个对象
    for i, o in enumerate(sorted(ducts, key=lambda d: wn(d).y)):
        cy = round(wn(o).y, 3)
        h = bpy.data.objects.get("镀锌通风主风管 · 吊架" + ("" if i == 0 else ".%03d" % i))
        if h is None:
            h = bpy.data.objects.new("镀锌通风主风管 · 吊架" + ("" if i == 0 else ".%03d" % i), hmesh)
            if coll is not None:
                coll.objects.link(h)
            else:
                bpy.context.scene.collection.objects.link(h)
        h.data = hmesh
        h.location = (DUCT_X0, cy, DUCT_CZ)
        h.rotation_euler = (0.0, 0.0, 0.0)
        h.scale = (1.0, 1.0, 1.0)

    # 法兰：z 下移，换框形 mesh + 角钢材质（原点在法兰背面，沿 x 厚 FLANGE_T）
    for o in flanges:
        x = round(wn(o).x - 0.013, 4)
        z = round(wn(o).z + Z_SHIFT, 4)
        o.data = fmesh
        o.location = (x, round(wn(o).y, 4), z)
        o.rotation_euler = (0.0, 0.0, 0.0)
        o.scale = (1.0, 1.0, 1.0)

    # 支管：下移，换带法兰的管身（局部 +y 为管轴，原点落在主风管侧面）
    for o in branches:
        loc = wn(o)
        o.data = bmesh_branch
        o.location = (round(loc.x, 4), round(loc.y - 0.55, 4), round(loc.z + Z_SHIFT, 4))
        o.rotation_euler = (0.0, 0.0, 0.0)
        o.scale = (1.0, 1.0, 1.0)

    # 散流器：换成方形扩散口，顶面贴支管底（4.715）
    for o in diffusers:
        loc = wn(o)
        o.data = diff_mesh
        o.location = (round(loc.x, 4), round(loc.y, 4), 4.715)
        o.rotation_euler = (0.0, 0.0, 0.0)
        o.scale = (1.0, 1.0, 1.0)

    bpy.context.view_layer.update()

    # 清掉没人用的旧精细 mesh
    for me in list(bpy.data.meshes):
        if SUFFIX in me.name and me.users == 0:
            bpy.data.meshes.remove(me)

    stats = {
        "ducts": len(ducts), "flanges": len(flanges),
        "branches": len(branches), "diffusers": len(diffusers),
        "duct_mesh v/f": [len(dmesh.vertices), len(dmesh.polygons)],
        "flange_mesh v/f": [len(fmesh.vertices), len(fmesh.polygons)],
        "hanger_mesh v/f": [len(hmesh.vertices), len(hmesh.polygons)],
        "branch_mesh v/f": [len(bmesh_branch.vertices), len(bmesh_branch.polygons)],
        "diffuser_mesh v/f": [len(diff_mesh.vertices), len(diff_mesh.polygons)],
        "mats": [mat_sheet.name, mat_angle.name],
        "duct_z": [round(DUCT_CZ - DUCT_HH, 3), round(DUCT_CZ + DUCT_HH, 3)],
    }
    print(json.dumps(stats, ensure_ascii=True))


try:
    main()
except Exception:
    print("ERR " + traceback.format_exc())
