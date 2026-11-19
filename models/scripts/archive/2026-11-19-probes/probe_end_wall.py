# Orthographic view of the NEW end wall (looking -X), to check openings/gaps.
import bpy
import os
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\right_cut"
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
old_cam = scene.camera
old_engine = scene.render.engine
old_res = (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage)
old_fp = scene.render.filepath
old_frame = scene.frame_current

cam_data = bpy.data.cameras.new("PROBE_CAM2")
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 16.0
cam = bpy.data.objects.new("PROBE_CAM2", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.resolution_x = 1400
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
try:
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = True
except Exception as e:
    print("shading:", e)
scene.frame_set(1)

cam.location = Vector((16.0, 0.0, 2.6))
cam.rotation_euler = (Vector((11.0, 0.0, 2.6)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
scene.render.filepath = os.path.join(OUT, "after_endwall.png")
bpy.ops.render.render(write_still=True)
print("rendered after_endwall")

# inspect the end wall mesh: openings = boundary edges
w = bpy.data.objects.get("后端山墙")
if w:
    me = w.data
    edges = {}
    bnd = [e for e in me.edges if len([p for p in me.polygons if e.key[0] in p.vertices and e.key[1] in p.vertices]) < 2]
    print("end wall verts=%d polys=%d boundary_edges=%d" % (len(me.vertices), len(me.polygons), len(bnd)))
    zs = [v.co.z for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    xs = [v.co.x for v in me.vertices]
    print("local bbox x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f"
          % (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
    print("polys by material:", sorted({p.material_index for p in me.polygons}))

bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_data)
scene.camera = old_cam
scene.render.engine = old_engine
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
scene.render.filepath = old_fp
scene.frame_set(old_frame)
print("done")
