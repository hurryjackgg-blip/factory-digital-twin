"""
FEEDER_001 底座柜体精细化（第二十六轮）

问题：原柜体是 4 根 40x40 方柱 + 8 mm 平板，全直角、无门缝/铰链/把手，
      视觉像积木。
做法：备份原网格 -> 删除旧柜体（金属网格内的柜体连通岛 + painted_d4d8da 对象）
      -> 重建为带门箱体：圆角主体、外凸门芯、门缝、铰链、把手、锁、铭牌、
      侧面百叶、顶盖折边、内缩踢脚。
坐标全部为世界坐标（FEEDER_001 无变换），父级挂 FEEDER_001，带 deviceCode。

幂等：可重复运行；第一次运行会生成 FEEDER_CABINET_BACKUP_* 备份网格。

在 Blender 5.2 中运行：
    exec(open(r"C:/dev/chizhouxueyuan25jike2ban2/models/scripts/refine_feeder_cabinet.py").read())
"""

import bpy
import bmesh
import math
from mathutils import Matrix

ROOT_NAME = "FEEDER_001"
OLD_METAL = "FEEDER_001__metal_c2c6cb"
OLD_PANEL = "FEEDER_001__painted_d4d8da"

CABINET_OBJS = [
    "FEEDER_001__cabinet_panel",
    "FEEDER_001__cabinet_frame",
    "FEEDER_001__cabinet_dark",
    "FEEDER_001__cabinet_plinth",
    "FEEDER_001__cabinet_steel",
    "FEEDER_001__cabinet_plate",
    "FEEDER_001__cabinet_badge",
]

MAT = {
    "panel": "mat_d4d8da_0.25_0.50_1.00",   # 浅灰烤漆
    "frame": "mat_c2c6cb_0.85_0.34_1.001",  # 金属灰
    "dark":  "mat_1c1e20_0.05_0.72_1.001",  # 深色缝/锁芯
    "plinth": "mat_2b3339_0.35_0.55_1.00",  # 深灰踢脚
    "steel": "mat_8d9aa0_0.85_0.30_1.001",  # 不锈钢把手/铰链轴
    "plate": "mat_9aa2a8_0.85_0.35_1.001",  # 铭牌
    "blue":  "mat_2277cc_0.10_0.45_1.00",   # 品牌蓝条
}


# ---------------------------------------------------------------- 基础几何
def add_box(bm, x0, x1, y0, y1, z0, z1, bev=0.0, segs=3):
    # 每个盒子在独立 bmesh 里倒角后再合并：
    # 同一个 bmesh 里连续 bevel 会把先前盒子的面压成零面积（实测）。
    tmp = bmesh.new()
    vs = bmesh.ops.create_cube(tmp, size=1.0)["verts"]
    for v in vs:
        v.co.x = x0 + (v.co.x + 0.5) * (x1 - x0)
        v.co.y = y0 + (v.co.y + 0.5) * (y1 - y0)
        v.co.z = z0 + (v.co.z + 0.5) * (z1 - z0)
    if bev > 0:
        es = set()
        for v in vs:
            es.update(v.link_edges)
        # bev 以毫米传入（2.5 / 1.5 / 0.8 …），bevel 需要米
        bmesh.ops.bevel(tmp, geom=list(es), offset=bev / 1000.0, segments=segs,
                        affect="EDGES", profile=0.5, clamp_overlap=True)
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    me_tmp = bpy.data.meshes.new("_tmp_cabinet_box")
    tmp.to_mesh(me_tmp)
    tmp.free()
    bm.from_mesh(me_tmp)
    bpy.data.meshes.remove(me_tmp)


def add_cyl(bm, cx, cy, cz, r, depth, axis="Z", segs=24):
    vs = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                               radius1=r, radius2=r, depth=depth)["verts"]
    m = Matrix.Translation((cx, cy, cz))
    if axis == "Y":
        m = m @ Matrix.Rotation(math.radians(90), 4, "X")
    elif axis == "X":
        m = m @ Matrix.Rotation(math.radians(90), 4, "Y")
    bmesh.ops.transform(bm, matrix=m, verts=vs)


def emit(root, name, mat, fn):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    fn(bm)
    # 多件合并后按连通岛重算外法线，避免薄板倒角出现翻面
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.update()
    ob = bpy.data.objects.new(name, me)
    root.users_collection[0].objects.link(ob)
    ob.parent = root
    ob.matrix_parent_inverse = root.matrix_world.inverted()
    me.materials.append(mat)
    ob["deviceCode"] = ROOT_NAME
    return ob


