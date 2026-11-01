# -*- coding: utf-8 -*-
"""CHECKWEIGH → PACKER 交界处补一段真实传送带（2026-10-31 用户截图红圈）。

现状：x3.51~3.84 只有 `PACKER_001__fix_feed_slide`（灰色滑板，y 宽 70 mm），
没有带面覆盖。

本脚本（幂等）：
- 删除 `PACKER_001__fix_feed_slide`；
- 新建 `CHECKWEIGH_001__belt_transfer`（绿色带面，x3.50~3.85，
  y-0.265~-0.135，z 0.7505→0.7665 微斜）；
- 两端滚筒 `_roller_0/1`（r15 mm，沿 y）；
- 两条侧梁 `_side_0/1`；
- 挂 CHECKWEIGH_001，带 deviceCode；与两端带面搭接 >1 mm。
不保存 .blend、不导出。
"""
import bpy
import bmesh
import math
from mathutils import Matrix

X0, X1 = 3.50, 3.85
Y0, Y1 = -0.265, -0.135
ZT0, ZT1 = 0.7505, 0.7665
TH = 0.002

BELT_MAT = "mat_2e7350_0.00_0.78_1.00"
SIDE_MAT = "mat_b5c2c6_0.80_0.25_1.00"
ROLL_MAT = "mat_16191c_0.30_0.55_1.00"

root = bpy.data.objects["CHECKWEIGH_001"]

# 清理旧滑板 + 旧补带
olds = ["PACKER_001__fix_feed_slide"]
for o in list(bpy.data.objects):
    if o.name.startswith("CHECKWEIGH_001__belt_transfer"):
        olds.append(o.name)
for n in olds:
    o = bpy.data.objects.get(n)
    if o is None:
        continue
    me = o.data if o.type == "MESH" else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)
    print("removed", n)


def new_mesh_obj(name, verts, faces, mat, parent=root):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    if mat:
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    o.matrix_parent_inverse = parent.matrix_world.inverted()
    o["deviceCode"] = "CHECKWEIGH_001"
    return o


def cuboid(cx, cy, cz, sx, sy, sz):
    v = []
    f = []
    b = 0
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2
    v.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
              (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    f.extend([(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7),
              (b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 6, b + 5),
              (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)])
    return v, f


belt_mat = bpy.data.materials.get(BELT_MAT)
side_mat = bpy.data.materials.get(SIDE_MAT)
roll_mat = bpy.data.materials.get(ROLL_MAT)

# 带面（8 顶点，沿 x 微斜）
zb0, zb1 = ZT0 - TH, ZT1 - TH
bv = [(X0, Y0, zb0), (X1, Y0, zb1), (X1, Y1, zb1), (X0, Y1, zb0),
      (X0, Y0, ZT0), (X1, Y0, ZT1), (X1, Y1, ZT1), (X0, Y1, ZT0)]
bf = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
      (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
new_mesh_obj("CHECKWEIGH_001__belt_transfer", bv, bf, belt_mat)

# 侧梁
for i, yy in enumerate((-0.278, -0.122)):
    v, f = cuboid((X0 + X1) / 2, yy, 0.738, X1 - X0, 0.012, 0.02)
    new_mesh_obj(f"CHECKWEIGH_001__belt_transfer_side_{i}", v, f, side_mat)

# 两端滚筒（轴向 y）
for i, (cx, cz) in enumerate(((X0 + 0.02, 0.7365), (X1 - 0.02, 0.7525))):
    bm = bmesh.new()
    mat = (Matrix.Translation((cx, (Y0 + Y1) / 2, cz))
           @ Matrix.Rotation(math.radians(90), 4, "X"))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16,
                          radius1=0.015, radius2=0.015, depth=0.12,
                          matrix=mat)
    me = bpy.data.meshes.new(f"CHECKWEIGH_001__belt_transfer_roller_{i}")
    bm.to_mesh(me)
    bm.free()
    me.update()
    if roll_mat:
        me.materials.append(roll_mat)
    o = bpy.data.objects.new(f"CHECKWEIGH_001__belt_transfer_roller_{i}", me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = root
    o.matrix_parent_inverse = root.matrix_world.inverted()
    o["deviceCode"] = "CHECKWEIGH_001"

bpy.context.view_layer.update()
print("transfer belt added; objects", len(bpy.data.objects))
