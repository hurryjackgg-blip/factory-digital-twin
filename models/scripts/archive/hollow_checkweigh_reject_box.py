# -*- coding: utf-8 -*-
"""把 CHECKWEIGH 回收盒 painted_6f7780 由实心块改成 3 mm 壁开口盒。

原 `CHECKWEIGH_001__painted_6f7780` 是 26 面实心块（0.2×0.14×0.18），
顶盖已由 `add_checkweigh_reject_demo.py` 分离为 `reject_lid`。
本脚本把盒体替换为 5 块 3 mm 板拼成的开口盒，纸片可真正落入。
幂等：已是 30 面 / 40 顶点时跳过。
"""
import bpy
import bmesh

NAME = "CHECKWEIGH_001__painted_6f7780"
X0, X1 = 3.48, 3.68
Y0, Y1 = -0.52, -0.38
Z0, Z1 = 0.0, 0.18
T = 0.003

o = bpy.data.objects.get(NAME)
if o is None:
    print("missing", NAME)
else:
    if len(o.data.polygons) == 30 and len(o.data.vertices) == 40:
        print("already hollow", NAME)
    else:
        old_mat = o.data.materials[0] if o.data.materials else None
        old_mesh = o.data
        verts = []
        faces = []

        def cuboid(x0, x1, y0, y1, z0, z1):
            b = len(verts)
            verts.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0),
                          (x0, y1, z0), (x0, y0, z1), (x1, y0, z1),
                          (x1, y1, z1), (x0, y1, z1)])
            faces.extend([(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7),
                          (b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 6, b + 5),
                          (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)])

        cuboid(X0, X1, Y0, Y1, Z0, Z0 + T)                    # 底板
        cuboid(X0, X1, Y0, Y0 + T, Z0, Z1)                    # -y 壁
        cuboid(X0, X1, Y1 - T, Y1, Z0, Z1)                    # +y 壁
        cuboid(X0, X0 + T, Y0 + T, Y1 - T, Z0, Z1)            # -x 壁
        cuboid(X1 - T, X1, Y0 + T, Y1 - T, Z0, Z1)            # +x 壁

        me = bpy.data.meshes.new(NAME + "_hollow")
        me.from_pydata(verts, [], faces)
        me.validate()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.update()
        if old_mat:
            me.materials.append(old_mat)
        o.data = me
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
        print("hollowed", NAME, "faces", len(me.polygons), "verts", len(me.vertices))

bpy.context.view_layer.update()
