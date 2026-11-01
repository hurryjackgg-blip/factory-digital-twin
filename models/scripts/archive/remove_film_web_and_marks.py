# -*- coding: utf-8 -*-
"""删除 PACKER 膜幅 DEMO_film_web、边缘条 DEMO_film_edge 和 4 个移动黑片。

用户 2026-10-31 要求：删掉 `DEMO_film_web` 及其上运行的小黑片。
- DEMO_film_web：6 面膜幅本体（mat_dfe7ea，半透明）；
- DEMO_film_edge：6 面黑色边缘条（mat_16191c，静止，随膜幅一起删）；
- DEMO_film_mark_0..3：4 件黑片（mat_1e2226），沿膜幅移动的动画标记。

只删演示对象，不动膜卷/导辊/设备。幂等。
注意：重跑 `animate_packaging.py` 会重建这些对象。
"""
import bpy

NAMES = [
    "DEMO_film_web",
    "DEMO_film_edge",
    "DEMO_film_mark_0",
    "DEMO_film_mark_1",
    "DEMO_film_mark_2",
    "DEMO_film_mark_3",
]

for n in NAMES:
    o = bpy.data.objects.get(n)
    if o is None:
        print("already absent", n)
        continue
    me = o.data if o.type == "MESH" else None
    ad = o.animation_data
    act = ad.action if ad else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)
    if act is not None and act.users == 0:
        bpy.data.actions.remove(act)
    print("removed", n)

bpy.context.view_layer.update()
print("objects now", len(bpy.data.objects))
print("DEMO now", len([o for o in bpy.data.objects
                       if o.name.startswith("DEMO_")]))
print("remaining DEMO_film:",
      [o.name for o in bpy.data.objects if o.name.startswith("DEMO_film")])
