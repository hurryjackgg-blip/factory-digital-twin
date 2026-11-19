import bpy, json, traceback
from mathutils import Vector

SHOTS = [
    ("up", Vector((-1.2, -4.6, 2.05)), Vector((-3.6, -0.8, 4.86)), 28.0,
     r"C:\Users\GoodLuck\AppData\Local\Temp\ducts_v1_up.png"),
    ("near", Vector((-5.4, -2.4, 4.35)), Vector((-6.6, -0.75, 4.86)), 45.0,
     r"C:\Users\GoodLuck\AppData\Local\Temp\ducts_v1_near.png"),
    ("side", Vector((-4.4, -3.4, 3.95)), Vector((-7.2, -0.85, 4.86)), 42.0,
     r"C:\Users\GoodLuck\AppData\Local\Temp\ducts_v1_side.png"),
    ("flange", Vector((-9.6, -1.9, 4.95)), Vector((-10.6, -0.8, 4.86)), 55.0,
     r"C:\Users\GoodLuck\AppData\Local\Temp\ducts_v1_flange.png"),
]

try:
    sc = bpy.context.scene
    old = (sc.render.engine, sc.render.resolution_x, sc.render.resolution_y,
           sc.camera, sc.render.filepath)
    old_samples = None
    try:
        old_samples = sc.eevee.taa_render_samples
    except Exception:
        pass

    cam_data = bpy.data.cameras.new("__DUCT_CAM__")
    cam = bpy.data.objects.new("__DUCT_CAM__", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x = 1200
    sc.render.resolution_y = 800
    sc.render.resolution_percentage = 100
    try:
        sc.eevee.taa_render_samples = 48
    except Exception:
        pass
    sc.render.image_settings.file_format = 'PNG'

    done = []
    for name, loc, tgt, lens, path in SHOTS:
        cam.location = loc
        cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
        cam_data.lens = lens
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        done.append(path)

    sc.render.engine = old[0]
    sc.render.resolution_x, sc.render.resolution_y = old[1], old[2]
    sc.camera = old[3]
    sc.render.filepath = old[4]
    try:
        if old_samples is not None:
            sc.eevee.taa_render_samples = old_samples
    except Exception:
        pass
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)
    print(json.dumps({"shots": done}, ensure_ascii=False))
except Exception:
    print("ERR " + traceback.format_exc())
