# -*- coding: utf-8 -*-
"""SEALER_001 精细化验收预览（活场景，不保存 .blend）。

输出：
  models/preview/sealer_refined_{3q,front,side,head,top,back}.png
  models/preview/sealer_refined_head_down.png（帧 172，压头下压）

隔离 SEALER + 胶带盘/压头/状态灯，临时相机/灯光；渲染后恢复
用户相机、引擎、分辨率、采样、帧号（默认帧 238）。
"""
import bpy
import os
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT, exist_ok=True)
KEEP = ("SEALER_001", "film_roll.001", "seal_head_", "DEMO_sealer",
        "status_light.009")

sc = bpy.context.scene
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
        keep = o.name.startswith(KEEP) and o.name != "DEMO_sealer_roll1_mark"
        hidden[o.name] = o.hide_render
        o.hide_render = not keep

cam_data = bpy.data.cameras.new("_sealer_ref_cam")
cam_data.lens = 60
cam = bpy.data.objects.new("_sealer_ref_cam", cam_data)
sc.collection.objects.link(cam)
cam.rotation_mode = "QUATERNION"
sc.camera = cam

lights = []
for nm, pos, energy, size in (
        ("_sr_key", (4.2, -2.8, 2.8), 520.0, 4.5),
        ("_sr_fill", (7.8, -1.6, 1.8), 240.0, 3.5),
        ("_sr_rim", (6.2, 2.6, 2.6), 340.0, 4.0),
        ("_sr_top", (6.2, -0.3, 4.2), 180.0, 3.0)):
    d = bpy.data.lights.new(nm, "AREA")
    d.energy = energy
    d.size = size
    o = bpy.data.objects.new(nm, d)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector((6.2, -0.15, 0.80)) - o.location
                        ).to_track_quat("-Z", "Y").to_euler()
    lights.append(o)

sc.render.engine = "BLENDER_EEVEE"
if old["samples"] is not None:
    sc.eevee.taa_render_samples = 48
sc.render.resolution_x = 1150
sc.render.resolution_y = 780
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.film_transparent = False

sc.frame_set(238)
views = {
    "3q": ((4.55, -2.40, 1.85), (6.18, -0.12, 0.86)),
    "front": ((6.15, -2.60, 1.05), (6.15, -0.12, 0.82)),
    "side": ((6.15, -1.15, 1.12), (6.15, -0.12, 0.92)),
    "head": ((5.20, -1.75, 1.35), (6.15, -0.16, 0.98)),
    "top": ((6.15, -0.18, 3.30), (6.15, -0.18, 0.78)),
    "back": ((7.65, 2.05, 1.80), (6.15, -0.12, 0.85)),
}
for name, (pos, target) in views.items():
    cam.location = pos
    cam.rotation_quaternion = (Vector(target) - Vector(pos)
                               ).to_track_quat("-Z", "Y")
    sc.render.filepath = os.path.join(OUT, "sealer_refined_%s.png" % name)
    print("### render", name, "->", sc.render.filepath)
    bpy.ops.render.render(write_still=True)

# 压头下压帧
sc.frame_set(172)
cam.location = (5.15, -1.75, 1.30)
cam.rotation_quaternion = (Vector((6.15, -0.16, 0.94)) - Vector(cam.location)
                           ).to_track_quat("-Z", "Y")
sc.render.filepath = os.path.join(OUT, "sealer_refined_head_down.png")
print("### render head_down ->", sc.render.filepath)
bpy.ops.render.render(write_still=True)

# 恢复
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
print("### SEALER 预览完成，设置已恢复（未保存 .blend）")
