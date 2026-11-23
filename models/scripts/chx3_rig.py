# -*- coding: utf-8 -*-
"""CHX-3 机械臂骨架模块（v2，2026-11-21 重写）

设计原则（对应主人 2026-11-21 反馈「运动时该部分脱离结构，只能沿关节处顺着结构设计旋转」）：
  1. 关节只做**绕真实轴心的刚体旋转**：世界空间里 M = T(P)·R(A,θ)·T(−P)·M_rest。
     枢轴 P 取「静止位下该关节对象的世界原点」，轴 A 取该关节的真实转轴。
     这样无论对象原点在哪，关节面都不会平移、不会甩出去。
  2. 累积变换按链条顺序合成：C_i = Tw(P_i', A_i', θ_i) · C_{i−1}，
     P_i' / A_i' 用 C_{i−1} 变换后的**当前**位置与方向（等价于父级先转、子级再转）。
  3. 子树刚性跟随：任何对象的世界矩阵 = C_(它最近的关节祖先) · 静止位世界矩阵，
     所以「按父级分块」天然不会错位。

只提供工具函数，不写关键帧、不存盘。
"""
import bpy
import math
from mathutils import Matrix, Vector, Quaternion

V = Vector

JOINT_NAMES = {
    "J1": "CHX3_J1_AZIMUTH",
    "J2": "CHX3_J2_BOOM",
    "J3": "CHX3_J3_FOREARM",
    "J6": "CHX3_J6_WRIST",
}
PITCH_NAME = "CHX3_J5_WRIST_PITCH"   # 补建的腕俯仰节点（见 arm_v2_wrist_pitch.py）
CHAIN = ("J1", "J2", "J3", "J6", "J5")
SUFFIX = {"A": "", "B": ".001", "C": ".002"}
REST_KEYS = ("rig_rest_loc", "rig_rest_quat", "rig_rest_scale")


# ---------------------------------------------------------------- 静止位存取
def has_rest(o):
    return all(k in o.keys() for k in REST_KEYS)


def capture_rest(o, force=False):
    """把对象当前 matrix_basis 记成静止位（幂等：已记过就不再覆盖）。"""
    if force or not has_rest(o):
        loc, rot, sc = o.matrix_basis.decompose()
        o["rig_rest_loc"] = [float(x) for x in loc]
        o["rig_rest_quat"] = [float(x) for x in rot]
        o["rig_rest_scale"] = [float(x) for x in sc]
    loc = V(tuple(o["rig_rest_loc"]))
    quat = Quaternion(tuple(o["rig_rest_quat"]))
    sc = V(tuple(o["rig_rest_scale"]))
    return Matrix.Translation(loc) @ quat.to_matrix().to_4x4() \
        @ Matrix.Diagonal((sc.x, sc.y, sc.z, 1.0))


def clear_rest(o):
    for k in REST_KEYS:
        if k in o.keys():
            del o[k]


def rest_basis(o):
    """静止位的 matrix_basis（没有记录则用当前值并记录）"""
    return capture_rest(o)


def restore_rest(o):
    o.matrix_basis = rest_basis(o)


def chain_world(o, use_rest=True):
    """从根往下的世界矩阵；use_rest=True 时，带静止位记录的对象用静止位 basis。"""
    stack = []
    x = o
    while x is not None:
        stack.append(x)
        x = x.parent
    M = Matrix.Identity(4)
    for x in reversed(stack):
        basis = rest_basis(x) if (use_rest and has_rest(x)) else x.matrix_basis
        M = M @ x.matrix_parent_inverse @ basis
    return M


def set_world(o, world):
    """把世界矩阵写回对象（保持父级关系正确）。"""
    if o.parent is None:
        o.matrix_world = world
    else:
        par = o.parent.matrix_world @ o.matrix_parent_inverse
        o.matrix_basis = par.inverted() @ world


def set_world_under(o, parent_world, world):
    """已知父级世界矩阵时写 basis —— 烘焙时不能依赖（可能过时的）matrix_world。"""
    if o.parent is None:
        o.matrix_basis = world
    else:
        o.matrix_basis = (parent_world @ o.matrix_parent_inverse).inverted() @ world


def twist(pivot, axis, angle):
    """绕「过 pivot、方向 axis」的直线旋转 angle 弧度的世界矩阵"""
    a = V(axis)
    if a.length < 1e-12 or abs(angle) < 1e-12:
        return Matrix.Identity(4)
    return (Matrix.Translation(V(pivot)) @ Matrix.Rotation(angle, 4, a.normalized())
            @ Matrix.Translation(-V(pivot)))


