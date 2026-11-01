# -*- coding: utf-8 -*-
"""在 CHECKWEIGH→PACKER 的灰色滑板上覆盖一段传送带面（2026-11-01 用户红圈）。

现状：`PACKER_001__fix_feed_slide` 是 3 mm 厚灰滑板
（x3.50~3.845，板顶 z0.7535→0.7735，宽 y-0.22~-0.15），
两侧夹黄色导板（y=-0.220/-0.150），表面没有带面。

本脚本（幂等）：
- 删除同名 `PACKER_001__fix_feed_belt`；
- 在两条黄导板之间铺 3 mm 绿色带面（材质 mat_2e7350，同两端带面），
  带底贴滑板顶面，x3.50→3.845 跟随滑板坡度；
- 挂 PACKER_001，deviceCode=PACKER_001。
不改滑板/导板，不改动画，不保存 .blend、不导出。
"""
import bpy
from mathutils import Matrix

ROOT_NAME = "PACKER_001"
NEW = "PACKER_001__fix_feed_belt"
BELT_MAT = "mat_2e7350_0.00_0.78_1.00"

# 取自 add_checkweigh_feed_slide.py：
# 滑板中心 (3.6725, -0.185, 0.7620)，尺寸 0.345 x 0.070 x 0.003，绕 y -0.058 rad
X0, X1 = 3.50, 3.845
ZT0, ZT1 = 0.7535, 0.7735      # 滑板顶面
Y0, Y1 = -0.2165, -0.1535      # 黄导板内侧之间
TH = 0.003

root = bpy.data.objects.get(ROOT_NAME)
if root is None:
    raise SystemExit("找不到 PACKER_001")

for o in list(bpy.data.objects):
    if o.name == NEW:
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
        print("removed old", NEW)

# 带底嵌入滑板顶面 0.2 mm，避免两块面共面 z-fighting
EMB = 0.0002
bv = [(X0, Y0, ZT0 - EMB), (X1, Y0, ZT1 - EMB),
      (X1, Y1, ZT1 - EMB), (X0, Y1, ZT0 - EMB),
      (X0, Y0, ZT0 + TH), (X1, Y0, ZT1 + TH),
      (X1, Y1, ZT1 + TH), (X0, Y1, ZT0 + TH)]
bf = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
      (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]

me = bpy.data.meshes.new(NEW)
me.from_pydata(bv, [], bf)
me.validate()
mat = bpy.data.materials.get(BELT_MAT)
if mat:
    me.materials.append(mat)
me.update()

ob = bpy.data.objects.new(NEW, me)
root.users_collection[0].objects.link(ob)
ob.parent = root
ob.matrix_parent_inverse = root.matrix_world.inverted()
ob.matrix_basis = Matrix.Identity(4)
ob["deviceCode"] = ROOT_NAME

bpy.context.view_layer.update()

mn = [min(v[i] for v in bv) for i in range(3)]
mx = [max(v[i] for v in bv) for i in range(3)]
print("added", NEW, "bbox", tuple(round(x, 4) for x in mn),
      tuple(round(x, 4) for x in mx), "verts", len(me.vertices))
print("objects", len(bpy.data.objects))
