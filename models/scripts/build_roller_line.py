# -*- coding: utf-8 -*-
"""B2：整段直接 copy —— 取样窗内**所有** mesh（滚筒 + 边框/侧轨 + 支腿 + 电机 + 紧固件），
一个都不筛。只做两件必须做的事：①按 x 平面裁到 1.5 m ②滚筒组不简化（保形），
结构组适度 Decimate。然后 11 段共享 mesh 铺满 x −5.00 … +11.50。

⚠️ join 前必须先把 active 的 data 本地化，否则会写坏 CAD 原件的数据块（已踩过）。
"""
import bpy, bmesh, math, json
from mathutils import Matrix, Vector

SRC = "linia do transportu pojemników i kartonów"
CODE = "CONVEYOR_001"
OLD_CODES = ("CONVEYOR_001", "CONVEYOR_002")
COL_NAME = "LINE01 | 复刻流水线"

CFG = {
    "x_start": -5.00,
    "n_seg": 11,
    "seg_len": 1.50,
    "roller_top": 0.80,
    "sample_x": (-28.90, -27.40),
    "rot_deg": -90.0,             # 直段原来沿 CAD +y，转 −90° 变成沿 +x
    "frame_target_tris": 30000,   # 结构组（边框/支腿/电机/紧固件）简化目标
    "stopper_x": (-4.60, 2.00, 6.60),
    "sensor_x": (-4.30, -2.60, -0.60, 1.40, 3.40, 5.40, 7.40, 8.40, 10.00),
    "sensor_h": 1.05,
    "sensor_y": 0.30,
    "light_xy": (-4.85, 0.42),
}
M_FRAME, M_ALU, M_STEEL, M_DARK, M_G, M_Y, M_R = range(7)

# y 裁剪面（相对取样段的滚筒带宽中心，±0.75 m 内是机架，超出的是横向分支）
CLIP_Y0, CLIP_Y1 = -0.75, 0.75


def wbb(o):
    xs, ys, zs = [], [], []
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        xs.append(w.x); ys.append(w.y); zs.append(w.z)
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def mat(name, hexcol, metallic=0.0, rough=0.5, emit=None):
    h = hexcol.lstrip("#")
    r, g, b = (srgb2lin(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            n.inputs["Base Color"].default_value = (r, g, b, 1.0)
            n.inputs["Metallic"].default_value = metallic
            n.inputs["Roughness"].default_value = rough
            if emit:
                n.inputs["Emission Color"].default_value = (r, g, b, 1.0)
                n.inputs["Emission Strength"].default_value = emit
            break
    m.diffuse_color = (r, g, b, 1.0)
    m.metallic = metallic
    m.roughness = rough
    return m


def faces_of(ret):
    fs = set()
    for v in ret.get("verts", []):
        fs.update(v.link_faces)
    return fs


def box(bm, c, s, mi):
    m = Matrix.Translation(Vector(c)) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    for f in faces_of(ret):
        f.material_index = mi


def cyl(bm, c, r, d, mi, axis='Z', seg=20):
    rot = Matrix.Identity(4)
    if axis == 'Y':
        rot = Matrix.Rotation(math.radians(90.0), 4, 'X')
    m = Matrix.Translation(Vector(c)) @ rot
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                                radius1=r, radius2=r, depth=d, matrix=m)
    for f in faces_of(ret):
        f.material_index = mi


def purge_old():
    olds, seen = [], set()
    for o in list(bpy.data.objects):
        try:
            if o.get("deviceCode") in OLD_CODES and o.name not in seen:
                olds.append(o); seen.add(o.name)
        except Exception:
            pass
    if not olds:
        return []
    names = [o.name for o in olds]
    meshes = {o.data for o in olds if o.type == 'MESH' and o.data}
    for o in olds:
        bpy.data.objects.remove(o, do_unlink=True)
    for me in meshes:
        if me.users == 0:
            bpy.data.meshes.remove(me)
    return names


def group_join(src_objs, tmpc, bake_world=True):
    """复制 → 本地化 data → join → 顶点烘焙成世界坐标 → 对象变换归一"""
    copies = []
    for o in src_objs:
        n = o.copy()
        n.data = o.data
        tmpc.objects.link(n)
        n.parent = None
        n.matrix_world = o.matrix_world.copy()
        copies.append(n)
    bpy.context.view_layer.update()
    tgt = copies[0]
    if tgt.data.users > 1:
        tgt.data = tgt.data.copy()      # ⚠️ join 之前
    with bpy.context.temp_override(active_object=tgt, object=tgt,
                                   selected_objects=copies,
                                   selected_editable_objects=copies):
        bpy.ops.object.join()
    me = tgt.data
    if bake_world:
        me.transform(tgt.matrix_world)
        tgt.matrix_world = Matrix.Identity(4)
    me.calc_loop_triangles()
    return tgt, me


def clip_x(me, x0, x1, ycenter, yhalf=0.75):
    """按平面裁剪：x 两侧 + y 两侧都要真删几何（只切不删会溢出）。
    ycenter = 取样段的滚筒带宽中心（CAD 世界坐标）。"""
    y0, y1 = ycenter - yhalf, ycenter + yhalf
    bm = bmesh.new(); bm.from_mesh(me)
    if bm.verts:
        geo = bm.verts[:] + bm.edges[:] + bm.faces[:]
        # x0：删掉 x < x0 的部分（法线 +x 的负方向 = clear_inner）
        bmesh.ops.bisect_plane(bm, geom=geo, dist=1e-5,
                               plane_co=(x0, 0, 0), plane_no=(1, 0, 0),
                               clear_inner=True)
        geo = bm.verts[:] + bm.edges[:] + bm.faces[:]
        # x1：删掉 x > x1 的部分
        bmesh.ops.bisect_plane(bm, geom=geo, dist=1e-5,
                               plane_co=(x1, 0, 0), plane_no=(1, 0, 0),
                               clear_outer=True)
        geo = bm.verts[:] + bm.edges[:] + bm.faces[:]
        # y 两侧：裁掉横向分支伸出去的横梁
        bmesh.ops.bisect_plane(bm, geom=geo, dist=1e-5,
                               plane_co=(0, y0, 0), plane_no=(0, 1, 0),
                               clear_inner=True)
        geo = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geo, dist=1e-5,
                               plane_co=(0, y1, 0), plane_no=(0, 1, 0),
                               clear_outer=True)
    bm.to_mesh(me); bm.free()
    me.calc_loop_triangles()


