# -*- coding: utf-8 -*-
"""FEEDER_001 吸头：缸体固定、只让下部活塞杆+吸嘴伸缩（活场景补丁）。

第十八轮把 suction_head 的横向移动冻结后，整个吸头组件仍随
suction_head.location.z 上下移动（0.9475~1.050，行程 102.5 mm），
上部灰色缸体跟着一起下探。用户要求：

    "此段动画伸缩只要下面那个金属杆伸缩，上面的部分不要运动"

做法：把缸体两件从 suction_head 改挂到 FEEDER_001（在静止帧 1 保持
世界变换），使它们不再受 suction_head 的 z 动画影响；下部细杆、吸嘴
与 DEMO_feeder_rod、carry_001 继续随 suction_head 伸缩。

对象对应关系（静止帧 1，Blender z）：
    suction_head__metal_c2c6cb  缸体外壳 Ø70  0.939~1.076  ← 固定
    suction_head__dark_2b3339   缸体顶部垫圈   1.019~1.029  ← 固定
    suction_head__metal_d5d8dc  细活塞杆 Ø16   0.887~0.953  ← 随动
    suction_head__metal_8d9aa0  杆端接头 Ø24   0.884~0.900  ← 随动
    suction_head__painted_2a5fa8 蓝色吸嘴      0.854~0.886  ← 随动
    DEMO_feeder_rod             外伸杆（scale.z 驱动，顶面恒 0.939）

幂等：已在 FEEDER_001 子级下则跳过，可反复运行。

回退（恢复第十八轮的整头上下移动）：
    for nm in ("suction_head__metal_c2c6cb", "suction_head__dark_2b3339"):
        o = bpy.data.objects[nm]
        o.parent = bpy.data.objects["suction_head"]
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.location = (0.0, 0.0, 0.0)

用法：
    python models\\scripts\\blender_bridge.py codefile models\\scripts\\fix_feeder_upper_static.py
"""
import bpy
from mathutils import Matrix

STATIC = ["suction_head__metal_c2c6cb", "suction_head__dark_2b3339"]
PARENT_NAME = "FEEDER_001"
HEAD_NAME = "suction_head"
CHECK_FRAMES = (1, 40, 96, 181)


def world_z_range(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    oe = obj.evaluated_get(dg)
    vs = [oe.matrix_world @ v.co for v in oe.data.vertices]
    return min(v.z for v in vs), max(v.z for v in vs)


sc = bpy.context.scene
orig_frame = sc.frame_current
parent = bpy.data.objects.get(PARENT_NAME)
head = bpy.data.objects.get(HEAD_NAME)

if parent is None or head is None:
    print("### 找不到 %s / %s，未修改" % (PARENT_NAME, HEAD_NAME))
else:
    changed = 0
    sc.frame_set(1)                     # 静止姿态，保证固定件落在 0.939~1.076
    bpy.context.view_layer.update()
    for nm in STATIC:
        o = bpy.data.objects.get(nm)
        if o is None:
            print("### 缺少对象", nm)
            continue
        if o.parent is parent:
            print("skip %s：已经是 %s 的子级" % (nm, PARENT_NAME))
            continue
        mw = o.matrix_world.copy()
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_world = mw
        changed += 1
        print("reparent %s -> %s，loc=%s" % (
            nm, PARENT_NAME, tuple(round(v, 4) for v in o.location)))
    sc.frame_set(orig_frame)
    bpy.context.view_layer.update()
    print("### 改动 %d 件；当前帧 %d" % (changed, sc.frame_current))

for f in CHECK_FRAMES:
    sc.frame_set(f)
    bpy.context.view_layer.update()
    out = []
    for nm in STATIC + ["suction_head__painted_2a5fa8", "DEMO_feeder_rod"]:
        o = bpy.data.objects.get(nm)
        if o is None or o.type != "MESH":
            continue
        z0, z1 = world_z_range(o)
        out.append("%s z %.3f~%.3f" % (nm.replace("suction_head__", ""), z0, z1))
    print("f%-3d %s" % (f, " | ".join(out)))

sc.frame_set(orig_frame)
print("### 完成，帧已恢复到", sc.frame_current)
