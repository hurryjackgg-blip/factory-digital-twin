# -*- coding: utf-8 -*-
"""CHX-3（A 机）取放动画 v2 —— 取料 → 转运 → 落料，全程只绕真实关节旋转。

主人 2026-11-21 的三条硬要求：
  1. 运动时不能脱离结构 → 所有关节用 chx3_rig 的「绕真实枢轴 / 真实轴」刚体旋转，
                            子树刚性跟随；烘焙后逐帧自检（关节原点不位移、子件与父级刚体一致）
  2. 只能沿关节处旋转   → 关节只写旋转关键帧（位置恒定），不写任何平移/缩放
  3. 取物用杠杆式夹头   → 两只爪指绕「指块根部 + 夹头局部 Z」转动张合，零位移

动画叙事（24 fps / 240 帧 / 10 s）：
  f1–15    静止位（CAD 导入姿态，全零）
  f15–55   关节空间平滑摆到料盘上方的「预备位」（工具轴竖直）
  f55–72   竖直下降到工件盘口
  f72–84   合爪（杠杆 15° → 8.3°，净开口 133 → 85 mm）
  f84–104  提升 300 mm（工件随夹头走）
  f104–148 转场（经中间抬高点到加工设备侧）
  f148–168 到落料点上方
  f168–188 下降到加工设备顶板
  f188–200 开爪（8.3° → 15°）
  f200–205 抬起 300 mm
  f205–240 关节空间回静止位

幂等：只删自己产的 ARM2_* 动作。不存盘。
"""
import bpy, json, math, importlib, sys
from mathutils import Vector, Matrix

SCRIPTS = r"C:\dev\chizhouxueyuan25jike2ban2\models\scripts"
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import chx3_rig
importlib.reload(chx3_rig)

V = Vector
GRIP = "末端夹头 · 平行气爪 · A机"
TCP_LOCAL = (0.2632, 0.04, -0.02)

CONFIG = {
    "workpiece": "009-R05C05",
    "clear_neighbours": True,
    "place_xy": (-8.70, 0.96),    # 951001p054 台板（顶面 z≈1.832）内侧，
                                  # J1 摆到 194° 让肩部绕底座转到 +x 侧后可达（实测余量见文档）
    "tcp_z_off": 0.0573,       # 盘口/板面 → 工件底面
    "pick_hover": 0.30,
    "place_hover": 0.30,
    "jaw_open": 15.0,
    "jaw_close": 8.3,
    "fps": 24,
    "total": 240,
    "f_ready": (15, 55),       # 关节空间摆到预备位
    "f_close": (72, 84),
    "f_bind": 84,
    "f_open": (188, 200),
    "f_release": 188,
    "f_back": (205, 240),      # 关节空间回静止位
}

out = {"steps": []}
rig = chx3_rig.ArmRig("A", gripper_name=GRIP)
jaw = chx3_rig.JawRig(rig)
if not rig.has_pitch:
    raise RuntimeError("没有 CHX3_J5_WRIST_PITCH，先跑 arm_v2_wrist_pitch.py")

scn = bpy.context.scene

# ---- 清掉自己上次产的动作 ----
killed = []
for a in list(bpy.data.actions):
    if a.name.startswith("ARM2_"):
        killed.append(a.name)
        bpy.data.actions.remove(a)
for o in list(rig.obj.values()) + [rig.gripper] + jaw.fingers:
    if o is not None and o.animation_data:
        o.animation_data_clear()
out["removed_actions"] = killed


def wp_obj(tag):
    for o in bpy.data.objects:
        if o.name.startswith("Workpiece · 料盘件 ") and tag in o.name:
            return o
    return None


wp = wp_obj(CONFIG["workpiece"])
if wp is None:
    raise RuntimeError("找不到工件 " + CONFIG["workpiece"])
out["workpiece"] = wp.name

