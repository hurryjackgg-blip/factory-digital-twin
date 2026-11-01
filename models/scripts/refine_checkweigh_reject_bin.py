# -*- coding: utf-8 -*-
"""CHECKWEIGH_001 剔除废料盒精细化（去乐高感）。

2026-11-01 用户红箭头指向检重秤地面废料盒：
- 盒体 `CHECKWEIGH_001__painted_6f7780`（3 mm 壁开口盒，x3.48~3.68 /
  y-0.52~-0.38 / z0~0.18）；
- 盒盖 `CHECKWEIGH_001__reject_lid`（6 面，铰链 y=-0.525、z0.181，
  f22~30 开、f52~60 关，动画在物体上）；
- 上一轮已加：`detail_cw_bin_rim` / `_handle` / `_label`。

本脚本（幂等）：
1. 删除重复的 `DEMO_bin_lid` + `DEMO_bin_lid_root`（与上一版盒盖同位置，
   60~76 帧无产品仍开盖，属遗留重复）；
2. 新建静态件 `CHECKWEIGH_001__detail_bin_*`：
   4 根角柱、底橡胶包边、2 组压盖扳手、2 副铰链座/铰链轴、
   正面 2 根竖向加强筋、拉手安装座；
3. 新建随盖件（父级 = `reject_lid`，matrix_parent_inverse 用 f1 静止矩阵）：
   盖板加强面板 + 4 颗螺钉、U 形拉手、盖内橡胶密封条；
4. 不合并不改动原盒体/原盖网格，不动 `reject_pusher`、不动 PRESS_001。

不保存 .blend、不导出 GLB。
"""
import bpy
import bmesh
import math
from mathutils import Matrix, Vector

PREFIX = "CHECKWEIGH_001__detail_bin_"
PARENT = "CHECKWEIGH_001"
LID = "CHECKWEIGH_001__reject_lid"

MAT_STEEL = "mat_c9ced2_0.85_0.28_1.00"
MAT_STEEL2 = "mat_b5c2c6_0.80_0.25_1.00"
MAT_DARK = "mat_16191c_0.30_0.55_1.00"
MAT_DARK2 = "mat_2c3136_0.45_0.45_1.00"
MAT_RUBBER = "mat_1c1e20_0.05_0.72_1.00"
MAT_YELLOW = "mat_e3b341_0.10_0.55_1.00"
MAT_BLACK = "mat_1a1a1a_0.20_0.50_1.00"


def get_mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        raise RuntimeError(f"缺少材质 {name}")
    return m


class Builder:
    def __init__(self):
        self.bm = bmesh.new()

    def box(self, lo, hi, bevel=0.0, segments=2):
        bm = self.bm
        ret = bmesh.ops.create_cube(bm, size=1.0)
        verts = ret["verts"]
        dx, dy, dz = hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]
        c = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2)
        m = Matrix.Translation(c) @ Matrix.Diagonal((dx, dy, dz, 1.0))
        bmesh.ops.transform(bm, matrix=m, verts=verts)
        if bevel > 0.0:
            edges = set()
            for v in verts:
                for e in v.link_edges:
                    edges.add(e)
            bmesh.ops.bevel(bm, geom=list(edges), offset=bevel,
                            segments=segments, affect="EDGES",
                            clamp_overlap=True, profile=0.5)
        return self

    def cyl(self, center, radius, depth, axis="Z", segments=16):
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


def cleanup():
    for ob in list(bpy.data.objects):
        if ob.name.startswith(PREFIX):
            bpy.data.objects.remove(ob, do_unlink=True)


def remove_duplicate_demo_lid():
    """删除 animate_packaging.py 遗留的重复盒盖（与 reject_lid 同位置）。"""
    removed = []
    for nm in ("DEMO_bin_lid", "DEMO_bin_lid_root"):
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            removed.append(nm)
            bpy.data.objects.remove(ob, do_unlink=True)
    print("  removed duplicate demo lid:", removed if removed else "none")