# ---------------------------------------------------------------- 机械臂
class ArmRig(object):
    """一台 CHX-3。链：J1(方位) → J2(肩) → J3(肘) → J6(腕滚)"""

    def __init__(self, tag="A", gripper_name=None):
        self.tag = tag
        self.suffix = SUFFIX[tag]
        self.obj = {}
        for k, base in JOINT_NAMES.items():
            name = base + self.suffix
            o = bpy.data.objects.get(name)
            if o is None:
                raise RuntimeError("找不到关节对象 " + name)
            self.obj[k] = o
        self.rest = {}
        for k, o in self.obj.items():
            self.rest[k] = chain_world(o, use_rest=True)
        # 枢轴 = 静止位世界原点
        self.P = {k: self.rest[k].translation.copy() for k in self.rest}
        # 轴
        b = V(tuple(self.obj["J2"]["joint_axis"])).normalized()
        self.A = {
            "J1": V((0.0, 0.0, 1.0)),
            "J2": b,
            "J3": -b,
        }
        # 腕滚轴 = 肘 → 工具法兰的连线（J6 原点与肘重合，所以轴必过原点）
        self.gripper = bpy.data.objects.get(gripper_name) if gripper_name else None
        if self.gripper is not None:
            capture_rest(self.gripper)
        flange = bpy.data.objects.get("CHX-3小手腕前端法兰-1" + self.suffix)
        ref = flange if flange is not None else self.gripper
        if ref is None:
            raise RuntimeError("找不到腕部参考件（小手腕前端法兰）")
        w = chain_world(ref, use_rest=True).translation
        self.wrist_center = w.copy()
        self.A["J6"] = (w - self.P["J3"]).normalized()
        # 可选的腕俯仰节点（补建）：轴 = 夹头局部 +Y 在静止位下的世界方向
        j5 = bpy.data.objects.get(PITCH_NAME + self.suffix)
        self.has_pitch = j5 is not None and self.gripper is not None
        if self.has_pitch:
            self.obj["J5"] = j5
            capture_rest(j5)
            self.rest["J5"] = chain_world(j5, use_rest=True)
            self.P["J5"] = self.rest["J5"].translation.copy()
            gw = chain_world(self.gripper, use_rest=True)
            self.A["J5"] = (gw.to_3x3() @ V((0.0, 1.0, 0.0))).normalized()
            self.tool_axis_rest = (gw.to_3x3() @ V((1.0, 0.0, 0.0))).normalized()
            self.mount_world_rest = gw.translation.copy()
        self.chain = tuple(k for k in CHAIN if k in self.obj)
        self.reach_L1 = (self.P["J3"] - self.P["J2"]).length
        self.C = {k: Matrix.Identity(4) for k in self.obj}

    # -- 派生几何 --
    def u(self):
        """小臂（工具）方向 = 腕滚轴方向，静止位下"""
        return self.A["J6"].copy()

    def head_key(self):
        """夹头所挂的那个关节 key（有腕俯仰就是 J5，否则 J6）"""
        return "J5" if "J5" in self.C else "J6"

    def tool_dir(self):
        """当前工具轴（夹头局部 +X）世界方向"""
        Gw = self.gripper_world()
        return (Gw.to_3x3() @ V((1.0, 0.0, 0.0))).normalized()

    def pitch_to_dir(self, target_dir, base=None):
        """算出让工具轴对到 target_dir 所需的 J5 角度（弧度）。

        J5 的转轴（夹头局部 +Y）在 J6 之后的当前姿态里始终垂直于工具轴，
        所以 t0 与目标都在同一个垂直于转轴的平面内，夹角就是所需角度。"""
        th = dict(base or {})
        th["J5"] = 0.0
        self.set_angles(th, update=False)
        Gw = self.gripper_world()
        t0 = (Gw.to_3x3() @ V((1.0, 0.0, 0.0))).normalized()
        n = (Gw.to_3x3() @ V((0.0, 1.0, 0.0))).normalized()
        tgt = V(target_dir).normalized()
        return math.atan2(t0.cross(tgt).dot(n), max(-1.0, min(1.0, t0.dot(tgt))))

    def rest_world_of(self, o):
        return chain_world(o, use_rest=True)

    def joint_of(self, o):
        """返回该对象最近的关节祖先 key（不属于本臂则 None）"""
        x = o
        while x is not None:
            for k, jo in self.obj.items():
                if x == jo:
                    return k
            x = x.parent
        return None

    # -- 姿态 --
    def set_angles(self, th, update=True):
        """th: {"J1":rad, "J2":rad, "J3":rad, "J6":rad, "J5":rad}，缺省 0。
        按链顺序累积合成；每级 basis 用**解析的父级世界矩阵**算，
        不读 o.parent.matrix_world（烘焙时它可能是旧的）。"""
        C = Matrix.Identity(4)
        Cprev = Matrix.Identity(4)
        for k in self.chain:
            a = float(th.get(k, 0.0))
            o = self.obj[k]
            P = C @ self.P[k]
            A = (C.to_3x3() @ self.A[k]).normalized()
            C = twist(P, A, a) @ C
            self.C[k] = C.copy()
            parent_world = Cprev @ self.rest_world_of(o.parent) if o.parent else Matrix.Identity(4)
            set_world_under(o, parent_world, C @ self.rest[k])
            Cprev = C
        if update:
            bpy.context.view_layer.update()
        return C

    def world_of(self, o):
        """按「最近关节祖先的累积变换 · 静止位世界」预测对象世界矩阵"""
        k = self.joint_of(o)
        if k is None:
            return self.rest_world_of(o)
        return self.C[k] @ self.rest_world_of(o)

    def tcp(self, local_in_gripper=None):
        """当前 TCP 世界位置。默认 = 夹头根节点世界位置。"""
        if self.gripper is None:
            return None
        Gw = self.gripper_world()
        if local_in_gripper is None:
            return Gw.translation.copy()
        return Gw @ V(local_in_gripper)

    def gripper_world(self):
        k = "J5" if "J5" in self.C else "J6"
        return self.C[k] @ self.rest_world_of(self.gripper)

    def reset(self):
        for o in self.obj.values():
            restore_rest(o)
        bpy.context.view_layer.update()

    # -- 数值自检 --
    def axis_line_dist(self, o, joint_key):
        """对象世界原点到「当前姿态下」该关节轴线的距离。
        刚体绕轴旋转时这个值必须恒定 —— 用来证明没有脱离结构。"""
        C = self.C[joint_key]
        P = C @ self.P[joint_key]
        A = (C.to_3x3() @ self.A[joint_key]).normalized()
        p = o.matrix_world.translation
        d = V(p) - V(P)
        return (d - A * d.dot(A)).length


