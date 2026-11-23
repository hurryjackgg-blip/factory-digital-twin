# -*- coding: utf-8 -*-
"""
把新导入的「机械臂夹头」按比例适配后，挂到场景里三台 CHX-3 六轴机械臂的腕部法兰上。
幂等、可复跑：每次先清掉上一次生成的副本与旧父子关系，再按几何重算。

比例依据（CONFIG["scale"]）：
  夹头原始尺寸 265 × 145 × 63 mm（1:1）。
  B 机腕法兰实测 Ø286.6 mm、凸台端面在轴向 318.2 mm。
  取 scale = 1.6 → 全长 424 mm、后安装面 232 × 101 mm、钳口跨度 ~218 mm，
  后安装面正好覆盖法兰螺栓圈，全长约为法兰直径的 1.5 倍，和这只 Ø287 法兰的重载腕匹配，
  钳口也能夹住 08 工位 Ø230 的电机端盖。1:1 时挂上去明显偏小（见 preview 的 cmp_s10_mid.png）。

几何取值（全部来自网格，不信 CAD 里的空物体位置）：
  1. 轴向 a = normalize(法兰质心 − 腕关节中心)，即"腕心指向法兰"的外向；
  2. 安装面深度 = 沿轴线从外侧打射线，腕部子树返回的最大命中深度
     （= 与轴线同心的凸台端面，B 机 318.2 mm，端面法向与 a 点积 0.99）；
  3. 夹头局部 +X = 抓取方向，局部 x 最小面 = 安装面（4 颗安装螺钉所在面）；
  4. X_local -> a；Z_local（两块侧盖法向）尽量贴近世界 +Z，钳口水平开合；
  5. 安装面中心对齐轴线，安装面贴紧安装面深度平面 + gap。
"""
import bpy, json, traceback
from mathutils import Vector, Matrix

CONFIG = {
    # 第一台用原始导入对象，其余各台从它复制（网格数据共享，不额外占体积）
    "targets": [
        {"wrist": "CHX3_J6_WRIST.001", "flange": "CHK-3前爪法兰.001", "copy_name": None},              # B 机 x≈+5.3
        {"wrist": "CHX3_J6_WRIST",     "flange": "CHK-3前爪法兰",     "copy_name": "末端夹头 · 平行气爪 · A机"},
        {"wrist": "CHX3_J6_WRIST.002", "flange": "CHK-3前爪法兰.002", "copy_name": "末端夹头 · 平行气爪 · C机"},
    ],
    "gripper_root": "Assembly",              # 原始导入名
    "master_name": "末端夹头 · 平行气爪",
    "scale": 1.6,                            # 见文件头"比例依据"
    "gap_mm": 0.5,
}

out = {"targets": []}

def subtree(root):
    lst, stack = [], [root]
    while stack:
        cur = stack.pop()
        lst.append(cur)
        stack.extend(cur.children)
    return lst

def subtree_meshes(root, exclude=()):
    return [o for o in subtree(root) if o.type == 'MESH' and o.data and o.name not in exclude]

def local_rear_face(root):
    inv = root.matrix_world.inverted()
    pts = []
    for m in subtree_meshes(root):
        m2 = inv @ m.matrix_world
        for v in m.data.vertices:
            pts.append(m2 @ v.co)
    xmin = min(p.x for p in pts)
    face = [p for p in pts if p.x - xmin < 5e-4]
    return xmin, sum(p.y for p in face) / len(face), sum(p.z for p in face) / len(face)

def ray_hit(obj, origin_w, dir_w):
    inv = obj.matrix_world.inverted()
    o_l = inv @ origin_w
    d_l = inv.to_3x3() @ dir_w
    if d_l.length < 1e-9:
        return None
    d_l.normalize()
    ok, loc, nor, idx = obj.ray_cast(o_l, d_l)
    if not ok:
        return None
    return obj.matrix_world @ loc

def axis_and_depth(wrist, flange, exclude):
    mwf = flange.matrix_world
    fp = [mwf @ v.co for v in flange.data.vertices]
    fc = Vector((0, 0, 0))
    for p in fp:
        fc += p
    fc /= len(fp)
    wc = wrist.matrix_world.translation.copy()
    a = (fc - wc).normalized()
    best = None
    for o in subtree_meshes(wrist, exclude=exclude):
        p = ray_hit(o, fc + a * 1.5, -a)
        if p is None:
            continue
        d = (p - fc).dot(a)
        if best is None or d > best[0]:
            best = (d, o.name)
    return fc, a, (best[0] if best else 0.32), (best[1] if best else None)