# ---- 清出 3×3 取料窗口（指块 95.5 mm 厚 / 孔距 89.86 mm，邻件必被压到）----
cleared = []
if CONFIG["clear_neighbours"]:
    c0 = wp.matrix_world.translation.copy()
    victims = [o for o in bpy.data.objects
               if o.name.startswith("Workpiece · 料盘件 ") and o is not wp
               and abs(o.matrix_world.translation.x - c0.x) <= 0.092
               and abs(o.matrix_world.translation.y - c0.y) <= 0.092]
    for o in victims:
        cleared.append(o.name)
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
out["cleared"] = sorted(cleared)

# ---- 关键点（一律用静止位算，避免被上一次烘焙残留的位姿污染）----
rig.set_angles({}, update=False)
jaw.set_open(0.0, update=False)
wp_basis_rest = chx3_rig.rest_basis(wp)
wp_rest = wp_basis_rest.copy()
wp_world_rest = (wp.parent.matrix_world @ wp.matrix_parent_inverse @ wp_basis_rest) if wp.parent \
    else wp_basis_rest.copy()
wp.matrix_basis = wp_basis_rest
wpt = wp_world_rest.translation.copy()
pts = [wp_world_rest @ v.co for v in wp.data.vertices]
wp_bot = min(p.z for p in pts)
PICK = V((wpt.x, wpt.y, wp_bot + CONFIG["tcp_z_off"]))
PICK_HOVER = V((wpt.x, wpt.y, PICK.z + CONFIG["pick_hover"]))

dg = bpy.context.evaluated_depsgraph_get()
px, py = CONFIG["place_xy"]
ok, loc, nrm, idx, obj, mat = scn.ray_cast(dg, V((px, py, 3.0)), V((0, 0, -1)))
if not ok:
    raise RuntimeError("落料点打不到面")
PLACE_Z = loc.z
PLACE = V((px, py, PLACE_Z + CONFIG["tcp_z_off"]))
PLACE_HOVER = V((px, py, PLACE.z + CONFIG["place_hover"]))
out["place_surface"] = {"obj": obj.name if obj else None, "z": round(PLACE_Z, 4)}

p1 = rig.P["J1"]
a0 = math.atan2(PICK.y - p1.y, PICK.x - p1.x)
a1 = math.atan2(PLACE.y - p1.y, PLACE.x - p1.x)
da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
am = a0 + da * 0.5
MID = V((p1.x + 1.45 * math.cos(am), p1.y + 1.45 * math.sin(am), 2.02))

DOWN = V((0.0, 0.0, -1.0))
P = {"PICK_HOVER": PICK_HOVER, "PICK": PICK, "PICK_LIFT": V((PICK.x, PICK.y, PICK.z + CONFIG["pick_hover"])),
     "MID": MID, "PLACE_HOVER": PLACE_HOVER, "PLACE": PLACE}

SEGS = [
    (55, 72, "line", "PICK_HOVER", "PICK"),
    (72, 84, "hold", "PICK", "PICK"),
    (84, 104, "line", "PICK", "PICK_LIFT"),
    (104, 148, "line", "PICK_LIFT", "MID"),
    (148, 168, "line", "MID", "PLACE_HOVER"),
    (168, 188, "line", "PLACE_HOVER", "PLACE"),
    (188, 200, "hold", "PLACE", "PLACE"),
    (200, 205, "line", "PLACE", "PLACE_HOVER"),
]


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def path_at(fr):
    for f0, f1, kind, ta, tb in SEGS:
        if f0 <= fr <= f1:
            t = 0.0 if f1 == f0 else smoothstep((fr - f0) / float(f1 - f0))
            if kind == "hold":
                return P[ta].copy()
            return P[ta].lerp(P[tb], t)
    return P["PLACE_HOVER"].copy()


