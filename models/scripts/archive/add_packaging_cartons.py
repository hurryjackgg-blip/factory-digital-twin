# -*- coding: utf-8 -*-
"""包装装箱流程（第 1 项）：拆 TABLE 上层 3 只静态合并箱，改为 3 只开口演示箱。

现状（2026-10-31 实测）：
- `TABLE_001__plain_b58e63` 是 3 只 0.25×0.20×0.22 m 的实心封闭箱合并网格，
  位于上层货架 z1.15~1.37，无箱口/内腔；
- `DEMO_bag_0/1` 在带面 z0.75 走到 x8.2 / x8.55 后停住。

本脚本（幂等，重复运行先删后建）：
1. 新建 3 只 3mm 壁开口箱（-x 侧为可翻下的内嵌门）：
   - DEMO_carton_0  工位 x8.20，接 DEMO_bag_0；
   - DEMO_carton_1  工位 x8.50，接 DEMO_bag_1；
   - DEMO_carton_2  留在上层货架 x8.25 作库存空箱；
2. 节拍：翻板打开 → 袋滑入 → 翻板关闭 → 箱向 -x 退出并缩小（带面内，避免穿过第二只箱）；
3. 最后删除 `TABLE_001__plain_b58e63`（TABLE 资产不再含周转箱）。

约束：只改活场景；不保存 .blend、不导出 GLB、不动 PRESS_001。
DEMO_ 对象不挂设备根节点、不带 deviceCode，不参与 check_line001。
"""
import bpy
import bmesh
from mathutils import Matrix

# ---------------- 参数 ----------------
T = 0.003          # 壁厚 3 mm
W, D, H = 0.25, 0.11, 0.22   # 长度、宽度、高度；宽度缩到 0.11 避开带面两侧挡块
BELT_Z = 0.752          # 箱底比带面/托辊顶高 2 mm
LANE_Y = -0.20
MAT_NAME = "mat_b58e63_0.05_0.70_1.00"
SRC_NAME = "TABLE_001__plain_b58e63"

X_A = 8.18         # 工位 A（接 bag_0，袋停在 x8.2）
X_B = 8.44         # 工位 B（避开 TABLE 末端横梁 x8.585~8.615）
X_STOCK, Y_STOCK, Z_STOCK = 8.95, -0.20, 0.0   # 备用空箱放 TABLE 旁地面

coll = bpy.data.collections.get("DEMO_ANIM")
if coll is None:
    coll = bpy.data.collections.new("DEMO_ANIM")
    bpy.context.scene.collection.children.link(coll)

mat = bpy.data.materials.get(MAT_NAME)
if mat is None:
    mat = bpy.data.materials.new(MAT_NAME)
    mat.diffuse_color = (0.71, 0.56, 0.39, 1.0)

# ---------------- 清理旧演示箱 ----------------
old_meshes = []
for o in list(bpy.data.objects):
    if o.name.startswith("DEMO_carton_"):
        if o.type == "MESH" and o.data and o.data.users <= 1:
            old_meshes.append(o.data)
        bpy.data.objects.remove(o, do_unlink=True)
for m in old_meshes:
    if m.users == 0:
        bpy.data.meshes.remove(m)


