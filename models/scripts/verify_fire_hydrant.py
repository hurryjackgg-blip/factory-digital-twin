# -*- coding: utf-8 -*-
"""Final health check for the fire hydrant replacement."""
import bpy
import mathutils

def wbox(ob):
    mw = ob.matrix_world
    co = [mw @ v.co for v in ob.data.vertices]
    mn = mathutils.Vector((min(p.x for p in co), min(p.y for p in co), min(p.z for p in co)))
    mx = mathutils.Vector((max(p.x for p in co), max(p.y for p in co), max(p.z for p in co)))
    return mn, mx

tris = 0
for o in bpy.data.objects:
    if o.type == 'MESH':
        tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
print("scene objects:", len(bpy.data.objects), "| materials:", len(bpy.data.materials),
      "| meshes:", len(bpy.data.meshes), "| total tris:", tris)

print("=== roots")
for nm in ("FIRE_HYDRANT_001", "FIRE_HYDRANT_002"):
    r = bpy.data.objects.get(nm)
    if not r:
        print(nm, "ABSENT"); continue
    mn, mx = mathutils.Vector((1e9,) * 3), mathutils.Vector((-1e9,) * 3)
    ptris = 0
    for ch in r.children:
        if ch.type != 'MESH':
            continue
        ptris += sum(len(p.vertices) - 2 for p in ch.data.polygons)
        cmn, cmx = wbox(ch)
        for i in range(3):
            mn[i] = min(mn[i], cmn[i]); mx[i] = max(mx[i], cmx[i])
    print("%s loc=(%.3f, %.3f, %.3f) parts=%d tris=%d mesh_data=%s"
          % (nm, r.location.x, r.location.y, r.location.z, len(r.children), ptris,
             sorted({ch.data.name for ch in r.children})))
    print("   world x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f"
          % (mn.x, mx.x, mn.y, mx.y, mn.z, mx.z))
    print("   props:", {k: r[k] for k in ("props_hydrant_rev", "Prop_Type", "Cabinet_W_m",
                                         "Cabinet_D_m", "Cabinet_H_m", "Install_Z_m")})
    for ch in sorted(r.children, key=lambda x: x.name):
        cmn, cmx = wbox(ch)
        c = {}
        for f in ch.data.polygons:
            c[f.material_index] = c.get(f.material_index, 0) + 1
        print("    %-20s tris=%-5d mats=%s faces/idx=%s"
              % (ch.name, sum(len(p.vertices) - 2 for p in ch.data.polygons),
                 [m.name for m in ch.data.materials], c))

print("=== old parts still in scene?")
for nm in ("消火栓箱体", "消火栓箱体.001", "消防箱玻璃门", "消防箱玻璃门.001", "消防盘芯",
           "消防盘芯.001", "消防标识", "消防标识.001", "消防软管喷枪", "消防软管喷枪.001",
           "消防卷盘.001"):
    if bpy.data.objects.get(nm) is not None:
        print("   STILL PRESENT:", nm)
print("   (nothing listed above = all archived)")

print("=== archive collection")
arc = bpy.data.collections.get("Archive | 旧道具（可删）")
print("   objects:", len(arc.objects) if arc else "none")
for o in sorted(arc.objects, key=lambda x: x.name):
    if any(k in o.name for k in ("消火栓", "消防", "HYDRANT")):
        print("   ", o.name, o.type, "polys=%d" % len(o.data.polygons) if o.type == 'MESH' else "",
              "hide_vp=%s hide_render=%s" % (o.hide_viewport, o.hide_render),
              "orig=%s" % o.get("OLD_original_collections"))

print("=== glass material")
m = bpy.data.materials.get("道具 · 消火栓箱玻璃")
if m:
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            print("   alpha=%.3f rough=%.3f base=%s"
                  % (n.inputs['Alpha'].default_value, n.inputs['Roughness'].default_value,
                     tuple(round(v, 2) for v in n.inputs['Base Color'].default_value)))
    print("   users:", m.users, "| blend:", m.blend_method)
print("=== collection membership")
coll = bpy.data.collections.get("Hall | 机电消防与照明")
print("   Hall | 机电消防与照明 objects:", len(coll.objects))
print("DONE_VERIFY_HYDRANT")
