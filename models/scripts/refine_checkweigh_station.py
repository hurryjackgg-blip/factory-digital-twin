# -*- coding: utf-8 -*-
"""CHECKWEIGH_001 在线检重秤精细化（去乐高感）。

2026-11-01 用户要求：对「减重（称重）部分」精细化建模，减少乐高感。

实测对象（活场景，Blender 5.2）：
- 根：CHECKWEIGH_001，x2.60~3.86 / y-0.48~-0.06 / z0~0.80；
- HMI 立柱：`metal_c9ced2` 内的 0.22×0.20×0.55 island，
  x3.24~3.46 / y-0.48~-0.28 / z0.745~1.295（纯方柱，本次原位重建）；
- 前封板：`metal_c9ced2` 内 1.08×0.004×0.30 薄板
  （y≈-0.08、z0.30~0.60），上面 3 条黑条在 `metal_1e2226`；
- 机架：`metal_b5c2c6`（上下板、导轨、托辊、地脚）；
- 称重台：scale_pan / scale_rail / scale_loadcell / scale_display；
- 剔除推杆：`reject_pusher` 空物体（静止位 y≈-0.05，运行时横移）；
- 废料盒：`painted_6f7780` + `reject_lid`（地面，x3.48~3.68）。

本脚本（幂等）：
1. 从 `metal_c9ced2` 删除旧方柱 + 旧前封板；
2. 从 `metal_1e2226` 删除 3 条旧黑条；
3. 重建 HMI：倒角箱体 + 前面板 + HMI 凸台 + 侧门（铰链/锁扣）+
   侧面百叶 + 顶盖/底法兰 + 地脚螺栓 + 电缆格兰 + 铭牌 + 灯座；
4. 重建前封板：外框 + 凹陷背板 + 9 条斜百叶 + 四角螺钉；
5. 机架：台面压边、导轨夹块/调节旋钮、支腿锁母、端面斜撑；
6. 剔除：推板橡胶面（随 reject_pusher 动画）、废料盒卷边/拉手/标牌；
7. 称重：称重传感器出线 + 格兰 + 显示表支架；
8. 全部新件 `CHECKWEIGH_001__detail_cw_*`，挂 CHECKWEIGH_001，
   带 deviceCode，与母体搭接 >1 mm（floating 自检用）。

不保存 .blend、不导出 GLB、不动 PRESS_001。
"""
import bpy
import bmesh
import math
from mathutils import Matrix, Vector

PREFIX = "CHECKWEIGH_001__detail_cw_"
PARENT = "CHECKWEIGH_001"
OBJ_STEEL = "CHECKWEIGH_001__metal_c9ced2"
OBJ_STEEL2 = "CHECKWEIGH_001__metal_b5c2c6"
OBJ_DARK = "CHECKWEIGH_001__metal_1e2226"
OBJ_PUSHER = "reject_pusher"

MAT_STEEL = "mat_c9ced2_0.85_0.28_1.00"
MAT_STEEL2 = "mat_b5c2c6_0.80_0.25_1.00"
MAT_DARK = "mat_16191c_0.30_0.55_1.00"
MAT_DARK2 = "mat_2c3136_0.45_0.45_1.00"
MAT_BLACK = "mat_1a1a1a_0.20_0.50_1.00"
MAT_RED = "mat_b92f3d_0.10_0.45_1.00"
MAT_YELLOW = "mat_e3b341_0.10_0.55_1.00"
MAT_WHITE = "mat_e9eae7_0.10_0.50_1.00"
MAT_RUBBER = "mat_1c1e20_0.05_0.72_1.00"
MAT_BLUE = "mat_2a5fa8_0.15_0.45_1.00"


def get_mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        raise RuntimeError(f"缺少材质 {name}")
    return m


