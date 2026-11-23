# -*- coding: utf-8 -*-
"""建 CONVEYOR_001 · 绿色皮带主线（参考视频 BV1MPWR6aEZB 复刻，第 ② 步）

幂等：先删同名旧对象/集合再重建。APPLY=False 只打印将要建什么。

坐标：Blender 世界坐标，x = 输送方向（西→东），y = 横向，z = 高度（米）。
中心线 y = 0，带面顶 z = 0.80，x −5.00 … +8.60（13.60 m，5 段 × 2.64 + 4 缝 × 0.10）。

对象树（全部挂在根空物体 CONVEYOR_001 下，均带 deviceCode extras）：
  CONVEYOR_001 (EMPTY)          deviceType = conveyor_line
    belt           带面 5 段 + 接缝压线            <- 可动节点 belt
    frame          侧板/护栏/支腿/地脚/光电门架   （静态合并）
    pulley_drive   驱动滚筒（东端）
    pulley_idle    从动滚筒（西端）
    stopper_01..03 EMPTY，枢轴在气缸底（世界 z 0.78），子件 stopper_0X_blade 可竖直升
    sensor_head_01..08  光电头（发光反馈，独立对象）
    status_light   三色塔灯

局部坐标约定：
  - 静态件（belt/frame）顶点直接写世界坐标，对象 matrix = 单位阵。
  - 可动件（stopper）对象原点 = 枢轴世界点，顶点为相对枢轴的局部坐标。
"""
import bpy, bmesh, math, json, os
from mathutils import Matrix, Vector

# ------------------------------------------------------------------ 参数
CFG = {
    "x0": -5.00, "x1": 8.60,
    "n_seg": 5, "seg_gap": 0.02,    # 段间缝 20 mm（原来 100 mm 视觉上会把带面切断）
    "belt_w": 0.30,          # 带面宽
    "frame_w": 0.45,         # 机架外宽
    "belt_top": 0.80,        # 带面顶标高
    "belt_th": 0.02,         # 带厚
    "side_h": 0.12,          # 侧板高（带面以下）
    "side_t": 0.020,
    "rail_h": 0.040,         # 护栏高（带面以上）
    "rail_t": 0.018,
    "leg_sq": 0.06,          # 支腿方管
    "leg_h": 0.66,           # 支腿上端标高
    "leg_y": 0.18,
    "n_leg": 12,
    "roller_r": 0.060,       # 滚筒半径（顶面 = 带面 0.80）
    "roller_len": 0.30,
    "roller_seg": 24,
    "stopper_x": [-4.60, 2.00, 6.60],
    "sensor_x": [-4.30, -2.60, -0.60, 1.40, 3.40, 5.40, 7.40, 8.40],
    "sensor_h": 1.05,
    "sensor_y": 0.28,
    "light_x": -4.85, "light_y": 0.34,
    "seam_pitch": 0.80,
}
APPLY = True
COL_NAME = "LINE01 | 复刻流水线"
CODE = "CONVEYOR_001"

# 材质索引
M_BELT, M_FRAME, M_ALU, M_STEEL, M_DARK, M_LED_G, M_LED_Y, M_LED_R = range(8)


def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex2lin(h):
    h = h.lstrip("#")
    return tuple(srgb2lin(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))


def make_mat(name, hexcol, metallic=0.0, rough=0.5, emit=None):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = None
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            bsdf = n
            break
    r, g, b = hex2lin(hexcol)
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = rough
        if emit is not None:
            bsdf.inputs["Emission Color"].default_value = (r, g, b, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (r, g, b, 1.0)   # Workbench MATERIAL 色
    m.metallic = metallic
    m.roughness = rough
    return m


# ------------------------------------------------------------------ bmesh 几何
def _tag(new_faces, mat):
    for f in new_faces:
        f.material_index = mat


def faces_of(ret):
    fs = set()
    for v in ret.get("verts", []):
        fs.update(v.link_faces)
    return fs


def box(bm, center, size, mat=M_FRAME, rot=None):
    m = Matrix.Translation(Vector(center))
    if rot is not None:
        m = m @ rot
    m = m @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    _tag(faces_of(ret), mat)


def cyl(bm, center, radius, depth, mat=M_STEEL, axis='Z', segments=20, radius2=None):
    rot = Matrix.Identity(4)
    if axis == 'Y':
        rot = Matrix.Rotation(math.radians(90.0), 4, 'X')
    elif axis == 'X':
        rot = Matrix.Rotation(math.radians(90.0), 4, 'Y')
    m = Matrix.Translation(Vector(center)) @ rot
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                                radius1=radius, radius2=(radius if radius2 is None else radius2),
                                depth=depth, matrix=m)
    _tag(faces_of(ret), mat)