# ---------------------------------------------------------------- 夹爪（杠杆式）
class JawRig(object):
    """把两只爪指做成「绕铰点旋转」的杠杆，而不是整体平移。

    实测（2026-11-21）：爪指 Part5-1 / Part5-2 的对象原点就在指块根部
    （夹头局部 x=0.1368，指块 x 范围 0.1288..0.2632），所以绕「自身原点 + 夹头局部 Z」
    旋转即可得到根部铰接、指尖张开的杠杆动作，且不需要任何位移。
    """

    def __init__(self, arm, names=None):
        self.arm = arm
        g = arm.gripper
        if g is None:
            raise RuntimeError("ArmRig 未绑定夹头")
        self.g = g
        if names is None:
            names = [g.get("jaw_left"), g.get("jaw_right")]
        names = [n for n in names if n]
        self.fingers = [bpy.data.objects[n] for n in names]
        for o in self.fingers:
            capture_rest(o)
        self.rest = {o.name: chain_world(o, use_rest=True) for o in self.fingers}
        self.grip_rest = chain_world(g, use_rest=True)
        # 每只爪的开合符号：按爪指原点在夹头局部坐标里的 y 判断谁在 +Y 侧
        Ginv = self.grip_rest.inverted()
        ys = {}
        for o in self.fingers:
            ys[o.name] = (Ginv @ V(self.rest[o.name].translation)).y
        order = sorted(ys, key=lambda n: ys[n])
        # 约定：sign = +1 表示该爪的指尖沿夹头局部 +Y 张开
        self.sign = {order[0]: -1.0, order[1]: +1.0}

    def hinge_local(self, o):
        """铰点 = 爪指对象原点（夹头局部坐标）"""
        Gw = self.arm.gripper_world()
        Ow = self.arm.C[self.arm.head_key()] @ self.rest[o.name]
        return Gw.inverted() @ Ow.translation

    def set_open(self, deg, update=True):
        """deg>0 表示张开（两爪绕夹头局部 Z 反向转 deg 度）。
        basis 用解析父级世界矩阵写，烘焙时才对。"""
        Gw = self.arm.gripper_world()
        parent_world = self.arm.C[self.arm.head_key()] @ self.grip_rest
        axis_w = (Gw.to_3x3() @ V((0, 0, 1))).normalized()
        for o in self.fingers:
            base = self.arm.C[self.arm.head_key()] @ self.rest[o.name]
            p = base.translation.copy()
            R = twist(p, axis_w, math.radians(deg) * self.sign[o.name])
            set_world_under(o, parent_world, R @ base)
        if update:
            bpy.context.view_layer.update()

    def set_slide(self, metres, update=True):
        """旧式的整体平移（仅用于对照/回退），沿夹头局部 ±Y。"""
        Gw = self.arm.gripper_world()
        axis_w = (Gw.to_3x3() @ V((0, 1, 0))).normalized()
        sc = Gw.to_scale().x
        for o in self.fingers:
            base = self.arm.C[self.arm.head_key()] @ self.rest[o.name]
            set_world(o, Matrix.Translation(axis_w * metres * sc * self.sign[o.name]) @ base)
        if update:
            bpy.context.view_layer.update()