def decimate_to(tgt, me, target):
    me.calc_loop_triangles()
    cur = len(me.loop_triangles)
    guard = 0
    while cur > target * 1.2 and guard < 4:
        r = max(0.02, float(target) / max(1, cur) * 0.95)
        md = tgt.modifiers.new("dec", 'DECIMATE'); md.ratio = r
        with bpy.context.temp_override(active_object=tgt, object=tgt,
                                       selected_objects=[tgt],
                                       selected_editable_objects=[tgt]):
            bpy.ops.object.modifier_apply(modifier=md.name)
        me.calc_loop_triangles()
        cur = len(me.loop_triangles)
        guard += 1
    return cur


def main():
    out = {"cfg": CFG, "status": "?"}
    scn = bpy.context.scene
    src = bpy.data.objects.get(SRC)
    if src is None:
        out["status"] = "error"; out["error"] = "CAD 根不存在"; return out

    mats = [mat("CONV · 机架灰", "#767687", 0.25, 0.55),
            mat("CONV · 铝型材", "#B9BCC2", 0.80, 0.35),
            mat("CONV · 深灰钢", "#4A4A4A", 0.65, 0.45),
            mat("CONV · 深灰胶", "#232323", 0.0, 0.75),
            mat("CONV · 信号绿", "#22C55E", 0.0, 0.35, 2.5),
            mat("CONV · 信号黄", "#F5C518", 0.0, 0.35, 2.5),
            mat("CONV · 信号红", "#E11D48", 0.0, 0.35, 2.5)]

    # ---- 1 取样窗内**全部** mesh（与窗口相交就算） ----
    stack = list(src.children); kids = []
    while stack:
        c = stack.pop(); kids.append(c); stack.extend(list(c.children))
    x0, x1 = CFG["sample_x"]
    allm = []
    for o in kids:
        if o.type != 'MESH' or o.data is None:
            continue
        b = wbb(o)
        if b[1] < x0 or b[0] > x1:
            continue
        allm.append(o)
    roller = [o for o in allm if o.name.lower().startswith("rolka")]
    struct = [o for o in allm if not o.name.lower().startswith("rolka")]
    out["picked"] = {"total": len(allm), "roller": len(roller), "struct": len(struct),
                     "categories": {}}
    for o in struct:
        k = o.name.split("_")[0].split("0")[0][:12]
        out["picked"]["categories"][k] = out["picked"]["categories"].get(k, 0) + 1

    # 滚筒带宽中心（CAD 世界 y），用于 y 裁剪与摆位对中
    # ① 只保留「滚筒轴线沿 ±x」的件 —— 它们的排列方向才是沿 y 的真直段；
    #    轴线转向 −y 的是弯道段，混进来会让"斜率"完全失真（17.5° 那个值就是这么来的假数）
    def axis_x_ratio(o):
        m = o.matrix_world.to_3x3()
        return abs((m @ Vector((1, 0, 0))).normalized().x)

    roller_straight = [o for o in roller if axis_x_ratio(o) > 0.99]
    if len(roller_straight) < 8:
        out["status"] = "error"
        out["error"] = "轴线沿 x 的滚筒只有 %d 个，取样窗不合适" % len(roller_straight)
        return out
    ys_ = [(wbb(o)[2], wbb(o)[3]) for o in roller_straight]
    gy0 = min(b[0] for b in ys_)
    gy1 = max(b[1] for b in ys_)
    xc = sum((wbb(o)[0] + wbb(o)[1]) / 2.0 for o in roller_straight) / len(roller_straight)
    out["straight"] = {"n_roller": len(roller_straight), "y_span": [round(gy0, 3), round(gy1, 3)],
                       "straight_len": round(gy1 - gy0, 3), "x_center": round(xc, 3),
                       "n_curved_dropped": len(roller) - len(roller_straight)}

    # ② 结构组：只取 y 落在直段内、x 在带宽 ±0.80 内的件（甩掉推板/导向柱/侧向分支）
    struct2 = []
    for o in struct:
        b = wbb(o)
        if b[3] < gy0 - 0.05 or b[2] > gy1 + 0.05:
            continue
        if abs((b[0] + b[1]) / 2.0 - xc) > 0.80:
            continue
        struct2.append(o)
    out["struct_filtered"] = {"in": len(struct2), "out": len(struct) - len(struct2)}

    tmpc = bpy.data.collections.new("TMP_ROLLER_BUILD")
    scn.collection.children.link(tmpc)
    ry = 0.0

    # ---- 2 滚筒组 + 结构组先各自 join（不裁剪、不简化） ----
    g_roll, me_roll = group_join(roller_straight, tmpc)
    g_st, me_st = group_join(struct2, tmpc)

    # ---- 3 旋转 −90°：直段原来沿 +y，转成沿 +x ----
    Mrot = Matrix.Rotation(math.radians(CFG["rot_deg"]), 4, 'Z')
    for me in (me_roll, me_st):
        me.transform(Mrot)

    # ---- 4 在转正后的坐标系里裁：沿输送方向 1.5 m + 横向 ±0.75（甩掉推板/导向柱/气缸） ----
    yr = [v.co.y for v in me_roll.vertices]
    ycen = (min(yr) + max(yr)) / 2.0
    xr = [v.co.x for v in me_roll.vertices]
    sx0 = min(xr) + 0.02
    for me in (me_roll, me_st):
        clip_x(me, sx0, sx0 + CFG["seg_len"], ycen, 0.75)
    out["after_rot"] = {"y_center": round(ycen, 3), "x_start": round(sx0, 3),
                        "roller_tris": len(me_roll.loop_triangles)}

    me_roll.materials.clear()
    me_roll.materials.append(mat("CONV · 镀锌滚筒", "#B9BCC2", 0.85, 0.30))
    for p in me_roll.polygons:
        p.material_index = 0
    out["roller_group"] = {"tris": len(me_roll.loop_triangles)}

    me_st.calc_loop_triangles()
    before = len(me_st.loop_triangles)
    after = decimate_to(g_st, me_st, CFG["frame_target_tris"])
    me_st.materials.clear()
    me_st.materials.append(mats[M_FRAME])
    for p in me_st.polygons:
        p.material_index = 0
    out["struct_group"] = {"before": before, "after": after}

    # ---- 4 摆位：滚筒面 = roller_top，落地，裁地面以下 ----
    zmax = max(v.co.z for v in me_roll.vertices)
    dz = CFG["roller_top"] - zmax
    gx = [v.co.x for v in me_roll.vertices]
    gy = [v.co.y for v in me_roll.vertices]
    ycen = (min(gy) + max(gy)) / 2.0
    T = Matrix.Translation(Vector((CFG["x_start"] - min(gx), -ycen, dz)))
    for me in (me_roll, me_st):
        me.transform(T)
    for tgt, me in ((g_roll, me_roll), (g_st, me_st)):
        bm = bmesh.new(); bm.from_mesh(me)
        if bm.verts:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                                   dist=1e-5, plane_co=(0, 0, 0), plane_no=(0, 0, 1),
                                   clear_inner=True)
        bm.to_mesh(me); bm.free()
        me.calc_loop_triangles()

    # ---- 5 组对象 ----
    col = bpy.data.collections.get(COL_NAME)
    if col is None:
        col = bpy.data.collections.new(COL_NAME); scn.collection.children.link(col)
    root = bpy.data.objects.new(CODE, None)
    root.empty_display_type = 'PLAIN_AXES'; root.empty_display_size = 0.6
    col.objects.link(root)
    root["deviceCode"] = CODE
    root["deviceType"] = "roller_conveyor"
    root["modelSource"] = "CAD 'linia do transportu pojemników i kartonów' 取样窗 %s 整段复制" % (CFG["sample_x"],)
    base = {"deviceCode": CODE}

    belt = bpy.data.objects.new("belt", None)
    belt.empty_display_type = 'PLAIN_AXES'; belt.empty_display_size = 0.25
    col.objects.link(belt)
    for k, v in dict(base, nodeId="belt", movable="true").items():
        belt[k] = v
    belt.parent = root

    seg = CFG["seg_len"]
    for i in range(CFG["n_seg"]):
        off = i * seg
        fr = bpy.data.objects.new("frame_%02d" % (i + 1), me_st)
        col.objects.link(fr)
        for k, v in dict(base, nodeId="frame_%02d" % (i + 1), movable="false").items():
            fr[k] = v
        fr.parent = root
        fr.location = (off, 0.0, 0.0)
        rb = bpy.data.objects.new("belt_%02d" % (i + 1), me_roll)
        col.objects.link(rb)
        for k, v in dict(base, nodeId="belt_%02d" % (i + 1), movable="true").items():
            rb[k] = v
        rb.parent = belt
        rb.location = (off, 0.0, 0.0)

    # ---- 6 挡停 / 光电 / 塔灯（功能件，CAD 无） ----
    r_top = CFG["roller_top"]
    for idx, sx in enumerate(CFG["stopper_x"], start=1):
        nm = "stopper_%02d" % idx
        seg_o = bpy.data.objects.new(nm, None)
        seg_o.empty_display_type = 'PLAIN_AXES'; seg_o.empty_display_size = 0.12
        col.objects.link(seg_o)
        for k, v in dict(base, nodeId=nm, movable="true").items():
            seg_o[k] = v
        seg_o.parent = root
        seg_o.location = (sx, 0.0, r_top - 0.06)
        bm = bmesh.new()
        cyl(bm, (0, 0, -0.04), 0.016, 0.20, M_ALU, seg=16)
        box(bm, (0, 0, 0.056), (0.060, 0.060, 0.014), M_STEEL)
        box(bm, (0, 0, 0.108), (0.030, 0.200, 0.096), M_DARK)
        box(bm, (0, 0, 0.164), (0.040, 0.210, 0.014), M_STEEL)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me_s = bpy.data.meshes.new(nm + "_mesh")
        bm.to_mesh(me_s); bm.free()
        for m in mats:
            me_s.materials.append(m)
        bl = bpy.data.objects.new(nm + "_blade", me_s)
        col.objects.link(bl)
        for k, v in dict(base, nodeId=nm + "_blade", movable="true").items():
            bl[k] = v
        bl.parent = seg_o

    bm = bmesh.new()
    for x in CFG["sensor_x"]:
        for sy in (-1, 1):
            cyl(bm, (x, sy * CFG["sensor_y"], CFG["sensor_h"] / 2), 0.008,
                CFG["sensor_h"], M_ALU, seg=12)
            box(bm, (x, sy * CFG["sensor_y"], 0.012), (0.070, 0.070, 0.024), M_STEEL)
            box(bm, (x, sy * 0.10, CFG["sensor_h"] - 0.028), (0.010, 0.010, 0.056), M_ALU)
        box(bm, (x, 0.0, CFG["sensor_h"]), (0.020, CFG["sensor_y"] * 2, 0.020), M_ALU)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_g = bpy.data.meshes.new("sensor_gantry_mesh")
    bm.to_mesh(me_g); bm.free()
    for m in mats:
        me_g.materials.append(m)
    g = bpy.data.objects.new("sensor_gantry", me_g)
    col.objects.link(g)
    for k, v in dict(base, nodeId="sensor_gantry", movable="false").items():
        g[k] = v
    g.parent = root

    for i, x in enumerate(CFG["sensor_x"], start=1):
        for sy in (-1, 1):
            nm = "sensor_head_%02d%s" % (i, "" if sy > 0 else "b")
            bm = bmesh.new()
            cyl(bm, (0, 0, 0), 0.016, 0.052, M_DARK, seg=14)
            cyl(bm, (0, 0, -0.030), 0.011, 0.012, M_G, seg=14)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            me_h = bpy.data.meshes.new(nm + "_mesh")
            bm.to_mesh(me_h); bm.free()
            for m in mats:
                me_h.materials.append(m)
            h = bpy.data.objects.new(nm, me_h)
            col.objects.link(h)
            for k, v in dict(base, nodeId=nm, movable="false", signal="ok").items():
                h[k] = v
            h.parent = root
            h.location = (x, sy * 0.10, CFG["sensor_h"] - 0.030)

    lx, ly = CFG["light_xy"]
    bm = bmesh.new()
    cyl(bm, (0, 0, 0.012), 0.055, 0.024, M_STEEL, seg=16)
    cyl(bm, (0, 0, 0.58), 0.013, 1.16, M_ALU, seg=12)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_p = bpy.data.meshes.new("status_light_pole_mesh")
    bm.to_mesh(me_p); bm.free()
    for m in mats:
        me_p.materials.append(m)
    pole = bpy.data.objects.new("status_light_pole", me_p)
    col.objects.link(pole)
    for k, v in dict(base, nodeId="status_light_pole", movable="false").items():
        pole[k] = v
    pole.parent = root
    pole.location = (lx, ly, 0.0)

    bm = bmesh.new()
    cyl(bm, (0, 0, 0.012), 0.030, 0.024, M_DARK, seg=16)
    cyl(bm, (0, 0, 0.070), 0.026, 0.092, M_STEEL, seg=16)
    cyl(bm, (0, 0, 0.128), 0.024, 0.026, M_R, seg=16)
    cyl(bm, (0, 0, 0.160), 0.024, 0.026, M_Y, seg=16)
    cyl(bm, (0, 0, 0.192), 0.024, 0.026, M_G, seg=16)
    cyl(bm, (0, 0, 0.212), 0.026, 0.014, M_DARK, seg=16)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_l = bpy.data.meshes.new("status_light_mesh")
    bm.to_mesh(me_l); bm.free()
    for m in mats:
        me_l.materials.append(m)
    light = bpy.data.objects.new("status_light", me_l)
    col.objects.link(light)
    for k, v in dict(base, nodeId="status_light", movable="false", signal="run").items():
        light[k] = v
    light.parent = root
    light.location = (lx, ly, 1.16)

    # ---- 7 清临时 + 自检 ----
    for o in list(tmpc.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(tmpc)
    bpy.context.view_layer.update()

    objs = [o for o in scn.objects if "deviceCode" in o and
            o.get("deviceCode") in OLD_CODES + (CODE,)]
    uniq = {}
    for o in objs:
        if o.type == 'MESH' and o.data:
            o.data.calc_loop_triangles()
            uniq[o.data.name] = len(o.data.loop_triangles)
    xs, ys, zs = [], [], []
    for o in objs:
        if o.type != 'MESH' or o.data is None:
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            xs.append(w.x); ys.append(w.y); zs.append(w.z)
    out["report"] = {
        "objects": len(objs),
        "unique_mesh_tris": sum(uniq.values()),
        "n_unique_mesh": len(uniq),
        "bbox": [[round(min(xs), 3), round(max(xs), 3)],
                 [round(min(ys), 3), round(max(ys), 3)],
                 [round(min(zs), 3), round(max(zs), 3)]],
        "total_len": round(CFG["n_seg"] * seg, 2),
    }
    out["status"] = "ok"
    return out


res = {"status": "?"}
try:
    res["purged"] = purge_old()
    res.update(main())
except Exception:
    import traceback
    res["status"] = "error"
    res["traceback"] = traceback.format_exc()
print("ROLLERLINE2>>" + json.dumps(res, ensure_ascii=False, default=str))
