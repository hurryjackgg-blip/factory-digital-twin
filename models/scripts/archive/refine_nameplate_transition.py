# -*- coding: utf-8 -*-
"""给 PACKER 的压印铭牌料片补可见过渡 + 压印标记（活场景补丁）。

现状：`DEMO_part_*` 到 `start+115` 后在袋口位置直接 scale 1→0，
没有“落进袋内/停稳”的过渡，看起来像消失。这里：
- 保留原进料/下落路径，最后 4 帧落到袋底并轻微摆动；
- 在袋内再停留几帧，随后才隐藏（隐藏点被袋体挡住）；
- 给料片加一块压印标记 `DEMO_part_stamp_*`，让它读作铭牌而不是白片；
- 不重跑整段 animate_packaging.py，避免改动 VISION/其他 DEMO 状态。

用法：
    python models\\scripts\\blender_bridge.py codefile models\\scripts\\refine_nameplate_transition.py
"""
import bpy
import bmesh

coll = bpy.data.collections.get("DEMO_ANIM")
if coll is None:
    print("### 没有 DEMO_ANIM，未修改")
    raise SystemExit

PART_SCHEDULE = [(0, 3.80, 0.753), (10, 3.88, 0.801),
                 (20, 3.98, 0.876), (30, 4.06, 0.936),
                 (36, 4.06, 0.925), (80, 4.06, 1.980),
                 (88, 4.50, 2.030), (100, 4.55, 1.700),
                 (110, 4.55, 1.250), (114, 4.55, 1.040)]

STAMP_MAT = "mat_stamp_001"
if bpy.data.materials.get(STAMP_MAT) is None:
    STAMP_MAT = "mat_16191c_0.30_0.55_1.00"


def kf_loc(ob, frame, x, y, z):
    ob.location = (x, y, z)
    ob.keyframe_insert(data_path="location", frame=frame)


def kf_scale(ob, frame, s):
    ob.scale = (s, s, s)
    ob.keyframe_insert(data_path="scale", frame=frame)


def kf_rot_y(ob, frame, angle):
    ob.rotation_euler[1] = angle
    ob.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)


def make_stamp(name, parent):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 0.032
        v.co.y *= 0.018
        v.co.z *= 0.0012
    bm.to_mesh(me)
    bm.free()
    m = bpy.data.materials.get(STAMP_MAT)
    if m:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.parent = parent
    # 料片顶面：厚 4mm，半高 2mm；压印标记贴在顶面
    ob.location = (0.0, 0.0, 0.0026)
    return ob


for i, start in enumerate((1, 80)):
    ob = bpy.data.objects.get(f"DEMO_part_{i}")
    if ob is None:
        print("### 缺 DEMO_part", i)
        continue
    # 清旧关键帧和旧压印标记
    ob.animation_data_clear()
    for ch in list(ob.children):
        me = ch.data if ch.type == "MESH" else None
        bpy.data.objects.remove(ch, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    stamp = make_stamp(f"DEMO_part_stamp_{i}", ob)

    init_x = 3.80 if i == 0 else 3.55
    kf_loc(ob, 1, init_x, -0.20, 0.753)
    kf_scale(ob, 1, 1.0 if i == 0 else 0.0)
    kf_rot_y(ob, 1, 0.0)
    if start > 1:
        kf_loc(ob, start - 10, init_x, -0.20, 0.753)
        kf_scale(ob, start - 10, 1.0)
        kf_loc(ob, start, 3.80, -0.20, 0.753)
        kf_rot_y(ob, start - 10, 0.0)
        kf_rot_y(ob, start, 0.0)

    for dt, xx, yy in PART_SCHEDULE:
        kf_loc(ob, start + dt, xx, -0.20, yy)
    kf_rot_y(ob, start + 10, -0.64)
    kf_rot_y(ob, start + 36, -0.64)
    kf_rot_y(ob, start + 42, 0.0)

    # 进入袋内：从筒底再落 2cm，轻微摆动后停稳；不要立刻 scale 0
    kf_loc(ob, start + 118, 4.55, -0.20, 1.020)
    kf_rot_y(ob, start + 118, 0.18)
    kf_loc(ob, start + 122, 4.55, -0.20, 1.015)
    kf_rot_y(ob, start + 122, 0.0)
    kf_scale(ob, start + 126, 1.0)
    kf_scale(ob, start + 127, 0.0)   # 已在袋内，隐藏点被袋体挡住

bpy.context.view_layer.update()
print("### 铭牌过渡补丁完成：落袋/停稳/压印标记；未重跑其他 DEMO")
