# -*- coding: utf-8 -*-
"""PACKER_001 精细化验收预览（活场景，不保存 .blend）。

输出：
  models/preview/packer_refined_{3q_front,front,3q_back,side,top,former,cabinet,jaw}.png

隔离 PACKER 包装机本体 + 袋钳 + 膜卷 + 进出料带，临时相机/灯光；
渲染后恢复用户相机、引擎、分辨率、采样、帧号、隐藏状态。
"""
import bpy
import os
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT, exist_ok=True)
KEEP = ("PACKER_001", "bag_jaw", "film_roll", "status_light.008",
        "belt.003", "feed_belt")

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

cam_data = bpy.data.cameras.new("_packer_ref_cam")
cam_data.lens = 58
cam = bpy.data.objects.new("_packer_ref_cam", cam_data)
sc.collection.objects.link(cam)
cam.rotation_mode = "QUATERNION"
sc.camera = cam

lights = []
for nm, pos, energy, size in (
        ("_pr_key", (3.2, -2.6, 2.9), 240.0, 4.5),
        ("_pr_fill", (6.6, -1.6, 1.9), 110.0, 3.5),
        ("_pr_rim", (4.6, 2.8, 2.8), 150.0, 4.0),
        ("_pr_top", (4.55, -0.2, 4.4), 70.0, 3.0)):
    d = bpy.data.lights.new(nm, "AREA")
    d.energy = energy
    d.size = size
    o = bpy.data.objects.new(nm, d)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector((4.55, -0.12, 0.95)) - o.location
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
    "3q_front": ((6.90, 3.10, 2.50), (4.55, -0.05, 1.15)),
    "front": ((4.55, 3.60, 1.45), (4.55, -0.05, 1.15)),
    "3q_back": ((2.60, -3.00, 2.30), (4.55, -0.05, 1.15)),
    "side": ((7.00, -0.10, 1.50), (4.55, -0.10, 1.10)),
    "overview": ((5.60, -2.60, 3.20), (4.50, -0.15, 1.20)),
    "hopper": ((4.55, -2.00, 2.60), (4.55, -0.20, 1.95)),
    "cabinet": ((4.55, 1.70, 0.85), (4.55, 0.15, 0.50)),
}
for name, (pos, target) in views.items():
    cam.location = pos
    cam.rotation_quaternion = (Vector(target) - Vector(pos)
                               ).to_track_quat("-Z", "Y")
    sc.render.filepath = os.path.join(OUT, "packer_refined_%s.png" % name)
    print("### render", name, "->", sc.render.filepath)
    bpy.ops.render.render(write_still=True)

# 舱内特写：临时隐藏玻璃
glass = bpy.data.objects.get("PACKER_001__glass_cfe0ea")
g_hide = glass.hide_render if glass else None
if glass:
    glass.hide_render = True

cam.location = (4.55, -1.35, 1.95)
cam.rotation_quaternion = (Vector((4.55, -0.20, 1.72)) - Vector(cam.location)
                           ).to_track_quat("-Z", "Y")
sc.render.filepath = os.path.join(OUT, "packer_refined_former.png")
print("### render former ->", sc.render.filepath)
bpy.ops.render.render(write_still=True)

# 袋钳咬合帧（112~126 之间）
sc.frame_set(118)
cam.location = (3.80, -1.05, 1.30)
cam.rotation_quaternion = (Vector((4.55, -0.20, 1.15)) - Vector(cam.location)
                           ).to_track_quat("-Z", "Y")
sc.render.filepath = os.path.join(OUT, "packer_refined_jaw.png")
print("### render jaw ->", sc.render.filepath)
bpy.ops.render.render(write_still=True)
if glass:
    glass.hide_render = g_hide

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
print("### PACKER 预览完成，设置已恢复（未保存 .blend）")
