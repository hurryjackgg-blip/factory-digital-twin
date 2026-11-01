# -*- coding: utf-8 -*-
"""把 PACKER 立管进料口扩大成低位侧进口，并给料片让路。

前一版窗口 z0.915~1.005，但料片在帧 22~28 从 z0.885 附近进入，
底部会切到：立管下段壁、底法兰、侧方斗底板。本脚本：
1) 立管 -x 侧窗口下延到 z≈0.890，并切掉 -x 扇区的底法兰；
2) 在侧方斗底板上开一条同宽的进料槽；
3) 溜槽宽度从 100mm 收到 70mm，正好落在窗口/导板之间；
4) 口框下沿随窗口下移。
"""
import bpy
import bmesh

METAL = "PACKER_001__metal_b5c2c6"
ob = bpy.data.objects.get(METAL)
if ob is None:
    print("### 找不到", METAL)
    raise SystemExit

mw = ob.matrix_world
bm = bmesh.new()
bm.from_mesh(ob.data)
bm.faces.ensure_lookup_table()
kill = []
for f in bm.faces:
    p = mw @ f.calc_center_median()
    # 立管 -x 侧：窗口下延；同时切掉底法兰与侧方斗底板上的同宽槽
    if (4.010 < p.x < 4.052 and -0.240 < p.y < -0.160
            and 0.890 < p.z < 1.010):
        kill.append(f)
    elif (3.950 < p.x < 4.055 and -0.245 < p.y < -0.155
            and 0.896 < p.z < 0.904):
        kill.append(f)
if kill:
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    print("### 立管低位进口/底板槽删除面", len(kill))
bm.to_mesh(ob.data)
bm.free()
ob.data.update()

# 溜槽收窄到 70mm
chute = bpy.data.objects.get("PACKER_001__fix_feed_chute")
if chute is not None:
    for v in chute.data.vertices:
        v.co.y *= 0.70
    chute.data.update()
    print("### 溜槽宽度收窄到 70mm")

# 口框：侧柱加长到 z0.885~1.005，下沿下移
for nm, z in (("PACKER_001__fix_feed_window_0", None),
              ("PACKER_001__fix_feed_window_1", None),
              ("PACKER_001__fix_feed_window_2", None),
              ("PACKER_001__fix_feed_window_3", 0.885)):
    o = bpy.data.objects.get(nm)
    if o is None:
        continue
    if z is None:
        o.scale.z = 1.25
        o.location.z = 0.945
    else:
        o.location.z = z
if chute is not None:
    pass
bpy.context.view_layer.update()
print("### PACKER 立管低位侧进口完成")
