# -*- coding: utf-8 -*-
"""修 PACKER 送料穿模：料片在锥形肩部段隐藏，进筒后再出现（活场景，幂等）。

问题（用户截图 2）：DEMO_part 从 x4.06 z1.98 横移到 x4.55，再下到 z1.25，
正好横穿成型锥肩；50mm 料片与锥面相交。

处理：在料片进入顶斗（z≈1.98）后 scale 0，到视窗筒内（z≈1.3）再 scale 1；
中间被顶斗/机罩遮挡，不再穿锥肩。

DEMO_part_0：f81 隐藏，f105 出现；
DEMO_part_1：f160 隐藏，f184 出现（其路径整体偏移 80 帧）。
"""
import bpy

SPECS = {
    "DEMO_part_0": [(81, 0.0), (105, 1.0)],
    "DEMO_part_1": [(160, 0.0), (184, 1.0)],
}

for nm, keys in SPECS.items():
    ob = bpy.data.objects.get(nm)
    if ob is None or not ob.animation_data or not ob.animation_data.action:
        print("### 跳过", nm)
        continue
    for f, val in keys:
        ob.scale = (val, val, val)
        ob.keyframe_insert(data_path="scale", frame=f)
    for fc in ob.animation_data.action.fcurves:
        if fc.data_path == "scale":
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
            fc.update()
    print("###", nm, "隐藏段", keys)

bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
print("### PACKER 送料隐藏段完成")