# ---------------------------------------------------------------- 小工具
def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def look_at_matrix(eye, target, up=V((0, 0, 1))):
    """给临时相机用的朝向矩阵（-Z 朝目标）"""
    d = (V(target) - V(eye)).normalized()
    r = d.cross(V(up))
    if r.length < 1e-6:
        r = d.cross(V((1, 0, 0)))
    r.normalize()
    u = r.cross(d).normalized()
    M = Matrix.Identity(4)
    for i in range(3):
        M[i][0] = r[i]
        M[i][1] = u[i]
        M[i][2] = -d[i]
        M[i][3] = eye[i]
    return M


# ---------------------------------------------------------------- 位姿求解
def frame_from_xz(x_dir, y_hint):
    """构造旋转矩阵：局部 +X = x_dir，局部 +Y 尽量贴近 y_hint（正交化）"""
    x = V(x_dir).normalized()
    y = V(y_hint) - x * V(y_hint).dot(x)
    if y.length < 1e-8:
        y = x.cross(V((0, 0, 1)))
        if y.length < 1e-8:
            y = x.cross(V((1, 0, 0)))
    y.normalize()
    z = x.cross(y)
    M = Matrix.Identity(4)
    for i in range(3):
        M[i][0] = x[i]
        M[i][1] = y[i]
        M[i][2] = z[i]
    return M


def solve_gripper_pose(rig, tcp_local, tcp_target, tool_dir=(0, 0, -1),
                       y_hint=None, th_prev=None, iters=8, tol=1e-5, outer=4):
    """解 J1/J2/J3/J5 让 TCP 到 tcp_target、工具轴指向 tool_dir。

    TCP 相对夹头根部有横向量（局部 y=0.04、z=-0.02，×1.6 ≈ 6/3 cm），
    夹头滚转角又由姿态决定，所以先用假设的旋转算偏移、解出来再按实测 TCP 残差
    修正目标，迭代 outer 次即收敛到亚毫米。

    两条路都试：(a) 臂平面 2R 解析初值 (b) 上一帧角度做初值；
    优先取误差小的，误差相当时取离上一帧更近的，保证不换分支、不跳变。
    """
    seeds = [None]
    if th_prev:
        seeds.append(th_prev)
    best = None
    for seed in seeds:
        th, info = _solve_outer(rig, tcp_local, tcp_target, tool_dir, y_hint, seed, iters, tol, outer)
        if th is None:
            continue
        score = (round(info.get("tcp_err_mm", 9e9), 2),
                 _th_dist(th, th_prev) if th_prev else 0.0)
        if best is None or score < best[0]:
            best = (score, th, info)
    if best is None:
        return None, {"cause": "no_convergence"}
    return best[1], best[2]


def _th_dist(a, b):
    keys = ("J1", "J2", "J3", "J5")
    return sum(abs(a.get(k, 0.0) - b.get(k, 0.0)) for k in keys)


def _solve_outer(rig, tcp_local, tcp_target, tool_dir, y_hint, seed, iters, tol, outer):
    tgt = V(tool_dir).normalized()
    tgt_eff = V(tcp_target)
    info = {}
    th = None
    for _ in range(outer):
        th, info = _solve_once(rig, tcp_local, tgt_eff, tgt, y_hint, seed, iters, tol)
        if th is None:
            return None, info
        actual = rig.gripper_world() @ V(tcp_local)
        err = V(tcp_target) - actual
        info["tcp_err_mm"] = round(err.length * 1000, 4)
        if err.length < 2e-4:
            break
        tgt_eff = tgt_eff + err
        seed = th
    return th, info


