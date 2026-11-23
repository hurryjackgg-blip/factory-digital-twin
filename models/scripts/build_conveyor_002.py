# -*- coding: utf-8 -*-
"""第 ③ 步：从厂房外那条 CAD 滚筒线（linia do transportu pojemników i kartonów）取 1 段直段，
甩掉紧固件，侧轨/支腿合并 + Decimate，滚筒程序化重建并共享 mesh，拼成 CONVEYOR_002 出库段。

幂等：按 deviceCode 属性清理旧件后重建。APPLY=False 只探测不建。

目标：x +8.60 … +11.60（3.00 m，2 段 × 1.50），中心线 y = 0，滚筒面 z = 0.55。
"""
import bpy, bmesh, math, json
from mathutils import Matrix, Vector

SRC = "linia do transportu pojemników i kartonów"
CODE = "CONVEYOR_002"
COL_NAME = "LINE01 | 复刻流水线"
APPLY = True

CFG = {
    "x_start": 8.60,        # 出库段起点
    "seg_len": 1.50,        # 单段长
    "n_seg": 2,
    "roller_top": 0.55,     # 滚筒面标高
    "roller_d": 0.056,      # 滚筒直径
    "roller_pitch": 0.075,  # 滚筒间距
    "sample_x": (-28.80, -27.30),   # CAD 取样窗（1.5 m）
    "frame_target_tris": 12000,     # 侧轨+支腿 合并后目标面数
}

SKIP = ("śruba", "wkręt", "socket", "sworzeń", "nakrętka", "podkładka", "washer",
        "zaślepka", "pas napędowy", "silnik", "p1d-t", "tuleja", "spring lock")
RETAIN = ("burta", "rant", "moc. burty", "elem.", "kolumna", "stopa", "wspornik", "łącznik")


def cat(nm):
    n = nm.lower()
    if n.startswith("rolka"):
        return "roller"
    for s in SKIP:
        if n.startswith(s):
            return "skip"
    for r in RETAIN:
        if n.startswith(r):
            return "frame"
    return "other"


def wbb(o):
    xs, ys, zs = [], [], []
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        xs.append(w.x); ys.append(w.y); zs.append(w.z)
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def make_mat(name, hexcol, metallic=0.0, rough=0.5):
    def srgb2lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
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
    m.diffuse_color = (r, g, b, 1.0)
    m.metallic = metallic
    m.roughness = rough
    return m


def purge_old():
    olds, seen = [], set()
    for o in list(bpy.data.objects):
        try:
            if o.get("deviceCode") == CODE and o.name not in seen:
                olds.append(o); seen.add(o.name)
        except Exception:
            pass
    root = bpy.data.objects.get(CODE)
    if root is not None and root.name not in seen:
        olds.append(root); seen.add(root.name)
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