# --------------------------------------------------------------------------
# bmesh 构建
# --------------------------------------------------------------------------
class Builder:
    def __init__(self):
        self.bm = bmesh.new()

    def box(self, lo, hi, bevel=0.0, segments=2):
        bm = self.bm
        ret = bmesh.ops.create_cube(bm, size=1.0)
        verts = ret["verts"]
        dx, dy, dz = hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]
        cx, cy, cz = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2
        m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((dx, dy, dz, 1.0))
        bmesh.ops.transform(bm, matrix=m, verts=verts)
        if bevel > 0.0:
            edges = set()
            for v in verts:
                for e in v.link_edges:
                    edges.add(e)
            bmesh.ops.bevel(bm, geom=list(edges), offset=bevel, segments=segments,
                            affect="EDGES", clamp_overlap=True, profile=0.5)
        return self

    def box_rotx(self, center, size, angle_deg, bevel=0.0, segments=2):
        bm = self.bm
        ret = bmesh.ops.create_cube(bm, size=1.0)
        verts = ret["verts"]
        m = (Matrix.Translation(center)
             @ Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
        bmesh.ops.transform(bm, matrix=m, verts=verts)
        r = (Matrix.Translation(center)
             @ Matrix.Rotation(math.radians(angle_deg), 4, "X")
             @ Matrix.Translation((-center[0], -center[1], -center[2])))
        bmesh.ops.transform(bm, matrix=r, verts=verts)
        if bevel > 0.0:
            edges = set()
            for v in verts:
                for e in v.link_edges:
                    edges.add(e)
            bmesh.ops.bevel(bm, geom=list(edges), offset=bevel, segments=segments,
                            affect="EDGES", clamp_overlap=True, profile=0.5)
        return self

    def cyl(self, center, radius, depth, axis="Z", segments=24):
        bm = self.bm
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                                    segments=segments, radius1=radius,
                                    radius2=radius, depth=depth)
        verts = ret["verts"]
        rot = Matrix.Identity(4)
        if axis == "X":
            rot = Matrix.Rotation(math.radians(90.0), 4, "Y")
        elif axis == "Y":
            rot = Matrix.Rotation(math.radians(90.0), 4, "X")
        bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ rot, verts=verts)
        return self

    def rod(self, p1, p2, radius, segments=12):
        bm = self.bm
        a, b = Vector(p1), Vector(p2)
        d = b - a
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                                    segments=segments, radius1=radius,
                                    radius2=radius, depth=d.length)
        verts = ret["verts"]
        quat = d.to_track_quat("Z", "Y")
        m = Matrix.Translation((a + b) / 2) @ quat.to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=m, verts=verts)
        return self


def finish(name, builder, mat_name, parent=PARENT):
    bm = builder.bm
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(get_mat(mat_name))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    par = bpy.data.objects[parent]
    ob.parent = par
    ob.matrix_parent_inverse = par.matrix_world.inverted()
    ob["deviceCode"] = PARENT
    return ob


