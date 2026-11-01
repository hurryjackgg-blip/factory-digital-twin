# -*- coding: utf-8 -*-
"""PACKER_001 蓝色气动站落地 + 导管连接（活场景、幂等）。

用户口径（2026-11-01 第十六轮）：
    「把这个部分放回地上，跟之前一样用导管链接」

基线实测（Blender 5.2.2，OBJECT 模式）：
- `PACKER_001__detail_pneu_*` 共 42 件，整组 bbox
  x3.598~3.842 / y0.438~0.662 / z0.097~0.561——底部离地约 97 mm；
- 背部快插 `rear_fitting_nut/collet` 在 y≈0.444、原 z≈0.327，
  是旧蓝色软管的出口（原软管在第十五轮重建蓝箱时被替换掉，场景里已无软管对象）；
- 地面 `PACK_FLOOR` 顶面 z=0（-0.002~0）。

本脚本：
1. 把全部 `detail_pneu_*` 网格整体下移，使最低点落在 z=-0.002
   （与地面搭接 2 mm）；对象变换/父级不动，只平移网格数据。
2. 重新布一根 Ø14 蓝色软管（mat_2a5fa8），从背部快插
   (3.72, 0.444, 0.228) 向下、贴地走一段，再从蓝电控箱底部
   (3.94, 0.35, 0.324) 穿板接入。
3. 软管两端补快插/穿板接头与 2 个管夹（气动站背面、蓝箱底各 1 个）。

不保存 .blend、不导出 GLB、不动 PRESS_001、不切用户模式。
可重复运行：先删全部 `PACKER_001__detail_pneu2_*`，再重建软管；
落地只在最低点不在 -0.002 时执行。
"""
import bpy
import bmesh
import math
from mathutils import Matrix, Vector

if bpy.context.mode != "OBJECT":
    print("### ABORT: 当前模式 %s，不是 OBJECT；未修改" % bpy.context.mode)
    raise SystemExit

ROOT = "PACKER_001"
PNEU = "PACKER_001__detail_pneu_"
GROUND_Z = -0.002

M_BLUE = "mat_2a5fa8_0.15_0.45_1.00"
M_STEEL = "mat_c9ced2_0.85_0.28_1.00"
M_DARK = "mat_1e2226_0.55_0.38_1.00"


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        raise RuntimeError("缺少材质 %s" % name)
    return m


def bbox(o):
    """按网格顶点计算（bound_box 在网格数据平移后可能仍是旧缓存）。"""
    mn = [1e9] * 3
    mx = [-1e9] * 3
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        for i in range(3):
            mn[i] = min(mn[i], w[i])
            mx[i] = max(mx[i], w[i])
    return mn, mx


def axis_rot(axis):
    if axis == "X":
        return Matrix.Rotation(math.radians(90.0), 4, "Y")
    if axis == "Y":
        return Matrix.Rotation(math.radians(90.0), 4, "X")
    return Matrix.Identity(4)


class B:
    def __init__(self):
        self.bm = bmesh.new()

    def cyl(self, center, r, depth, axis="Z", segments=16):
        bm = self.bm
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                                    segments=segments, radius1=r,
                                    radius2=r, depth=depth)
        m = Matrix.Translation(center) @ axis_rot(axis)
        bmesh.ops.transform(bm, matrix=m, verts=ret["verts"])
        return self

    def cyl_between(self, p1, p2, r, segments=16):
        p1 = Vector(p1)
        p2 = Vector(p2)
        d = p2 - p1
        L = d.length
        if L <= 1e-9:
            return self
        mid = (p1 + p2) * 0.5
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        ret = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False,
                                    segments=segments, radius1=r,
                                    radius2=r, depth=L)
        bmesh.ops.transform(self.bm,
                            matrix=Matrix.Translation(mid) @ rot,
                            verts=ret["verts"])
        return self

    def sphere(self, center, r, subdivisions=2):
        ret = bmesh.ops.create_icosphere(self.bm, subdivisions=subdivisions,
                                         radius=r)
        bmesh.ops.transform(self.bm, matrix=Matrix.Translation(center),
                            verts=ret["verts"])
        return self

    def box(self, lo, hi):
        dx = hi[0] - lo[0]
        dy = hi[1] - lo[1]
        dz = hi[2] - lo[2]
        c = ((lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5,
             (lo[2] + hi[2]) * 0.5)
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        m = Matrix.Translation(c) @ Matrix.Diagonal((dx, dy, dz, 1.0))
        bmesh.ops.transform(self.bm, matrix=m, verts=ret["verts"])
        return self

    def ring(self, center, r_out, r_in, depth, axis="Z", segments=24):
        bm = self.bm
        top, bot = depth * 0.5, -depth * 0.5
        vo_t, vi_t, vo_b, vi_b = [], [], [], []
        for i in range(segments):
            a = 2.0 * math.pi * i / segments
            c, s = math.cos(a), math.sin(a)
            vo_t.append(bm.verts.new((r_out * c, r_out * s, top)))
            vi_t.append(bm.verts.new((r_in * c, r_in * s, top)))
            vo_b.append(bm.verts.new((r_out * c, r_out * s, bot)))
            vi_b.append(bm.verts.new((r_in * c, r_in * s, bot)))
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((vo_t[j], vo_t[i], vo_b[i], vo_b[j]))
            bm.faces.new((vi_t[i], vi_t[j], vi_b[j], vi_b[i]))
            bm.faces.new((vo_t[i], vi_t[i], vi_t[j], vo_t[j]))
            bm.faces.new((vo_b[j], vi_b[j], vi_b[i], vo_b[i]))
        m = Matrix.Translation(center) @ axis_rot(axis)
        bmesh.ops.transform(bm, matrix=m, verts=(vo_t + vi_t + vo_b + vi_b))
        return self


def emit(name, b, material):
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces[:])
    me = bpy.data.meshes.new(name)
    b.bm.to_mesh(me)
    b.bm.free()
    me.materials.append(mat(material))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = bpy.data.objects[ROOT]
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob["deviceCode"] = ROOT
    print("  new %-48s faces=%d" % (name, len(me.polygons)))
    return ob


