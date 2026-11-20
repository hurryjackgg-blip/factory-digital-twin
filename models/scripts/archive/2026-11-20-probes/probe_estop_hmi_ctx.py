import bpy, json, traceback
from mathutils import Vector

try:
    def bb(o):
        pts = [o.matrix_world @ v.co for v in o.data.vertices]
        return [min(p[i] for p in pts) for i in range(3)] + [max(p[i] for p in pts) for i in range(3)]

    def overlaps(a, b, pad=0.05):
        return not (a[3] + pad < b[0] or b[3] + pad < a[0] or
                    a[4] + pad < b[1] or b[4] + pad < a[1] or
                    a[5] + pad < b[2] or b[5] + pad < a[2])

    def near_box(box, pad=0.45, skip_prefix=("安全 · 急停", "操作台 ·")):
        res = []
        for o in bpy.data.objects:
            if o.type != 'MESH':
                continue
            if any(o.name.startswith(s) for s in skip_prefix):
                continue
            try:
                b = bb(o)
            except Exception:
                continue
            if overlaps(box, b, pad):
                res.append({"n": o.name, "bb": [round(v, 3) for v in b]})
        return res[:40]

    def matinfo(name):
        m = bpy.data.materials.get(name)
        if m is None or not m.use_nodes:
            return None
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                def g(k):
                    try:
                        v = n.inputs[k].default_value
                        try:
                            return [round(x, 3) for x in v]
                        except TypeError:
                            return round(v, 3)
                    except Exception:
                        return None
                return {"base": g('Base Color'), "metal": g('Metallic'),
                        "rough": g('Roughness'), "alpha": g('Alpha'),
                        "blend": getattr(m, "blend_method", None)}
        return None

    MATS = ["补建 · 安全黄", "补建 · 急停红", "补建 · 石墨喷涂", "补建 · 拉丝不锈钢",
            "补建 · 窗玻璃", "补建 · 运行灯", "补建 · 灯具扩散板", "补建 · 设备灰白",
            "补建 · 工业蓝", "补建 · 耐油橡胶", "厂房 · 安全黄", "厂房 · 消防红",
            "厂房 · 镀锌及不锈钢", "厂房 · 深灰金属", "厂房 · 设备青蓝"]

    hmi_panel = bb(bpy.data.objects["操作台 · 控制面板"])
    estop_box = bb(bpy.data.objects["安全 · 急停按钮盒"])

    # 地坪：z≈0.002 附近的大面
    floors = []
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        if any(k in o.name for k in ("地坪", "ground", "Ground")):
            floors.append({"n": o.name, "bb": [round(v, 3) for v in bb(o)]})

    print(json.dumps({
        "mats": {k: matinfo(k) for k in MATS},
        "hmi_near": near_box(hmi_panel),
        "estop_near": near_box(estop_box),
        "floors": floors[:12],
    }, ensure_ascii=False))
except Exception:
    print(traceback.format_exc())
