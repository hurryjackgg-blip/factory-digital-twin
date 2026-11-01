# -*- coding: utf-8 -*-
"""VISION 检测/剔除验证渲染（活场景，不保存 .blend）。

输出：models/preview/vision_check_020/040/070/090.png
使用 DEMO_CAMERA 的分镜 1 机位（1~90 帧）。
"""
import bpy
import os
from mathutils import Vector

OUT_DIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT_DIR, exist_ok=True)
FRAMES = (20, 40, 70, 90)

sc = bpy.context.scene
old = {
    "engine": sc.render.engine,
    "res": (sc.render.resolution_x, sc.render.resolution_y,
            sc.render.resolution_percentage),
    "fmt": sc.render.image_settings.file_format,
    "cam": sc.camera,
    "samples": getattr(sc.eevee, "taa_render_samples", None),
    "frame": sc.frame_current,
    "fstart": sc.frame_start,
    "fend": sc.frame_end,
    "fps": sc.render.fps,
}

cam = bpy.data.objects.get("DEMO_CAMERA")
if cam is not None:
    sc.camera = cam

# 验证剖视：临时隐藏 VISION 玻璃门，看清内部剔除
hidden = []
for o in bpy.data.objects:
    if o.name.startswith("VISION_001__glass_"):
        hidden.append((o, o.hide_render))
        o.hide_render = True

lights = []
for nm, pos, en, sz in [("_vs_key", (3.0, 2.5, 4.0), 1200.0, 5.0),
                        ("_vs_fill", (-0.5, 1.5, 3.0), 500.0, 4.0),
                        ("_vs_rim", (1.0, -2.0, 3.5), 700.0, 4.0)]:
    d = bpy.data.lights.new(nm, type="AREA")
    d.energy = en
    d.size = sz
    o = bpy.data.objects.new(nm, d)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (
        Vector((0.7, -0.2, 0.9)) - o.location
    ).to_track_quat("-Z", "Y").to_euler()
    lights.append((o, d))

sc.render.engine = "BLENDER_EEVEE"
if old["samples"] is not None:
    sc.eevee.taa_render_samples = 20
sc.render.resolution_x = 960
sc.render.resolution_y = 540
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"

for f in FRAMES:
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT_DIR, f"vision_check_{f:03d}.png")
    print(f"### render {f} -> {sc.render.filepath}")
    bpy.ops.render.render(write_still=True)

# 状态灯近景：黄/红/绿
cam2_d = bpy.data.cameras.new("_vision_light_cam")
cam2_d.lens = 80
cam2 = bpy.data.objects.new("_vision_light_cam", cam2_d)
sc.collection.objects.link(cam2)
cam2.rotation_mode = "QUATERNION"
cam2.location = Vector((1.20, 1.80, 2.30))
cam2.rotation_quaternion = (
    Vector((0.47, -0.62, 2.10)) - cam2.location
).to_track_quat("-Z", "Y")
sc.camera = cam2
for f in (1, 35, 70):
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT_DIR, f"vision_light_{f:03d}.png")
    print(f"### render light {f} -> {sc.render.filepath}")
    bpy.ops.render.render(write_still=True)
cam2_d2 = cam2.data
bpy.data.objects.remove(cam2, do_unlink=True)
bpy.data.cameras.remove(cam2_d2)
sc.camera = cam

# 恢复
sc.render.engine = old["engine"]
(sc.render.resolution_x, sc.render.resolution_y,
 sc.render.resolution_percentage) = old["res"]
sc.render.image_settings.file_format = old["fmt"]
sc.camera = old["cam"]
if old["samples"] is not None:
    sc.eevee.taa_render_samples = old["samples"]
sc.frame_start, sc.frame_end = old["fstart"], old["fend"]
sc.render.fps = old["fps"]
sc.frame_set(old["frame"])
for o, hr in hidden:
    o.hide_render = hr
for o, d in lights:
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.lights.remove(d)
print("### VISION 渲染完成，设置已恢复（未保存 .blend）")
