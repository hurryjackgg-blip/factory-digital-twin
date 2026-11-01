# -*- coding: utf-8 -*-
"""PACKER 气动控制单元精细化（去乐高感）。

2026-11-01 用户要求：对 PACKER 旁蓝色小气动站做精细建模，减少乐高感。

对象定位（活场景实测）：
- 蓝色箱体：`PACKER_001__painted_2a5fa8` 的小 island，
  x3.62~3.82 / y0.46~0.64 / z0.10~0.40（另一个 island 是大蓝箱，保留）；
- 顶部灰色圆柱：`PACKER_001__painted_6f7780`（16 边圆柱，z0.34~0.54）；
- 侧面表盘：`PACKER_001__painted_e9eae7`（+x 面，直径 0.052）；
- 底座：`PACKER_001__metal_b5c2c6` 内 0.24×0.22×0.10 的一块（不改原网格）。

本脚本（幂等）：
1. 从 `PACKER_001__painted_2a5fa8` 删除小蓝箱 island；
2. 删除旧圆柱与旧表盘；
3. 重建为：倒角箱体 + 凹陷门板（铰链/锁扣/急停/铭牌）、
   压力表组件（表座/表框/刻度/指针）、侧面散热百叶、接地柱、
   底座橡胶垫与地脚螺栓、顶盖、气缸（法兰/缸体/端盖/调节螺钉/
   快插接头）、箱顶快插；
4. 全部新件命名 `PACKER_001__detail_pneu_*`，挂 PACKER_001 下，
   带 deviceCode，与母体搭接 >1 mm（floating 自检用）。

不保存 .blend、不导出 GLB、不动 PRESS_001。
"""
import bpy
import bmesh
import math
from mathutils import Matrix, Vector

PREFIX = "PACKER_001__detail_pneu_"
PARENT = "PACKER_001"
SRC_BLUE = "PACKER_001__painted_2a5fa8"
OLD_CYL = "PACKER_001__painted_6f7780"
OLD_GAUGE = "PACKER_001__painted_e9eae7"

MAT_BLUE = "mat_2a5fa8_0.15_0.45_1.00"
MAT_BLUE_DOOR = "mat_2a5fa8_0.15_0.55_1.00"
MAT_BLUE_TOP = "mat_2a5fa8_0.15_0.42_1.00"
MAT_DARK = "mat_6f7780_0.35_0.50_1.00"
MAT_STEEL = "mat_c9ced2_0.85_0.28_1.00"
MAT_WHITE = "mat_e9eae7_0.10_0.50_1.00"
MAT_BLACK = "mat_1a1a1a_0.15_0.55_1.00"
MAT_YELLOW = "mat_e3b341_0.10_0.55_1.00"
MAT_RED = "mat_b92f3d_0.10_0.45_1.00"
MAT_RUBBER = "mat_1c1e20_0.05_0.72_1.00"


# --------------------------------------------------------------------------
# 材质
# --------------------------------------------------------------------------
def get_mat(name):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    if name == MAT_RED:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = None
        for n in m.node_tree.nodes:
            if n.bl_idname == "ShaderNodeBsdfPrincipled":
                bsdf = n
                break
        if bsdf is None:
            raise RuntimeError("找不到 Principled BSDF")
        for s in bsdf.inputs:
            if s.identifier == "Base Color":
                # sRGB #b92f3d -> linear
                s.default_value = (0.484, 0.028, 0.047, 1.0)
            elif s.identifier == "Metallic":
                s.default_value = 0.10
            elif s.identifier == "Roughness":
                s.default_value = 0.45
        m["surface"] = "plain"
        return m
    raise RuntimeError(f"缺少材质 {name}")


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
        dx = hi[0] - lo[0]
        dy = hi[1] - lo[1]
        dz = hi[2] - lo[2]
        c = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2)
        m = Matrix.Translation(c) @ Matrix.Diagonal((dx, dy, dz, 1.0))
        bmesh.ops.transform(bm, matrix=m, verts=verts)
        if bevel > 0.0:
            edges = set()
            for v in verts:
                for e in v.link_edges:
                    edges.add(e)
            bmesh.ops.bevel(
                bm, geom=list(edges), offset=bevel, segments=segments,
                affect="EDGES", clamp_overlap=True, profile=0.5,
            )
        return self

    def cyl(self, center, radius, depth, axis="Z", segments=32):
        bm = self.bm
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segments,
            radius1=radius, radius2=radius, depth=depth,
        )
        verts = ret["verts"]
        rot = Matrix.Identity(4)
        if axis == "X":
            rot = Matrix.Rotation(math.radians(90.0), 4, "Y")
        elif axis == "Y":
            rot = Matrix.Rotation(math.radians(90.0), 4, "X")
        bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ rot, verts=verts)
        return self


