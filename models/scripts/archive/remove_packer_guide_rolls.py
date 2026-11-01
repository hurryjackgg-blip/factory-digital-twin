# -*- coding: utf-8 -*-
"""删除 PACKER 成型锥旁的膜路导辊（用户 2026-10-31 截图红箭头，已授权删除）。

对象：
- DEMO_guide_roll_1 / DEMO_guide_roll_1_mark
- DEMO_guide_roll_2 / DEMO_guide_roll_2_mark

这 4 件是 DEMO_ANIM 演示对象，不进导出。幂等。
注意：重跑 `animate_packaging.py` 会重新创建它们。
"""
import bpy

NAMES = [
    "DEMO_guide_roll_1", "DEMO_guide_roll_1_mark",
    "DEMO_guide_roll_2", "DEMO_guide_roll_2_mark",
]

for n in NAMES:
    o = bpy.data.objects.get(n)
    if o is None:
        print("already absent", n)
        continue
    me = o.data if o.type == "MESH" else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)
    print("removed", n)

bpy.context.view_layer.update()
print("objects now", len(bpy.data.objects))
print("DEMO now", len([o for o in bpy.data.objects
                       if o.name.startswith("DEMO_")]))