def main():
    out = {"cfg": CFG, "status": "?"}
    scn = bpy.context.scene
    src = bpy.data.objects.get(SRC)
    if src is None:
        out["status"] = "error"
        out["error"] = "找不到滚筒线根 " + SRC
        return out

    # ---- 1 取样窗内的对象分类 ----
    x0, x1 = CFG["sample_x"]
    roller, frame, other = [], [], []
    for o in src.children_recursive if hasattr(src, "children_recursive") else []:
        pass
    stack = list(src.children)
    allkids = []
    while stack:
        c = stack.pop()
        allkids.append(c)
        stack.extend(list(c.children))
    for o in allkids:
        if o.type != 'MESH' or o.data is None:
            continue
        b = wbb(o)
        cx = (b[0] + b[1]) / 2
        if cx < x0 or cx > x1:
            continue
        k = cat(o.name)
        if k == "roller":
            roller.append(o)
        elif k == "frame":
            frame.append(o)
        elif k == "other":
            other.append(o)
    out["counts"] = {"roller": len(roller), "frame": len(frame), "other": len(other),
                     "total_kids": len(allkids)}
    if not frame:
        out["status"] = "error"
        out["error"] = "取样窗内没有侧轨/支腿，换个窗口"
        return out

    # 先求滚筒带宽中心，再把偏离 >0.8 m 的 frame 对象（侧向分支/别的线）踢掉
    rys, rz = [], []
    for o in roller:
        b = wbb(o)
        rys.append((b[2], b[3]))
        rz.append(b[5])
    roll_width = round(max(y[1] - y[0] for y in rys), 3) if rys else 0.52
    ry_center = sum((y[0] + y[1]) / 2 for y in rys) / len(rys) if rys else 0.0
    # 再按尺寸筛：侧轨/支腿沿 x 走（x 长、y 窄）；横向分支的横梁 y 跨度能到 2 m，要去掉
    keep_frame = []
    dropped = 0
    for o in frame:
        b = wbb(o)
        cy = (b[2] + b[3]) / 2.0
        dy_span = b[3] - b[2]
        if abs(cy - ry_center) <= 0.80 and dy_span <= 0.70 and (b[5] - b[4]) <= 0.80:
            keep_frame.append(o)
        else:
            dropped += 1
    out["frame_y_filter"] = {"roller_y_center": round(ry_center, 3),
                            "kept": len(keep_frame), "dropped": dropped}
    frame = keep_frame

    # ---- 2 侧轨/支腿：复制 → join → Decimate ----
    mat_frame = make_mat("CONV · 机架灰", "#767687", 0.25, 0.55)
    mat_roll = make_mat("CONV · 镀锌滚筒", "#B9BCC2", 0.85, 0.30)
    mat_dark = make_mat("CONV · 深灰钢", "#4A4A4A", 0.65, 0.45)

    tmpc = bpy.data.collections.new("TMP_CONV002_BUILD")
    scn.collection.children.link(tmpc)
    copies = []
    for o in frame:
        n = o.copy()
        n.data = o.data          # 共享，join 时才合并
        tmpc.objects.link(n)
        n.parent = None          # 断开 CAD 父链，避免 matrix_world 受父级缩放影响
        n.matrix_world = o.matrix_world.copy()
        copies.append(n)
    bpy.context.view_layer.update()

    tgt = copies[0]
    # ⚠️ 必须在 join **之前**把 data 做成本地唯一：join 会直接改写 active 的 mesh 数据块，
    # 而它此刻还与 CAD 原件共享 → 原件会被合并体污染（实测把 łącznik011 撑到 534 万面）
    if tgt.data.users > 1:
        tgt.data = tgt.data.copy()
    with bpy.context.temp_override(active_object=tgt, object=tgt,
                                   selected_objects=copies,
                                   selected_editable_objects=copies):
        bpy.ops.object.join()
    me_frame = tgt.data
    # 顶点烘焙成世界坐标，对象变换归一（否则后面 bbox / 平移全算错）
    me_frame.transform(tgt.matrix_world)
    tgt.matrix_world = Matrix.Identity(4)
    # CAD 侧轨是长件，跨出取样窗 → 按 x 平面裁到 seg_len
    bm = bmesh.new()
    bm.from_mesh(me_frame)
    gx0 = min(v.co.x for v in bm.verts)
    gxcut = gx0 + CFG["seg_len"]
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5,
                           plane_co=(gxcut, 0.0, 0.0), plane_no=(1.0, 0.0, 0.0),
                           clear_outer=True)
    bm.to_mesh(me_frame)
    bm.free()
    me_frame.calc_loop_triangles()
    tris0 = len(me_frame.loop_triangles)
    ratio = max(0.004, min(1.0, float(CFG["frame_target_tris"]) / max(1, tris0)))
    mod = tgt.modifiers.new("dec", 'DECIMATE')
    mod.ratio = ratio
    with bpy.context.temp_override(active_object=tgt, object=tgt,
                                   selected_objects=[tgt], selected_editable_objects=[tgt]):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    me_frame.calc_loop_triangles()
    tris1 = len(me_frame.loop_triangles)
    # Decimate 对超高密度 CAD 网格常常压不到目标 → 再压一轮
    guard = 0
    while tris1 > CFG["frame_target_tris"] * 1.2 and guard < 3:
        r2 = max(0.05, float(CFG["frame_target_tris"]) / max(1, tris1) * 0.9)
        m2 = tgt.modifiers.new("dec2", 'DECIMATE')
        m2.ratio = r2
        with bpy.context.temp_override(active_object=tgt, object=tgt,
                                       selected_objects=[tgt], selected_editable_objects=[tgt]):
            bpy.ops.object.modifier_apply(modifier=m2.name)
        me_frame.calc_loop_triangles()
        tris1 = len(me_frame.loop_triangles)
        guard += 1
    # 统一材质
    me_frame.materials.clear()
    me_frame.materials.append(mat_frame)
    for p in me_frame.polygons:
        p.material_index = 0
    out["frame"] = {"src_objs": len(frame), "tris_before": tris0, "ratio": round(ratio, 4),
                    "tris_after": tris1}

    # ---- 3 量取几何：带宽 / 滚筒面 / 段长 ----
    fx = [v.co.x for v in me_frame.vertices]
    fy = [v.co.y for v in me_frame.vertices]
    fz = [v.co.z for v in me_frame.vertices]
    geo = {"x": [round(min(fx), 3), round(max(fx), 3)],
           "y": [round(min(fy), 3), round(max(fy), 3)],
           "z": [round(min(fz), 3), round(max(fz), 3)]}
    # 滚筒参考：已在上面对 frame 过滤前算过
    geo["roller_y_center"] = round(ry_center, 3)
    geo["roller_zmax"] = round(max(rz), 3) if rz else geo["z"][1]
    geo["roller_width"] = roll_width
    out["geo_cad"] = geo

    r_d = CFG["roller_d"]
    r_top = CFG["roller_top"]
    roll_len = round(max(0.25, roll_width - 0.01), 3)

    # 机架：不缩放（压缩会把型材截面压扁），整体下移到「滚筒面 = r_top」，再把地面以下的支腿裁掉
    dz = r_top - geo["roller_zmax"]
    y_center = (geo["y"][0] + geo["y"][1]) / 2.0
    M = Matrix.Translation(Vector((CFG["x_start"] - geo["x"][0],
                                   0.0 - y_center,
                                   dz)))
    me_frame.transform(M)
    bm = bmesh.new()
    bm.from_mesh(me_frame)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5,
                           plane_co=(0.0, 0.0, 0.0), plane_no=(0.0, 0.0, 1.0),
                           clear_inner=True)
    bm.to_mesh(me_frame)
    bm.free()
    me_frame.calc_loop_triangles()
    out["frame_z_shift"] = round(dz, 3)

    # ---- 4 滚筒程序化（共享 1 个 mesh） ----
    bm = bmesh.new()
    rot = Matrix.Rotation(math.radians(90.0), 4, 'X')
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24,
                                radius1=r_d / 2.0, radius2=r_d / 2.0, depth=roll_len,
                                matrix=rot)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_roll = bpy.data.meshes.new("CONV002_roller_mesh")
    bm.to_mesh(me_roll)
    bm.free()
    me_roll.materials.append(mat_roll)

    # ---- 5 组对象 ----
    col = bpy.data.collections.get(COL_NAME)
    if col is None:
        col = bpy.data.collections.new(COL_NAME)
        scn.collection.children.link(col)
    root = bpy.data.objects.new(CODE, None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.5
    col.objects.link(root)
    root["deviceCode"] = CODE
    root["deviceType"] = "roller_conveyor"
    root["modelSource"] = "CAD 'linia do transportu pojemników i kartonów' 取样窗 %s 移植 + 简化" % (CFG["sample_x"],)
    base = {"deviceCode": CODE}

    belt = bpy.data.objects.new("belt", None)
    belt.empty_display_type = 'PLAIN_AXES'
    belt.empty_display_size = 0.25
    col.objects.link(belt)
    for k, v in dict(base, nodeId="belt", movable="true").items():
        belt[k] = v
    belt.parent = root
    belt.location = (0.0, 0.0, 0.0)

    seg_len = CFG["seg_len"]
    n_roll = int(seg_len / CFG["roller_pitch"])
    made = {"rollers": 0, "frames": 0}

    # 机架 mesh 顶点已是最终世界坐标 → 对象只按段偏移
    frame_objs = []
    for i in range(CFG["n_seg"]):
        off = i * seg_len
        fo = bpy.data.objects.new("frame_%02d" % (i + 1), me_frame)
        col.objects.link(fo)
        for k, v in dict(base, nodeId="frame_%02d" % (i + 1), movable="false").items():
            fo[k] = v
        fo.parent = root
        fo.location = (off, 0.0, 0.0)
        frame_objs.append(fo)
        made["frames"] += 1
        for j in range(n_roll):
            ro = bpy.data.objects.new("belt_%02d_r%02d" % (i + 1, j + 1), me_roll)
            col.objects.link(ro)
            for k, v in dict(base, nodeId="belt", movable="true").items():
                ro[k] = v
            ro.parent = belt
            # 滚筒 mesh 顶点在局部原点 → 位置必须是**绝对世界坐标**（不要加 dx/dy/dz）
            ro.location = (CFG["x_start"] + off + CFG["roller_pitch"] * (j + 0.5),
                           0.0, r_top - r_d / 2.0)
            made["rollers"] += 1

    # ---- 6 清理临时 ----
    for o in list(tmpc.objects):
        if o.name != tgt.name:
            bpy.data.objects.remove(o, do_unlink=True)
    if tgt.name in bpy.data.objects:
        bpy.data.objects.remove(tgt, do_unlink=True)
    bpy.data.collections.remove(tmpc)

    # ---- 7 自检 ----
    bpy.context.view_layer.update()
    objs = [o for o in bpy.data.objects if (o.name == CODE or
            (o.parent and o.name != CODE and (o.parent.name == CODE or
             (o.parent.parent and o.parent.parent.name == CODE))))]
    tris = 0
    for o in objs:
        if o.type == 'MESH' and o.data:
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
    xs, ys, zs = [], [], []
    for o in objs:
        if o.type != 'MESH' or o.data is None:
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            xs.append(w.x); ys.append(w.y); zs.append(w.z)
    out["built"] = made
    out["report"] = {
        "objects": len(objs),
        "tris": tris,
        "unique_roller_mesh": len([m for m in bpy.data.meshes if m.name == "CONV002_roller_mesh"]),
        "bbox": [[round(min(xs), 3), round(max(xs), 3)],
                 [round(min(ys), 3), round(max(ys), 3)],
                 [round(min(zs), 3), round(max(zs), 3)]] if xs else None,
        "roller_len": roll_len,
        "n_roller_per_seg": n_roll,
    }
    out["status"] = "ok"
    return out


res = {"status": "?"}
try:
    purged = purge_old()
    res["purged"] = purged
    if APPLY:
        res.update(main())
    else:
        res["status"] = "dry-run"
except Exception:
    import traceback
    res["status"] = "error"
    res["traceback"] = traceback.format_exc()
print("CONV002>>" + json.dumps(res, ensure_ascii=False, default=str))
