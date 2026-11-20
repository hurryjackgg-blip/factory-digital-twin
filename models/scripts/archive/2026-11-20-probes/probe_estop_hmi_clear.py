import bpy, json, traceback
from mathutils import Vector

try:
    def bb(o):
        pts = [o.matrix_world @ v.co for v in o.data.vertices]
        return [min(p[i] for p in pts) for i in range(3)] + [max(p[i] for p in pts) for i in range(3)]

    def hits(box, skip=()):
        res = []
        for o in bpy.data.objects:
            if o.type != 'MESH' or o.name.startswith(skip):
                continue
            try:
                b = bb(o)
            except Exception:
                continue
            if (b[0] < box[3] and box[0] < b[3] and
                    b[1] < box[4] and box[1] < b[4] and
                    b[2] < box[5] and box[2] < b[5]):
                res.append({"n": o.name, "bb": [round(v, 3) for v in b]})
        return res

    out = {}
    # HMI 立柱足迹（比现状略放大：Ø0.16 底座 + 屏体外扩）
    out["hmi_column"] = hits([-0.60, -1.42, 0.0, -0.16, -0.98, 1.20])
    out["hmi_panel"] = hits([-0.64, -1.34, 0.85, -0.14, -1.02, 1.40])
    # 两处急停柱（法兰 Ø0.17 + 屏体外扩）
    out["estop_a"] = hits([-2.75, -1.18, 0.0, -2.35, -0.78, 1.20])
    out["estop_b"] = hits([0.78, -1.18, 0.0, 1.18, -0.78, 1.20])
    print(json.dumps(out, ensure_ascii=False))
except Exception:
    print(traceback.format_exc())
