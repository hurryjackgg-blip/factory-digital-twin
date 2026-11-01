# -*- coding: utf-8 -*-
"""渲染 24 fps 演示视频帧序列（不改动画数据，用子帧采样提高帧率）。

原时间轴 1~360 帧 @ 12 fps（30 s）。输出 719 帧 @ 24 fps：
    输出第 i 帧 -> 原帧 f = 1 + (i-1) * 0.5
半帧落在 Bezier 曲线上，运动更顺；硬切点仍精确落在整帧。

输出: models/preview/frames_24fps/frame_0001.png ... frame_0719.png
之后用 ffmpeg 编码:
    ffmpeg -y -framerate 24 -i frames_24fps/frame_%04d.png \
           -c:v libx264 -pix_fmt yuv420p -crf 18 -movflags +faststart out.mp4

运行: python blender_bridge.py codefile ../scripts/render_demo_video.py
"""
import bpy
import os
import time

OUT_DIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\frames_24fps"
FPS_OUT = 24
N_OUT = 719          # 1 + (719-1)*0.5 = 360.0
RES_X, RES_Y = 1280, 720

sc = bpy.context.scene
os.makedirs(OUT_DIR, exist_ok=True)

old_frame = sc.frame_current
old_path = sc.render.filepath
old_pct = sc.render.resolution_percentage
old_x, old_y = sc.render.resolution_x, sc.render.resolution_y
old_fmt = sc.render.image_settings.file_format

try:
    bpy.ops.screen.animation_cancel(restore_frame=False)
except Exception as e:
    print("anim_cancel skip", e)

sc.render.resolution_x, sc.render.resolution_y = RES_X, RES_Y
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"

t0 = time.time()
for i in range(1, N_OUT + 1):
    f = 1.0 + (i - 1) * 0.5
    fi = int(f)
    sc.frame_set(fi, subframe=f - fi)
    sc.render.filepath = os.path.join(OUT_DIR, "frame_%04d.png" % i)
    bpy.ops.render.render(write_still=True)
    if i % 60 == 0 or i == N_OUT:
        el = time.time() - t0
        print("rendered %d/%d  %.1fs  eta %.1fs" % (i, N_OUT, el, el / i * (N_OUT - i)))

sc.render.filepath = old_path
sc.render.resolution_percentage = old_pct
sc.render.resolution_x, sc.render.resolution_y = old_x, old_y
sc.render.image_settings.file_format = old_fmt
sc.frame_set(old_frame)
print("done in %.1fs, restored frame %d" % (time.time() - t0, sc.frame_current))