# ---------------- 几何 ----------------
def cuboid(verts, faces, cx, cy, cz, sx, sy, sz):
    b = len(verts)
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2
    verts.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                  (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    faces.extend([(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7),
                  (b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 6, b + 5),
                  (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)])


def make_mesh(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    return me


def make_carton(idx, x, y, z):
    """3 块 3mm 壁 + 底板，-x 侧开口；翻板单独建、parent 到箱体。"""
    v, f = [], []
    cuboid(v, f, 0, 0, T / 2, W, D, T)                      # 底板
    cuboid(v, f, W / 2 - T / 2, 0, H / 2, T, D, H)          # +x 壁
    cuboid(v, f, 0, D / 2 - T / 2, H / 2, W, T, H)          # +y 壁
    cuboid(v, f, 0, -D / 2 + T / 2, H / 2, W, T, H)         # -y 壁
    body = bpy.data.objects.new(f"DEMO_carton_{idx}",
                                make_mesh(f"DEMO_carton_{idx}", v, f))
    body.data.materials.append(mat)
    coll.objects.link(body)
    body.location = (x, y, z)

    v2, f2 = [], []
    cuboid(v2, f2, T / 2, 0, H / 2, T, D, H)
    flap = bpy.data.objects.new(f"DEMO_carton_{idx}_flap",
                                make_mesh(f"DEMO_carton_{idx}_flap", v2, f2))
    flap.data.materials.append(mat)
    coll.objects.link(flap)
    bpy.context.view_layer.update()
    flap.parent = body
    flap.matrix_parent_inverse = body.matrix_world.inverted()
    flap.matrix_world = Matrix.Translation((x - W / 2, y, z))
    return body, flap


# ---------------- 动画工具 ----------------
def set_loc(obj, frame, x, y, z):
    obj.location = (x, y, z)
    obj.keyframe_insert("location", frame=frame)


def set_loc_axis(obj, frame, index, value):
    """只动一个轴，避免覆盖其它轴已有的插值。"""
    obj.location[index] = value
    obj.keyframe_insert("location", index=index, frame=frame)


def set_scale(obj, frame, s):
    obj.scale = (s, s, s)
    obj.keyframe_insert("scale", frame=frame)


def set_flap(obj, frame, ang):
    obj.rotation_euler[1] = ang
    obj.keyframe_insert("rotation_euler", index=1, frame=frame)


def clear_after(obj, frame):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    removed = 0
    for fc in list(ad.action.fcurves):
        if fc.data_path in ("location", "scale", "rotation_euler"):
            kps = fc.keyframe_points
            i = len(kps) - 1
            while i >= 0:
                if kps[i].co[0] > frame:
                    kps.remove(kps[i])
                    removed += 1
                i -= 1
            try:
                fc.update()
            except RuntimeError:
                # Blender 5.2：删到没有活动帧时 update() 会抛异常，忽略即可
                pass
    print(f"  clear_after({obj.name}, {frame}): removed {removed} keys")


# ---------------- 建箱 ----------------
body_a, flap_a = make_carton(0, X_A, LANE_Y, BELT_Z)
body_b, flap_b = make_carton(1, X_B, LANE_Y, BELT_Z)
body_c, flap_c = make_carton(2, X_STOCK, Y_STOCK, Z_STOCK)

# 箱 A：bag_0 在 f230 到 x8.2；翻板须在袋到达翻板区（x7.855~8.075）前放平
set_flap(flap_a, 195, 0.0)
set_flap(flap_a, 208, -1.5708)     # 向 -x 外翻下（-90°，水平）
set_flap(flap_a, 236, -1.5708)
set_flap(flap_a, 250, 0.0)       # 关回
set_loc(body_a, 1, X_A, LANE_Y, BELT_Z)
set_loc(body_a, 250, X_A, LANE_Y, BELT_Z)
set_loc(body_a, 258, 7.60, LANE_Y, BELT_Z)
set_scale(body_a, 254, 1.0)
set_scale(body_a, 264, 0.0)

# 箱 B：bag_1 在 f310 到 x8.55；翻板须在袋到达翻板区（x8.155~8.375）前放平
set_flap(flap_b, 275, 0.0)
set_flap(flap_b, 288, -1.5708)
set_flap(flap_b, 316, -1.5708)
set_flap(flap_b, 330, 0.0)
set_loc(body_b, 1, X_B, LANE_Y, BELT_Z)
set_loc(body_b, 330, X_B, LANE_Y, BELT_Z)
set_loc(body_b, 338, 7.95, LANE_Y, BELT_Z)
set_scale(body_b, 334, 1.0)
set_scale(body_b, 344, 0.0)

# 箱 C：货架库存，无动画（翻板默认关闭）

# ---------------- 袋 ----------------
bag0 = bpy.data.objects.get("DEMO_bag_0")
bag1 = bpy.data.objects.get("DEMO_bag_1")

if bag0 is not None:
    clear_after(bag0, 200)
    # x 轴：原 f192（6.8）保留，重写 f230 并接箱 A 移出
    set_loc_axis(bag0, 230, 0, X_A)
    set_loc_axis(bag0, 250, 0, X_A)
    set_loc_axis(bag0, 258, 0, 7.60)
    # z 轴：进箱前抬 4 mm（袋底 0.754，比箱内底/翻板顶 0.753 高 1 mm）
    set_loc_axis(bag0, 204, 2, 0.840)
    set_loc_axis(bag0, 208, 2, 0.846)
    set_loc_axis(bag0, 230, 2, 0.846)
    set_loc_axis(bag0, 250, 2, 0.846)
    set_loc_axis(bag0, 258, 2, 0.846)
    set_scale(bag0, 254, 1.0)
    set_scale(bag0, 264, 0.0)

if bag1 is not None:
    clear_after(bag1, 280)
    set_loc_axis(bag1, 310, 0, 8.44)                # 原 8.55，避开末端横梁后内移
    set_loc_axis(bag1, 330, 0, 8.44)
    set_loc_axis(bag1, 338, 0, 7.95)
    set_loc_axis(bag1, 284, 2, 0.840)
    set_loc_axis(bag1, 288, 2, 0.846)
    set_loc_axis(bag1, 310, 2, 0.846)
    set_loc_axis(bag1, 330, 2, 0.846)
    set_loc_axis(bag1, 338, 2, 0.846)
    set_scale(bag1, 334, 1.0)
    set_scale(bag1, 344, 0.0)

# ---------------- 删除原静态箱 ----------------
src = bpy.data.objects.get(SRC_NAME)
if src is not None:
    n_src = len(src.data.polygons)
    bpy.data.objects.remove(src, do_unlink=True)
    print(f"removed {SRC_NAME} ({n_src} polys)")
else:
    print(f"{SRC_NAME} already absent")

bpy.context.view_layer.update()

# ---------------- 汇总 ----------------
print("=== add_packaging_cartons done ===")
print("objects:", len(bpy.data.objects))
print("DEMO_ objects:", len([o for o in bpy.data.objects
                             if o.name.startswith("DEMO_")]))
for o in [body_a, flap_a, body_b, flap_b, body_c, flap_c]:
    print(" ", o.name, "faces", len(o.data.polygons),
          "loc", [round(v, 3) for v in o.matrix_world.translation])
print("TABLE_001 children:", len(
    bpy.data.objects["TABLE_001"].children_recursive))
