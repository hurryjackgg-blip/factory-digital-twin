# -*- coding: utf-8 -*-
"""渲染分镜验收帧：每段中点 + 拉远终点，输出到 preview/shot_*.png。

运行: python blender_bridge.py codefile ../scripts/render_shot_list.py
只读动画、不改场景数据；渲染后恢复用户帧/输出路径。
"""
import bpy
import os

sc = bpy.context.scene
out_dir = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(out_dir, exist_ok=True)

# 每段中点；360 为拉远终点
FRAMES = [23, 68, 111, 153, 198, 238, 273, 301, 360]

old_frame = sc.frame_current
old_path = sc.render.filepath
old_pct = sc.render.resolution_percentage

try:
    bpy.ops.screen.animation_cancel(restore_frame=False)
except Exception as e:
    print("anim_cancel skip", e)

sc.render.resolution_percentage = 100

for f in FRAMES:
    sc.frame_set(f)
    sc.render.filepath = os.path.join(out_dir, f"shot_f{f:03d}.png")
    bpy.ops.render.render(write_still=True)
    cam = bpy.data.objects["DEMO_CAMERA"]
    p = cam.matrix_world.translation
    print(f"rendered f{f} cam=({p.x:+.2f},{p.y:+.2f},{p.z:+.2f}) lens={cam.data.lens:.0f}")

sc.render.filepath = old_path
sc.render.resolution_percentage = old_pct
sc.frame_set(old_frame)
print("restored frame", sc.frame_current)