def delete_old():
    n = 0
    for o in list(bpy.data.objects):
        if o.name.startswith("PACKER_001__detail_pneu2_"):
            me = o.data if o.type == "MESH" else None
            bpy.data.objects.remove(o, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
            n += 1
    print("  removed old pneu2 objects:", n)


print("=== ground PACKER air station ===")
delete_old()

pneu = [o for o in bpy.data.objects
        if o.name.startswith(PNEU) and o.type == "MESH"]
if not pneu:
    raise RuntimeError("没有 detail_pneu_* 对象")

mn_all = [1e9] * 3
mx_all = [-1e9] * 3
for o in pneu:
    mn, mx = bbox(o)
    for i in range(3):
        mn_all[i] = min(mn_all[i], mn[i])
        mx_all[i] = max(mx_all[i], mx[i])
print("  before bbox", [round(x, 4) for x in mn_all],
      [round(x, 4) for x in mx_all])

dz = GROUND_Z - mn_all[2]
if abs(dz) > 1e-4:
    for o in pneu:
        if o.data.users == 1:
            o.data.transform(Matrix.Translation((0.0, 0.0, dz)))
        else:
            cp = o.data.copy()
            cp.name = o.data.name + "_ground"
            o.data = cp
            cp.transform(Matrix.Translation((0.0, 0.0, dz)))
    print("  shifted all pneu meshes dz = %.4f" % dz)
else:
    print("  already on ground, dz = 0")

mn_all = [1e9] * 3
mx_all = [-1e9] * 3
for o in pneu:
    mn, mx = bbox(o)
    for i in range(3):
        mn_all[i] = min(mn_all[i], mn[i])
        mx_all[i] = max(mx_all[i], mx[i])
print("  after  bbox", [round(x, 4) for x in mn_all],
      [round(x, 4) for x in mx_all])

# 快插位置随整组下移，重新读取
collet = bpy.data.objects.get(PNEU + "rear_fitting_collet")
fc0, fc1 = bbox(collet)
px = (fc0[0] + fc1[0]) * 0.5
py = (fc0[1] + fc1[1]) * 0.5
pz = (fc0[2] + fc1[2]) * 0.5
print("  rear fitting center", round(px, 4), round(py, 4), round(pz, 4))

# ---- 软管路径：快插 -> 向下 -> 贴地 -> 上升 -> 蓝箱底穿板 ----
pts = [
    (px, py, pz),
    (px, py - 0.012, pz - 0.088),
    (px, py - 0.018, 0.060),
    (px + 0.050, py - 0.026, 0.024),
    (px + 0.150, py - 0.039, 0.024),
    (3.940, 0.385, 0.045),
    (3.940, 0.360, 0.150),
    (3.940, 0.352, 0.260),
    (3.940, 0.350, 0.334),
]
h = B()
for i in range(len(pts) - 1):
    h.cyl_between(pts[i], pts[i + 1], 0.007, segments=16)
for p in pts[1:-1]:
    h.sphere(p, 0.007, subdivisions=2)
emit("PACKER_001__detail_pneu2_air_hose", h, M_BLUE)

# ---- 接头：快插端卡套 + 蓝箱底穿板螺母/卡套 ----
f = B()
f.cyl((px, py + 0.004, pz), 0.0095, 0.014, axis="Y", segments=6)      # 软管端 D 型快插
f.cyl((px, py - 0.006, pz), 0.0075, 0.010, axis="Y", segments=16)
f.cyl((3.940, 0.350, 0.320), 0.0110, 0.012, axis="Z", segments=6)     # 蓝箱底锁母
f.cyl((3.940, 0.350, 0.331), 0.0085, 0.012, axis="Z", segments=16)    # 穿板卡套
emit("PACKER_001__detail_pneu2_hose_fittings", f, M_STEEL)

# ---- 管夹 2 个：气动站背面 / 蓝箱底 ----
c = B()
# 夹 1：固定在气动站背面（y≈0.46）
c.box((px - 0.006, py - 0.034, 0.092), (px + 0.006, 0.462, 0.108))
c.ring((px, py - 0.016, 0.100), 0.015, 0.008, 0.012, axis="Z", segments=20)
# 夹 2：固定在蓝箱底（z≈0.324）
c.box((3.932, 0.346, 0.280), (3.948, 0.366, 0.328))
c.ring((3.940, 0.356, 0.286), 0.015, 0.008, 0.012, axis="Z", segments=20)
# 夹 3：地面固定扣（托住贴地水平段）
c.box((3.806, 0.401, 0.000), (3.834, 0.425, 0.014))
c.box((3.812, 0.405, 0.000), (3.828, 0.421, 0.026))
c.ring((3.820, 0.413, 0.024), 0.015, 0.008, 0.012, axis="X", segments=20)
emit("PACKER_001__detail_pneu2_hose_clamps", c, M_STEEL)

bpy.context.view_layer.update()
print("=== done ===")
print("  pneu objects:", len(pneu),
      "pneu2 objects:", sum(1 for o in bpy.data.objects
                            if o.name.startswith("PACKER_001__detail_pneu2_")))
