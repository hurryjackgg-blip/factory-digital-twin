# -*- coding: utf-8 -*-
"""把活场景里的 `六轴机械手装配体`(CHX-3) 拆成可驱动关节链（修正版）。

链路：
    六轴机械手装配体 (root, loc -9.879,-0.460,-0.093, scale 1.5968, 无旋转)
      ├ BASE_FIX            电箱/箱体底座/底盘法兰盖
      └ CHX3_J1_AZIMUTH     绕世界 Z，pivot = 底盘推力轴承中心
          └ CHX3_J2_BOOM    绕水平轴 A2，pivot = 大臂减速机法兰中点
              └ CHX3_J3_FOREARM  绕水平轴 A3，pivot = 小臂关节轴芯中点
                  └ CHX3_J6_WRIST    手腕总成（47 件）
                      └ 前爪总成（4 件，直接挂 WRIST）

要点（上一版踩的坑）：
- 新建空物体的 matrix_world 在 view_layer.update() 之前是单位阵，
  直接 `obj.matrix_world = X` 会算错 basis。这里统一用 place_world() 显式反算
  matrix_basis，并且每步 update。
- root 带 1.5968 均匀缩放、无旋转 → 关节世界矩阵取纯平移，绕世界轴转即可。

幂等 + 可回滚（`_orig_parent`）。不用 sys.exit。
"""
import bpy
import json
from mathutils import Vector, Matrix

DRY_RUN = False

ROOT = "\u516d\u8f74\u673a\u68b0\u624b\u88c5\u914d\u4f53"
J1N = "CHX3_J1_AZIMUTH"
J2N = "CHX3_J2_BOOM"
J3N = "CHX3_J3_FOREARM"
WRN = "CHX3_J6_WRIST"
COLL = "Motion | CHX-3 \u5173\u8282\u63a7\u5236"

RULES = [
    ("GRIPPER",   ["CHK-3"]),
    ("BASE_FIX",  ["\u7bb1\u4f53\u5e95\u5ea7", "\u5c0f\u7535\u7bb1", "\u5e95\u76d8\u6cd5\u5170\u76d6"]),
    ("J1",        ["\u5e95\u76d8\u65cb\u8f6c"]),
    ("J2",        ["\u5927\u624b\u81c2", "\u8fde\u6746", "TVM-611", "\u9a71\u52a8\u81c2\u5ea7",
                   "\u65cb\u8f6c\u81c2", "\u8f74\u627f1"]),
    ("J3",        ["\u5c0f\u624b\u81c2"]),
    ("WRIST",     ["\u624b\u8155", "\u8155\u90e8"]),
]

report = {"created": [], "moved": {}, "errors": [], "axes": {}}
VL = bpy.context.view_layer
VL.update()

root = bpy.data.objects.get(ROOT)
if root is None:
    report["errors"].append("root not found")
    print(json.dumps(report, ensure_ascii=False))
