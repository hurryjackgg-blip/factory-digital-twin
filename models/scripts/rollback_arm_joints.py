# -*- coding: utf-8 -*-
"""回滚 refine_arm_joints.py 的改动：把部件挂回原父级并保持世界变换，删除 4 个关节空物体。

用法：桥里执行本文件。幂等（无 `_orig_parent` 标记时什么也不做）。
不用 sys.exit。
"""
import bpy
import json
from mathutils import Matrix

np = bpy.context.view_layer
np.update()

JOINTS = ["CHX3_J1_AZIMUTH", "CHX3_J2_BOOM", "CHX3_J3_FOREARM", "CHX3_J6_WRIST"]
report = {"restored": 0, "removed_joints": [], "skipped": 0}

# 1) 先把所有带标记的对象脱离到无父级，锁定世界矩阵
items = []
for o in list(bpy.data.objects):
    if "_orig_parent" not in o:
        continue
    items.append((o, o["_orig_parent"], o.matrix_world.copy()))
    o.parent = None
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_world = items[-1][2]
np.update()

# 2) 挂回原父级，同样锁定世界矩阵
for o, orig, mw in items:
    tgt = bpy.data.objects.get(orig) if orig else None
    if tgt is None:
        report["skipped"] += 1
        continue
    o.parent = tgt
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_world = mw
    del o["_orig_parent"]
    report["restored"] += 1
np.update()

# 3) 删除关节空物体（此时已无子级）
for n in JOINTS:
    o = bpy.data.objects.get(n)
    if o is None:
        continue
    if len(o.children):
        report.setdefault("still_has_children", {})[n] = len(o.children)
        continue
    bpy.data.objects.remove(o, do_unlink=True)
    report["removed_joints"].append(n)
np.update()

root = bpy.data.objects.get("\u516d\u8f74\u673a\u68b0\u624b\u88c5\u914d\u4f53")
report["root_children_n"] = len(root.children) if root else None
report["remaining_orig_parent"] = sum(1 for o in bpy.data.objects if "_orig_parent" in o)
print(json.dumps(report, ensure_ascii=False))
