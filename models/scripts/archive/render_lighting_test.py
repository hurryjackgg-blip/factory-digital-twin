# -*- coding: utf-8 -*-
"""布光测试渲染：用 DEMO_CAMERA 渲染 4 段分镜代表帧（不保存 .blend）。"""
import bpy
import os

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene

old = (sc.render.engine,
       sc.render.resolution_x, sc.render.resolution_y,
       sc.render.resolution_percentage,
       sc.render.image_settings.file_format,
       sc.frame_current,
       getattr(sc.eevee, "taa_render_samples", None))

sc.render.engine = "BLENDER_EEVEE"
if old[6] is not None:
    sc.eevee.taa_render_samples = 32
sc.render.resolution_x = 960
sc.render.resolution_y = 540
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"

for f in (60, 160, 260, 330):
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT, f"lighting_test_{f:03d}.png")
    print("render", f, "->", sc.render.filepath)
    bpy.ops.render.render(write_still=True)

sc.render.engine = old[0]
(sc.render.resolution_x, sc.render.resolution_y,
 sc.render.resolution_percentage) = old[1:4]
sc.render.image_settings.file_format = old[4]
if old[6] is not None:
    sc.eevee.taa_render_samples = old[6]
sc.frame_set(old[5])
print("done (未保存 .blend)")
