# -*- coding: utf-8 -*-
"""把原有 DEMO_part_0/1 的起步段改到新滑道上。

滑道加好后，原动画从 x3.80、z0.753 起步，会从滑道下面穿上来；
这里把两段路径改成：
    x3.50, z0.7545 → x3.70, z0.7665 → x3.88, z0.801
分别对应原帧 1/11（part_0）和 70/80/90（part_1），后续关键帧不动。
"""
import bpy


def set_key(ob, frame, x, y, z, rot_y):
    ob.location = (x, y, z)
    ob.rotation_euler = (0.0, rot_y, 0.0)
    ob.keyframe_insert("location", frame=frame)
    ob.keyframe_insert("rotation_euler", index=1, frame=frame)


o0 = bpy.data.objects.get("DEMO_part_0")
if o0:
    set_key(o0, 1, 3.50, -0.2, 0.7575, -0.058)
    set_key(o0, 6, 3.70, -0.2, 0.7695, -0.058)
    print("### DEMO_part_0 起步段改到滑道")

o1 = bpy.data.objects.get("DEMO_part_1")
if o1:
    set_key(o1, 70, 3.50, -0.2, 0.7575, -0.058)
    set_key(o1, 80, 3.70, -0.2, 0.7695, -0.058)
    print("### DEMO_part_1 起步段改到滑道")

bpy.context.view_layer.update()