def finish(name, builder, mat_name):
    bm = builder.bm
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(get_mat(mat_name))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = bpy.data.objects[PARENT]
    ob["deviceCode"] = PARENT
    return ob


def cleanup_old_details():
    for ob in list(bpy.data.objects):
        if ob.name.startswith(PREFIX):
            bpy.data.objects.remove(ob, do_unlink=True)


def remove_old_small_box():
    """从 painted_2a5fa8 里删掉 0.20×0.18×0.30 的小蓝箱 island。"""
    src = bpy.data.objects.get(SRC_BLUE)
    if src is None:
        return False
    bm = bmesh.new()
    bm.from_mesh(src.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    seen = set()
    target = []
    mw = src.matrix_world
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
        pts = [mw @ v.co for f2 in comp for v in f2.verts]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        d = mx - mn
        c = (mn + mx) / 2
        if (abs(d.x - 0.20) < 0.01 and abs(d.y - 0.18) < 0.01
                and abs(d.z - 0.30) < 0.01
                and abs(c.x - 3.72) < 0.01 and abs(c.y - 0.55) < 0.01
                and abs(c.z - 0.25) < 0.01):
            target = comp
            break
    removed = False
    if target:
        bmesh.ops.delete(bm, geom=target, context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.to_mesh(src.data)
        src.data.update()
        removed = True
    bm.free()
    return removed


def remove_old_cyl_gauge():
    for n in (OLD_CYL, OLD_GAUGE):
        ob = bpy.data.objects.get(n)
        if ob is not None:
            bpy.data.objects.remove(ob, do_unlink=True)


# --------------------------------------------------------------------------
# 主构建
# --------------------------------------------------------------------------
def build():
    packer = bpy.data.objects.get(PARENT)
    if packer is None:
        raise RuntimeError("PACKER_001 根空物体不存在")

    cleanup_old_details()
    removed_box = remove_old_small_box()
    remove_old_cyl_gauge()

    bx0, bx1 = 3.62, 3.82
    by0, by1 = 0.46, 0.64
    bz0, bz1 = 0.10, 0.40
    cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2

    # 1. 橡胶垫（夹在底座与箱体之间，藏进箱底 5 mm）
    b = Builder()
    b.box((3.615, 0.455, 0.097), (3.825, 0.645, 0.1025), bevel=0.0012)
    finish(PREFIX + "gasket", b, MAT_RUBBER)

    # 2. 箱体（倒角 1.5 mm）
    b = Builder()
    b.box((bx0, by0, bz0), (bx1, by1, bz1), bevel=0.0015, segments=3)
    finish(PREFIX + "body", b, MAT_BLUE)

    # 3. 顶盖（嵌进箱体 3.5 mm，四角沉头螺钉）
    b = Builder()
    b.box((3.625, 0.465, 0.3965), (3.815, 0.635, 0.4065), bevel=0.0010, segments=2)
    finish(PREFIX + "top_cover", b, MAT_BLUE_TOP)

    b = Builder()
    for x in (3.632, 3.808):
        for y in (0.472, 0.628):
            b.cyl((x, y, 0.4075), 0.0028, 0.006, axis="Z", segments=6)
    finish(PREFIX + "top_screws", b, MAT_STEEL)

    # 4. 前门：黑色门缝内衬 + 凸出门板（门缝只露 2 mm）
    b = Builder()
    b.box((3.643, 0.6388, 0.122), (3.797, 0.6403, 0.378), bevel=0.0004)
    finish(PREFIX + "door_recess", b, MAT_BLACK)

    b = Builder()
    b.box((3.645, 0.6380, 0.125), (3.795, 0.6430, 0.375), bevel=0.0008, segments=2)
    finish(PREFIX + "door", b, MAT_BLUE_DOOR)

    # 5. 铰链 ×2（沿 Z 的圆柱，压住门板左缘）
    b = Builder()
    for z in (0.165, 0.335):
        b.cyl((3.6425, 0.6415, z), 0.0038, 0.030, axis="Z", segments=16)
    finish(PREFIX + "hinges", b, MAT_STEEL)

    # 6. 锁扣 + 锁芯
    b = Builder()
    b.box((3.793, 0.6400, 0.240), (3.802, 0.6480, 0.268), bevel=0.0008)
    finish(PREFIX + "latch", b, MAT_DARK)

    b = Builder()
    b.cyl((3.798, 0.6484, 0.254), 0.0028, 0.0048, axis="Y", segments=16)
    finish(PREFIX + "latch_core", b, MAT_STEEL)

    # 7. 门板急停（黄圈 + 红钮）
    b = Builder()
    b.cyl((3.772, 0.64325, 0.352), 0.0130, 0.0035, axis="Y", segments=32)
    finish(PREFIX + "estop_ring", b, MAT_YELLOW)

    b = Builder()
    b.cyl((3.772, 0.64575, 0.352), 0.0090, 0.0085, axis="Y", segments=32)
    finish(PREFIX + "estop", b, MAT_RED)

    # 7b. C 形门把手（两根立柱 + 一根横杆）
    b = Builder()
    for z in (0.285, 0.315):
        b.cyl((3.784, 0.64575, z), 0.0022, 0.0085, axis="Y", segments=12)
    finish(PREFIX + "handle_posts", b, MAT_STEEL)

    b = Builder()
    b.cyl((3.7865, 0.6500, 0.300), 0.0028, 0.042, axis="Z", segments=16)
    finish(PREFIX + "handle_bar", b, MAT_STEEL)

    # 8. 铭牌（黑底 + 黄条，嵌入门板 1.2 mm）
    b = Builder()
    b.box((3.745, 0.6418, 0.131), (3.794, 0.6438, 0.159), bevel=0.0004)
    finish(PREFIX + "nameplate", b, MAT_BLACK)

    b = Builder()
    b.box((3.747, 0.6425, 0.151), (3.792, 0.6443, 0.1555), bevel=0.0003)
    finish(PREFIX + "nameplate_bar", b, MAT_YELLOW)

    # 9. 左侧散热百叶（6 条，嵌入 2 mm）
    b = Builder()
    for i in range(6):
        z = 0.150 + i * 0.024
        b.box((3.6170, 0.492, z - 0.003), (3.6220, 0.608, z + 0.003), bevel=0.0004)
    finish(PREFIX + "louvers", b, MAT_BLACK)

    # 10. 接地柱 + 黄标
    b = Builder()
    b.cyl((3.6175, 0.600, 0.125), 0.0048, 0.012, axis="X", segments=6)
    finish(PREFIX + "ground_stud", b, MAT_STEEL)

    b = Builder()
    b.box((3.6180, 0.575, 0.110), (3.6215, 0.588, 0.122), bevel=0.0004)
    finish(PREFIX + "ground_label", b, MAT_YELLOW)

    # 11. 压力表（+x 面，中心 y0.55 z0.35）
    gy, gz = 0.55, 0.35
    b = Builder()
    b.cyl((3.8215, gy, gz), 0.0120, 0.011, axis="X", segments=6)
    finish(PREFIX + "gauge_base", b, MAT_DARK)

    b = Builder()
    b.cyl((3.8300, gy, gz), 0.0315, 0.012, axis="X", segments=32)
    finish(PREFIX + "gauge_bezel", b, MAT_DARK)

    b = Builder()
    b.cyl((3.8350, gy, gz), 0.0270, 0.004, axis="X", segments=32)
    finish(PREFIX + "gauge_dial", b, MAT_WHITE)

    # 4 条主刻度（12/3/6/9 点）+ 8 个副刻度点
    b = Builder()
    for ty, tz, dy, dz in (
        (gy, gz + 0.0215, 0.0014, 0.0060),   # 12
        (gy + 0.0215, gz, 0.0060, 0.0014),   # 3
        (gy, gz - 0.0215, 0.0014, 0.0060),   # 6
        (gy - 0.0215, gz, 0.0060, 0.0014),   # 9
    ):
        b.box((3.8355, ty - dy / 2, tz - dz / 2),
              (3.8400, ty + dy / 2, tz + dz / 2))
    for i in range(12):
        if i % 3 == 0:
            continue
        a = math.radians(i * 30.0)
        ty = gy + math.cos(a) * 0.0225
        tz = gz + math.sin(a) * 0.0225
        b.box((3.8355, ty - 0.0006, tz - 0.0006),
              (3.8400, ty + 0.0006, tz + 0.0006))
    finish(PREFIX + "gauge_ticks", b, MAT_DARK)

    b = Builder()
    # 指针：从中心指向 75°，嵌进表盘 1.2 mm
    b.box((3.8355, gy - 0.0012, gz - 0.0012),
          (3.8400, gy + 0.0105, gz + 0.0185))
    finish(PREFIX + "gauge_needle", b, MAT_RED)

    b = Builder()
    b.cyl((3.8385, gy, gz), 0.0022, 0.0050, axis="X", segments=16)
    finish(PREFIX + "gauge_hub", b, MAT_STEEL)

    # 12. 气缸法兰（嵌顶盖 1.5 mm + 4 颗内六角）
    b = Builder()
    b.box((3.655, 0.485, 0.4050), (3.785, 0.615, 0.4170), bevel=0.0010, segments=2)
    finish(PREFIX + "cyl_flange", b, MAT_DARK)

    b = Builder()
    for x in (3.667, 3.773):
        for y in (0.497, 0.603):
            b.cyl((x, y, 0.4155), 0.0032, 0.006, axis="Z", segments=6)
    finish(PREFIX + "cyl_bolts", b, MAT_STEEL)

    # 13. 缸体 / 装饰环 / 端盖 / 锁母 / 调节螺钉
    b = Builder()
    b.cyl((cx, cy, 0.4750), 0.0500, 0.1240, axis="Z", segments=32)
    finish(PREFIX + "cyl_barrel", b, MAT_DARK)

    b = Builder()
    for z in (0.452, 0.498):
        b.cyl((cx, cy, z), 0.0506, 0.0018, axis="Z", segments=32)
    finish(PREFIX + "cyl_o_rings", b, MAT_BLACK)

    b = Builder()
    b.cyl((cx, cy, 0.5285), 0.0525, 0.0055, axis="Z", segments=32)
    finish(PREFIX + "cyl_ring", b, MAT_STEEL)

    b = Builder()
    b.cyl((cx, cy, 0.5420), 0.0555, 0.0170, axis="Z", segments=32)
    finish(PREFIX + "cyl_cap", b, MAT_DARK)

    b = Builder()
    b.cyl((cx, cy, 0.5520), 0.0115, 0.0050, axis="Z", segments=6)
    finish(PREFIX + "cyl_locknut", b, MAT_DARK)

    b = Builder()
    b.cyl((cx, cy, 0.5570), 0.0075, 0.0080, axis="Z", segments=6)
    finish(PREFIX + "cyl_adjust", b, MAT_STEEL)

    # 14. 缸体侧快插（+y）
    b = Builder()
    b.cyl((cx, 0.6045, 0.470), 0.0090, 0.011, axis="Y", segments=6)
    finish(PREFIX + "cyl_fitting_nut", b, MAT_DARK)

    b = Builder()
    b.cyl((cx, 0.6150, 0.470), 0.0065, 0.013, axis="Y", segments=16)
    finish(PREFIX + "cyl_fitting_collet", b, MAT_STEEL)

    # 15. 背部气路穿板快插（对准原蓝色软管出口 y=0.46, z=0.327）
    b = Builder()
    b.cyl((3.72, 0.45525, 0.327), 0.0095, 0.0135, axis="Y", segments=6)
    finish(PREFIX + "rear_fitting_nut", b, MAT_DARK)

    b = Builder()
    b.cyl((3.72, 0.4440, 0.327), 0.0065, 0.0120, axis="Y", segments=16)
    finish(PREFIX + "rear_fitting_collet", b, MAT_STEEL)

    # 15b. 底座顶面压边（4 条 3.5 mm 亮边）
    b = Builder()
    for lo, hi in (
        ((3.598, 0.438, 0.1000), (3.842, 0.452, 0.1035)),
        ((3.598, 0.648, 0.1000), (3.842, 0.662, 0.1035)),
        ((3.598, 0.438, 0.1000), (3.612, 0.662, 0.1035)),
        ((3.828, 0.438, 0.1000), (3.842, 0.662, 0.1035)),
    ):
        b.box(lo, hi, bevel=0.0005)
    finish(PREFIX + "base_edge_frame", b, MAT_STEEL)

    # 15c. 侧面警示牌（黄底 + 黑杠）
    b = Builder()
    b.box((3.8185, 0.585, 0.150), (3.8205, 0.615, 0.180), bevel=0.0003)
    finish(PREFIX + "warning_label", b, MAT_YELLOW)

    b = Builder()
    b.box((3.8185, 0.589, 0.162), (3.8210, 0.611, 0.165), bevel=0.0002)
    finish(PREFIX + "warning_bar", b, MAT_BLACK)

    # 16. 底座地脚螺栓 ×4（六角 + 垫片）
    b = Builder()
    for x in (3.610, 3.830):
        for y in (0.450, 0.650):
            b.cyl((x, y, 0.1030), 0.0055, 0.008, axis="Z", segments=6)
    finish(PREFIX + "base_bolts", b, MAT_STEEL)

    b = Builder()
    for x in (3.610, 3.830):
        for y in (0.450, 0.650):
            b.box((x - 0.011, y - 0.011, 0.0995),
                  (x + 0.011, y + 0.011, 0.1025), bevel=0.0004)
    finish(PREFIX + "base_pads", b, MAT_DARK)

    b = Builder()
    for x in (3.610, 3.830):
        for y in (0.450, 0.650):
            b.cyl((x, y, 0.1005), 0.0085, 0.002, axis="Z", segments=24)
    finish(PREFIX + "base_washers", b, MAT_STEEL)

    bpy.context.view_layer.update()
    return {
        "removed_small_box": removed_box,
        "new_objects": len([o for o in bpy.data.objects if o.name.startswith(PREFIX)]),
    }


if __name__ == "__main__":
    print("RESULT", build())
