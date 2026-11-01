# -*- coding: utf-8 -*-
"""交接前只读核对：场景数值、临时对象、关键对象存在性。"""
import bpy

objs = bpy.data.objects
meshes = [o for o in objs if o.type == 'MESH']
demo = [o for o in objs if o.name.startswith("DEMO_")]
tmp = [o.name for o in objs if o.name.startswith(("TMP_", "probe_"))]
print("OBJECTS", len(objs), "MESH", len(meshes), "DEMO", len(demo),
      "MAT", len(bpy.data.materials),
      "LIGHT", len([o for o in objs if o.type == 'LIGHT']))
print("TMP", tmp)
print("FILE", bpy.data.filepath, "FRAME", bpy.context.scene.frame_current,
      "RANGE", bpy.context.scene.frame_start, bpy.context.scene.frame_end,
      "FPS", bpy.context.scene.render.fps,
      "ENGINE", bpy.context.scene.render.engine,
      "RES", bpy.context.scene.render.resolution_x,
      bpy.context.scene.render.resolution_y)

for n in ("PACKER_001__fix_feed_belt", "DEMO_line_part_3",
          "CHECKWEIGH_001__reject_lid", "reject_pusher__painted_2a5fa8"):
    o = objs.get(n)
    print("HAS", n, bool(o))
print("HAS DEMO_reject_part",
      objs.get("DEMO_reject_part") is not None)

p = objs.get("PRESS_001__painted_2277cc")
print("PRESS", len(p.data.vertices), len(p.data.polygons) if p else None)
