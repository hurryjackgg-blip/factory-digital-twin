# Verify the recovered session state. Read-only, no SystemExit.
import bpy
from mathutils import Vector

print("file:", bpy.data.filepath)
n_mesh = sum(1 for o in bpy.data.objects if o.type == 'MESH')
print("objects=%d meshes=%d collections=%d" % (len(bpy.data.objects), n_mesh, len(bpy.data.collections)))

for name in ("框架柱", "框架柱.016"):
    o = bpy.data.objects.get(name)
    if o and o.type == 'MESH':
        print("%s verts=%d polys=%d mesh=%s" % (name, len(o.data.vertices), len(o.data.polygons), o.data.name))

gmn = Vector((1e9, 1e9, 1e9))
gmx = Vector((-1e9, -1e9, -1e9))
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name == "Studio ground":
        continue
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    for i in range(3):
        gmn[i] = min(gmn[i], min(c[i] for c in cs))
        gmx[i] = max(gmx[i], max(c[i] for c in cs))
print("scene bbox x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f"
      % (gmn.x, gmx.x, gmn.y, gmx.y, gmn.z, gmx.z))
for cname in ("Hall | CAD柱网与梁板", "Hall | 墙体门窗与屋面", "Hall | 控制与配电附属用房"):
    c = bpy.data.collections.get(cname)
    print("%s exists=%s objs=%s" % (cname, bool(c), len(c.objects) if c else 0))
print("frame:", bpy.context.scene.frame_current)