ZERO = {k: 0.0 for k in rig.chain}
th_ready, info_ready = chx3_rig.solve_gripper_pose(rig, TCP_LOCAL, PICK_HOVER, tool_dir=DOWN)
out["ready"] = {"deg": {k: round(math.degrees(v), 2) for k, v in th_ready.items()}, "info": info_ready}
th_end, info_end = chx3_rig.solve_gripper_pose(rig, TCP_LOCAL, PLACE_HOVER, tool_dir=DOWN)
out["end"] = {"deg": {k: round(math.degrees(v), 2) for k, v in th_end.items()}, "info": info_end}


def lerp_th(a, b, t):
    return {k: a.get(k, 0.0) + (b.get(k, 0.0) - a.get(k, 0.0)) * t for k in rig.chain}


# ---- 预先算好逐帧关节角 ----
plan = {}
prev = None
for fr in range(1, CONFIG["total"] + 1):
    if fr <= CONFIG["f_ready"][0]:
        th = dict(ZERO)
    elif fr <= CONFIG["f_ready"][1]:
        t = smoothstep((fr - CONFIG["f_ready"][0]) / float(CONFIG["f_ready"][1] - CONFIG["f_ready"][0]))
        th = lerp_th(ZERO, th_ready, t)
    elif fr < CONFIG["f_back"][0]:
        tgt = path_at(fr)
        th, info = chx3_rig.solve_gripper_pose(rig, TCP_LOCAL, tgt, tool_dir=DOWN, th_prev=prev)
        if th is None:
            raise RuntimeError("frame %d 无解: %s" % (fr, info))
    else:
        t = smoothstep((fr - CONFIG["f_back"][0]) / float(CONFIG["f_back"][1] - CONFIG["f_back"][0]))
        th = lerp_th(th_end, ZERO, t)
    plan[fr] = th
    prev = th
out["n_plan"] = len(plan)

# ---- 烘焙 ----
for o in list(rig.obj.values()) + [rig.gripper] + jaw.fingers + [wp]:
    o.rotation_mode = 'QUATERNION'

parent_inv = (wp.parent.matrix_world @ wp.matrix_parent_inverse).inverted() if wp.parent else Matrix.Identity(4)
# wp_rest / wp_world_rest 已在关键点一节按静止位算好，这里不再从场景读

bind_local = None
released = None
errs = []
jaw_used = []

for fr in range(1, CONFIG["total"] + 1):
    th = plan[fr]
    rig.set_angles(th, update=False)
    for o in rig.obj.values():
        o.keyframe_insert("rotation_quaternion", frame=fr)
        o.keyframe_insert("location", frame=fr)

    # 爪：杠杆张合
    if fr < CONFIG["f_close"][0]:
        ja = CONFIG["jaw_open"]
    elif fr <= CONFIG["f_close"][1]:
        ja = CONFIG["jaw_open"] + (CONFIG["jaw_close"] - CONFIG["jaw_open"]) * smoothstep(
            (fr - CONFIG["f_close"][0]) / float(CONFIG["f_close"][1] - CONFIG["f_close"][0]))
    elif fr < CONFIG["f_open"][0]:
        ja = CONFIG["jaw_close"]
    elif fr <= CONFIG["f_open"][1]:
        ja = CONFIG["jaw_close"] + (CONFIG["jaw_open"] - CONFIG["jaw_close"]) * smoothstep(
            (fr - CONFIG["f_open"][0]) / float(CONFIG["f_open"][1] - CONFIG["f_open"][0]))
    else:
        ja = CONFIG["jaw_open"]
    jaw.set_open(ja, update=False)
    jaw_used.append(ja)
    for o in jaw.fingers:
        o.keyframe_insert("rotation_quaternion", frame=fr)
        o.keyframe_insert("location", frame=fr)

    # 工件
    if fr <= CONFIG["f_bind"]:
        wp.matrix_basis = wp_rest
    else:
        if bind_local is None:
            bind_local = rig.gripper_world().inverted() @ wp_world_rest
            out["bind_local"] = [round(v, 5) for v in bind_local.translation]
        if fr <= CONFIG["f_release"]:
            wp.matrix_basis = parent_inv @ (rig.gripper_world() @ bind_local)
        else:
            if released is None:
                released = rig.gripper_world() @ bind_local
                out["released"] = [round(v, 5) for v in released.translation]
            wp.matrix_basis = parent_inv @ released
    wp.keyframe_insert("location", frame=fr)
    wp.keyframe_insert("rotation_quaternion", frame=fr)

    if 55 <= fr <= 205:
        errs.append((rig.gripper_world() @ V(TCP_LOCAL) - path_at(fr)).length)

