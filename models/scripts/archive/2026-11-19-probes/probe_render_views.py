# Render orthographic top / front / side views of the hall to inspect layout.
# Temp camera + temp scene settings are restored afterwards.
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
old_filepath = scene.render.filepath
old_frame = scene.frame_current
try:
    bpy.ops.screen.animation_cancel(restore_frame=False)
except Exception:
    pass

cam_data = bpy.data.cameras.new("PROBE_CAM")
cam_data.type = 'ORTHO'
cam = bpy.data.objects.new("PROBE_CAM", cam_data)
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
    print("shading cfg:", e)

scene.frame_set(1)

shots = [
    # name, location, rotation_euler, ortho_scale
    ("top", (9.0, 0.0, 40.0), (0.0, 0.0, 0.0), 50.0),
    ("front", (9.0, -45.0, 3.0), (math.radians(90), 0.0, 0.0), 50.0),
    ("side", (55.0, 0.0, 3.0), (math.radians(90), 0.0, math.radians(90)), 24.0),
]
for name, loc, rot, scale in shots:
    cam.location = loc
    cam.rotation_euler = rot
    cam_data.ortho_scale = scale
    scene.render.filepath = os.path.join(OUT, "view_%s.png" % name)
    bpy.ops.render.render(write_still=True)
    print("rendered", name)

# cleanup
bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_data)
scene.camera = old_cam
scene.render.engine = old_engine
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
scene.render.filepath = old_filepath
scene.frame_set(old_frame)
print("done", os.listdir(OUT))
