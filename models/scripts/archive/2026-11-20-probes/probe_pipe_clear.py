import bpy, json, traceback, math
from mathutils import Vector

try:
    SITES = {"hmi": (-0.38, -1.20), "estop_a": (-2.55, -0.98), "estop_b": (0.98, -0.98)}
    NAMES = ["工艺管路 · circulation", "工艺管路 · circulation_return",
             "工艺管路 · return", "工艺管路 · pressure", "OLD_model_0"]
    out = {}
    for k, (cx, cy) in SITES.items():
        res = []
        for n in NAMES:
            o = bpy.data.objects.get(n)
            if o is None or o.type != 'MESH':
                continue
            mw = o.matrix_world
            best = 1e9
            bestz = None
            for v in o.data.vertices:
                p = mw @ v.co
                d = math.hypot(p.x - cx, p.y - cy)
                if d < best:
                    best = d
                    bestz = p.z
            res.append({"n": n, "min_xy_dist": round(best, 3), "z_at_min": round(bestz, 3),
                        "verts": len(o.data.vertices)})
        out[k] = res
    print(json.dumps(out, ensure_ascii=False))
except Exception:
    print(traceback.format_exc())
