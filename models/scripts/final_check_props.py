# -*- coding: utf-8 -*-
"""Final check: quick overview render with the scene camera + object/geometry census."""
import bpy
import os
import mathutils

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\props\after"
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
keep = {"engine": sc.render.engine, "rx": sc.render.resolution_x, "ry": sc.render.resolution_y,
        "pct": sc.render.resolution_percentage}
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = 1200
sc.render.resolution_y = 660
sc.render.resolution_percentage = 100
try:
    sc.eevee.taa_render_samples = 24
except Exception:
    pass
sc.render.filepath = os.path.join(OUT, "overview.png")
bpy.ops.render.render(write_still=True)
sc.render.engine = keep["engine"]
sc.render.resolution_x = keep["rx"]
sc.render.resolution_y = keep["ry"]
sc.render.resolution_percentage = keep["pct"]
print("rendered overview with camera", sc.camera.name if sc.camera else None)

vis_objs = [o for o in bpy.data.objects]
print("total objects:", len(vis_objs))
print("meshes:", len([o for o in bpy.data.objects if o.type == 'MESH']))
print("scene collections:", len(bpy.data.collections))
arc = bpy.data.collections.get("Archive | 旧道具（可删）")
print("archive objects:", len(arc.objects) if arc else 0, "| linked to scene:",
      bool(arc and arc.name in [c.name for c in sc.collection.children_recursive]))
print("orphan meshes:", len([m for m in bpy.data.meshes if m.users == 0]))
print("images:", [(i.name, tuple(i.size)) for i in bpy.data.images if i.name != 'Render Result'])

print("=== new props census ===")
for nm in ["TRASH_BIN_001", "FIRE_EXTINGUISHER_001", "FIRE_EXTINGUISHER_002",
           "FIRE_EXTINGUISHER_003", "FIRE_EXTINGUISHER_004"]:
    o = bpy.data.objects.get(nm)
    print("  %-22s %s children=%s" % (nm, "OK" if o else "MISSING",
                                      [c.name for c in o.children] if o else "-"))
for i in range(6):
    nm = "Workpiece · 机加工法兰件" if i == 0 else "Workpiece · 机加工法兰件.%03d" % i
    o = bpy.data.objects.get(nm)
    print("  %-34s %s parent=%s" % (nm, "OK" if o else "MISSING",
                                    o.parent.name if o and o.parent else "-"))
print("DONE_FINAL")
