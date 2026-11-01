# -*- coding: utf-8 -*-
"""只读：并队后的节拍、间距、推杆/盒盖时序核对。跑完恢复用户帧。"""
import bpy

scene = bpy.context.scene
orig = scene.frame_current

parts = ([f"DEMO_checkweigh_part_{i}" for i in range(4)] +
         [f"DEMO_feed_part_{i}" for i in range(4)] +
         [f"DEMO_line_part_{i}" for i in range(4)])
plate = bpy.data.objects.get("reject_pusher__painted_2a5fa8")
lid = bpy.data.objects.get("CHECKWEIGH_001__reject_lid")

print("REJECT exists:", bpy.data.objects.get("DEMO_reject_part") is not None)
for f in (1, 18, 22, 27, 30, 36, 48, 66, 90, 120, 200):
    scene.frame_set(f)
    rows = []
    for n in parts:
        o = bpy.data.objects.get(n)
        if o:
            rows.append((o.name.replace("DEMO_", ""), round(o.location.x, 3),
                         round(o.location.y, 3), round(o.location.z, 3),
                         round(o.scale.x, 2)))
    print("F%03d" % f)
    for r in rows:
        print("   ", r)
    p = plate.matrix_world.translation if plate else None
    print("    pusher_world", tuple(round(v, 3) for v in p) if p else None,
          "lid_rotx", round(lid.rotation_euler[0], 3) if lid else None)

scene.frame_set(orig)
print("restored", scene.frame_current)
