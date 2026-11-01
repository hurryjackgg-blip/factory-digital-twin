# -*- coding: utf-8 -*-
"""CHECKWEIGH 剔除演示：不合格纸片被推入回收盒。

2026-10-31 用户要求：
- 分拣要把对应的不符合规格的纸片推下到盒子里回收。

实现（幂等）：
1. 把回收盒盖（CHECKWEIGH_001__metal_b5c2c6 中一块 6 mm 薄板）
   分离成 `CHECKWEIGH_001__reject_lid`，绕远侧边（y=-0.525）立起打开；
2. `reject_pusher` 移到带面 +y 侧（y=-0.05），旋转 180°，向 -y 伸出；
3. 新建 `DEMO_reject_part`（复制铭牌网格），走 y=-0.168 车道，
   与直队同速并保持在两件之间，到 x3.60 被推下，落入盒内。

不保存 .blend、不导出 GLB、不动 PRESS_001。
"""
import bpy
import bmesh
from mathutils import Matrix, Vector

LID = "CHECKWEIGH_001__reject_lid"
SRC = "CHECKWEIGH_001__metal_b5c2c6"
PART = "DEMO_reject_part"
LID_HINGE = Vector((3.58, -0.525, 0.181))

coll = bpy.data.collections.get("DEMO_ANIM")

# ---------------- 1. 分离盒盖 ----------------
src = bpy.data.objects.get(SRC)
lid = bpy.data.objects.get(LID)

