# Wide perspective of the trimmed hall, framing close to the user's screenshot.
import bpy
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

cam_data = bpy.data.cameras.new("PROBE_CAM3")
cam_data.lens = 42.0
cam = bpy.data.objects.new("PROBE_CAM3", cam_data)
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

for name, loc, tgt, lens in (
    ("after_wide", (21.0, -24.0, 16.0), (-1.0, 0.0, 3.0), 40.0),
    ("after_wide2", (14.0, -26.0, 13.0), (0.0, 0.5, 3.0), 38.0),
):
    cam_data.lens = lens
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
