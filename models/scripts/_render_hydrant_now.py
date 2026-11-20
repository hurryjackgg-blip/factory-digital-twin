# -*- coding: utf-8 -*-
"""Render what is currently standing at the two fire-hydrant wall spots (EEVEE, temp camera)."""
import bpy
import os
import traceback
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\hydrant\now"
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
keep = {"engine": sc.render.engine, "rx": sc.render.resolution_x, "ry": sc.render.resolution_y,
        "pct": sc.render.resolution_percentage, "cam": sc.camera}

cam_data = bpy.data.cameras.new("TMP_NOW_CAM")
cam = bpy.data.objects.new("TMP_NOW_CAM", cam_data)
sc.collection.objects.link(cam)
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_percentage = 100
try:
    sc.eevee.taa_render_samples = 64
except Exception:
    pass
sc.camera = cam

def look_at(o, t):
    o.rotation_euler = (Vector(t) - o.location).to_track_quat('-Z', 'Y').to_euler()

shots = [
    ("west_front", (-9.95, 3.60, 1.20), (-9.95, 5.45, 1.35), 50, 1000, 700),
    ("west_34",    (-9.20, 3.90, 1.50), (-9.95, 5.45, 1.35), 50, 1000, 700),
    ("east_front", (9.34, 3.60, 1.20), (9.34, 5.45, 1.35), 50, 1000, 700),
    ("west_wide",  (-8.40, 0.60, 2.20), (-10.10, 5.50, 1.10), 35, 1000, 700),
]
try:
    for name, pos, tgt, lens, rx, ry in shots:
        sc.render.resolution_x = rx
        sc.render.resolution_y = ry
        cam.location = Vector(pos)
        cam_data.lens = lens
        look_at(cam, tgt)
        sc.render.filepath = os.path.join(OUT, "%s.png" % name)
        bpy.ops.render.render(write_still=True)
        print("rendered", name)
except Exception:
    print("ERROR"); print(traceback.format_exc())
finally:
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)
    sc.render.engine = keep["engine"]
    sc.render.resolution_x = keep["rx"]
    sc.render.resolution_y = keep["ry"]
    sc.render.resolution_percentage = keep["pct"]
    sc.camera = keep["cam"]
print("DONE_RENDER_NOW")
