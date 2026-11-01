# -*- coding: utf-8 -*-
"""把被剔除纸片并回工件流，并整体放慢（2026-11-01 用户要求）。

现状：
- 12 件队列（DEMO_checkweigh_part / DEMO_feed_part / DEMO_line_part）
  y=-0.20，周期 120 帧，x0.66→3.80；
- `DEMO_reject_part` 是额外一张，走 y=-0.168（偏 32 mm），
  从 x2.86 凭空出现，f28 到 x3.63 被推下。

本脚本（幂等）：
- 队列周期 120 → 180 帧（速度慢 1/3），保持 12 件、间距 0.262 m；
- 取消额外件 `DEMO_reject_part`（删除）；
- 由队列第 12 件 `DEMO_line_part_3` 在 f≈27 到 x3.63 被推下盒，
  落盒过程放慢到 f66 到底，之后停在盒内；
- 推杆/盒盖时序按新节拍重排：推板 f30 起伸出、f36 到位、f52 回；
  盒盖 f20 开、f32 全开、f66 后关。

不动静态几何，不保存 .blend、不导出。
"""
import bpy

F0, F1 = 1, 360
CYCLE = 180.0
COUNT = 12
LANE_Y = -0.20
X0, SPAN = 0.66, 3.14
X_REJ = 3.63
V = SPAN / CYCLE            # 0.017444 m/帧
PHASE_ANCHOR = 22.0         # 0 号件在 f22 位于 X0（接 DEMO_vision_pass）
REJ_NAME = "DEMO_line_part_3"

scene = bpy.context.scene
orig_frame = scene.frame_current

# ---------- 1. 删除额外剔除件 ----------
old = bpy.data.objects.get("DEMO_reject_part")
if old is not None:
    me = old.data if old.type == "MESH" else None
    bpy.data.objects.remove(old, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)
    print("removed DEMO_reject_part")

# ---------- 2. 队列件 ----------
parts = ([bpy.data.objects.get(f"DEMO_checkweigh_part_{i}") for i in range(4)] +
         [bpy.data.objects.get(f"DEMO_feed_part_{i}") for i in range(4)] +
         [bpy.data.objects.get(f"DEMO_line_part_{i}") for i in range(4)])
parts = [p for p in parts if p is not None]
if len(parts) != COUNT:
    print("### 队列件数量不对：", len(parts))
    raise SystemExit


def path_z(x):
    if x <= 2.55:
        return 0.7522
    if x < 2.76:
        return 0.7555
    if x <= 3.44:
        return 0.7534 if 3.08 < x < 3.18 else 0.7522
    if x <= 3.84:
        return 0.759 + (x - 3.50) * 0.058
    return 0.7747 + (x - 3.84) * 0.7448


def rebind(ob):
    ob.animation_data_clear()
    old_act = bpy.data.actions.get(ob.name + "_queue")
    if old_act is not None and old_act.users == 0:
        bpy.data.actions.remove(old_act)
    ad = ob.animation_data_create()
    act = bpy.data.actions.new(ob.name + "_queue")
    ad.action = act
    return act


def linear(ob):
    ad = ob.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def key(ob, f, x, y, z, sc, ang=0.0):
    ob.location = (x, y, z)
    ob.scale = (sc, sc, sc)
    ob.rotation_euler = (0.0, ang, 0.0)
    ob.keyframe_insert("location", frame=f)
    ob.keyframe_insert("scale", frame=f)
    ob.keyframe_insert("rotation_euler", index=1, frame=f)


for i, ob in enumerate(parts):
    rebind(ob)
    ob.rotation_mode = "XYZ"
    ob.rotation_euler = (0.0, 0.0, 0.0)

    if ob.name == REJ_NAME:
        # 第 12 件：按队列速度走到 x3.63，被推下后停在盒内
        f_reach = PHASE_ANCHOR + ((X_REJ - X0) / V) - i * (CYCLE / COUNT)
        # f_reach ≈ 27.3
        for f in range(F0, F1 + 1):
            if f <= f_reach:
                x = X_REJ - (f_reach - f) * V
                key(ob, f, x, LANE_Y, path_z(x), 1.0)
            elif f <= 30:
                key(ob, f, X_REJ, LANE_Y, path_z(X_REJ), 1.0)
            elif f <= 36:
                a = (f - 30) / 6.0
                key(ob, f, X_REJ, -0.20 - 0.133 * a,
                    path_z(X_REJ) + 0.0005 * a, 1.0)
            elif f <= 66:
                a = (f - 36) / 30.0
                key(ob, f, X_REJ, -0.333 - 0.117 * a, 0.767 - 0.763 * a, 1.0)
            else:
                key(ob, f, X_REJ, -0.45, 0.004, 1.0)
        print("REJECT part", ob.name, "reach x3.63 at f%.1f" % f_reach)
    else:
        phase = i * (CYCLE / COUNT)
        for f in range(F0, F1 + 1):
            u = (f - PHASE_ANCHOR + phase) % CYCLE
            x = X0 + (u / CYCLE) * SPAN
            sc = 1.0 if (0.5 <= u <= CYCLE - 0.5) else 0.0
            ang = -0.64 if x > 3.86 else 0.0
            key(ob, f, x, LANE_Y, path_z(x), sc, ang)
    linear(ob)

# ---------- 3. 推杆（只动推板） ----------
plate = bpy.data.objects.get("reject_pusher__painted_2a5fa8")
if plate is not None:
    ad = plate.animation_data
    if ad and ad.action:
        for fc in list(ad.action.fcurves):
            if fc.data_path == "location":
                for i in range(len(fc.keyframe_points) - 1, -1, -1):
                    fc.keyframe_points.remove(fc.keyframe_points[i])
                try:
                    fc.update()
                except RuntimeError:
                    pass
    for f, ly in [(1, 0.0), (30, 0.0), (36, 0.17), (42, 0.17),
                  (52, 0.0), (360, 0.0)]:
        plate.location = (0.0, ly, 0.0)
        plate.keyframe_insert("location", index=1, frame=f)
    print("pusher retimed")

# ---------- 4. 回收盒盖 ----------
lid = bpy.data.objects.get("CHECKWEIGH_001__reject_lid")
if lid is not None:
    lid.rotation_mode = "XYZ"
    if lid.animation_data and lid.animation_data.action:
        for fc in list(lid.animation_data.action.fcurves):
            if fc.data_path == "rotation_euler":
                for i in range(len(fc.keyframe_points) - 1, -1, -1):
                    fc.keyframe_points.remove(fc.keyframe_points[i])
                try:
                    fc.update()
                except RuntimeError:
                    pass
    for f, a in [(1, 0.0), (20, 0.0), (32, 1.5708),
                 (66, 1.5708), (76, 0.0)]:
        lid.rotation_euler[0] = a
        lid.keyframe_insert("rotation_euler", index=0, frame=f)
    print("lid retimed")

scene.frame_set(orig_frame)
bpy.context.view_layer.update()
print("objects", len(bpy.data.objects),
      "DEMO", len([o for o in bpy.data.objects if o.name.startswith("DEMO_")]))