# --------------------------------------------------------------------------
# 静态件
# --------------------------------------------------------------------------
def build_static():
    # 1. 四角角柱（0.012×0.012，z0.006~0.174）
    b = Builder()
    for x in (3.480, 3.680):
        for y in (-0.520, -0.380):
            b.box((x - 0.006, y - 0.006, 0.006),
                  (x + 0.006, y + 0.006, 0.174),
                  bevel=0.0010, segments=2)
    finish(PREFIX + "corner_posts", b, MAT_STEEL2)

    # 2. 底部橡胶包边（0.014 高，外挑 2 mm）
    b = Builder()
    b.box((3.474, -0.384, 0.002), (3.686, -0.378, 0.016), bevel=0.0008)
    b.box((3.474, -0.522, 0.002), (3.686, -0.516, 0.016), bevel=0.0008)
    b.box((3.474, -0.522, 0.002), (3.480, -0.378, 0.016), bevel=0.0008)
    b.box((3.680, -0.522, 0.002), (3.686, -0.378, 0.016), bevel=0.0008)
    finish(PREFIX + "base_band", b, MAT_RUBBER)

    # 3. 正面两根竖向加强筋
    b = Builder()
    for x in (3.520, 3.640):
        b.box((x - 0.004, -0.3835, 0.020), (x + 0.004, -0.3805, 0.160),
              bevel=0.0006, segments=2)
    finish(PREFIX + "front_ribs", b, MAT_STEEL2)

    # 4. 拉手安装座（上一轮 C 形拉手的底板）
    b = Builder()
    for x in (3.530, 3.630):
        b.box((x - 0.008, -0.382, 0.097), (x + 0.008, -0.376, 0.113),
              bevel=0.0006, segments=2)
    finish(PREFIX + "handle_bosses", b, MAT_STEEL2)

    # 5. 压盖扳手 ×2（正面）
    b = Builder()
    for x in (3.500, 3.660):
        b.box((x - 0.008, -0.376, 0.154), (x + 0.008, -0.366, 0.172),
              bevel=0.0008, segments=2)
        b.box((x - 0.006, -0.370, 0.159), (x + 0.006, -0.358, 0.167),
              bevel=0.0006, segments=2)
    finish(PREFIX + "rim_clamps", b, MAT_STEEL)

    # 6. 铰链座（背面）+ 铰链轴
    b = Builder()
    for x in (3.509, 3.651):
        b.box((x - 0.011, -0.526, 0.158), (x + 0.011, -0.515, 0.182),
              bevel=0.0008, segments=2)
    finish(PREFIX + "hinge_leaves", b, MAT_STEEL2)

    b = Builder()
    for x in (3.509, 3.651):
        for z in (0.164, 0.176):
            b.cyl((x, -0.527, z), 0.0024, 0.004, axis="Y", segments=6)
    finish(PREFIX + "hinge_screws", b, MAT_STEEL)

    b = Builder()
    for x in (3.509, 3.651):
        b.cyl((x, -0.525, 0.181), 0.0045, 0.026, axis="X", segments=16)
    finish(PREFIX + "hinge_barrels", b, MAT_STEEL)

    # 7. 背面旧黄色标牌的压框 + 4 颗螺钉（不再是裸贴片）
    b = Builder()
    b.box((3.520, -0.5205, 0.052), (3.640, -0.5185, 0.128),
          bevel=0.0006, segments=2)
    finish(PREFIX + "back_placard_frame", b, MAT_STEEL2)

    b = Builder()
    for x in (3.525, 3.635):
        for z in (0.058, 0.122):
            b.cyl((x, -0.5205, z), 0.0026, 0.004, axis="Y", segments=6)
    finish(PREFIX + "back_placard_screws", b, MAT_STEEL)


# --------------------------------------------------------------------------
# 随盖件（父级 = reject_lid）
# --------------------------------------------------------------------------
def build_lid_details():
    # 盖板加强面板（嵌进盖面 0.5 mm）
    b = Builder()
    b.box((3.483, -0.518, 0.1835), (3.677, -0.382, 0.1870),
          bevel=0.0008, segments=2)
    finish(PREFIX + "lid_panel", b, MAT_STEEL2, parent=LID)

    b = Builder()
    for x in (3.489, 3.671):
        for y in (-0.512, -0.388):
            b.cyl((x, y, 0.1875), 0.0026, 0.0035, axis="Z", segments=6)
    finish(PREFIX + "lid_panel_screws", b, MAT_STEEL, parent=LID)

    # U 形拉手（free edge 侧）
    b = Builder()
    for x in (3.535, 3.625):
        b.cyl((x, -0.396, 0.189), 0.0035, 0.014, axis="Z", segments=12)
    b.cyl((3.580, -0.396, 0.1965), 0.0040, 0.100, axis="X", segments=14)
    finish(PREFIX + "lid_handle", b, MAT_STEEL, parent=LID)

    # 盖内橡胶密封条（压在盒口卷边上）
    b = Builder()
    b.box((3.479, -0.382, 0.175), (3.681, -0.378, 0.179),
          bevel=0.0003)
    b.box((3.479, -0.522, 0.175), (3.681, -0.518, 0.179),
          bevel=0.0003)
    b.box((3.478, -0.522, 0.175), (3.482, -0.378, 0.179),
          bevel=0.0003)
    b.box((3.678, -0.522, 0.175), (3.682, -0.378, 0.179),
          bevel=0.0003)
    finish(PREFIX + "lid_seal", b, MAT_RUBBER, parent=LID)


def build():
    root = bpy.data.objects.get(PARENT)
    lid = bpy.data.objects.get(LID)
    if root is None or lid is None:
        raise RuntimeError("CHECKWEIGH_001 或 reject_lid 不存在")

    f0 = bpy.context.scene.frame_current
    bpy.context.scene.frame_set(1)   # 用盒盖静止矩阵建随盖件

    print("== 剔除废料盒精细化 ==")
    cleanup()
    remove_duplicate_demo_lid()
    build_static()
    build_lid_details()

    bpy.context.scene.frame_set(f0)

    n = len([o for o in bpy.data.objects if o.name.startswith(PREFIX)])
    print(f"  新建详情对象：{n}")
    print(f"  场景对象：{len(bpy.data.objects)} / "
          f"mesh {len([o for o in bpy.data.objects if o.type == 'MESH'])}")
    print(f"  frame restored: {bpy.context.scene.frame_current}")


build()
