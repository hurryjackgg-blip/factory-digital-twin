# -*- coding: utf-8 -*-
"""只读侦察渲染：CAD_assembly 靠机器人一侧（y 0.4..1.6）的接料结构。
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

cam_data = bpy.data.cameras.new("PROBE_PP3")
cam = bpy.data.objects.new("PROBE_PP3", cam_data)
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

shots = [
    ("20_assembly_intake_top", (-9.0, 1.0, 9.0), (-9.0, 1.0, 0.0), 0.0, 'ORTHO', 4.5),
    ("21_assembly_intake_iso", (-6.4, -1.6, 2.4), (-9.3, 1.0, 1.0), 32.0, 'PERSP', 0.0),
    ("22_between_arm_asm", (-7.4, -1.4, 2.9), (-9.6, 1.2, 1.1), 34.0, 'PERSP', 0.0),
    ("23_arm_from_plusy", (-9.9, 3.6, 2.6), (-9.85, -0.4, 1.3), 34.0, 'PERSP', 0.0),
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
print("done")