# ---------------------------------------------------------------- 旧柜体
def backup_mesh(me, name):
    if bpy.data.meshes.get(name):
        return bpy.data.meshes[name]
    b = me.copy()
    b.name = name
    b.use_fake_user = True
    print("  backup ->", name, len(b.vertices), "v")
    return b


def strip_old_cabinet():
    """删除 metal_c2c6cb 内所有落在柜体卷内的连通岛，以及 painted_d4d8da 对象。

    柜体卷：x[-1.215,-0.765] y[-0.145,0.145] z[0.044,0.5536]
    例外：龙门外侧立柱的 40x40 底面（z=0.553、dx/dy<=0.05）保留，否则立柱会没底。
    """
    old = bpy.data.objects.get(OLD_METAL)
    if old:
        backup_mesh(old.data, "FEEDER_CABINET_BACKUP_metal")
        bm = bmesh.new()
        bm.from_mesh(old.data)
        bm.verts.ensure_lookup_table()
        mw = old.matrix_world
        seen, kill = set(), []
        for v in bm.verts:
            if v.index in seen:
                continue
            stack, comp, cs = [v], [], set()
            while stack:
                x = stack.pop()
                if x.index in cs:
                    continue
                cs.add(x.index)
                comp.append(x)
                for e in x.link_edges:
                    ov = e.other_vert(x)
                    if ov.index not in cs:
                        stack.append(ov)
            seen |= cs
            co = [mw @ x.co for x in comp]
            mn = [min(c[i] for c in co) for i in range(3)]
            mx = [max(c[i] for c in co) for i in range(3)]
            in_zone = (mx[2] <= 0.5536 and mx[0] <= -0.765 and mn[0] >= -1.215
                       and mx[1] <= 0.1455 and mn[1] >= -0.1455)
            keep_post = (mn[2] >= 0.5525 and (mx[0] - mn[0]) <= 0.05
                         and (mx[1] - mn[1]) <= 0.05)
            if in_zone and not keep_post:
                kill.extend(comp)
        if kill:
            bmesh.ops.delete(bm, geom=kill, context="VERTS")
            bm.to_mesh(old.data)
        bm.free()
        print("  strip metal:", len(kill), "verts removed, left",
              len(old.data.vertices), "v")

    oldp = bpy.data.objects.get(OLD_PANEL)
    if oldp:
        backup_mesh(oldp.data, "FEEDER_CABINET_BACKUP_painted")
        me = oldp.data
        bpy.data.objects.remove(oldp, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)
        print("  strip painted object")


