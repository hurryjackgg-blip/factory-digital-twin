import bpy, json, traceback
from mathutils import Vector

OUT = r"C:\Users\GoodLuck\AppData\Local\Temp\cross_probe.png"

try:
    res = {}
    res["file"] = bpy.data.filepath
    res["objects"] = len(bpy.data.objects)
    res["scene_objects"] = len(bpy.context.scene.objects)

    # 精细化痕迹抽查
    def probe(n):
        o = bpy.data.objects.get(n)
        if o is None:
            return "MISSING"
        return {"mesh": o.data.name, "v": len(o.data.vertices), "f": len(o.data.polygons)}

    res["check"] = {
        "框架柱": probe("框架柱"),
        "柱角防护": probe("柱角防护"),
        "镀锌通风主风管": probe("镀锌通风主风管"),
        "风管连接法兰": probe("风管连接法兰"),
        "风管吊架": probe("镀锌通风主风管 · 吊架"),
        "送风散流器": probe("送风散流器"),
    }

    # 室外地面对象（y < -6.2）
    grounds = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.users_scene == 0:
            continue
        mw = o.matrix_world
        co = [mw @ v.co for v in o.data.vertices]
        if not co:
            continue
        xs = [v.x for v in co]; ys = [v.y for v in co]; zs = [v.z for v in co]
        if max(ys) < -6.0 and max(zs) < 0.6:
            grounds.append({"n": o.name,
                            "z": [round(min(zs), 3), round(max(zs), 3)],
                            "x": [round(min(xs), 2), round(max(xs), 2)],
                            "y": [round(min(ys), 2), round(max(ys), 2)],
                            "mats": [s.material.name for s in o.material_slots if s.material]})
    res["outdoor"] = grounds[:40]
    res["outdoor_count"] = len(grounds)

    # 渲染
    sc = bpy.context.scene
    old = (sc.render.engine, sc.render.resolution_x, sc.render.resolution_y,
           sc.camera, sc.render.filepath)
    old_samples = None
    try:
        old_samples = sc.eevee.taa_render_samples
    except Exception:
        pass

    cam_data = bpy.data.cameras.new("__CW_CAM__")
    cam = bpy.data.objects.new("__CW_CAM__", cam_data)
    sc.collection.objects.link(cam)
    loc = Vector((-8.6, -2.4, 2.6))
    tgt = Vector((-7.0, -7.2, 0.05))
    cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    cam_data.lens = 32.0

    sc.camera = cam
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x = 1200
    sc.render.resolution_y = 800
    sc.render.resolution_percentage = 100
    try:
        sc.eevee.taa_render_samples = 48
    except Exception:
        pass
    sc.render.filepath = OUT
    sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)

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
    res["render"] = OUT
    print(json.dumps(res, ensure_ascii=False))
except Exception:
    print("ERR " + traceback.format_exc())
