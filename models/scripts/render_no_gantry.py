# Verification renders after removing the gantry robot.
import bpy
import os
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\gantry_removed"
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
old_cam = scene.camera
old_engine = scene.render.engine
old_res = (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage)
old_fp = scene.render.filepath
old_frame = scene.frame_current

cam_data = bpy.data.cameras.new("PROBE_CAM5")
cam = bpy.data.objects.new("PROBE_CAM5", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.resolution_x = 1800
scene.render.resolution_y = 1080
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
    # name, location, target, lens, camera type, ortho scale
    ("no_gantry_inside", (2.0, -3.2, 1.9), (9.0, 1.0, 2.6), 24.0, 'PERSP', 0.0),
    ("no_gantry_inside2", (-6.5, -2.6, 2.2), (6.0, 1.5, 2.4), 22.0, 'PERSP', 0.0),
    ("no_gantry_wide", (21.0, -24.0, 16.0), (-1.0, 0.0, 3.0), 40.0, 'PERSP', 0.0),
    ("no_gantry_front", (0.0, -45.0, 3.0), (0.0, 0.0, 3.0), 0.0, 'ORTHO', 36.0),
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
