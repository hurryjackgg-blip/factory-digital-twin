# -*- coding: utf-8 -*-
"""PACKER 进料交接：DEMO_part_0/1 只在进料口 x4.06 出现，避免与直队重叠。

背景：
- 直队 8 件在 x2.76~4.00 单车道运输（fix_nameplate_straight_queue.py）；
- 原 DEMO_part_0/1 从 x3.50 沿斜坡走到 x4.06，与直队在 3.50~4.00 重叠。
- 本脚本把 DEMO_part 前段（进进料口之前）固定到 x4.06 / z0.90~0.936，
  只在低位进料口内出现，直队负责带面段。

只改 location 的 x/z 关键帧数值，不增删帧，可重复运行。
"""
import bpy

HANDOFF_X = 4.06
SPECS = {
    "DEMO_part_0": {1: 0.900, 6: 0.905, 11: 0.915, 21: 0.925},
    "DEMO_part_1": {70: 0.900, 80: 0.915, 90: 0.925, 100: 0.930},
}

for nm, zmaps in SPECS.items():
    ob = bpy.data.objects.get(nm)
    if ob is None or not ob.animation_data or not ob.animation_data.action:
        print("### 跳过", nm)
        continue
    changed = 0
    for fc in ob.animation_data.action.fcurves:
        if fc.data_path != "location":
            continue
        for kp in fc.keyframe_points:
            f = int(round(kp.co[0]))
            if f not in zmaps:
                continue
            if fc.array_index == 0:          # x
                kp.co[1] = HANDOFF_X
                changed += 1
            elif fc.array_index == 2:        # z
                kp.co[1] = zmaps[f]
                changed += 1
        fc.update()
    print(f"### {nm}: 修改 {changed} 个关键帧 -> x{HANDOFF_X}")

bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
print("### PACKER 进料交接完成")
