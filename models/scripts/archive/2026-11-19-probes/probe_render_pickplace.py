# -*- coding: utf-8 -*-
"""只读侦察渲染：整线俯视 + 上料机 / TP80 / UR5 近景。
临时相机与临时渲染设置全部恢复；不保存、不导出。
"""
import bpy
import os
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\robot_pickplace"
os.makedirs(OUT, exist_ok=True)

scene = bpy.context.scene
old_cam = scene.camera
old_engine = scene.render.engine
old_res = (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage)
old_fp = scene.render.filepath
old_frame = scene.frame_current

try:
    bpy.ops.screen.animation_cancel(restore_frame=False)
except Exception:
    pass

cam_data = bpy.data.cameras.new("PROBE_PICKPLACE")
cam = bpy.data.objects.new("PROBE_PICKPLACE", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.resolution_x = 1800
scene.render.resolution_y = 1200
scene.render.resolution_percentage = 100
try:
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = True
except Exception as e:
    print("shading:", e)

scene.frame_set(1)

# name, location, target, lens, ctype, ortho_scale
shots = [
    ("00_top_line", (-1.5, 0.0, 30.0), (-1.5, 0.0, 0.0), 0.0, 'ORTHO', 16.0),
    ("01_feeder", (-5.6, -2.4, 2.0), (-4.2, -0.4, 0.6), 30.0, 'PERSP', 0.0),
    ("02_tp80", (-1.0, -2.6, 2.2), (-1.05, 0.0, 0.9), 32.0, 'PERSP', 0.0),
    ("03_ur5", (-2.2, -3.0, 1.6), (-2.2, -0.3, 0.65), 34.0, 'PERSP', 0.0),
    ("04_belt_isometric", (-1.0, -3.6, 3.0), (-2.6, -0.2, 0.5), 30.0, 'PERSP', 0.0),
]
for name, loc, tgt, lens, ctype, oscale in shots:
    cam_data.type = ctype
    cam_data.lens = lens
    cam_data.ortho_scale = oscale
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name)

bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_data)
scene.camera = old_cam
scene.render.engine = old_engine
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
scene.render.filepath = old_fp
scene.frame_set(old_frame)
print("done", sorted(os.listdir(OUT)))
