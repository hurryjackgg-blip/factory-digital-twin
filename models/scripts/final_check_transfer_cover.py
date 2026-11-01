# -*- coding: utf-8 -*-
"""只读：第二十二轮改动后的场景总核对。"""
import bpy

objs = bpy.data.objects
meshes = [o for o in objs if o.type == 'MESH']
demo = [o for o in objs if o.name.startswith("DEMO_")]
lights = [o for o in objs if o.type == 'LIGHT']
print("OBJECTS", len(objs), "MESH", len(meshes), "DEMO", len(demo),
      "MAT", len(bpy.data.materials), "LIGHT", len(lights))
print("FILE", bpy.data.filepath, "FRAME", bpy.context.scene.frame_current,
      "RANGE", bpy.context.scene.frame_start, bpy.context.scene.frame_end,
      "FPS", bpy.context.scene.render.fps)

b = objs.get("PACKER_001__fix_feed_belt")
print("BELT", bool(b), b.parent.name if b and b.parent else None,
      b.get("deviceCode") if b else None,
      [m.name for m in b.data.materials if m] if b else None,
      len(b.data.vertices) if b else None)

p = objs.get("PRESS_001__painted_2277cc")
if p:
    print("PRESS", len(p.data.vertices), len(p.data.polygons))

d = objs.get("DEMO_part_1")
if d:
    print("DEMO_part_1 action", d.animation_data.action.name if d.animation_data else None)