if lid is None and src is not None:
    bm = bmesh.new()
    bm.from_mesh(src.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bm.verts.ensure_lookup_table()
    seen = set()
    target = []
    mw = src.matrix_world
    for v in bm.verts:
        if v.index in seen:
            continue
        stack = [v]
        seen.add(v.index)
        grp = []
        while stack:
            c = stack.pop()
            grp.append(c)
            for e in c.link_edges:
                q = e.other_vert(c)
                if q.index not in seen:
                    seen.add(q.index)
                    stack.append(q)
        cos = [mw @ c.co for c in grp]
        lo = [min(p[i] for p in cos) for i in range(3)]
        hi = [max(p[i] for p in cos) for i in range(3)]
        if (0.17 < lo[2] < 0.19 and 3.4 < lo[0] < 3.7 and lo[1] < -0.5
                and hi[1] < -0.3):
            target = grp
            break

    if target:
        # 记录世界坐标后删除
        coords = [mw @ c.co for c in target]
        bmesh.ops.delete(bm, geom=target, context="VERTS")
        bm.to_mesh(src.data)
        bm.free()
        src.data.update()

        # 用已知 8 点构建盒盖，原点在铰链线
        x0, x1 = 3.475, 3.685
        y0, y1 = -0.525, -0.375
        z0, z1 = 0.178, 0.184
        verts = [(x0 - LID_HINGE.x, 0, z0 - LID_HINGE.z),
                 (x1 - LID_HINGE.x, 0, z0 - LID_HINGE.z),
                 (x1 - LID_HINGE.x, y1 - y0, z0 - LID_HINGE.z),
                 (x0 - LID_HINGE.x, y1 - y0, z0 - LID_HINGE.z),
                 (x0 - LID_HINGE.x, 0, z1 - LID_HINGE.z),
                 (x1 - LID_HINGE.x, 0, z1 - LID_HINGE.z),
                 (x1 - LID_HINGE.x, y1 - y0, z1 - LID_HINGE.z),
                 (x0 - LID_HINGE.x, y1 - y0, z1 - LID_HINGE.z)]
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                 (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        me = bpy.data.meshes.new(LID)
        me.from_pydata(verts, [], faces)
        me.validate()
        bm2 = bmesh.new()
        bm2.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
        bm2.to_mesh(me)
        bm2.free()
        me.update()
        mat = src.data.materials[0] if src.data.materials else None
        if mat:
            me.materials.append(mat)
        lid = bpy.data.objects.new(LID, me)
        src.users_collection[0].objects.link(lid)
        lid.parent = bpy.data.objects["CHECKWEIGH_001"]
        lid.matrix_parent_inverse = lid.parent.matrix_world.inverted()
        lid.matrix_world = Matrix.Translation(LID_HINGE)
        lid["deviceCode"] = "CHECKWEIGH_001"
        print("lid separated from", SRC)
    else:
        bm.free()
        print("WARNING: lid island not found in", SRC)
elif lid is not None:
    print("lid already separated")

# ---------------- 2. 盒盖动画 ----------------
if lid is not None:
    lid.rotation_mode = "XYZ"
    for f, a in [(1, 0.0), (22, 0.0), (30, 1.5708),
                 (52, 1.5708), (60, 0.0)]:
        lid.rotation_euler[0] = a
        lid.keyframe_insert("rotation_euler", index=0, frame=f)

# ---------------- 3. 推杆（基座固定，只动推板 + 杆） ----------------
pusher = bpy.data.objects["reject_pusher"]
pusher.location = (3.58, -0.05, 0.7305)
pusher.rotation_mode = "XYZ"
pusher.rotation_euler = (0.0, 0.0, 3.14159265)

ad = pusher.animation_data
if ad and ad.action:
    for fc in list(ad.action.fcurves):
        if fc.data_path in ("location", "rotation_euler"):
            for i in range(len(fc.keyframe_points) - 1, -1, -1):
                fc.keyframe_points.remove(fc.keyframe_points[i])
            try:
                fc.update()
            except RuntimeError:
                pass

plate = bpy.data.objects["reject_pusher__painted_2a5fa8"]
ad = plate.animation_data
if ad and ad.action:
    for fc in list(ad.action.fcurves):
        if fc.data_path == "location":
            for i in range(len(fc.keyframe_points) - 1, -1, -1):
                fc.keyframe_points.remove(fc.keyframe_points[i])
            try:
                fc.update()
            except RuntimeError:
                pass

# local y 增加 = 世界 -y 方向伸出（EMPTY 绕 z 转 180°）
# 快速伸出/保持，避开直队铭牌经过 x3.58 的时段；回程在直队离开后进行。
for f, ly in [(1, 0.0), (24, 0.0), (27, 0.0), (31, 0.17),
              (36, 0.17), (44, 0.0), (360, 0.0)]:
    plate.location = (0.0, ly, 0.0)
    plate.keyframe_insert("location", index=1, frame=f)

# 推杆杆（DEMO，随推板移动，填补基座与推板间隙）
rod_name = "DEMO_pusher_rod"
old_rod = bpy.data.objects.get(rod_name)
if old_rod is not None:
    om = old_rod.data
    bpy.data.objects.remove(old_rod, do_unlink=True)
    if om and om.users == 0:
        bpy.data.meshes.remove(om)
rv = []
rf = []
x0, x1 = -0.01, 0.01
y0, y1 = -0.13, 0.005
z0, z1 = 0.02, 0.05
rv = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
      (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
rf = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
      (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
rme = bpy.data.meshes.new(rod_name)
rme.from_pydata(rv, [], rf)
rme.validate()
if plate.data.materials:
    rme.materials.append(plate.data.materials[0])
rod = bpy.data.objects.new(rod_name, rme)
if coll is not None:
    coll.objects.link(rod)
else:
    bpy.context.scene.collection.objects.link(rod)
rod.parent = plate
rod.location = (0, 0, 0)

# ---------------- 4. 不合格纸片 ----------------
old = bpy.data.objects.get(PART)
if old is not None:
    old_mesh = old.data if old.type == "MESH" else None
    bpy.data.objects.remove(old, do_unlink=True)
    if old_mesh is not None and old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)

src_part = bpy.data.objects.get("DEMO_checkweigh_part_0")
if src_part is not None:
    part = src_part.copy()
    part.data = src_part.data.copy()
    part.name = PART
    part.animation_data_clear()
    part.parent = None
    part.location = (2.86, -0.168, 0.7522)
    part.rotation_euler = (0, 0, 0)
    part.scale = (1, 1, 1)
    if coll is not None:
        coll.objects.link(part)
    else:
        bpy.context.scene.collection.objects.link(part)
    for o in src_part.users_collection:
        if part.name not in o.objects:
            pass

    for f, x, y, z in [(1, 2.86, -0.168, 0.7522),
                       (28, 3.63, -0.168, 0.7522),
                       (30, 3.63, -0.290, 0.767),
                       (31, 3.63, -0.333, 0.767),
                       (36, 3.63, -0.333, 0.767),
                       (38, 3.63, -0.38, 0.68),
                       (42, 3.63, -0.43, 0.45),
                       (48, 3.63, -0.45, 0.004),
                       (360, 3.63, -0.45, 0.004)]:
        part.location = (x, y, z)
        part.keyframe_insert("location", frame=f)
    print("reject part created")
else:
    print("WARNING: DEMO_checkweigh_part_0 missing")

bpy.context.view_layer.update()
print("=== checkweigh reject demo done ===")
print("objects", len(bpy.data.objects))
print("DEMO", len([o for o in bpy.data.objects if o.name.startswith("DEMO_")]))
