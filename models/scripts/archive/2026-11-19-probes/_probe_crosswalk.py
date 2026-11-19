import bpy, json, traceback
from mathutils import Vector

try:
    out = {"strips": [], "ground_near": []}

    def info(o):
        mw = o.matrix_world
        co = [mw @ v.co for v in o.data.vertices]
        xs = [v.x for v in co]; ys = [v.y for v in co]; zs = [v.z for v in co]
        return {
            "n": o.name, "mesh": o.data.name,
            "v": len(o.data.vertices), "f": len(o.data.polygons),
            "scale": [round(v, 3) for v in o.scale],
            "loc": [round(v, 3) for v in o.location],
            "rot": [round(v, 4) for v in o.rotation_euler],
            "min": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
            "max": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
            "mats": [s.material.name for s in o.material_slots if s.material],
            "c": [c.name for c in o.users_collection],
        }

    for o in bpy.data.objects:
        if o.type == 'MESH' and "人行横线" in o.name:
            out["strips"].append(info(o))

    # 门外区域（x -9..-5, y -8.5..-5.5）的地面类对象
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.users_scene == 0:
            continue
        mw = o.matrix_world
        co = [mw @ v.co for v in o.data.vertices]
        if not co:
            continue
        xs = [v.x for v in co]; ys = [v.y for v in co]
        cx = (min(xs) + max(xs)) / 2
        cy = (min(ys) + max(ys)) / 2
        if -9.5 <= cx <= -4.5 and -8.8 <= cy <= -5.5:
            zs = [v.z for v in co]
            if max(zs) < 0.45:
                out["ground_near"].append(info(o))

    out["ground_near"].sort(key=lambda r: (r["min"][2], r["n"]))
    print(json.dumps(out, ensure_ascii=False))
except Exception:
    print("ERR " + traceback.format_exc())
