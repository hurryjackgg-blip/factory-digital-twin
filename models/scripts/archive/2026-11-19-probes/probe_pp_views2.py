# -*- coding: utf-8 -*-
"""只读探测 5：加工段靠臂侧角落、左端输送段近景。渲染 4 张，不写场景。
"""
import bpy
import os
import json
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\robot_pickplace\pp_probe2"
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
temps = []


def add_cam(loc, look, lens):
    cd = bpy.data.cameras.new("PROBE_CAM")
    cam = bpy.data.objects.new("PROBE_CAM", cd)
    scene.collection.objects.link(cam)
    cd.lens = lens
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    temps.append(cam)
    return cam


old_cam = scene.camera
old_engine = scene.render.engine
old_res = (scene.render.resolution_x, scene.render.resolution_y,
           scene.render.resolution_percentage)
old_fp = scene.render.filepath
old_frame = scene.frame_current
try:
    bpy.ops.screen.animation_cancel(restore_frame=False)
except Exception:
    pass
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.resolution_x = 1400
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.display.shading.light = 'STUDIO'
scene.display.shading.color_type = 'MATERIAL'
scene.display.shading.show_shadows = True
scene.display.shading.show_cavity = True
scene.frame_set(1)

views = [
    # 加工段靠臂侧角落（前左角 x-9.3 y0.9）
    ("c1_corner_iso", (-8.05, -0.85, 2.05), (-9.35, 0.95, 0.95), 45),
    ("c2_corner_from_arm", (-9.25, -1.35, 1.85), (-9.35, 1.05, 0.95), 45),
    # 加工段左端的板链/滚道段
    ("c3_left_conv", (-9.2, 0.3, 2.6), (-10.25, 1.95, 0.95), 40),
    # 整体：臂-上料机-加工段
    ("c4_wide", (-6.6, -4.9, 4.0), (-9.6, -0.3, 1.1), 30),
]
for name, loc, look, lens in views:
    cam = add_cam(loc, look, lens)
    scene.camera = cam
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)

scene.camera = old_cam
scene.render.engine = old_engine
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
scene.render.filepath = old_fp
scene.frame_set(old_frame)
for o in temps:
    d = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.cameras.remove(d)
print(json.dumps({"ok": True, "objects": len(bpy.data.objects)}))