# ---------------------------------------------------------------- 新柜体
def build_cabinet(root, mats):
    # 浅灰漆面：主体 / 门扇 / 门芯 / 后检修板 / 顶盖 / 顶盖折边
    def b_panel(bm):
        add_box(bm, -1.198, -0.782, -0.128, 0.128, 0.092, 0.5445, 2.5, 3)
        add_box(bm, -1.185, -0.797, 0.128, 0.134, 0.105, 0.533, 1.5, 3)
        add_box(bm, -1.171, -0.811, 0.134, 0.138, 0.123, 0.515, 1.2, 3)
        add_box(bm, -1.171, -0.811, -0.136, -0.128, 0.123, 0.515, 1.2, 3)
        add_box(bm, -1.206, -0.774, -0.136, 0.136, 0.545, 0.5532, 1.5, 3)
        add_box(bm, -1.206, -0.774, 0.130, 0.136, 0.536, 0.5445)
        add_box(bm, -1.206, -0.774, -0.136, -0.130, 0.536, 0.5445)
        add_box(bm, -1.206, -1.198, -0.136, 0.136, 0.536, 0.5445)
        add_box(bm, -0.782, -0.774, -0.136, 0.136, 0.536, 0.5445)
    emit(root, CABINET_OBJS[0], mats["panel"], b_panel)

    # 金属灰：四角竖包边 / 门框上下檐 / 百叶遮檐 / 铰链座 / 锁座
    def b_frame(bm):
        add_box(bm, -1.202, -1.188, 0.118, 0.130, 0.095, 0.5445)
        add_box(bm, -1.202, -1.188, -0.130, -0.118, 0.095, 0.5445)
        add_box(bm, -0.794, -0.780, 0.118, 0.130, 0.095, 0.5445)
        add_box(bm, -0.794, -0.780, -0.130, -0.118, 0.095, 0.5445)
        add_box(bm, -1.202, -0.780, 0.128, 0.130, 0.5355, 0.5445)
        add_box(bm, -1.202, -0.780, 0.128, 0.130, 0.0925, 0.1025)
        for i in range(6):
            z0 = 0.180 + i * 0.040
            add_box(bm, -0.7825, -0.7745, -0.098, 0.098, z0 + 0.005, z0 + 0.008)
        for z0 in (0.110, 0.460):
            add_box(bm, -1.196, -1.166, 0.134, 0.144, z0, z0 + 0.070, 0.8, 2)
        add_box(bm, -0.892, -0.848, 0.138, 0.142, 0.318, 0.364, 0.8, 2)
    emit(root, CABINET_OBJS[1], mats["frame"], b_frame)

    # 深色：门缝背板 / 侧面百叶开口 / 锁芯 / 拼缝 / 铭牌文字
    def b_dark(bm):
        add_box(bm, -1.192, -0.790, 0.1265, 0.1285, 0.098, 0.540)
        for i in range(6):
            z0 = 0.180 + i * 0.040
            add_box(bm, -0.7825, -0.779, -0.098, 0.098, z0, z0 + 0.005)
        add_cyl(bm, -0.870, 0.1445, 0.341, 0.010, 0.007, axis="Y", segs=24)
        add_box(bm, -0.8735, -0.8665, 0.1475, 0.1485, 0.333, 0.349)
        for z0 in (0.200, 0.320, 0.440):
            add_box(bm, -1.172, -0.808, -0.137, -0.1355, z0, z0 + 0.002)
        for z0 in (0.200, 0.360):
            add_box(bm, -1.199, -1.1975, -0.120, 0.120, z0, z0 + 0.002)
        add_box(bm, -1.146, -1.096, 0.140, 0.1408, 0.127, 0.129)
        add_box(bm, -1.146, -1.096, 0.140, 0.1408, 0.133, 0.135)
    emit(root, CABINET_OBJS[2], mats["dark"], b_dark)

    # 深灰：内缩踢脚
    def b_plinth(bm):
        add_box(bm, -1.188, -0.792, -0.118, 0.118, 0.045, 0.0915, 0.8, 2)
    emit(root, CABINET_OBJS[3], mats["plinth"], b_plinth)

    # 不锈钢：把手 / 铰链轴 / 铭牌铆钉
    def b_steel(bm):
        add_cyl(bm, -0.822, 0.160, 0.335, 0.009, 0.146, axis="Z", segs=24)
        add_box(bm, -0.836, -0.808, 0.138, 0.160, 0.262, 0.281, 0.8, 2)
        add_box(bm, -0.836, -0.808, 0.138, 0.160, 0.389, 0.408, 0.8, 2)
        for z0 in (0.110, 0.460):
            add_cyl(bm, -1.181, 0.147, z0 + 0.035, 0.005, 0.075, axis="Z", segs=16)
        for cx in (-1.164, -1.088):
            for cz in (0.132, 0.154):
                add_cyl(bm, cx, 0.1405, cz, 0.0015, 0.003, axis="Y", segs=10)
    emit(root, CABINET_OBJS[4], mats["steel"], b_steel)

    # 铭牌 + 品牌蓝条
    def b_plate(bm):
        add_box(bm, -1.168, -1.080, 0.138, 0.140, 0.124, 0.156, 0.5, 2)
    emit(root, CABINET_OBJS[5], mats["plate"], b_plate)

    def b_badge(bm):
        add_box(bm, -1.162, -1.150, 0.140, 0.1408, 0.135, 0.145)
    emit(root, CABINET_OBJS[6], mats["blue"], b_badge)


def report(root):
    def wbb(o):
        pts = [o.matrix_world @ v.co for v in o.data.vertices]
        return [round(min(p[i] for p in pts), 4) for i in range(3)] + \
               [round(max(p[i] for p in pts), 4) for i in range(3)]
    print("FEEDER cabinet report")
    for n in CABINET_OBJS:
        o = bpy.data.objects.get(n)
        if o:
            print(f"  {n:32s} {len(o.data.vertices):5d} v {len(o.data.polygons):5d} f "
                  f"{wbb(o)}")
    old = bpy.data.objects.get(OLD_METAL)
    if old:
        print(f"  {OLD_METAL:32s} {len(old.data.vertices):5d} v "
              f"{len(old.data.polygons):5d} f {wbb(old)}")
    print(f"  objects={len(bpy.data.objects)} meshes={len(bpy.data.meshes)} "
          f"materials={len(bpy.data.materials)} frame={bpy.context.scene.frame_current}")


def main():
    root = bpy.data.objects.get(ROOT_NAME)
    if not root:
        raise RuntimeError("FEEDER_001 not found")
    mats = {}
    for k, n in MAT.items():
        m = bpy.data.materials.get(n)
        if not m:
            raise RuntimeError("missing material: " + n)
        mats[k] = m

    strip_old_cabinet()

    for n in CABINET_OBJS:
        o = bpy.data.objects.get(n)
        if o:
            me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if me.users == 0:
                bpy.data.meshes.remove(me)

    build_cabinet(root, mats)
    report(root)


main()
