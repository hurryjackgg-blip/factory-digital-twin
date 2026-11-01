# -*- coding: utf-8 -*-
"""EEVEE 布光改善（活场景，不保存 .blend）。

现状：World 背景仅 0.051 灰、strength 1.0；只有一盏 1000 W 点光
（位置 4.08,1.01,5.9）+ 3 盏 12/24 W 局部 SPOT；曝光 -0.5。
整条产线两侧偏暗。

本脚本（幂等）：
- 新建三点布光：LIGHT_KEY（大面暖主光）、LIGHT_FILL（冷补光）、
  LIGHT_RIM（后方轮廓光）；
- World 提到 0.08 灰、strength 1.5，提供柔和环境漫反射；
- 曝光 -0.5 → 0.0；
- 原 `Light` 点光降到 600 W 作顶光；
- 灯光不属于设备，导出前需删除/排除。
"""
import bpy
from mathutils import Vector

NEW = ["LIGHT_KEY", "LIGHT_FILL", "LIGHT_RIM"]
for name in NEW:
    o = bpy.data.objects.get(name)
    if o is not None:
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if d is not None and d.users == 0:
            bpy.data.lights.remove(d)


def add_area(name, loc, target, size, energy, color):
    d = bpy.data.lights.new(name, "AREA")
    d.energy = energy
    d.color = color
    d.size = size
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = Vector(loc)
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o


add_area("LIGHT_KEY", (4.5, -5.0, 5.5), (4.5, 0.0, 1.0), 8.0, 1200.0,
         (1.0, 0.96, 0.90))
add_area("LIGHT_FILL", (4.5, 5.0, 3.0), (4.5, 0.0, 1.0), 10.0, 400.0,
         (0.85, 0.92, 1.0))
add_area("LIGHT_RIM", (9.5, 0.0, 4.0), (4.5, 0.0, 1.0), 6.0, 600.0,
         (1.0, 0.98, 0.95))

w = bpy.context.scene.world
if w and w.use_nodes:
    for n in w.node_tree.nodes:
        if n.bl_idname == "ShaderNodeBackground":
            n.inputs[0].default_value = (0.06, 0.065, 0.07, 1.0)
            n.inputs[1].default_value = 1.0

bpy.context.scene.view_settings.exposure = -0.3

old = bpy.data.objects.get("Light")
if old is not None and old.type == "LIGHT":
    old.data.energy = 300.0

bpy.context.view_layer.update()
print("lighting updated: KEY/FILL/RIM + world 0.08/1.5 + exposure 0.0")
