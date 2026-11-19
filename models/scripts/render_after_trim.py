# Verification renders after the right-end trim. Temp camera removed afterwards.
import bpy
import math
import os
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\right_cut"
os.makedirs(OUT, exist_ok=True)

scene = bpy.context.scene
old_cam = scene.camera
old_engine = scene.render.engine
old_res = (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage)
old_fp = scene.render.filepath
old_frame = scene.frame_current

cam_data = bpy.data.cameras.new("PROBE_CAM")
cam = bpy.data.objects.new("PROBE_CAM", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.resolution_x = 1700
scene.render.resolution_y = 1050
scene.render.resolution_percentage = 100
try:
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = True
except Exception as e:
    print("shading:", e)
scene.frame_set(1)


def look_at(loc, target):
    cam.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


shots = [
    ("after_persp", (19.0, -21.0, 12.0), (0.0, 0.0, 3.0), 'PERSP', 0.0, 55.0),
    ("after_from_right", (26.0, -14.0, 10.0), (1.0, 0.0, 3.0), 'PERSP', 0.0, 55.0),
    ("after_front", (0.0, -45.0, 3.0), (0.0, 0.0, 3.0), 'ORTHO', 36.0, 0.0),
    ("after_top", (0.0, 0.0, 40.0), (0.0, 0.0, 0.0), 'ORTHO', 40.0, 0.0),
]
for name, loc, tgt, ctype, oscale, lens in shots:
    cam_data.type = ctype
    if ctype == 'ORTHO':
        cam_data.ortho_scale = oscale
    else:
        cam_data.lens = lens
    look_at(loc, tgt)
    if name == "after_top":
        cam.rotation_euler = (0.0, 0.0, 0.0)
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
