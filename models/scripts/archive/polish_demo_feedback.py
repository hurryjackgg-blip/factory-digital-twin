# -*- coding: utf-8 -*-
"""按 2026-10-31 用户截图反馈做低风险修复（活场景，幂等，不保存 .blend）。

1. 整线放慢：fps 24 → 12（帧号不变，播放秒数翻倍）；
2. SEALER 第一个 Teflon 卷 `film_roll.001` 加随卷旋转的标记
   （原来只有光滑卷体，视觉上“不动”）；
3. TABLE 上两个袋终点错开：bag_1 从 x8.2 改到 x8.55，
   不再与 bag_0 完全重合。
"""
import bpy
import bmesh

F0, F1 = 1, 360

# ---- 1. 放慢 ----
sc = bpy.context.scene
sc.render.fps = 12
print("### fps ->", sc.render.fps)

# ---- 2. film_roll.001 旋转标记 ----
coll = bpy.data.collections.get("DEMO_ANIM")
if coll is None:
    coll = bpy.data.collections.new("DEMO_ANIM")
    sc.collection.children.link(coll)

roll = bpy.data.objects.get("film_roll.001")
if roll is not None:
    old = bpy.data.objects.get("DEMO_sealer_roll1_mark")
    if old is not None:
        me = old.data if old.type == "MESH" else None
        bpy.data.objects.remove(old, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new("DEMO_sealer_roll1_mark")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 0.012
        v.co.y *= 0.006
        v.co.z *= 0.012
    bm.to_mesh(me)
    bm.free()
    m = bpy.data.materials.get("mat_16191c_0.30_0.55_1.00")
    if m:
        me.materials.append(m)
    mark = bpy.data.objects.new("DEMO_sealer_roll1_mark", me)
    coll.objects.link(mark)
    mark.parent = roll
    mark.matrix_parent_inverse = roll.matrix_world.inverted()
    # 卷轴沿 Blender y；标记偏离轴 0.06 m，随卷绕 y 旋转即可见
    mark.location = (0.060, 0.0, 0.0)
    print("### film_roll.001 旋转标记已加")
else:
    print("### film_roll.001 缺失")

# ---- 3. bag_1 终点错开 ----
bag1 = bpy.data.objects.get("DEMO_bag_1")
if bag1 and bag1.animation_data and bag1.animation_data.action:
    changed = 0
    for fc in bag1.animation_data.action.fcurves:
        if fc.data_path == "location" and fc.array_index == 0:
            for kp in fc.keyframe_points:
                if abs(kp.co[1] - 8.2) < 1e-4:
                    kp.co[1] = 8.55
                    changed += 1
            fc.update()
    print("### DEMO_bag_1 终点 x8.2 -> 8.55，修改", changed, "帧")
else:
    print("### DEMO_bag_1 缺失或无动画")

bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
print("### 反馈修复完成（未保存 .blend）")
