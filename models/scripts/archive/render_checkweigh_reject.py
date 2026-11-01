# -*- coding: utf-8 -*-
"""CHECKWEIGH 剔除演示关键帧渲染（活场景，不保存 .blend）。

输出：models/preview/checkweigh_reject_<frame>.png
"""
import bpy
import os
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT, exist_ok=True)
FRAMES = (18, 26, 30, 34, 40, 48, 58)
sc = bpy.context.scene

old = {
    "engine": sc.render.engine,
    "res": (sc.render.resolution_x, sc.render.resolution_y,
            sc.render.resolution_percentage),
    "fmt": sc.render.image_settings.file_format,
    "cam": sc.camera,
    "samples": getattr(sc.eevee, "taa_render_samples", None),
    "frame": sc.frame_current,
    "exposure": sc.view_settings.exposure,
}

cam_d = bpy.data.cameras.new("_cr_cam")
cam_d.lens = 40
cam = bpy.data.objects.new("_cr_cam", cam_d)
sc.collection.objects.link(cam)
cam.location = Vector((4.25, -0.55, 1.12))
cam.rotation_mode = "QUATERNION"
cam.rotation_quaternion = (
    Vector((3.45, -0.33, 0.66)) - cam.location
).to_track_quat("-Z", "Y")
sc.camera = cam

hidden = []
for o in bpy.data.objects:
    if (o.name.startswith("CHECKWEIGH_001__glass_")
            or o.name == "CHECKWEIGH_001__metal_c9ced2"):
        hidden.append((o, o.hide_render))
        o.hide_render = True

# 临时把剔除纸片标红，便于看清落点（渲染后恢复）
part = bpy.data.objects.get("DEMO_reject_part")
orig_mats = []
probe_mat = None
if part is not None:
    orig_mats = list(part.data.materials)
    probe_mat = bpy.data.materials.new("_reject_probe_red")
    probe_mat.diffuse_color = (0.9, 0.08, 0.08, 1.0)
    probe_mat.use_nodes = False
    for i in range(len(part.data.materials)):
        part.data.materials[i] = probe_mat

lights = []
for nm, pos, en in [("_crk", (4.4, -1.4, 2.4), 380.0),
                    ("_crf", (2.7, 0.4, 1.9), 180.0)]:
    d = bpy.data.lights.new(nm, type="AREA")
    d.energy = en
    d.size = 3.0
    o = bpy.data.objects.new(nm, d)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector((3.55, -0.38, 0.5)) - o.location).to_track_quat("-Z", "Y").to_euler()
    lights.append((o, d))

sc.view_settings.exposure = -0.4
sc.render.engine = "BLENDER_EEVEE"
if old["samples"] is not None:
    sc.eevee.taa_render_samples = 32
sc.render.resolution_x = 960
sc.render.resolution_y = 540
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"

for f in FRAMES:
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT, f"checkweigh_reject_{f:03d}.png")
    print("render", f, "->", sc.render.filepath)
    bpy.ops.render.render(write_still=True)

sc.render.engine = old["engine"]
(sc.render.resolution_x, sc.render.resolution_y,
 sc.render.resolution_percentage) = old["res"]
sc.render.image_settings.file_format = old["fmt"]
sc.camera = old["cam"]
if old["samples"] is not None:
    sc.eevee.taa_render_samples = old["samples"]
sc.frame_set(old["frame"])
sc.view_settings.exposure = old["exposure"]
if part is not None and probe_mat is not None:
    for i, m in enumerate(orig_mats):
        part.data.materials[i] = m
    bpy.data.materials.remove(probe_mat)
for o, hr in hidden:
    o.hide_render = hr
for o, d in lights:
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.lights.remove(d)
cam_d2 = cam.data
bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_d2)
print("done (未保存 .blend)")