# --------------------------------------------------------------------------
# 删除旧 island
# --------------------------------------------------------------------------
def _islands(bm):
    bm.faces.ensure_lookup_table()
    seen = set()
    out = []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack = [f]
        comp = []
        seen.add(f.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in seen:
                        seen.add(nf.index)
                        stack.append(nf)
        out.append(comp)
    return out


def _island_bbox(ob, comp):
    pts = [ob.matrix_world @ v.co for f in comp for v in f.verts]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def remove_islands(obj_name, matcher, label):
    ob = bpy.data.objects.get(obj_name)
    if ob is None:
        return 0
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    targets = []
    for comp in _islands(bm):
        mn, mx = _island_bbox(ob, comp)
        if matcher(mn, mx):
            targets.extend(comp)
    if targets:
        bmesh.ops.delete(bm, geom=targets, context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.to_mesh(ob.data)
        ob.data.update()
    bm.free()
    print(f"  removed islands from {obj_name} [{label}]: "
          f"{len(targets) // 6 if targets else 0}")
    return len(targets)


def cleanup():
    for ob in list(bpy.data.objects):
        if ob.name.startswith(PREFIX):
            bpy.data.objects.remove(ob, do_unlink=True)

    def is_tower(mn, mx):
        d = mx - mn
        c = (mn + mx) / 2
        return (abs(d.x - 0.220) < 0.01 and abs(d.y - 0.200) < 0.01
                and abs(d.z - 0.550) < 0.01
                and abs(c.x - 3.350) < 0.01 and abs(c.y + 0.380) < 0.01
                and abs(c.z - 1.020) < 0.01)

    def is_front_panel(mn, mx):
        d = mx - mn
        c = (mn + mx) / 2
        return (abs(d.x - 1.080) < 0.01 and d.y < 0.01
                and abs(d.z - 0.300) < 0.01
                and abs(c.x - 3.200) < 0.01 and abs(c.y + 0.080) < 0.01
                and abs(c.z - 0.450) < 0.01)

    def is_old_bar(mn, mx):
        d = mx - mn
        c = (mn + mx) / 2
        return (abs(d.x - 0.600) < 0.01 and d.y < 0.01 and d.z < 0.02
                and abs(c.x - 3.200) < 0.01 and abs(c.y + 0.0785) < 0.01
                and 0.37 < c.z < 0.51)

    remove_islands(OBJ_STEEL, is_tower, "old HMI column")
    remove_islands(OBJ_STEEL, is_front_panel, "old front guard")
    remove_islands(OBJ_DARK, is_old_bar, "old 3 slots")


# --------------------------------------------------------------------------
# 1. HMI 操作箱（原位重建，x3.24~3.46 / y-0.48~-0.28 / z0.745~1.295）
# --------------------------------------------------------------------------
def build_hmi():
    x0, x1 = 3.240, 3.460
    y0, y1 = -0.480, -0.280
    z0, z1 = 0.745, 1.295

    # 1.1 箱体（倒角 2.5 mm，四边留 3 mm 收口）
    b = Builder()
    b.box((x0 + 0.004, y0 + 0.003, z0 + 0.005),
          (x1 - 0.004, y1 - 0.003, z1 - 0.008),
          bevel=0.0025, segments=3)
    finish(PREFIX + "hmi_body", b, MAT_STEEL)

    # 1.2 底法兰（外挑 10 mm）+ 4 颗六角地脚螺栓
    b = Builder()
    b.box((x0 - 0.006, y0 - 0.007, z0), (x1 + 0.006, y1 + 0.007, z0 + 0.009),
          bevel=0.0015, segments=2)
    finish(PREFIX + "hmi_base_flange", b, MAT_STEEL2)

    b = Builder()
    for x in (x0 + 0.002, x1 - 0.002):
        for y in (y0 - 0.001, y1 + 0.001):
            b.cyl((x, y, z0 + 0.0080), 0.0042, 0.010, axis="Z", segments=6)
    finish(PREFIX + "hmi_base_bolts", b, MAT_STEEL)

    # 1.3 顶盖（外挑 6 mm，4 颗沉头螺钉）+ 灯座
    b = Builder()
    b.box((x0 - 0.004, y0 - 0.004, z1 - 0.008), (x1 + 0.004, y1 + 0.004, z1),
          bevel=0.0015, segments=2)
    finish(PREFIX + "hmi_top_cap", b, MAT_STEEL)

    b = Builder()
    for x in (x0 + 0.006, x1 - 0.006):
        for y in (y0 + 0.006, y1 - 0.006):
            b.cyl((x, y, z1), 0.0032, 0.004, axis="Z", segments=6)
    finish(PREFIX + "hmi_top_screws", b, MAT_STEEL2)

    b = Builder()
    b.cyl((3.350, -0.380, z1 + 0.0055), 0.022, 0.015, axis="Z", segments=24)
    finish(PREFIX + "hmi_beacon_base", b, MAT_DARK)

    # 1.4 前面板（下段，凸出 1.5 mm）+ 按钮图例 + 铭牌
    b = Builder()
    b.box((x0 + 0.012, y1 - 0.0045, 0.760), (x1 - 0.012, y1 + 0.0015, 1.078),
          bevel=0.0008, segments=2)
    finish(PREFIX + "hmi_front_panel", b, MAT_STEEL2)

    # 1.4b 前面板检修门：黑色门缝 + 门板（凸 2 mm）+ 2 铰链 + 锁扣
    b = Builder()
    b.box((x0 + 0.016, y1 + 0.0000, 0.764), (x1 - 0.016, y1 + 0.0030, 1.072),
          bevel=0.0004)
    finish(PREFIX + "hmi_front_gasket", b, MAT_DARK)

    b = Builder()
    b.box((x0 + 0.020, y1 + 0.0005, 0.768), (x1 - 0.020, y1 + 0.0040, 1.068),
          bevel=0.0008, segments=2)
    finish(PREFIX + "hmi_front_door", b, MAT_STEEL2)

    b = Builder()
    for z in (0.800, 1.030):
        b.cyl((x0 + 0.0225, y1 + 0.0045, z), 0.0042, 0.028, axis="Z",
              segments=16)
    finish(PREFIX + "hmi_front_hinges", b, MAT_STEEL)

    b = Builder()
    b.cyl((x1 - 0.026, y1 + 0.0046, 0.918), 0.0080, 0.006, axis="Y",
          segments=20)
    finish(PREFIX + "hmi_front_latch", b, MAT_STEEL)

    b = Builder()
    b.box((x1 - 0.0300, y1 + 0.0025, 0.916), (x1 - 0.0220, y1 + 0.0052, 0.920),
          bevel=0.0002)
    finish(PREFIX + "hmi_front_latch_slot", b, MAT_DARK)

    # 钥匙开关 + USB 口（填补门板空白，本体式凸起）
    b = Builder()
    b.cyl((3.300, y1 + 0.0055, 0.885), 0.0125, 0.007, axis="Y", segments=24)
    finish(PREFIX + "hmi_key_ring", b, MAT_STEEL)

    b = Builder()
    b.cyl((3.300, y1 + 0.0078, 0.885), 0.0085, 0.006, axis="Y", segments=20)
    finish(PREFIX + "hmi_key_barrel", b, MAT_DARK)

    b = Builder()
    b.box((3.2992, y1 + 0.0085, 0.8805), (3.3008, y1 + 0.0112, 0.8895),
          bevel=0.0001)
    finish(PREFIX + "hmi_key_slot", b, MAT_STEEL)

    b = Builder()
    b.box((3.380, y1 + 0.0025, 0.877), (3.406, y1 + 0.0060, 0.893),
          bevel=0.0004)
    finish(PREFIX + "hmi_usb_plate", b, MAT_STEEL)

    b = Builder()
    b.box((3.387, y1 + 0.0045, 0.8825), (3.399, y1 + 0.0066, 0.8875),
          bevel=0.0001)
    finish(PREFIX + "hmi_usb_slot", b, MAT_DARK)

    b = Builder()
    for xc in (3.280, 3.350, 3.420):
        b.box((xc - 0.010, y1 + 0.0025, 1.010), (xc + 0.010, y1 + 0.0052, 1.016),
              bevel=0.0002)
    finish(PREFIX + "hmi_button_legends", b, MAT_WHITE)

    b = Builder()
    b.box((3.285, y1 + 0.0025, 0.790), (3.415, y1 + 0.0060, 0.814),
          bevel=0.0005)
    finish(PREFIX + "hmi_nameplate", b, MAT_BLACK)

    b = Builder()
    b.box((3.292, y1 + 0.0040, 0.8025), (3.408, y1 + 0.0064, 0.8050),
          bevel=0.0002)
    finish(PREFIX + "hmi_nameplate_bar", b, MAT_STEEL2)

    # 1.5 HMI 凸台（包住原屏幕，四周 4 颗螺钉；屏幕前脸 -0.266，凸台前脸 -0.2665）
    b = Builder()
    b.box((x0 + 0.008, y1 - 0.0005, 1.082), (x1 - 0.008, y1 + 0.0135, 1.258),
          bevel=0.0030, segments=3)
    finish(PREFIX + "hmi_screen_boss", b, MAT_DARK2)

    b = Builder()
    for x in (3.256, 3.444):
        for z in (1.090, 1.250):
            b.cyl((x, y1 + 0.0142, z), 0.0032, 0.0035, axis="Y", segments=6)
    finish(PREFIX + "hmi_screen_screws", b, MAT_STEEL)

    # 1.5b 右下角红色侧按钮的安装底板（原按钮挂在旧立柱上）
    b = Builder()
    b.box((3.440, -0.2845, 1.022), (3.474, -0.2795, 1.058),
          bevel=0.0008, segments=2)
    finish(PREFIX + "hmi_side_button_pad", b, MAT_STEEL2)

    # 1.6 左侧检修门（黑色门缝 + 门板 + 2 铰链 + 锁扣）
    b = Builder()
    b.box((x0 + 0.0030, -0.470, 0.771), (x0 + 0.0055, -0.290, 1.116),
          bevel=0.0004)
    finish(PREFIX + "hmi_door_gasket", b, MAT_DARK)

    b = Builder()
    b.box((x0 - 0.0020, -0.466, 0.775), (x0 + 0.0045, -0.294, 1.112),
          bevel=0.0008, segments=2)
    finish(PREFIX + "hmi_door", b, MAT_STEEL)

    b = Builder()
    for z in (0.820, 1.060):
        b.cyl((x0 - 0.0025, -0.462, z), 0.0045, 0.030, axis="Z", segments=16)
    finish(PREFIX + "hmi_hinges", b, MAT_STEEL2)

    b = Builder()
    b.cyl((x0 - 0.0045, -0.300, 0.945), 0.0090, 0.010, axis="X", segments=20)
    finish(PREFIX + "hmi_latch", b, MAT_STEEL)

    b = Builder()
    b.box((x0 - 0.0105, -0.305, 0.943), (x0 - 0.0075, -0.295, 0.947),
          bevel=0.0002)
    finish(PREFIX + "hmi_latch_slot", b, MAT_DARK)

    # 1.7 右侧散热百叶（暗背板 + 5 条不锈钢叶片）
    b = Builder()
    b.box((x1 - 0.0005, -0.452, 0.790), (x1 + 0.0008, -0.318, 0.905),
          bevel=0.0003)
    finish(PREFIX + "hmi_vent_recess", b, MAT_DARK)

    b = Builder()
    for i in range(5):
        z = 0.796 + i * 0.024
        b.box((x1 + 0.0005, -0.452, z), (x1 + 0.0040, -0.318, z + 0.005),
              bevel=0.0004)
    finish(PREFIX + "hmi_vent_slats", b, MAT_STEEL)

    # 1.8 背部电缆格兰 ×2（对准原黑线出口 z0.900）
    b = Builder()
    for (x, z, r) in ((3.350, 0.900, 0.010), (3.300, 0.840, 0.008)):
        b.cyl((x, y0 - 0.0040, z), r, 0.016, axis="Y", segments=16)
    finish(PREFIX + "hmi_glands", b, MAT_BLACK)

    b = Builder()
    for (x, z, r) in ((3.350, 0.900, 0.014), (3.300, 0.840, 0.012)):
        b.cyl((x, y0 - 0.0010, z), r, 0.006, axis="Y", segments=6)
    finish(PREFIX + "hmi_gland_nuts", b, MAT_STEEL)

    # 1.9 背面检修盖板（避开下方电缆格兰）
    b = Builder()
    b.box((3.252, y0 - 0.0020, 0.960), (3.448, y0 + 0.0030, 1.210),
          bevel=0.0004)
    finish(PREFIX + "hmi_rear_gasket", b, MAT_DARK)

    b = Builder()
    b.box((3.256, y0 + 0.0015, 0.964), (3.444, y0 + 0.0035, 1.206),
          bevel=0.0008, segments=2)
    finish(PREFIX + "hmi_rear_panel", b, MAT_STEEL2)

    b = Builder()
    for x in (3.263, 3.437):
        for z in (0.971, 1.199):
            b.cyl((x, y0 + 0.0038, z), 0.0030, 0.004, axis="Y", segments=6)
    finish(PREFIX + "hmi_rear_screws", b, MAT_STEEL)


# --------------------------------------------------------------------------
# 2. 前封板（外框 + 凹背板 + 9 条斜百叶）
# --------------------------------------------------------------------------
def build_front_guard():
    xa, xb = 2.662, 3.738
    ya, yb = -0.0875, -0.0735
    za, zb = 0.298, 0.602

    b = Builder()
    # 外框四边
    b.box((xa, ya, zb - 0.014), (xb, yb, zb), bevel=0.0008, segments=2)
    b.box((xa, ya, za), (xb, yb, za + 0.014), bevel=0.0008, segments=2)
    b.box((xa, ya, za), (xa + 0.016, yb, zb), bevel=0.0008, segments=2)
    b.box((xb - 0.016, ya, za), (xb, yb, zb), bevel=0.0008, segments=2)
    # 四角沉头螺钉
    for x in (xa + 0.012, xb - 0.012):
        for z in (za + 0.008, zb - 0.008):
            b.cyl((x, yb - 0.002, z), 0.0045, 0.004, axis="Y", segments=6)
    finish(PREFIX + "guard_frame", b, MAT_STEEL2)

    # 平滑不锈钢边框（留出中央百叶窗，避免整片“散热器”感）
    wx0, wx1 = 2.840, 3.560
    wz0, wz1 = 0.345, 0.555
    b = Builder()
    b.box((xa + 0.016, -0.0815, wz1), (xb - 0.016, -0.0795, zb - 0.014),
          bevel=0.0006, segments=2)
    b.box((xa + 0.016, -0.0815, za + 0.014), (xb - 0.016, -0.0795, wz0),
          bevel=0.0006, segments=2)
    b.box((xa + 0.016, -0.0815, wz0), (wx0, -0.0795, wz1),
          bevel=0.0006, segments=2)
    b.box((wx1, -0.0815, wz0), (xb - 0.016, -0.0795, wz1),
          bevel=0.0006, segments=2)
    finish(PREFIX + "guard_panel", b, MAT_STEEL)

    b = Builder()
    b.box((wx0, -0.0825, wz0), (wx1, -0.0805, wz1), bevel=0.0003)
    finish(PREFIX + "guard_recess", b, MAT_DARK)

    b = Builder()
    # 10 条 30° 斜百叶，20.5 mm 间距
    for i in range(10):
        zc = wz0 + 0.011 + i * 0.0205
        b.box_rotx((3.200, -0.0810, zc), (0.712, 0.012, 0.011), 30.0,
                   bevel=0.0003)
    finish(PREFIX + "guard_louvers", b, MAT_STEEL)

    # 百叶窗压边（把窗口“框”起来）
    b = Builder()
    b.box((wx0 - 0.010, -0.0805, wz1), (wx1 + 0.010, -0.0735, wz1 + 0.010),
          bevel=0.0008, segments=2)
    b.box((wx0 - 0.010, -0.0805, wz0 - 0.010), (wx1 + 0.010, -0.0735, wz0),
          bevel=0.0008, segments=2)
    b.box((wx0 - 0.010, -0.0805, wz0), (wx0, -0.0735, wz1),
          bevel=0.0008, segments=2)
    b.box((wx1, -0.0805, wz0), (wx1 + 0.010, -0.0735, wz1),
          bevel=0.0008, segments=2)
    finish(PREFIX + "guard_bezel", b, MAT_STEEL2)

    # 中央竖分隔条，把百叶窗分成两扇（避免整条“散热器”观感）
    b = Builder()
    b.box((3.193, -0.0805, 0.350), (3.207, -0.0725, 0.560),
          bevel=0.0010, segments=2)
    finish(PREFIX + "guard_mullion", b, MAT_STEEL2)


# --------------------------------------------------------------------------
# 3. 机架细节
# --------------------------------------------------------------------------
def build_frame_details():
    # 3.1 台面四边压边（外挑 4 mm）
    b = Builder()
    b.box((2.670, -0.072, 0.735), (3.750, -0.056, 0.746), bevel=0.0015, segments=2)
    b.box((2.670, -0.344, 0.735), (3.750, -0.328, 0.746), bevel=0.0015, segments=2)
    b.box((2.664, -0.344, 0.735), (2.680, -0.056, 0.746), bevel=0.0015, segments=2)
    b.box((3.730, -0.344, 0.735), (3.746, -0.056, 0.746), bevel=0.0015, segments=2)
    finish(PREFIX + "deck_trim", b, MAT_STEEL2)

    # 3.2 导轨夹块 + 调节旋钮（前后各 3 组）
    b = Builder()
    for x in (2.840, 3.200, 3.560):
        # 前导轨 y-0.089~-0.071 / 后导轨 y-0.329~-0.311
        for y0, y1, knob_y in ((-0.096, -0.064, -0.058),
                               (-0.336, -0.304, -0.342)):
            b.box((x - 0.012, y0, 0.732), (x + 0.012, y1, 0.756),
                  bevel=0.0010, segments=2)
            # 旋钮连杆 + 滚花头
            b.cyl((x, (y1 + knob_y) / 2 if y1 > knob_y else (y0 + knob_y) / 2,
                   0.752), 0.0030, abs(knob_y - (y1 if y1 > knob_y else y0)),
                  axis="Y", segments=10)
            b.cyl((x, knob_y, 0.752), 0.0068, 0.008, axis="Y", segments=16)
    finish(PREFIX + "rail_clamps", b, MAT_STEEL2)

    # 3.3 支腿锁母 + 垫圈
    b = Builder()
    for x in (2.680, 3.740):
        for y in (-0.080, -0.320):
            b.cyl((x, y, 0.022), 0.026, 0.002, axis="Z", segments=16)
            b.cyl((x, y, 0.030), 0.023, 0.012, axis="Z", segments=6)
    finish(PREFIX + "leg_locknuts", b, MAT_STEEL2)

    # 3.3b 支腿与横梁交接处的六角螺栓（前后各 8 颗）
    b = Builder()
    for x in (2.680, 3.740):
        for y, depth in ((-0.060, 0.008), (-0.340, 0.008)):
            for z in (0.250, 0.700):
                b.cyl((x, y, z), 0.0055, depth, axis="Y", segments=6)
    finish(PREFIX + "leg_joint_bolts", b, MAT_STEEL2)

    # 3.4 两端斜撑（消除端面空框的乐高感）
    b = Builder()
    for x in (2.683, 3.737):
        b.rod((x, -0.303, 0.310), (x, -0.097, 0.650), 0.0060, segments=12)
        # 端部压板
        b.box((x - 0.014, -0.315, 0.296), (x + 0.014, -0.291, 0.324),
              bevel=0.0010, segments=2)
        b.box((x - 0.014, -0.109, 0.636), (x + 0.014, -0.085, 0.664),
              bevel=0.0010, segments=2)
    finish(PREFIX + "end_braces", b, MAT_STEEL2)

    # 3.5 机架内气源处理件（背面，装在背导轨下方）
    b = Builder()
    b.box((3.360, -0.330, 0.400), (3.420, -0.298, 0.700),
          bevel=0.0010, segments=2)
    finish(PREFIX + "air_bracket", b, MAT_STEEL2)

    b = Builder()
    # 过滤杯 + 调压旋钮 + 两只电磁阀
    b.cyl((3.390, -0.300, 0.455), 0.018, 0.062, axis="Z", segments=20)
    b.cyl((3.390, -0.300, 0.505), 0.012, 0.020, axis="Z", segments=16)
    b.box((3.372, -0.318, 0.545), (3.408, -0.298, 0.575), bevel=0.0008)
    b.box((3.372, -0.318, 0.585), (3.408, -0.298, 0.615), bevel=0.0008)
    finish(PREFIX + "air_prep", b, MAT_DARK2)

    b = Builder()
    b.cyl((3.390, -0.300, 0.415), 0.016, 0.020, axis="Z", segments=20)
    finish(PREFIX + "air_bowl", b, MAT_WHITE)


# --------------------------------------------------------------------------
# 4. 剔除机构 + 废料盒
# --------------------------------------------------------------------------
def build_reject():
    # 4.1 推板橡胶面（挂在 reject_pusher 下，随动画横移；搭接 2 mm）
    b = Builder()
    b.box((3.541, -0.098, 0.688), (3.619, -0.088, 0.772),
          bevel=0.0015, segments=2)
    finish(PREFIX + "pusher_rubber", b, MAT_RUBBER, parent=OBJ_PUSHER)

    # 4.2 废料盒卷边
    b = Builder()
    b.box((3.474, -0.384, 0.166), (3.686, -0.370, 0.178), bevel=0.0008, segments=2)
    b.box((3.474, -0.530, 0.166), (3.686, -0.516, 0.178), bevel=0.0008, segments=2)
    b.box((3.474, -0.530, 0.166), (3.486, -0.370, 0.178), bevel=0.0008, segments=2)
    b.box((3.674, -0.530, 0.166), (3.686, -0.370, 0.178), bevel=0.0008, segments=2)
    finish(PREFIX + "bin_rim", b, MAT_STEEL2)

    # 4.3 废料盒拉手 + 标牌
    b = Builder()
    b.cyl((3.530, -0.374, 0.105), 0.0040, 0.016, axis="Y", segments=12)
    b.cyl((3.630, -0.374, 0.105), 0.0040, 0.016, axis="Y", segments=12)
    b.cyl((3.580, -0.364, 0.105), 0.0045, 0.100, axis="X", segments=14)
    finish(PREFIX + "bin_handle", b, MAT_STEEL)

    b = Builder()
    b.box((3.545, -0.3820, 0.058), (3.615, -0.3775, 0.088), bevel=0.0004)
    finish(PREFIX + "bin_label", b, MAT_BLACK)

    b = Builder()
    b.box((3.551, -0.3790, 0.074), (3.609, -0.3771, 0.078), bevel=0.0002)
    finish(PREFIX + "bin_label_bar", b, MAT_YELLOW)


# --------------------------------------------------------------------------
# 5. 称重显示表 + 出线
# --------------------------------------------------------------------------
def build_scale_details():
    # 5.1 显示表支架（从台面伸到表底）
    b = Builder()
    b.box((3.120, -0.346, 0.735), (3.132, -0.334, 0.790),
          bevel=0.0008, segments=2)
    b.box((3.108, -0.372, 0.748), (3.144, -0.336, 0.758),
          bevel=0.0008, segments=2)
    finish(PREFIX + "scale_bracket", b, MAT_STEEL2)

    # 5.2 传感器出线 + 格兰
    b = Builder()
    b.cyl((3.140, -0.250, 0.722), 0.0040, 0.050, axis="Z", segments=12)
    finish(PREFIX + "scale_cable", b, MAT_BLACK)

    b = Builder()
    b.cyl((3.140, -0.250, 0.742), 0.0075, 0.008, axis="Z", segments=16)
    finish(PREFIX + "scale_gland", b, MAT_STEEL)

    # 5.3 称重台前端黄色挡边加倒角压条（现有 scale_rail 是薄片）
    b = Builder()
    for y in (-0.2745, -0.1275):
        b.box((3.079, y, 0.746), (3.181, y + 0.005, 0.762),
              bevel=0.0012, segments=2)
    finish(PREFIX + "scale_rail_caps", b, MAT_YELLOW)


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def build():
    root = bpy.data.objects.get(PARENT)
    if root is None:
        raise RuntimeError("CHECKWEIGH_001 根空物体不存在")

    print("== CHECKWEIGH 精细化 ==")
    cleanup()
    build_hmi()
    build_front_guard()
    build_frame_details()
    build_reject()
    build_scale_details()

    n = len([o for o in bpy.data.objects if o.name.startswith(PREFIX)])
    print(f"  新建详情对象：{n}")
    total = len(bpy.data.objects)
    meshes = len([o for o in bpy.data.objects if o.type == "MESH"])
    print(f"  场景对象：{total} / mesh {meshes}")


build()