else:
    def place_world(obj, target):
        """把 obj 的世界矩阵设成 target；显式反算 matrix_basis，避免未更新缓存。"""
        par = obj.parent
        if par is not None:
            VL.update()
            par_w = par.matrix_world.copy()
        else:
            par_w = Matrix.Identity(4)
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.matrix_basis = par_w.inverted() @ target
        VL.update()

    def wcenter(o):
        xs, ys, zs = [], [], []
        for d in o.children_recursive:
            if d.type != "MESH" or not d.data:
                continue
            mw = d.matrix_world
            for v in d.data.vertices:
                p = mw @ v.co
                xs.append(p.x); ys.append(p.y); zs.append(p.z)
        if not xs:
            return None
        return Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))

    # ---------- 轴心 ----------
    b = bpy.data.objects.get("CHX-3\u5e95\u76d8\u65cb\u8f6c51315\u8f74\u627f-2")
    c1 = wcenter(b) if b else Vector((-9.8535, -0.384, 0.2884))
    f1 = bpy.data.objects.get("CHX-3\u5927\u624b\u81c2\u6446\u7ebf\u51cf\u901f\u673a\u5b89\u88c5\u6cd5\u5170-1")
    f2 = bpy.data.objects.get("CHX-3\u5927\u624b\u81c2\u6446\u7ebf\u51cf\u901f\u673a\u5b89\u88c5\u6cd5\u5170-2")
    pA = wcenter(f1) if f1 else Vector((-10.318, -0.345, 0.957))
    pB = wcenter(f2) if f2 else Vector((-9.784, -0.845, 0.957))
    c2 = (pA + pB) / 2.0
    a2 = (pB - pA).normalized()
    k1 = bpy.data.objects.get("CHX-3\u5c0f\u624b\u81c2\u5173\u8282\u8f74\u82af-1")
    k2 = bpy.data.objects.get("CHX-3\u5c0f\u624b\u81c2\u5173\u8282\u8f74\u82af-2")
    qA = wcenter(k1) if k1 else Vector((-9.5398, -0.1559, 1.7806))
    qB = wcenter(k2) if k2 else Vector((-9.647, -0.056, 1.781))
    c3 = (qA + qB) / 2.0
    a3 = (qB - qA).normalized()

    report["axes"] = {
        "J1_pivot": [round(v, 4) for v in c1], "J1_axis": [0, 0, 1],
        "J2_pivot": [round(v, 4) for v in c2], "J2_axis": [round(v, 5) for v in a2],
        "J3_pivot": [round(v, 4) for v in c3], "J3_axis": [round(v, 5) for v in a3],
    }

    def group_of(name):
        for g, keys in RULES:
            for k in keys:
                if k in name:
                    return g
        return None

    parts = [o for o in root.children if o.name.startswith(("CHX-3", "CHK-3"))]
    buckets = {"BASE_FIX": [], "J1": [], "J2": [], "J3": [], "WRIST": [], "GRIPPER": []}
    for o in parts:
        g = group_of(o.name)
        if g is None:
            report["errors"].append("unmatched: " + o.name)
        else:
            buckets[g].append(o)
    report["moved"] = {k: len(v) for k, v in buckets.items()}

    if not DRY_RUN:
        coll = bpy.data.collections.get(COLL)
        if coll is None:
            coll = bpy.data.collections.new(COLL)
            bpy.context.scene.collection.children.link(coll)

        def new_empty(name):
            o = bpy.data.objects.get(name)
            if o is None:
                o = bpy.data.objects.new(name, None)
                o.empty_display_type = 'PLAIN_AXES'
                o.empty_display_size = 0.1
                coll.objects.link(o)
                report["created"].append(name)
            o.rotation_mode = 'QUATERNION'
            o["deviceCode"] = "ROBOT_001"
            return o

        J1 = new_empty(J1N)
        J2 = new_empty(J2N)
        J3 = new_empty(J3N)
        WR = new_empty(WRN)

        # 依次建立父子并固化世界矩阵（纯平移，无旋转无缩放）
        J1.parent = root
        place_world(J1, Matrix.Translation(c1))
        J2.parent = J1
        place_world(J2, Matrix.Translation(c2))
        J3.parent = J2
        place_world(J3, Matrix.Translation(c3))
        WR.parent = J3
        place_world(WR, Matrix.Translation(c3))
        # 清掉残留旋转，确保 identity
        for o in (J1, J2, J3, WR):
            o.rotation_quaternion = (1, 0, 0, 0)
        VL.update()

        def reparent(obj, new_parent):
            mw = obj.matrix_world.copy()
            if "_orig_parent" not in obj:
                obj["_orig_parent"] = obj.parent.name if obj.parent else ""
            obj.parent = new_parent
            place_world(obj, mw)

        for o in buckets["J1"]:
            reparent(o, J1)
        for o in buckets["J2"]:
            reparent(o, J2)
        for o in buckets["J3"]:
            reparent(o, J3)
        for o in buckets["WRIST"]:
            reparent(o, WR)
        for o in buckets["GRIPPER"]:
            reparent(o, WR)

        J1["joint_axis"] = [0.0, 0.0, 1.0]
        J2["joint_axis"] = [round(v, 6) for v in a2]
        J3["joint_axis"] = [round(v, 6) for v in a3]
        root["deviceCode"] = "ROBOT_001"
        root["deviceType"] = "robotic_arm"
        VL.update()

        # ---------- 校验 ----------
        chk = {}
        for n, t in ((J1N, c1), (J2N, c2), (J3N, c3), (WRN, c3)):
            o = bpy.data.objects[n]
            now = o.matrix_world.translation
            chk[n] = {"err_m": round((now - t).length, 6),
                      "world_scale": [round(v, 4) for v in o.matrix_world.to_scale()],
                      "rot_deg": round(o.matrix_world.to_euler().z * 57.29578, 3)}
        report["verify"] = chk
        report["verify"]["root_children"] = [c.name for c in root.children]
        report["verify"]["child_counts"] = {
            J1N: len(J1.children), J2N: len(J2.children),
            J3N: len(J3.children), WRN: len(WR.children)}

print(json.dumps(report, ensure_ascii=False, indent=1))