def _solve_once(rig, tcp_local, tcp_target, tgt, y_hint, seed, iters, tol):
    p1 = rig.P["J1"]
    rig.set_angles({}, update=False)     # 复位到静止位，下面要用静止位的臂长常量
    if y_hint is None:
        az = math.atan2(tcp_target[1] - p1.y, tcp_target[0] - p1.x)
        y_hint = V((-math.sin(az), math.cos(az), 0.0))
    R = frame_from_xz(tgt, y_hint)
    sc = rig.gripper.matrix_world.to_scale().x
    off = R.to_3x3() @ (V(tcp_local) * sc)
    target = V(tcp_target) - off

    th = {"J1": 0.0, "J2": 0.0, "J3": 0.0}
    if seed:
        for k in ("J1", "J2", "J3"):
            th[k] = float(seed.get(k, 0.0))
    else:
        # 初值：用臂平面里的 2R 解析解（肘上解）
        b = rig.A["J2"]
        f = b.cross(V((0, 0, 1)))
        f.normalize()
        f_az = math.atan2(f.y, f.x)
        dh = V((target.x - p1.x, target.y - p1.y, 0.0))
        th["J1"] = math.atan2(dh.y, dh.x) - f_az
        j2p = V(((rig.P["J2"] - p1).dot(f), rig.P["J2"].z - p1.z, 0.0))
        e1_0 = V(((rig.P["J3"] - p1).dot(f), rig.P["J3"].z - p1.z, 0.0)) - j2p
        e1_0.normalize()
        m_0 = V(((rig.gripper_world().translation - p1).dot(f),
                 rig.gripper_world().translation.z - p1.z, 0.0)) \
            - V(((rig.P["J3"] - p1).dot(f), rig.P["J3"].z - p1.z, 0.0))
        u_0 = m_0.normalized()
        E1_0 = math.atan2(e1_0.y, e1_0.x)
        U_0 = math.atan2(u_0.y, u_0.x)
        tgt2 = V((dh.length, target.z - p1.z, 0.0))
        dv = tgt2 - j2p
        d = dv.length
        L1 = (rig.P["J3"] - rig.P["J2"]).length
        L2 = (rig.gripper_world().translation - rig.P["J3"]).length
        if d < 1e-6 or d > L1 + L2:
            return None, {"cause": "unreachable_init", "d": d, "max": L1 + L2}
        cosb = max(-1.0, min(1.0, (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)))
        alpha = math.atan2(dv.y, dv.x)
        e1 = alpha + math.acos(cosb)          # 肘上
        j3c = j2p + V((math.cos(e1), math.sin(e1), 0.0)) * L1
        uu = (tgt2 - j3c).normalized()
        th["J2"] = E1_0 - e1
        th["J3"] = (math.atan2(uu.y, uu.x) - U_0) - (e1 - E1_0)

    keys = ("J1", "J2", "J3")
    for it in range(iters):
        rig.set_angles(th, update=False)
        err = target - rig.gripper_world().translation
        if err.length < tol:
            break
        Jm = Matrix.Identity(3)
        for j, k in enumerate(keys):
            probe = dict(th)
            probe[k] += 1e-4
            rig.set_angles(probe, update=False)
            d = (rig.gripper_world().translation - (target - err)) / 1e-4
            for i in range(3):
                Jm[i][j] = d[i]
        try:
            delta = Jm.inverted() @ err
        except ValueError:
            return None, {"cause": "singular"}
        for j, k in enumerate(keys):
            th[k] += max(-0.35, min(0.35, delta[j]))
    rig.set_angles(th, update=False)
    err = (target - rig.gripper_world().translation).length
    th["J6"] = 0.0
    if rig.has_pitch:
        th["J5"] = rig.pitch_to_dir(tgt, base=th)
    rig.set_angles(th, update=False)
    tcp_now = rig.gripper_world() @ V(tcp_local)
    return th, {"mount_err_mm": round(err * 1000, 4),
                "tcp_err_mm": round((V(tcp_target) - tcp_now).length * 1000, 4),
                "J5_deg": round(math.degrees(th.get("J5", 0.0)), 2)}
