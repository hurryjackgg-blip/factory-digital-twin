# -*- coding: utf-8 -*-
"""柱子近景渲染（临时相机，跑完显式删除并恢复用户帧/相机）。

配置从 C:\\Users\\GoodLuck\\AppData\\Local\\Temp\\shot_cfg.json 读：
  {"out_dir": "...", "tag": "before"}

约定（踩坑记录）：
- 渲染前 animation_cancel(restore_frame=False) + frame_set(1)，跑完恢复原帧
- 临时相机必须显式删除；scene.camera 必须还原
- EEVEE 输出 1200x1500 竖幅，模拟用户给的参考截图比例
"""
import bpy
import json
import math
import os
from mathutils import Vector

CFG = r"C:\Users\GoodLuck\AppData\Local\Temp\shot_cfg.json"
with open(CFG, "r", encoding="utf-8-sig") as f:   # PowerShell 写的文件带 BOM
    cfg = json.load(f)
OUT = cfg["out_dir"]
TAG = cfg["tag"]
os.makedirs(OUT, exist_ok=True)

sc = bpy.context.scene
user_frame = sc.frame_current
user_cam = sc.camera
sc.frame_set(1)

# 定位一根位于墙角网格上的柱子：取 (x=-12, y=-6) 那根
base = None
for o in bpy.data.objects:
    if o.name == '框架柱':
        base = o
        break
if base is None:
    raise RuntimeError("找不到 框架柱")
bx, by = base.matrix_world.translation.x, base.matrix_world.translation.y
bb = [base.matrix_world @ Vector(c) for c in base.bound_box]
zmin = min(v.z for v in bb); zmax = max(v.z for v in bb)
cx = sum(v.x for v in bb) / 8.0; cy = sum(v.y for v in bb) / 8.0

cam_data = bpy.data.cameras.new("__tmp_cam_data")
cam = bpy.data.objects.new("__tmp_cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam
cam_data.sensor_width = 36.0

VIEWS = [
    # name, camera pos, look-at, lens, res
    ("base_closeup", (cx + 1.55, cy + 1.55, 1.15), (cx, cy, 0.62), 60.0, (1200, 1500)),
    ("capital_closeup", (cx + 2.05, cy + 2.05, 6.05), (cx, cy, 5.12), 60.0, (1200, 1500)),
    ("row_wide", (cx + 9.0, cy + 4.0, 2.15), (cx + 3.0, cy, 1.75), 35.0, (1600, 900)),
    ("roof_joint", (cx + 3.6, cy + 3.4, 7.2), (cx + 0.6, cy - 0.4, 5.05), 50.0, (1600, 900)),
]

sc.render.engine = 'BLENDER_EEVEE'
sc.render.image_settings.file_format = 'PNG'
sc.render.film_transparent = False

written = []
for name, pos, tgt, lens, res in VIEWS:
    cam.location = Vector(pos)
    d = Vector(tgt) - Vector(pos)
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = d.to_track_quat('-Z', 'Y')
    cam_data.lens = lens
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(OUT, "hall_column_%s_%s.png" % (name, TAG))
    bpy.ops.render.render(write_still=True)
    written.append(sc.render.filepath)

# 清理 + 还原
sc.camera = user_cam
bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_data, do_unlink=True)
sc.frame_set(user_frame)

print("RENDERED " + " | ".join(written))
