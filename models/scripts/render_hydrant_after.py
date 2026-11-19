# -*- coding: utf-8 -*-
"""Render AFTER views of the new fire hydrant cabinets (EEVEE, temporary camera)."""
import bpy
import os
import traceback
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\hydrant\after"
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
keep = {"engine": sc.render.engine, "rx": sc.render.resolution_x, "ry": sc.render.resolution_y,
        "pct": sc.render.resolution_percentage, "cam": sc.camera}

cam_data = bpy.data.cameras.new("TMP_HYD_CAM")
cam = bpy.data.objects.new("TMP_HYD_CAM", cam_data)
sc.collection.objects.link(cam)
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_percentage = 100
try:
    sc.eevee.taa_render_samples = 80
except Exception:
    pass
sc.camera = cam

def look_at(o, t):
    o.rotation_euler = (Vector(t) - o.location).to_track_quat('-Z', 'Y').to_euler()

# name, cam pos, target, lens, res_x, res_y
shots = [
    ("west_front", (-10.00, 3.60, 1.15), (-10.00, 5.70, 1.02), 50, 1000, 700),
    ("west_34", (-9.10, 3.90, 1.45), (-10.00, 5.70, 1.02), 50, 1000, 700),
    ("west_wide", (-8.40, 0.60, 2.20), (-10.20, 5.60, 1.00), 35, 1000, 700),
    ("east_front", (8.00, 3.60, 1.15), (8.00, 5.70, 1.02), 50, 1000, 700),
    ("detail_door", (-9.80, 4.55, 1.10), (-9.95, 5.66, 0.98), 70, 1200, 900),
    ("detail_interior", (-10.05, 4.85, 1.06), (-10.02, 5.68, 0.94), 90, 1200, 900),
    ("detail_low", (-9.85, 4.30, 0.72), (-10.00, 5.70, 0.90), 55, 1200, 900),
    ("top_edge", (-9.90, 4.10, 1.95), (-10.00, 5.70, 1.45), 55, 1200, 900),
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
print("DONE_RENDER_AFTER_HYDRANT")
