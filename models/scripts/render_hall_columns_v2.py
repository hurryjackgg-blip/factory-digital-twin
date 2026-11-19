import bpy, json, traceback
from mathutils import Vector

SHOTS = [
    ("overview", Vector((-21.0, -16.5, 10.5)), Vector((-7.5, -2.5, 2.2)), 32.0,
     r"C:\Users\GoodLuck\AppData\Local\Temp\cols_v2_overview.png"),
    ("foot", Vector((-10.2, -8.4, 1.35)), Vector((-12.0, -6.0, 0.75)), 50.0,
     r"C:\Users\GoodLuck\AppData\Local\Temp\cols_v2_foot.png"),
    ("shaft", Vector((-14.6, -10.4, 3.1)), Vector((-12.0, -6.0, 2.85)), 40.0,
     r"C:\Users\GoodLuck\AppData\Local\Temp\cols_v2_shaft.png"),
    ("cap", Vector((-13.2, -9.0, 6.0)), Vector((-12.0, -5.95, 5.0)), 45.0,
     r"C:\Users\GoodLuck\AppData\Local\Temp\cols_v2_cap.png"),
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

    cam_data = bpy.data.cameras.new("__COL_CAM__")
    cam = bpy.data.objects.new("__COL_CAM__", cam_data)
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