def place(root, wrist, flange, exclude, scale, gap_mm):
    fc, a, depth, owner = axis_and_depth(wrist, flange, exclude)
    rear_x, cy, cz = local_rear_face(root)
    up = Vector((0, 0, 1))
    z = up - a * up.dot(a)
    if z.length < 1e-6:
        z = Vector((0, 1, 0)) - a * Vector((0, 1, 0)).dot(a)
    z.normalize()
    y = z.cross(a)
    R = Matrix(((a.x, y.x, z.x), (a.y, y.y, z.y), (a.z, y.z, z.z))).to_4x4()
    s = float(scale)
    p_c = Vector((rear_x, cy, cz))
    axis_pt = fc + a * (depth + gap_mm / 1000.0)
    pos = axis_pt - (R @ (p_c * s))

    if root.parent is not None:
        mw = root.matrix_world.copy()
        root.parent = None
        root.matrix_world = mw
    root.parent = wrist
    root.matrix_parent_inverse = Matrix.Identity(4)
    root.matrix_world = Matrix.Translation(pos) @ R @ Matrix.Diagonal((s, s, s, 1.0))

    root["attach_to"] = wrist.name
    for stale in ("attach_axis_world", "mount_plane_mm"):
        if stale in root.keys():
            del root[stale]
    root["attach_axis"] = [round(x, 5) for x in a]
    root["mount_depth_mm"] = round(depth * 1000, 1)
    root["scale"] = round(s, 3)
    root["size_mm"] = "%dx%dx%d" % (round(265 * s), round(145 * s), round(63 * s))
    # 钳口（在自身的空物体里找）
    jaws = [c.name for c in root.children if c.name.startswith("Part5")]
    if len(jaws) >= 2:
        root["jaw_left"], root["jaw_right"] = jaws[0], jaws[1]

    bpy.context.view_layer.update()
    pts = []
    for m in subtree_meshes(root):
        mw2 = m.matrix_world
        pts.extend(mw2 @ v.co for v in m.data.vertices)
    lo = [round(min(p[i] for p in pts), 3) for i in range(3)]
    hi = [round(max(p[i] for p in pts), 3) for i in range(3)]
    return {"wrist": wrist.name, "root": root.name,
            "axis": [round(x, 5) for x in a],
            "mount_depth_mm": round(depth * 1000, 1), "mount_owner": owner,
            "scale": round(s, 3),
            "world_size_m": [round(hi[i] - lo[i], 3) for i in range(3)],
            "world_bbox": [lo, hi]}

def delete_objects(objs):
    for o in objs:
        try:
            bpy.data.objects.remove(o, do_unlink=True)
        except Exception:
            pass

def dup_subtree(src, new_name):
    order = subtree(src)
    mp = {}
    for o in order:
        n = o.copy()
        if o.type == 'MESH':
            n.data = o.data          # 共享网格数据
        for c in o.users_collection:
            c.objects.link(n)
        mp[o.name] = n
    for o in order:
        n = mp[o.name]
        if o.parent is not None and o.parent.name in mp and o is not src:
            n.parent = mp[o.parent.name]
            n.matrix_parent_inverse = o.matrix_parent_inverse.copy()
            n.matrix_basis = o.matrix_basis.copy()
    new = mp[src.name]
    new.parent = None
    new.matrix_parent_inverse = Matrix.Identity(4)
    new.matrix_basis = src.matrix_basis.copy()
    new.name = new_name
    return new

try:
    # 1) 清掉上次生成的副本
    stale = []
    for t in CONFIG["targets"]:
        cn = t.get("copy_name")
        if cn and cn in bpy.data.objects:
            stale.extend(subtree(bpy.data.objects[cn]))
    if stale:
        out["deleted_copies"] = len(stale)
        delete_objects(stale)

    # 2) 主对象
    master = bpy.data.objects.get(CONFIG["gripper_root"]) or bpy.data.objects.get(CONFIG["master_name"])
    if master is None:
        raise RuntimeError("找不到夹头根对象（Assembly / 末端夹头 · 平行气爪）")
    if master.name != CONFIG["master_name"]:
        master.name = CONFIG["master_name"]

    for i, t in enumerate(CONFIG["targets"]):
        wrist = bpy.data.objects[t["wrist"]]
        flange = bpy.data.objects[t["flange"]]
        all_grippers = {CONFIG["master_name"]} | {x.get("copy_name") for x in CONFIG["targets"] if x.get("copy_name")}
        # 对齐前把夹头自身排除在腕部子树之外
        exclude = set()
        for nm in all_grippers:
            if nm and nm in bpy.data.objects:
                exclude |= {o.name for o in subtree(bpy.data.objects[nm])}

        if i == 0:
            root = master
        else:
            root = dup_subtree(master, t["copy_name"])
            exclude |= {o.name for o in subtree(root)}
        info = place(root, wrist, flange, exclude, CONFIG["scale"], CONFIG["gap_mm"])
        out["targets"].append(info)

    out["scene"] = {"all": len(bpy.data.objects), "in_scene": len(bpy.context.scene.objects),
                    "materials": len(bpy.data.materials), "dirty": bpy.data.is_dirty}
except Exception:
    out["error"] = traceback.format_exc()

print("ATTACH3>>" + json.dumps(out, ensure_ascii=False))
