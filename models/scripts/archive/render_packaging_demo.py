# -*- coding: utf-8 -*-
"""渲染包装段演示视频（活场景 + animate_packaging.py 的关键帧）。

输出：models/preview/packaging_demo.mp4
- 960×540 / 24 fps / 1~360 帧（15 s）/ EEVEE；
- 使用 DEMO_CAMERA 的 4 段分镜：VISION/OUTFEED -> PACKER -> SEALER -> TABLE；
- 渲染后恢复设置并删除临时灯，**不保存 .blend**。

用法：
    python models\\scripts\\blender_bridge.py codefile models\\scripts\\animate_packaging.py
    python models\\scripts\\blender_bridge.py codefile models\\scripts\\render_packaging_demo.py
"""
import bpy
import os
from mathutils import Vector

OUT_DIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT_DIR, exist_ok=True)
OUT_BASE = os.path.join(OUT_DIR, "packaging_demo")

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

# 相机：优先使用 animate_packaging.py 建好的 DEMO_CAMERA；
# 没有时临时建一台同样路径的相机。
cam = bpy.data.objects.get("DEMO_CAMERA")
made_cam = False
if cam is None:
    cam_d = bpy.data.cameras.new("_demo_cam")
    cam_d.lens = 38
    cam = bpy.data.objects.new("_demo_cam", cam_d)
    sc.collection.objects.link(cam)
    made_cam = True
    cam.rotation_mode = "QUATERNION"
    KEYS = [
        (1,   (2.8, -4.4, 2.7), (3.2, 0.0, 0.85)),
        (120, (6.2, -4.8, 2.8), (5.0, 0.0, 0.85)),
        (240, (9.0, -4.8, 2.8), (6.6, 0.0, 0.85)),
    ]
    for f, pos, tgt in KEYS:
        cam.location = Vector(pos)
        cam.rotation_quaternion = (Vector(tgt) - Vector(pos)).to_track_quat(
            "-Z", "Y")
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
sc.camera = cam

lights = []
for nm, pos, en, sz in [("_demo_key", (7.5, -4.5, 5.5), 1400.0, 5.0),
                        ("_demo_fill", (2.0, -3.0, 4.0), 600.0, 4.0),
                        ("_demo_rim", (9.0, 3.0, 4.5), 800.0, 4.0)]:
    d = bpy.data.lights.new(nm, type="AREA")
    d.energy = en
    d.size = sz
    o = bpy.data.objects.new(nm, d)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector((5.0, 0.0, 0.85)) - o.location).to_track_quat(
        "-Z", "Y").to_euler()
    lights.append((o, d))

sc.frame_start, sc.frame_end = 1, 360
sc.render.fps = 24

# 演示剖视：隐藏 VISION/PACKER 玻璃机罩，保留 PACKER 视窗筒
hidden = []
for o in bpy.data.objects:
    if o.name.startswith(("VISION_001__glass_", "PACKER_001__glass_")):
        hidden.append((o, o.hide_render))
        o.hide_render = True
sc.render.engine = "BLENDER_EEVEE"
if old["samples"] is not None:
    sc.eevee.taa_render_samples = 20
sc.render.resolution_x = 960
sc.render.resolution_y = 540
sc.render.resolution_percentage = 100
sc.render.film_transparent = False

# 该 Blender 构建不含 FFmpeg：先出 PNG 序列，再用外部 ffmpeg 编码。
TMP_DIR = os.path.join(OUT_DIR, "_demo_frames")
os.makedirs(TMP_DIR, exist_ok=True)
for f in os.listdir(TMP_DIR):
    if f.endswith(".png"):
        os.remove(os.path.join(TMP_DIR, f))
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = os.path.join(TMP_DIR, "frame_")

print("### 渲染演示 PNG 序列 ->", TMP_DIR)
bpy.ops.render.render(animation=True)
print("### PNG 序列完成，外部编码后输出", OUT_BASE + ".mp4")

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
if made_cam:
    cam_d = cam.data
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_d)
print("### 渲染设置已恢复（动画关键帧保留）")
