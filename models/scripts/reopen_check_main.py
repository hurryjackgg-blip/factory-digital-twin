# -*- coding: utf-8 -*-
"""Read-only re-open check of the saved main .blend (run headless: blender -b <blend> --python this)."""
import bpy
import mathutils

tris = 0
for o in bpy.data.objects:
    if o.type == 'MESH':
        tris += sum(len(p.vertices) - 2 for p in o.data.polygons)

print("FILE:", bpy.data.filepath)
print("objects=%d materials=%d meshes=%d collections=%d tris=%d"
      % (len(bpy.data.objects), len(bpy.data.materials), len(bpy.data.meshes),
         len(bpy.data.collections), tris))

for nm in ("FIRE_HYDRANT_001", "FIRE_HYDRANT_002"):
    r = bpy.data.objects.get(nm)
    if r is None:
        print(nm, "ABSENT")
        continue
    mn = mathutils.Vector((1e9,) * 3)
    mx = mathutils.Vector((-1e9,) * 3)
    for ch in r.children:
        if ch.type != 'MESH':
            continue
        for v in ch.data.vertices:
            q = ch.matrix_world @ v.co
            for i in range(3):
                mn[i] = min(mn[i], q[i])
                mx[i] = max(mx[i], q[i])
    print("%s rev=%s parts=%d x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f"
          % (nm, r.get("props_hydrant_rev"), len(r.children), mn.x, mx.x, mn.y, mx.y, mn.z, mx.z))

arc = bpy.data.collections.get("Archive | 旧道具（可删）")
print("archive:", bool(arc), "| objects:", len(arc.objects) if arc else 0,
      "| fake_user:", arc.use_fake_user if arc else None)
print("archive hydrant parts:",
      [o.name for o in arc.objects if "消火栓" in o.name or "消防" in o.name] if arc else None)
print("old hydrant parts still in Hall:",
      [n for n in ("消火栓箱体", "消防箱玻璃门", "消防盘芯", "消防标识", "消防软管喷枪", "消防卷盘.001")
       if bpy.data.objects.get(n) is not None])
print("glass material:",
      bool(bpy.data.materials.get("道具 · 消火栓箱玻璃")))
for cn in ("Hall | 机电消防与照明", "Hall | 墙体门窗与屋面", "Hall | 地坪道路与标识"):
    c = bpy.data.collections.get(cn)
    print("coll %-28s %s" % (cn, len(c.objects) if c else "MISSING"))
print("cameras:", [o.name for o in bpy.data.objects if o.type == 'CAMERA'])
print("DONE_REOPEN_CHECK")
