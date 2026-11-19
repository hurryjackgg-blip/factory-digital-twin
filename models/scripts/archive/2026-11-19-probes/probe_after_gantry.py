# Post-check after gantry removal.
import bpy

print("objects=%d meshes=%d" % (len(bpy.data.objects),
                               sum(1 for o in bpy.data.objects if o.type == 'MESH')))
c = None
for cand in bpy.data.collections:
    if cand.name.startswith("Continuous"):
        c = cand
        break
print("Continuous collection now: %d objects" % len(c.objects))
print("remaining top-level children of Continuous_Process: %d"
      % len(bpy.data.objects["Continuous_Process"].children))
names = sorted(o.name for o in c.objects)
print("names: %s" % ", ".join(names))
