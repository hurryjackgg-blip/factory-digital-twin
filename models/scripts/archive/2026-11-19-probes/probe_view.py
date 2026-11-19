# Probe: viewport context, view matrix, selection state. Read-only.
import bpy

print("=== context ===")
print("mode:", bpy.context.mode)
area = getattr(bpy.context, "area", None)
print("area:", getattr(area, "type", None), getattr(area, "width", None), getattr(area, "height", None))
sd = getattr(bpy.context, "space_data", None)
print("space_data:", getattr(sd, "type", None))
try:
    r3d = sd.region_3d
    print("r3d type:", r3d.type)
    vm = r3d.view_matrix
    print("view_matrix rows:")
    for r in vm:
        print("  [%9.4f %9.4f %9.4f %9.4f]" % (r[0], r[1], r[2], r[3]))
    print("view_location:", tuple(round(v, 4) for v in r3d.view_location))
    print("view_rotation:", tuple(round(v, 4) for v in r3d.view_rotation))
    print("view_distance:", round(r3d.view_distance, 4))
    print("view_perspective:", r3d.view_perspective)
except Exception as e:
    print("no region_3d:", e)

print("=== selection ===")
sel = list(bpy.context.selected_objects)
print("selected:", len(sel))
for o in sel[:20]:
    print("  ", o.name, o.type, tuple(round(v, 3) for v in o.location))

print("=== active ===")
print(getattr(bpy.context, "object", None))
print("frame:", bpy.context.scene.frame_current, "camera:", bpy.context.scene.camera.name if bpy.context.scene.camera else None)
print("hide flags on some hall objs sample:")
for name in ("厂房基础地坪", "屋面次梁.026", "主梁.004"):
    o = bpy.data.objects.get(name)
    if o:
        print("  %s hide_viewport=%s hide_render=%s hide_get=%s" % (name, o.hide_viewport, o.hide_render, o.hide_get()))
