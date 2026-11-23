# -*- coding: utf-8 -*-
"""删除 x >= CUT 的右侧设备（保留厂房壳体 / 围栏 / 安全标识 / 气源 / 左侧上料机与 A、C 臂）。

幂等：重复跑不会二次删（已删的不存在）。
先在 APPLY = False 下跑一遍看清单，确认后再改 True 执行。
不动 .blend、不导出；只改内存场景。
"""
import bpy, json, os, traceback
from mathutils import Vector

APPLY = True
CUT = -5.0
OUT = os.path.join(os.environ.get("TEMP", "C:\\Users\\GoodLuck\\AppData\\Local\\Temp"),
                   "v2chk", "delete_right.json")

# 建筑壳体 / 展示 / 备件区：整集合保留
KEEP_COLL_PREFIX = ("Hall | ", "Studio | ", "Environment | ")
KEEP_COLL_EXACT = ("Scene Collection",)

# 安全、标识、气源、消防：按名字前缀保留（可能挂在别的集合里）
KEEP_NAME_PREFIX = (
    "围栏", "安全 ·", "安全·", "防撞柱", "ESTOP", "CAD设备安全轮廓", "CAD设备区域号",
    "人行导向", "地标", "通道", "6-4消火栓", "FIRE_EXTINGUISHER", "AIR_STATION",
    "15MM_BAOLILONG", "Workpiece · 料盘件", "TRAY_FEED_009",
)

# 左侧设备根（按名字保留整棵子树）
KEEP_ROOT_NAMES = ("GG-ASM_AF0_ASM",)


def bbox_x(o):
    if o.type == 'MESH' and o.data and len(o.data.vertices):
        try:
            xs = [(o.matrix_world @ Vector(c)).x for c in o.bound_box]
            return min(xs), max(xs)
        except Exception:
            pass
    try:
        x = o.matrix_world.translation.x
        return x, x
    except Exception:
        return None


def subtree(o):
    out = [o]
    stack = list(o.children)
    while stack:
        c = stack.pop()
        out.append(c)
        stack.extend(list(c.children))
    return out


def coll_tree_names(col):
    names = set()
    stack = [col]
    while stack:
        c = stack.pop()
        names.add(c.name)
        stack.extend(list(c.children))
    return names


def main():
    d = {}
    sc = bpy.context.scene
    objs = list(sc.objects)

    keep_colls = set()
    for c in bpy.data.collections:
        if any(c.name.startswith(p) for p in KEEP_COLL_PREFIX) or c.name in KEEP_COLL_EXACT:
            keep_colls |= coll_tree_names(c)

    keep_objs = set()
    for o in objs:
        if any(c.name in keep_colls for c in o.users_collection):
            keep_objs.add(o.name)
        elif o.name.startswith(KEEP_NAME_PREFIX):
            keep_objs.add(o.name)

    # 左侧设备根 + 负 x 的整棵子树
    for o in objs:
        if o.name in KEEP_ROOT_NAMES:
            for n in subtree(o):
                keep_objs.add(n.name)

    # 机械臂：按位置判断（x 中心 < 0 的臂根保留，>0 的 B 机删）
    arm_roots = [o for o in objs if o.name.startswith("六轴机械手装配体") and o.parent is None]
    arm_info = []
    for r in arm_roots:
        bb = bbox_x(r)
        arm_info.append({"root": r.name, "x": [round(bb[0], 2), round(bb[1], 2)] if bb else None})
        if bb and bb[0] < CUT:  # 在左侧：整棵保留
            for n in subtree(r):
                keep_objs.add(n.name)
    d["arm_roots"] = arm_info

    # 待删集合
    delete = []
    for o in objs:
        if o.name in keep_objs:
            continue
        bb = bbox_x(o)
        if bb is None:
            continue
        if bb[0] < CUT:  # 整个在左侧（含跨界件按左端判断）
            continue
        delete.append(o)

    # 扩展子树（空物体根被选中时，子件一起删）
    sel = {}
    for o in delete:
        for n in subtree(o):
            sel[n.name] = n
    # 但子树里若含保留件（例如臂根），剔除
    final = [o for n, o in sel.items() if n not in keep_objs]

    # 统计
    tri = 0
    n_mesh = 0
    by_coll = {}
    for o in final:
        if o.type == 'MESH' and o.data:
            n_mesh += 1
            me = o.data
            me.calc_loop_triangles()
            tri += len(me.loop_triangles)
        for c in o.users_collection:
            by_coll[c.name] = by_coll.get(c.name, 0) + 1

    d["apply"] = APPLY
    d["cut"] = CUT
    d["scene_objects_before"] = len(objs)
    d["delete_objects"] = len(final)
    d["delete_mesh"] = n_mesh
    d["delete_tris"] = tri
    d["delete_by_collection"] = dict(sorted(by_coll.items(), key=lambda kv: -kv[1])[:20])
    d["delete_sample"] = sorted([o.name for o in final])[:12]
    d["delete_sample_tail"] = sorted([o.name for o in final])[-12:]

    # 右侧仍然留下的东西（按面数排序的前 15），给主人看"还留了什么"
    kept_right = []
    for o in objs:
        if o.name in keep_objs:
            continue
        bb = bbox_x(o)
        if bb and bb[0] >= CUT:
            continue
        if o.name in [x.name for x in final]:
            continue
        if o.type == 'MESH' and o.data:
            o.data.calc_loop_triangles()
            t = len(o.data.loop_triangles)
        else:
            t = 0
        bb2 = bbox_x(o)
        if bb2 and bb2[0] >= -5.0:
            kept_right.append((o.name, t, [round(bb2[0], 1), round(bb2[1], 1)]))
    kept_right.sort(key=lambda r: -r[1])
    d["kept_on_right_sample"] = kept_right[:15]
    d["kept_on_right_n"] = len(kept_right)

    # 执行
    if APPLY:
        removed = 0
        for o in final:
            try:
                bpy.data.objects.remove(o, do_unlink=True)
                removed += 1
            except Exception:
                pass
        d["removed"] = removed
        d["scene_objects_after"] = len(sc.objects)
        d["left_after"] = {
            "feeder": "GG-ASM_AF0_ASM" in bpy.data.objects,
            "armA": any(o.name == "六轴机械手装配体" for o in bpy.data.objects),
            "armB_root_gone": not any(o.name.startswith("六轴机械手装配体") and o.parent is None
                                      and (bbox_x(o) or (0, 0))[0] >= CUT
                                      for o in bpy.data.objects),
            "tray_parts": sum(1 for o in bpy.data.objects if o.name.startswith("Workpiece · 料盘件 ")),
            "J5": "CHX3_J5_WRIST_PITCH" in bpy.data.objects,
            "gripper": "末端夹头 · 平行气爪 · A机" in bpy.data.objects,
            "n_ARM2": sum(1 for a in bpy.data.actions if a.name.startswith("ARM2_")),
        }

    d["status"] = "ok"
    return d


D = {}
def run():
    global D
    try:
        D = main()
    except Exception:
        D = {"status": "error", "traceback": traceback.format_exc()}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(D, f, ensure_ascii=False, indent=1, default=str)
    print("DELETE_RIGHT_DONE " + OUT)


run()
