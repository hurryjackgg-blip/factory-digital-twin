# -*- coding: utf-8 -*-
"""Tidy archive: keep world placement but drop parents, so replaced carriers keep a
clean child list (only the new prop). Also reports what the archive holds."""
import bpy

arc = bpy.data.collections.get("Archive | 旧道具（可删）")
if not arc:
    print("no archive")
else:
    moved = 0
    for o in arc.objects:
        if o.parent is not None:
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw
            moved += 1
    print("unparented archived objects:", moved, "total:", len(arc.objects))

for rn in ["Workpiece_CAD_Template", "Motor_Cycle", "Motor_Buffer_0", "Motor_Buffer_1",
           "Motor_Buffer_2", "Motor_Buffer_3"]:
    r = bpy.data.objects.get(rn)
    if r:
        print("%-24s children: %s" % (rn, [c.name for c in r.children]))
print("DONE_TIDY_ARCHIVE")
