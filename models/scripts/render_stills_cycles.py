# -*- coding: utf-8 -*-
"""用 Cycles 渲染 9 张分镜/总览静帧（1280x720，256 samples + denoise）。

输出: models/preview/stills_cycles/01_vision.png ... 09_overview_plus_y.png
只读动画与场景灯光；渲染完恢复帧号、分辨率、采样数、引擎。
运行: python blender_bridge.py codefile ../scripts/render_stills_cycles.py
"""
import bpy
import os
import time

OUT_DIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\stills_cycles"
SAMPLES = 256
RES_X, RES_Y = 1280, 720

SHOTS = [
    (23, "01_vision"),
    (68, "02_checkweigh"),
    (111, "03_packer_former"),
    (153, "04_bag_release"),
    (198, "05_packer_wide"),
    (238, "06_sealer_close"),
    (273, "07_sealer_wide"),
    (301, "08_table"),
    (360, "09_overview_plus_y"),
]

sc = bpy.context.scene
os.makedirs(OUT_DIR, exist_ok=True)

old_engine = sc.render.engine
old_samples = sc.cycles.samples
old_device = sc.cycles.device
old_denoise = sc.cycles.use_denoising
old_frame = sc.frame_current
old_path = sc.render.filepath
old_pct = sc.render.resolution_percentage
old_x, old_y = sc.render.resolution_x, sc.render.resolution_y

try:
    bpy.ops.screen.animation_cancel(restore_frame=False)
except Exception as e:
    print("anim_cancel skip", e)

sc.render.engine = "CYCLES"
sc.cycles.device = "GPU"
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = RES_X, RES_Y
sc.render.resolution_percentage = 100

t0 = time.time()
for f, name in SHOTS:
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT_DIR, name + ".png")
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    print("rendered %s (f%d) %.1fs" % (name, f, time.time() - t1))

sc.render.engine = old_engine
sc.cycles.samples = old_samples
sc.cycles.device = old_device
sc.cycles.use_denoising = old_denoise
sc.render.resolution_x, sc.render.resolution_y = old_x, old_y
sc.render.resolution_percentage = old_pct
sc.render.filepath = old_path
sc.frame_set(old_frame)
print("done %.1fs; restored engine=%s samples=%d frame=%d"
      % (time.time() - t0, sc.render.engine, sc.cycles.samples, sc.frame_current))
