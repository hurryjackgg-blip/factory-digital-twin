# -*- coding: utf-8 -*-
"""DEMO_part_1 滑道段抬 4 mm，避免被新增带面盖住（幂等）。

只改 z 首键（帧 1，0.753 -> 0.757），其余键不动；
已抬过的（>=0.756）直接跳过。
"""
import bpy

ob = bpy.data.objects.get("DEMO_part_1")
if ob is None or not ob.animation_data or not ob.animation_data.action:
    raise SystemExit("DEMO_part_1 / action 缺失")

act = ob.animation_data.action
fcs = list(act.fcurves)
try:
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                fcs.extend(cb.fcurves)
except Exception:
    pass

done = 0
for fc in fcs:
    if fc.data_path != "location" or fc.array_index != 2:
        continue
    for kp in fc.keyframe_points:
        if abs(kp.co[0] - 1.0) < 0.01 and 0.750 < kp.co[1] < 0.755:
            d = 0.004
            kp.co[1] += d
            kp.handle_left[1] += d
            kp.handle_right[1] += d
            done += 1
    try:
        fc.update()
    except Exception:
        pass

print("raised keys", done, "action", act.name)
print("frame1 loc", tuple(round(v, 4) for v in ob.location))
