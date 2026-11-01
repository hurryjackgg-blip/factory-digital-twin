# -*- coding: utf-8 -*-
"""PACKER 进料通道专项验证渲染（活场景，不保存 .blend）。

输出：models/preview/packer_feed_100/110/118/128/140/180.png
- 960×540，EEVEE，20 samples；
- 临时相机从 -z 操作侧看 PACKER 进料/顶斗/成型筒/袋；
- 渲染后恢复引擎、分辨率、相机、帧、灯并删除临时相机/灯。
"""
import bpy
import os
from mathutils import Vector

OUT_DIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT_DIR, exist_ok=True)
FRAMES = (100, 110, 118, 128, 140, 180)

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

cam_d = bpy.data.cameras.new("_packer_feed_cam")
cam_d.lens = 45
cam = bpy.data.objects.new("_packer_feed_cam", cam_d)
sc.collection.objects.link(cam)
cam.rotation_mode = "QUATERNION"
cam.location = Vector((5.55, 3.00, 2.45))
cam.rotation_quaternion = (
    Vector((4.42, -0.20, 1.45)) - cam.location
).to_track_quat("-Z", "Y")
sc.camera = cam

# 验证渲染用剖视：临时隐藏 PACKER 玻璃，看清进料/顶斗/钳口/袋
hidden = []
for o in bpy.data.objects:
    if o.name.startswith("PACKER_001__glass_"):
        hidden.append((o, o.hide_render))
        o.hide_render = True

lights = []
for nm, pos, en, sz in [("_pf_key", (6.5, 3.2, 4.5), 1100.0, 5.0),
                        ("_pf_fill", (3.0, 2.0, 3.0), 450.0, 4.0),
                        ("_pf_rim", (5.0, -2.0, 4.0), 650.0, 4.0)]:
    d = bpy.data.lights.new(nm, type="AREA")
    d.energy = en
    d.size = sz
    o = bpy.data.objects.new(nm, d)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (
        Vector((4.6, -0.2, 1.1)) - o.location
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
    sc.render.filepath = os.path.join(OUT_DIR, f"packer_feed_{f:03d}.png")
    print(f"### render {f} -> {sc.render.filepath}")
    bpy.ops.render.render(write_still=True)

# 侧 3/4 视：从 +x / -z 看膜卷 -> 导辊 -> 领口，膜幅不再是一条边线
cam.location = Vector((6.30, -1.60, 2.20))
cam.rotation_quaternion = (
    Vector((4.20, -0.05, 1.35)) - cam.location
).to_track_quat("-Z", "Y")
for f in FRAMES:
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT_DIR, f"packer_film_side_{f:03d}.png")
    print(f"### render side {f} -> {sc.render.filepath}")
    bpy.ops.render.render(write_still=True)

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
cam_d2 = cam.data
bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_d2)
print("### PACKER 进料渲染完成，设置已恢复（未保存 .blend）")