def mid_of(c):
    return (c["x0"] + c["x1"]) / 2.0


def new_mesh_obj(name, bm, mats, coll, props):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    for k, v in props.items():
        o[k] = v
    return o


# ------------------------------------------------------------------ 清理
def purge_old():
    """按 deviceCode 自定义属性收全（比按名字猜父子链可靠：子件的父级可能已被先删掉）。"""
    olds = []
    seen = set()
    for o in list(bpy.data.objects):
        if o.name in seen:
            continue
        try:
            if o.get("deviceCode") == CODE:
                olds.append(o)
                seen.add(o.name)
        except Exception:
            pass
    root = bpy.data.objects.get(CODE)
    if root is not None and root.name not in seen:
        olds.append(root)
        seen.add(root.name)
    col = bpy.data.collections.get(COL_NAME)
    if col is not None:
        for o in list(col.objects):
            if o.name not in seen:
                olds.append(o)
                seen.add(o.name)
    if not olds:
        return []
    names = [o.name for o in olds]
    meshes = set()
    for o in olds:
        if o.type == 'MESH' and o.data:
            meshes.add(o.data)
    for o in olds:
        bpy.data.objects.remove(o, do_unlink=True)
    for me in meshes:
        if me.users == 0:
            bpy.data.meshes.remove(me)
    if col is not None and len(col.objects) == 0:
        bpy.data.collections.remove(col)
        col = None
    return names


