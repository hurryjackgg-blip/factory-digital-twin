# -*- coding: utf-8 -*-
"""Render AFTER views of the three replaced props (EEVEE, temporary camera)."""
import bpy
import os
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\props\after"
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
keep = {"engine": sc.render.engine, "rx": sc.render.resolution_x, "ry": sc.render.resolution_y,
        "pct": sc.render.resolution_percentage, "cam": sc.camera}

cam_data = bpy.data.cameras.new("TMP_PROP_CAM")
cam = bpy.data.objects.new("TMP_PROP_CAM", cam_data)
sc.collection.objects.link(cam)
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = 1100
sc.render.resolution_y = 760
sc.render.resolution_percentage = 100
try:
    sc.eevee.taa_render_samples = 32
except Exception:
    pass
sc.camera = cam

def look_at(o, t):
    o.rotation_euler = (Vector(t) - o.location).to_track_quat('-Z', 'Y').to_euler()

shots = [
    ("bin_wide", (-12.35, -5.10, 1.45), (-11.15, -3.45, 0.50), 32),
    ("bin_front", (-9.70, -2.40, 1.55), (-11.15, -3.55, 0.50), 40),
    ("bin_aisle", (-10.30, -5.60, 0.95), (-11.10, -3.60, 0.55), 35),
    ("ext_a", (-10.0, 3.80, 1.10), (-10.0, 5.20, 0.40), 45),
    ("ext_a_side", (-11.35, 4.10, 0.85), (-10.15, 5.20, 0.32), 45),
    ("ext_b", (8.0, 3.80, 1.10), (8.0, 5.20, 0.40), 45),
    ("workpiece_cycle", (-5.00, 0.10, 1.28), (-4.35, 0.558, 0.60), 45),
    ("workpiece_buffer", (3.19, -2.20, 0.98), (3.00, -2.40, 0.80), 85),
]
for name, pos, tgt, lens in shots:
    cam.location = Vector(pos)
    cam_data.lens = lens
    look_at(cam, tgt)
    sc.render.filepath = os.path.join(OUT, "%s.png" % name)
    bpy.ops.render.render(write_still=True)
    print("rendered", name)

bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_data, do_unlink=True)
sc.render.engine = keep["engine"]
sc.render.resolution_x = keep["rx"]
sc.render.resolution_y = keep["ry"]
sc.render.resolution_percentage = keep["pct"]
sc.camera = keep["cam"]
print("DONE_RENDER_AFTER")
