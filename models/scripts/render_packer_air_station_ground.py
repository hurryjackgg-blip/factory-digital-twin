# -*- coding: utf-8 -*-
"""PACKER 蓝色气动站落地 + 导管 验收预览（活场景，不保存 .blend）。

输出：
  models/preview/packer_air_ground_{3q,front,hose}.png

隔离 PACKER_001 + 地面，临时相机/灯光；渲染后恢复用户设置。
"""
import bpy
import os
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT, exist_ok=True)
KEEP = ("PACKER_001", "PACK_FLOOR")

sc = bpy.context.scene
try:
    bpy.ops.screen.animation_cancel(restore_frame=False)
except Exception:
    pass
old = {
    "frame": sc.frame_current,
    "cam": sc.camera,
    "engine": sc.render.engine,
    "res": (sc.render.resolution_x, sc.render.resolution_y,
            sc.render.resolution_percentage),
    "fmt": sc.render.image_settings.file_format,
    "samples": getattr(sc.eevee, "taa_render_samples", None),
}
hidden = {}
for o in bpy.data.objects:
    if o.type in ("MESH", "EMPTY"):
        keep = any(o.name.startswith(k) for k in KEEP)
        hidden[o.name] = o.hide_render
        o.hide_render = not keep

cam_data = bpy.data.cameras.new("_pneu_ref_cam")
cam_data.lens = 58
cam = bpy.data.objects.new("_pneu_ref_cam", cam_data)
sc.collection.objects.link(cam)
cam.rotation_mode = "QUATERNION"
sc.camera = cam

lights = []
for nm, pos, energy, size in (
        ("_pn_key", (3.10, -1.60, 2.00), 220.0, 3.0),
        ("_pn_fill", (4.40, 1.80, 1.20), 130.0, 2.5),
        ("_pn_rim", (2.80, 1.20, 1.60), 110.0, 2.0)):
    d = bpy.data.lights.new(nm, "AREA")
    d.energy = energy
    d.size = size
    o = bpy.data.objects.new(nm, d)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector((3.72, 0.48, 0.25)) - o.location
                        ).to_track_quat("-Z", "Y").to_euler()
    lights.append(o)

sc.render.engine = "BLENDER_EEVEE"
if old["samples"] is not None:
    sc.eevee.taa_render_samples = 48
sc.render.resolution_x = 1100
sc.render.resolution_y = 760
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.film_transparent = False

sc.frame_set(234)
views = {
    "3q": ((3.05, 1.95, 1.05), (3.74, 0.50, 0.26)),
    "front": ((3.72, 1.75, 0.55), (3.72, 0.50, 0.23)),
    "hose": ((4.46, 1.02, 0.52), (3.87, 0.38, 0.18)),
}
for name, (pos, target) in views.items():
    cam.location = pos
    cam.rotation_quaternion = (Vector(target) - Vector(pos)
                               ).to_track_quat("-Z", "Y")
    sc.render.filepath = os.path.join(OUT, "packer_air_ground_%s.png" % name)
    print("### render", name, "->", sc.render.filepath)
    bpy.ops.render.render(write_still=True)

for o in bpy.data.objects:
    if o.name in hidden:
        o.hide_render = hidden[o.name]
sc.camera = old["cam"]
sc.render.engine = old["engine"]
(sc.render.resolution_x, sc.render.resolution_y,
 sc.render.resolution_percentage) = old["res"]
sc.render.image_settings.file_format = old["fmt"]
if old["samples"] is not None:
    sc.eevee.taa_render_samples = old["samples"]
sc.frame_set(old["frame"])
for o in lights:
    d = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.lights.remove(d)
cd = cam.data
bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cd)
print("### PACKER 气动站预览完成，设置已恢复（未保存 .blend）")
