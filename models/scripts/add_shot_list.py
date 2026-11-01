# -*- coding: utf-8 -*-
"""DEMO_CAMERA 分镜重排：8 段硬切 + 末尾连续拉远总镜头（共 9 段）。

运行（活场景，不保存）:
    python blender_bridge.py codefile ../scripts/add_shot_list.py

幂等：每次运行先清空 DEMO_CAMERA 动作里的全部 fcurve 再重插。
原始 4 段机位首次运行时备份为 `DEMO_CAMERA动作_BAK_4SHOT`（fake user）。
不改帧范围、不切用户模式、不保存 .blend。
"""
import bpy
from mathutils import Vector

ACTION_NAME = "DEMO_CAMERA动作"
BAK_NAME = "DEMO_CAMERA动作_BAK_4SHOT"

# (start, end, eye, look, lens, marker)
# eye/look 为世界坐标，单位米；Blender 轴向：x 输送方向，y 横向（-y 为设备正面），z 高度。
SHOTS = [
    (1,   45,  (2.45, -4.50, 2.55), (1.45, -0.35, 1.05), 45.0, "S01_VISION_WIDE"),
    (46,  90,  (3.00, -3.00, 2.60), (3.20, -0.10, 0.85), 40.0, "S02_CHECKWEIGH"),
    (91,  130, (5.90, -2.70, 1.95), (4.55,  0.05, 1.50), 50.0, "S03_PACKER_FORMER"),
    (131, 175, (6.90, -1.90, 1.50), (5.10, -0.20, 0.90), 40.0, "S04_BAG_RELEASE"),
    (176, 220, (5.35, -3.60, 2.25), (4.45,  0.00, 1.10), 38.0, "S05_PACKER_WIDE"),
    (221, 255, (5.60, -2.60, 1.70), (5.35, -0.15, 1.00), 40.0, "S06_SEALER_CLOSE"),
    (256, 290, (5.30, -3.00, 2.70), (6.10, -0.10, 0.80), 40.0, "S07_SEALER_WIDE"),
    (291, 312, (7.35, -2.70, 1.75), (7.85, -0.25, 1.05), 45.0, "S08_TABLE"),
    (313, 360, (8.60, 4.20, 3.30), (6.60, 0.00, 1.20), 42.0, "S09_PULLBACK"),
]
# 末尾总镜头：整段在 +y 侧（设备背面），从封口机中景连续后退成整线全景。
# +y 侧光照更均匀，FEEDER 不再淹没在暗部。
PULLBACK_KEYS = [
    (340, (9.40, 7.00, 4.40), (4.80, 0.00, 1.10), 36.0),
    (360, (9.80, 8.20, 5.00), (4.20, 0.00, 1.10), 34.0),
]


def channelbags(action):
    for lay in action.layers:
        for st in lay.strips:
            for cb in st.channelbags:
                yield cb


def clear_fcurves(action):
    n = 0
    for cb in channelbags(action):
        for fc in list(cb.fcurves):
            cb.fcurves.remove(fc)
            n += 1
    return n


def all_fcurves(action):
    out = []
    for cb in channelbags(action):
        out.extend(list(cb.fcurves))
    return out


def aim(eye, look):
    d = (Vector(look) - Vector(eye)).normalized()
    return d.to_track_quat("-Z", "Y")


sc = bpy.context.scene
cam = bpy.data.objects["DEMO_CAMERA"]
act = cam.animation_data.action
assert act.name == ACTION_NAME, f"unexpected action {act.name}"

old_frame = sc.frame_current
old_mode = bpy.context.mode

# 1) 首次备份原始 4 段动作
if BAK_NAME not in bpy.data.actions:
    bak = act.copy()
    bak.name = BAK_NAME
    bak.use_fake_user = True
    print("backup created:", bak.name)
else:
    print("backup exists:", BAK_NAME)

# 2) 清空并重插
n = clear_fcurves(act)
print("cleared fcurves:", n)

for start, end, eye, look, lens, _marker in SHOTS:
    q = aim(eye, look)
    for f in (start, end):
        sc.frame_set(f)
        cam.location = Vector(eye)
        cam.rotation_mode = "QUATERNION"
        cam.rotation_quaternion = q
        cam.data.lens = lens
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_quaternion", frame=f)
        cam.data.keyframe_insert(data_path="lens", frame=f)

# 3) 末尾拉远：S09 起点 -> 升起 -> 越过产线 -> +y 侧全景
last = SHOTS[-1]
pull_keys = [(last[0], last[2], last[3], last[4])] + list(PULLBACK_KEYS)
prev_q = None
for f, eye, look, lens in pull_keys:
    q = aim(eye, look)
    if prev_q is not None and prev_q.dot(q) < 0:
        q.negate()
    prev_q = q
    sc.frame_set(f)
    cam.location = Vector(eye)
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = q
    cam.data.lens = lens
    cam.keyframe_insert(data_path="location", frame=f)
    cam.keyframe_insert(data_path="rotation_quaternion", frame=f)
    cam.data.keyframe_insert(data_path="lens", frame=f)

# 4) 插值：段末 CONSTANT 实现硬切；拉远段用 BEZIER
cut_frames = {s[1] for s in SHOTS[:-1]}
for fc in all_fcurves(act):
    for kp in fc.keyframe_points:
        kp.interpolation = "CONSTANT" if int(round(kp.co[0])) in cut_frames else "BEZIER"
        if kp.interpolation == "BEZIER":
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"
    try:
        fc.update()
    except Exception:
        pass

# 5) 时间轴标记
for m in list(sc.timeline_markers):
    if m.name.startswith("S0") or m.name.startswith("S1"):
        sc.timeline_markers.remove(m)
for start, end, eye, look, lens, marker in SHOTS:
    sc.timeline_markers.new(marker, frame=start)

# 6) 验证
print("\n=== VERIFY ===")
print("fcurves", len(all_fcurves(act)))
for start, end, eye, look, lens, marker in SHOTS:
    sc.frame_set(start)
    loc = cam.matrix_world.translation
    fwd = (cam.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    tgt = loc + fwd * 3.0
    print(f"{marker:18s} f{start:>3}-{end:<3} cam=({loc.x:+.2f},{loc.y:+.2f},{loc.z:+.2f}) "
          f"tgt3=({tgt.x:+.2f},{tgt.y:+.2f},{tgt.z:+.2f}) lens={cam.data.lens:.0f}")
sc.frame_set(360)
loc = cam.matrix_world.translation
print(f"PULLBACK_END      f360 cam=({loc.x:+.2f},{loc.y:+.2f},{loc.z:+.2f}) lens={cam.data.lens:.0f}")

# 7) 恢复用户帧与模式（不改模式，仅回帧）
sc.frame_set(old_frame)
print("restored frame", sc.frame_current, "mode", bpy.context.mode, "(was", old_mode, ")")
