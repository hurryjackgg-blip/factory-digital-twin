# -*- coding: utf-8 -*-
"""给 A 机补腕俯仰节点 CHX3_J5_WRIST_PITCH（方案 B）—— 定稿版，幂等。

为什么需要（实测见 docs/整理记录_2026-11-21-机械臂取放动画_v2_交接01.md）：
  CAD 只暴露 4 个节点（方位/肩/肘/腕滚），小臂到指尖 1.82 m、大臂 1.06 m，
  把 TCP 送到料盘（半径 1.4~2.1 m）时工具轴必然偏离竖直 48~57°，夹爪无法垂直下压取件。
  真机这一段本来就是球腕（腕部锥齿轮 / 61907 轴承就堆在这里）。

结构（写死并校验，全部用显式 basis，不依赖 matrix_world 赋值的时序）：
  CHX3_J6_WRIST
    └─ CHX3_J5_WRIST_PITCH（枢轴 = 夹头安装面中心，轴 = 夹头局部 +Y）
        └─ 末端夹头 · 平行气爪 · A机
  J6 下另挂 WRIST_BALL_A（Ø150 灰球，遮住俯仰露出的接缝）

实测常量（arm 静止位下，各关节世界旋转均为单位阵）：
  P6（J6 世界原点）           = (-9.36197, -0.47585, 1.70868)
  夹头改挂前的 basis 平移      = (-1.004734, -0.962508, 0.180334)   → 夹头静止位世界 (-10.36673, -1.43839, 1.88868)
  夹头改挂后的 basis 平移      = 安装面中心在夹头局部 -0.002 / 0.04 / -0.0235 的负像
                              = (-0.045814, 0.044700, 0.037727)
  枢轴 = 夹头静止位世界 − 改挂后 basis 平移 = (-10.32093, -1.48309, 1.85098)

不存盘。
"""
import bpy, bmesh, json, math, importlib, sys
from mathutils import Vector, Matrix, Quaternion

SCRIPTS = r"C:\dev\chizhouxueyuan25jike2ban2\models\scripts"
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import chx3_rig
importlib.reload(chx3_rig)

V = Vector
GRIP = "末端夹头 · 平行气爪 · A机"
J6 = "CHX3_J6_WRIST"
J5 = "CHX3_J5_WRIST_PITCH"
BALL = "WRIST_BALL_A"
BALL_R = 0.075
MAT_NAME = "补件 · 腕球深灰"

P6 = V((-9.36197, -0.47585, 1.70868))
GRIP_W0 = V((-10.36673, -1.43839, 1.88868))
GRIP_BASIS_NEW = V((-0.045814, 0.044700, 0.037727))
PIVOT = GRIP_W0 - GRIP_BASIS_NEW          # (-10.32093, -1.48309, 1.85098)

out = {"PIVOT": [round(v, 5) for v in PIVOT]}


def get_mat():
    m = bpy.data.materials.get(MAT_NAME)
    if m:
        return m
    m = bpy.data.materials.new(MAT_NAME)
    m.use_nodes = True
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            n.inputs["Base Color"].default_value = (0.34, 0.35, 0.36, 1.0)
            n.inputs["Metallic"].default_value = 0.85
            n.inputs["Roughness"].default_value = 0.42
            break
    m.diffuse_color = (0.34, 0.35, 0.36, 1.0)
    return m


try:
    j6 = bpy.data.objects[J6]
    grip = bpy.data.objects[GRIP]
    assert (j6.matrix_world.translation - P6).length < 1e-3, "J6 不在静止位：%s" % (
        list(j6.matrix_world.translation),)

    # ---- 1. 俯仰空物体：world = T(PIVOT)，旋转单位阵 ----
    j5 = bpy.data.objects.get(J5)
    if j5 is None:
        j5 = bpy.data.objects.new(J5, None)
        j5.empty_display_type = 'PLAIN_AXES'
        j5.empty_display_size = 0.08
        bpy.context.scene.collection.objects.link(j5)
        out["j5_created"] = True
    j5.parent = j6
    j5.matrix_parent_inverse = Matrix.Identity(4)
    j5.matrix_basis = (j6.matrix_world @ j5.matrix_parent_inverse).inverted() @ Matrix.Translation(PIVOT)
    j5["deviceCode"] = "ROBOT_001"
    j5["deviceType"] = "wrist_pitch"
    j5["note"] = "腕俯仰（补建节点）：轴 = 夹头局部 +Y（水平、垂直于臂的竖直平面）"

    # ---- 2. 夹头改挂（basis 用实测常量，不依赖读取时序）----
    q0 = Quaternion((0.393427, -0.048683, -0.020868, -0.917829))
    grip.parent = j5
    grip.matrix_parent_inverse = Matrix.Identity(4)
    grip.matrix_basis = (Matrix.Translation(GRIP_BASIS_NEW) @ q0.to_matrix().to_4x4()
                         @ Matrix.Diagonal((1.6, 1.6, 1.6, 1.0)))
    grip["attach_to"] = J5
    bpy.context.view_layer.update()
    out["grip_w_after_reparent"] = [round(v, 5) for v in grip.matrix_world.translation]
    assert (grip.matrix_world.translation - GRIP_W0).length < 1e-3, "夹头回不到静止位"

    # ---- 3. 球 ----
    b = bpy.data.objects.get(BALL)
    if b is not None:
        me = b.data
        bpy.data.objects.remove(b, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(BALL + "_mesh")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=BALL_R)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    b = bpy.data.objects.new(BALL, me)
    bpy.context.scene.collection.objects.link(b)
    b.parent = j6
    b.matrix_parent_inverse = Matrix.Identity(4)
    b.matrix_basis = (j6.matrix_world @ b.matrix_parent_inverse).inverted() @ Matrix.Translation(PIVOT)
    me.materials.append(get_mat())
    b["note"] = "腕俯仰接缝遮罩（Ø150 球），非 CAD 原件"
    bpy.context.view_layer.update()
    out["ball_w"] = [round(v, 5) for v in b.matrix_world.translation]

    # ---- 4. 记静止位 ----
    for o in (j5, grip, b):
        chx3_rig.capture_rest(o, force=True)

    # ---- 5. 校验 ----
    rig = chx3_rig.ArmRig("A", gripper_name=GRIP)
    out["has_pitch"] = rig.has_pitch
    out["P_J5"] = [round(v, 5) for v in rig.P["J5"]]
    out["A_J5"] = [round(v, 5) for v in rig.A["J5"]]
    out["tool_rest"] = [round(v, 5) for v in rig.tool_dir()]
    out["grip_w_rest"] = [round(v, 5) for v in rig.gripper_world().translation]
    th = rig.pitch_to_dir(V((0, 0, -1)))
    out["pitch_to_down_deg"] = round(math.degrees(th), 3)
    rig.set_angles({"J5": th})
    out["tool_after"] = [round(v, 4) for v in rig.tool_dir()]
    out["tcp_after"] = [round(v, 4) for v in (rig.gripper_world() @ V((0.2632, 0.04, -0.02)))]
    out["pivot_drift_mm"] = round(((rig.C["J5"] @ rig.P["J5"]) - rig.P["J5"]).length * 1000, 6)
    rig.set_angles({})
    out["info"] = "ok"
except Exception:
    import traceback
    out["error"] = traceback.format_exc()

print("WRIST2>>" + json.dumps(out, ensure_ascii=False))