# ------------------------------------------------------------------ 建
def build():
    c = CFG
    scn = bpy.context.scene
    total = c["x1"] - c["x0"]
    seg_len = (total - (c["n_seg"] - 1) * c["seg_gap"]) / c["n_seg"]

    mats = [
        make_mat("CONV · 绿色皮带", "#09CF13", 0.0, 0.50),
        make_mat("CONV · 机架灰", "#767687", 0.25, 0.55),
        make_mat("CONV · 铝型材", "#B9BCC2", 0.80, 0.35),
        make_mat("CONV · 深灰钢", "#4A4A4A", 0.65, 0.45),
        make_mat("CONV · 深灰胶", "#232323", 0.0, 0.75),
        make_mat("CONV · 信号绿", "#22C55E", 0.0, 0.35, emit=2.5),
        make_mat("CONV · 信号黄", "#F5C518", 0.0, 0.35, emit=2.5),
        make_mat("CONV · 信号红", "#E11D48", 0.0, 0.35, emit=2.5),
    ]

    col = bpy.data.collections.get(COL_NAME)
    if col is None:
        col = bpy.data.collections.new(COL_NAME)
        scn.collection.children.link(col)

    root = bpy.data.objects.new(CODE, None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.6
    col.objects.link(root)
    root["deviceCode"] = CODE
    root["deviceType"] = "conveyor_line"
    root["modelSource"] = "procedural · 复刻 BV1MPWR6aEZB"
    base = {"deviceCode": CODE}

    belt_top = c["belt_top"]
    belt_bot = belt_top - c["belt_th"]
    hw_frame = c["frame_w"] / 2.0
    hw_belt = c["belt_w"] / 2.0

    # ---------------- belt：带面 5 段 + 接缝压线 ----------------
    bm = bmesh.new()
    seg_starts = []
    for i in range(c["n_seg"]):
        sx = c["x0"] + i * (seg_len + c["seg_gap"])
        seg_starts.append(sx)
        box(bm, (sx + seg_len / 2, 0.0, (belt_top + belt_bot) / 2),
            (seg_len, c["belt_w"], c["belt_th"]), M_BELT)
        # 段端包边（深灰），让接缝有层次
        box(bm, (sx + 0.008, 0.0, (belt_top + belt_bot) / 2),
            (0.016, c["belt_w"] + 0.004, c["belt_th"] + 0.002), M_DARK)
        box(bm, (sx + seg_len - 0.008, 0.0, (belt_top + belt_bot) / 2),
            (0.016, c["belt_w"] + 0.004, c["belt_th"] + 0.002), M_DARK)
    # 接缝压线：每 0.80 m 一条暗线（贴带面，宽 0.02）
    n_seam = int(total // c["seam_pitch"])
    for k in range(1, n_seam + 1):
        x = c["x0"] + k * c["seam_pitch"]
        if x > c["x1"] - 0.05:
            break
        box(bm, (x, 0.0, belt_top + 0.0006), (0.020, c["belt_w"], 0.0012), M_DARK)
    belt = new_mesh_obj("belt", bm, mats, col, dict(base, nodeId="belt", movable="true"))
    belt.parent = root

    # ---------------- frame：侧板 + 护栏 + 支腿 + 地脚 + 横撑 + 光电门架 ----------------
    bm = bmesh.new()
    # 侧板与护栏通长（只有带面分段，机架是连续的，否则缝处会露出阶梯）
    for sy in (-1, 1):
        y = sy * (hw_frame - c["side_t"] / 2)
        box(bm, (mid_of(c), y, belt_bot - c["side_h"] / 2),
            (c["x1"] - c["x0"], c["side_t"], c["side_h"]), M_FRAME)
        box(bm, (mid_of(c), y + sy * (c["side_t"] / 2 + 0.004), belt_bot - 0.035),
            (c["x1"] - c["x0"], 0.008, 0.014), M_ALU)
        box(bm, (mid_of(c), y + sy * (c["side_t"] / 2 + 0.004), belt_bot - 0.095),
            (c["x1"] - c["x0"], 0.008, 0.014), M_ALU)
        box(bm, (mid_of(c), y, belt_top + c["rail_h"] / 2),
            (c["x1"] - c["x0"], c["rail_t"], c["rail_h"]), M_ALU)
    # 端头封板
    for xe in (c["x0"], c["x1"]):
        box(bm, (xe + (0.01 if xe == c["x0"] else -0.01), 0.0, belt_bot - c["side_h"] / 2),
            (0.020, c["frame_w"], c["side_h"]), M_DARK)
    # 段内加强横梁 + 段间连接板
    for i in range(c["n_seg"]):
        sx = c["x0"] + i * (seg_len + c["seg_gap"])
        cx = sx + seg_len / 2
        box(bm, (cx, 0.0, belt_bot - c["side_h"] + 0.012),
            (seg_len - 0.05, c["frame_w"] - 0.03, 0.020), M_FRAME)
        if i < c["n_seg"] - 1:
            box(bm, (sx + seg_len + c["seg_gap"] / 2, 0.0, belt_bot - c["side_h"] / 2),
                (c["seg_gap"], c["frame_w"] - 0.02, c["side_h"] * 0.8), M_DARK)

    # 支腿 12 组（每组 2 根 + 横撑 + 地脚）
    legs = []
    span = c["x1"] - c["x0"] - 0.70
    for k in range(c["n_leg"]):
        x = c["x0"] + 0.35 + span * k / (c["n_leg"] - 1)
        legs.append(x)
        for sy in (-1, 1):
            y = sy * c["leg_y"]
            box(bm, (x, y, c["leg_h"] / 2), (c["leg_sq"], c["leg_sq"], c["leg_h"]), M_STEEL)
            # 地脚：螺杆 + 底盘
            cyl(bm, (x, y, 0.014), 0.045, 0.028, M_STEEL, axis='Z', segments=16)
            cyl(bm, (x, y, 0.042), 0.009, 0.056, M_ALU, axis='Z', segments=12)
        # 两腿之间横撑（下层）
        box(bm, (x, 0.0, 0.20), (0.040, c["leg_y"] * 2, 0.040), M_STEEL)
        # 腿顶与机架的托板
        box(bm, (x, 0.0, c["leg_h"] + 0.008), (0.070, c["frame_w"] - 0.02, 0.016), M_STEEL)

    # 光电门架（两根细立柱 + 顶部横梁 + 光电头吊杆）
    for x in c["sensor_x"]:
        for sy in (-1, 1):
            cyl(bm, (x, sy * c["sensor_y"], c["sensor_h"] / 2), 0.008, c["sensor_h"], M_ALU, segments=12)
            box(bm, (x, sy * c["sensor_y"], 0.012), (0.070, 0.070, 0.024), M_STEEL)
            # 立柱 → 横梁的角码
            box(bm, (x, sy * (c["sensor_y"] - 0.020), c["sensor_h"] - 0.012),
                (0.024, 0.045, 0.024), M_STEEL)
        box(bm, (x, 0.0, c["sensor_h"]), (0.020, c["sensor_y"] * 2, 0.020), M_ALU)
        # 横梁 → 两个光电头的吊杆（否则光电头悬空）
        for sy in (-1, 1):
            box(bm, (x, sy * 0.10, c["sensor_h"] - 0.028), (0.010, 0.010, 0.056), M_ALU)

    # 电缆桥架（贴着机架南侧外沿，通长一条）+ 每个支腿一个托臂
    cb_y = -(hw_frame + 0.020)
    mid_x = (c["x0"] + c["x1"]) / 2
    box(bm, (mid_x, cb_y, 0.440), (total - 0.10, 0.080, 0.050), M_FRAME)
    box(bm, (mid_x, cb_y, 0.470), (total - 0.10, 0.090, 0.010), M_ALU)
    for x in legs:
        box(bm, (x, -(hw_frame + 0.012), 0.440), (0.030, 0.060, 0.030), M_STEEL)

    frame = new_mesh_obj("frame", bm, mats, col, dict(base, nodeId="frame", movable="false"))
    frame.parent = root

    # ---------------- 滚筒（pulley_drive / pulley_idle） ----------------
    rollers = {}
    for nm, x in (("pulley_drive", c["x1"] - 0.12), ("pulley_idle", c["x0"] + 0.12)):
        bm = bmesh.new()
        z = belt_top - c["roller_r"]          # 滚筒顶面 = 带面
        cyl(bm, (0.0, 0.0, 0.0), c["roller_r"], c["roller_len"], M_STEEL,
            axis='Y', segments=c["roller_seg"])
        cyl(bm, (0.0, 0.0, 0.0), c["roller_r"] * 0.28, c["roller_len"] + 0.02, M_ALU,
            axis='Y', segments=12)             # 轴头
        o = new_mesh_obj(nm, bm, mats, col, dict(base, nodeId=nm, movable="true"))
        o.parent = root
        o.location = (x, 0.0, z)               # 顶点是局部（轴心）
        rollers[nm] = o

    # ---------------- 挡停（3 组，可升降） ----------------
    stoppers = []
    for i, x in enumerate(c["stopper_x"], start=1):
        nm = "stopper_%02d" % i
        # 枢轴 = 气缸底部安装面
        pivot_z = belt_bot - 0.02
        seg = bpy.data.objects.new(nm, None)
        seg.empty_display_type = 'PLAIN_AXES'
        seg.empty_display_size = 0.12
        col.objects.link(seg)
        for k, v in dict(base, nodeId=nm, movable="true").items():
            seg[k] = v
        seg.parent = root
        seg.location = (x, 0.0, pivot_z)
        # 局部坐标：z 0 = 枢轴面，向上为带面方向
        bm = bmesh.new()
        dz = belt_top - pivot_z            # 到带面的距离
        # 气缸体（固定部分也放这里，跟着动不影响外观）
        cyl(bm, (0.0, 0.0, dz - 0.09), 0.016, 0.18, M_ALU, segments=16)
        box(bm, (0.0, 0.0, dz - 0.005), (0.060, 0.060, 0.014), M_STEEL)
        # 挡板（升起时高于带面 0.11，横向跨带 0.20 才挡得住 Ø85 的件）
        box(bm, (0.0, 0.0, dz + 0.050), (0.030, 0.200, 0.100), M_DARK)
        box(bm, (0.0, 0.0, dz + 0.112), (0.040, 0.210, 0.014), M_STEEL)
        blade = new_mesh_obj(nm + "_blade", bm, mats, col, dict(base, nodeId=nm + "_blade", movable="true"))
        blade.parent = seg
        stoppers.append((seg, blade))

    # ---------------- 光电头（8 个，独立可发光） ----------------
    heads = []
    for i, x in enumerate(c["sensor_x"], start=1):
        nm = "sensor_head_%02d" % i
        bm = bmesh.new()
        cyl(bm, (0.0, 0.0, 0.0), 0.016, 0.052, M_DARK, segments=14)
        cyl(bm, (0.0, 0.0, -0.030), 0.011, 0.012, M_LED_G, segments=14)  # 发光面朝下
        o = new_mesh_obj(nm, bm, mats, col, dict(base, nodeId=nm, movable="false",
                                                 signal="ok"))
        o.parent = root
        o.location = (x, 0.10, c["sensor_h"] - 0.030)
        heads.append(o)
        # 另一侧对称的光电头（对射）
        nm2 = nm + "b"
        bm2 = bmesh.new()
        cyl(bm2, (0.0, 0.0, 0.0), 0.016, 0.052, M_DARK, segments=14)
        cyl(bm2, (0.0, 0.0, -0.030), 0.011, 0.012, M_LED_G, segments=14)
        o2 = new_mesh_obj(nm2, bm2, mats, col, dict(base, nodeId=nm2, movable="false", signal="ok"))
        o2.parent = root
        o2.location = (x, -0.10, c["sensor_h"] - 0.030)
        heads.append(o2)

    # ---------------- 塔灯 ----------------
    bm = bmesh.new()
    cyl(bm, (0.0, 0.0, 0.012), 0.030, 0.024, M_DARK, segments=16)
    cyl(bm, (0.0, 0.0, 0.070), 0.026, 0.092, M_STEEL, segments=16)
    cyl(bm, (0.0, 0.0, 0.128), 0.024, 0.026, M_LED_R, segments=16)
    cyl(bm, (0.0, 0.0, 0.160), 0.024, 0.026, M_LED_Y, segments=16)
    cyl(bm, (0.0, 0.0, 0.192), 0.024, 0.026, M_LED_G, segments=16)
    cyl(bm, (0.0, 0.0, 0.212), 0.026, 0.014, M_DARK, segments=16)
    light = new_mesh_obj("status_light", bm, mats, col, dict(base, nodeId="status_light",
                                                            movable="false", signal="run"))
    light.parent = root
    light.location = (c["light_x"], c["light_y"], belt_top + c["rail_h"])
    # 灯杆落地（原来是悬空短杆，会"穿"在带面高度上）
    bm = bmesh.new()
    pole_h = 0.34 + belt_top + c["rail_h"]        # 从地面到灯座
    cyl(bm, (0.0, 0.0, 0.012), 0.055, 0.024, M_STEEL, segments=16)
    cyl(bm, (0.0, 0.0, pole_h / 2), 0.013, pole_h, M_ALU, segments=12)
    box(bm, (0.0, 0.0, pole_h - 0.02), (0.036, 0.036, 0.040), M_STEEL)
    pole = new_mesh_obj("status_light_pole", bm, mats, col, dict(base, nodeId="status_light_pole",
                                                                movable="false"))
    pole.parent = root
    pole.location = (c["light_x"], c["light_y"], 0.0)

    return {
        "seg_len": round(seg_len, 4),
        "seg_starts": [round(v, 3) for v in seg_starts],
        "legs": [round(v, 3) for v in legs],
        "n_objects": len(col.objects),
    }


def report():
    bpy.context.view_layer.update()   # 不刷新的话 matrix_world 是旧的，bbox 会算出假数字
    scn = bpy.context.scene
    objs = [o for o in scn.objects if o.name == CODE or (o.parent and o.name != CODE
            and (o.parent.name == CODE or (o.parent.parent and o.parent.parent.name == CODE)))]
    tris = 0
    meshes = 0
    for o in objs:
        if o.type == 'MESH' and o.data:
            meshes += 1
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
    # 世界 bbox（沿皮带）
    xs, ys, zs = [], [], []
    for o in objs:
        if o.type != 'MESH' or o.data is None:
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            xs.append(w.x); ys.append(w.y); zs.append(w.z)
    bbox = None
    if xs:
        bbox = [[round(min(xs), 3), round(max(xs), 3)],
                [round(min(ys), 3), round(max(ys), 3)],
                [round(min(zs), 3), round(max(zs), 3)]]
    # 带面顶：取 belt 的最高点
    belt = bpy.data.objects.get("belt")
    belt_top = None
    if belt and belt.data:
        belt_top = round(max((belt.matrix_world @ v.co).z for v in belt.data.vertices), 4)
    return {"objects": len(objs), "meshes": meshes, "tris": tris, "bbox": bbox,
            "belt_top_z": belt_top}


if __name__ == "__main__" or True:
    out = {}
    try:
        removed = purge_old()
        out["purged"] = removed
        if APPLY:
            out["built"] = build()
            out["report"] = report()
            out["status"] = "ok"
        else:
            out["status"] = "dry-run"
    except Exception:
        import traceback
        out["status"] = "error"
        out["traceback"] = traceback.format_exc()
    print("CONVEYOR001>>" + json.dumps(out, ensure_ascii=False, default=str))
