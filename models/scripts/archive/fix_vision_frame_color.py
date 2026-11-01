# -*- coding: utf-8 -*-
"""VISION_001 腰线以下黑骨架改浅色（活场景，演示/外观补丁）。

用户指出 OUTFEED/VISION 传送带下方露出一排黑柱。它们是
VISION_001 的四根 40×40 底座腿 + 底框（原设计整副骨架用
M_DARK #1e2226），不是输送机零件。

这里只把 **z <= 0.62** 的面改到外罩同色 mat_b9bbb8，
保留上部黑色角柱（在玻璃罩内，作为深色骨架）。
不改几何、不动动画、不重建 VISION_001，可重复运行。

用法：
    python models\\scripts\\blender_bridge.py codefile models\\scripts\\fix_vision_frame_color.py
"""
import bpy

OBJ = "VISION_001__metal_1e2226"
LIGHT_MAT = "mat_b9bbb8_0.30_0.45_1.00"
Z_MAX = 0.62

ob = bpy.data.objects.get(OBJ)
mat = bpy.data.materials.get(LIGHT_MAT)
if ob is None or ob.type != "MESH":
    print("### 找不到", OBJ, "未修改")
    raise SystemExit
if mat is None:
    print("### 找不到材质", LIGHT_MAT, "未修改")
    raise SystemExit

slot_names = [m.name for m in ob.data.materials if m]
if LIGHT_MAT not in slot_names:
    ob.data.materials.append(mat)
    slot_names = [m.name for m in ob.data.materials if m]
idx = slot_names.index(LIGHT_MAT)

mw = ob.matrix_world
n = 0
for p in ob.data.polygons:
    zmax = max((mw @ ob.data.vertices[i].co).z for i in p.vertices)
    if zmax <= Z_MAX:
        p.material_index = idx
        n += 1
ob.data.update()
print(f"### VISION 底座改色完成：{n} 个面向 -> {LIGHT_MAT}（z <= {Z_MAX}）")
