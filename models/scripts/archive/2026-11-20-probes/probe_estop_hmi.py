import bpy, json, traceback
from mathutils import Vector

try:
    TARGETS = ["安全 · 急停立柱", "安全 · 急停按钮盒", "安全 · 急停蘑菇头",
               "操作台 · 立柱", "操作台 · 控制面板", "操作台 · HMI屏幕",
               "操作台 · 屏幕字样", "操作台 · 按钮"]

    def bbox(o):
        if o.type != 'MESH':
            return None
        pts = [o.matrix_world @ v.co for v in o.data.vertices]
        return [round(min(p[i] for p in pts), 4) for i in range(3)] + \
               [round(max(p[i] for p in pts), 4) for i in range(3)]

    out = []
    for t in TARGETS:
        o = bpy.data.objects.get(t)
        if o is None:
            out.append({"name": t, "missing": True})
            continue
        out.append({
            "name": o.name,
            "type": o.type,
            "mesh": o.data.name if o.type == 'MESH' else None,
            "mesh_users": o.data.users if o.type == 'MESH' else None,
            "verts": len(o.data.vertices) if o.type == 'MESH' else None,
            "polys": len(o.data.polygons) if o.type == 'MESH' else None,
            "mats": [m.name for m in o.data.materials] if o.type == 'MESH' else None,
            "bb": bbox(o),
            "loc": [round(v, 4) for v in o.location],
            "rot": [round(v, 4) for v in o.rotation_euler],
            "scale": [round(v, 4) for v in o.scale],
            "parent": o.parent.name if o.parent else None,
            "cols": [c.name for c in o.users_collection],
            "props": {k: str(o[k]) for k in o.keys() if not k.startswith('_')},
        })

    # 附近还有什么（同一集合里的邻近对象，按 xy 半径 1.2 m）
    near = []
    for t in ["安全 · 急停立柱", "安全 · 急停立柱.001", "操作台 · 立柱"]:
        o = bpy.data.objects.get(t)
        if o is None:
            continue
        c = o.matrix_world.translation
        for q in bpy.data.objects:
            if q.type != 'MESH' or q is o:
                continue
            d = (q.matrix_world.translation - c).length
            if d < 1.2 and '急停' not in q.name and '操作台' not in q.name:
                near.append({"from": t, "n": q.name, "d": round(d, 3),
                             "bb": bbox(q)})

    mats = sorted([m.name for m in bpy.data.materials])
    print(json.dumps({"targets": out, "near": near, "mats": mats}, ensure_ascii=False))
except Exception:
    print(traceback.format_exc())
