# -*- coding: utf-8 -*-
"""只读验证：覆盖带面 vs 滑板/两端带/演示件的间隙。跑完恢复用户帧。"""
import bpy
from mathutils import Vector

scene = bpy.context.scene
orig_frame = scene.frame_current
scene.frame_set(1)

ob = bpy.data.objects["PACKER_001__fix_feed_belt"]
deps = bpy.context.evaluated_depsgraph_get()


def wbbox(o):
    oe = o.evaluated_get(deps)
    me = oe.to_mesh()
    mn = Vector((1e9, 1e9, 1e9)); mx = Vector((-1e9, -1e9, -1e9))
    for v in me.vertices:
        p = o.matrix_world @ v.co
        for i in range(3):
            mn[i] = min(mn[i], p[i]); mx[i] = max(mx[i], p[i])
    oe.to_mesh_clear()
    return mn, mx

mn, mx = wbbox(ob)
print("BELT", tuple(round(x, 4) for x in mn), tuple(round(x, 4) for x in mx))
print("PARENT", ob.parent.name, "dev", ob.get("deviceCode"),
      "mat", [m.name for m in ob.data.materials if m], "v", len(ob.data.vertices))

for n in ("PACKER_001__fix_feed_slide", "belt.002", "feed_belt",
          "PACKER_001__fix_feed_slide_rail_0", "PACKER_001__fix_feed_slide_rail_1"):
    o = bpy.data.objects.get(n)
    if o:
        a, b = wbbox(o)
        print("REF", n, tuple(round(x, 4) for x in a), tuple(round(x, 4) for x in b))

# 滑板顶面 z(x)
def z_top(x):
    return 0.7535 + (x - 3.50) * (0.0200 / 0.345)

# DEMO_part_1（沿滑道走）逐帧最低点与带面的间隙
p = bpy.data.objects.get("DEMO_part_1")
if p:
    worst = None
    for f in range(1, 361):
        scene.frame_set(f)
        a, b = wbbox(p)
        cx = (a.x + b.x) / 2
        if 3.49 <= cx <= 3.85 and b.x > 3.49 and a.x < 3.85:
            gap = a.z - (z_top(cx) + 0.003)
            if p.scale.x > 0.05 and (worst is None or gap < worst[1]):
                worst = (f, round(gap, 4), round(cx, 3), round(a.z, 4),
                         round(p.scale.x, 2))
    print("DEMO_part_1 min gap above belt (visible frames)", worst)
else:
    print("DEMO_part_1 missing")

scene.frame_set(orig_frame)
print("restored frame", scene.frame_current, "objects", len(bpy.data.objects))