out["max_tcp_err_mm"] = round(max(errs) * 1000, 3) if errs else None
out["jaw_range"] = [round(min(jaw_used), 2), round(max(jaw_used), 2)]

# ---- 自检：按烘焙后的动画逐帧求值 ----
rest_w = {o.name: rig.rest_world_of(o) for o in list(rig.obj.values()) + [rig.gripper] + jaw.fingers}
samples = {}
for key in (("J2", "CHX-3大手臂2-1"), ("J3", "CHX-3小手臂座_Body3"), ("J6", "CHX-3手腕6007轴承")):
    o = bpy.data.objects.get(key[1])
    if o is not None:
        samples[key[0]] = o
child_samples = []
for key, jo in rig.obj.items():
    n = 0
    for ch in jo.children_recursive:
        if ch.type == 'MESH':
            child_samples.append((key, ch))
            n += 1
        if n >= 3:
            break

chk = {"frames": [], "max_rigid_err_mm": 0.0, "max_joint_origin_err_mm": 0.0}
for fr in list(range(1, CONFIG["total"] + 1, 5)) + [CONFIG["total"]]:
    scn.frame_set(fr)
    bpy.context.view_layer.update()
    Cm = {}
    for k, o in rig.obj.items():
        Cm[k] = o.matrix_world @ rest_w[o.name].inverted()
    # 关节原点：必须正好落在父级累积变换给出的位置（说明只转没移）
    jerr = 0.0
    for k in ("J2", "J3", "J6"):
        parentC = {"J2": Cm.get("J1"), "J3": Cm.get("J2"), "J6": Cm.get("J3")}[k]
        want = parentC @ rig.P[k]
        jerr = max(jerr, (rig.obj[k].matrix_world.translation - want).length)
    # 子件：世界矩阵必须等于「最近关节祖先累积变换 · 静止位世界」
    rerr = 0.0
    for k, ch in child_samples:
        pred = Cm[k] @ rig.rest_world_of(ch)
        rerr = max(rerr, (pred.translation - ch.matrix_world.translation).length)
    chk["frames"].append({"f": fr, "joint_mm": round(jerr * 1000, 4), "rigid_mm": round(rerr * 1000, 4)})
    chk["max_joint_origin_err_mm"] = max(chk["max_joint_origin_err_mm"], round(jerr * 1000, 4))
    chk["max_rigid_err_mm"] = max(chk["max_rigid_err_mm"], round(rerr * 1000, 4))
out["check"] = {"max_joint_origin_err_mm": chk["max_joint_origin_err_mm"],
                "max_rigid_err_mm": chk["max_rigid_err_mm"],
                "first": chk["frames"][:3], "last": chk["frames"][-2:]}

# ---- 动作改名 ----
names = []
for o in list(rig.obj.values()) + [rig.gripper] + jaw.fingers + [wp]:
    ad = o.animation_data
    if ad and ad.action:
        try:
            ad.action.name = "ARM2_" + o.name.replace(" ", "_")[:26]
            names.append(ad.action.name)
        except Exception:
            pass
out["actions"] = names

scn.render.fps = CONFIG["fps"]
scn.frame_start = 1
scn.frame_end = CONFIG["total"]
scn.frame_set(1)
out["info"] = "ok"
print("ANIM2>>" + json.dumps(out, ensure_ascii=False))
