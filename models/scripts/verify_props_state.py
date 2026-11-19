# -*- coding: utf-8 -*-
"""End-state verification of the three prop replacements."""
import bpy
import mathutils

def wbox(ob):
    mw = ob.matrix_world
    co = [mw @ v.co for v in ob.data.vertices]
    mn = mathutils.Vector((min(p.x for p in co), min(p.y for p in co), min(p.z for p in co)))
    mx = mathutils.Vector((max(p.x for p in co), max(p.y for p in co), max(p.z for p in co)))
    return mn, mx

tris_all = 0
for o in bpy.data.objects:
    if o.type == 'MESH' and not o.name.startswith("OLD_"):
        tris_all += sum(len(p.vertices) - 2 for p in o.data.polygons)
print("scene objects:", len(bpy.data.objects), "| visible tris:", tris_all)

print("=== carriers / workpieces ===")
for rn in ["Workpiece_CAD_Template", "Motor_Cycle", "Motor_Buffer_0", "Motor_Buffer_1",
           "Motor_Buffer_2", "Motor_Buffer_3"]:
    r = bpy.data.objects.get(rn)
    if not r:
        print(rn, "ABSENT"); continue
    kids = [(c.name, c.type) for c in r.children]
    print("%s | world z=%.3f | children=%d %s" % (rn, r.matrix_world.translation.z, len(kids), kids))
    for c in r.children:
        if c.type == 'MESH':
            mn, mx = wbox(c)
            print("    %-42s world z %.4f..%.4f  size=(%.3f, %.3f, %.3f) polys=%d"
                  % (c.name, mn.z, mx.z, mx.x - mn.x, mx.y - mn.y, mx.z - mn.z, len(c.data.polygons)))

print("=== extinguishers ===")
for i in range(1, 5):
    nm = "FIRE_EXTINGUISHER_%03d" % i
    r = bpy.data.objects.get(nm)
    if not r:
        print(nm, "ABSENT"); continue
    print("%s loc=(%.2f, %.2f, %.3f) yaw=%.0f children=%s"
          % (nm, r.location.x, r.location.y, r.location.z,
             r.rotation_euler.z * 57.2958, [c.name for c in r.children]))
    for c in r.children:
        if c.type == 'MESH':
            mn, mx = wbox(c)
            print("    world x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f polys=%d"
                  % (mn.x, mx.x, mn.y, mx.y, mn.z, mx.z, len(c.data.polygons)))

print("=== trash bin ===")
r = bpy.data.objects.get("TRASH_BIN_001")
if r:
    print("loc=(%.2f, %.2f, %.3f) yaw=%.0f" % (r.location.x, r.location.y, r.location.z,
                                               r.rotation_euler.z * 57.2958))
    for c in r.children:
        mn, mx = wbox(c)
        print("  body x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f polys=%d"
              % (mn.x, mx.x, mn.y, mx.y, mn.z, mx.z, len(c.data.polygons)))

arc = bpy.data.collections.get("Archive | 旧道具（可删）")
print("=== archive ===")
print("objects:", len(arc.objects) if arc else "none")
if arc:
    for o in sorted(arc.objects, key=lambda x: x.name):
        print("   ", o.name, o.type, "polys=%d" % len(o.data.polygons) if o.type == 'MESH' else "")
print("DONE_VERIFY_PROPS")
