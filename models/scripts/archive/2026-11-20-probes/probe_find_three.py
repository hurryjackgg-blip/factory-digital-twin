import bpy, json, traceback

try:
    KW = ["安全", "柱", "警示", "屏", "HMI", "操作", "泵", "液压", "指示", "急停", "按钮", "塔灯", "信号"]
    out = []
    for o in bpy.data.objects:
        n = o.name
        hit = [k for k in KW if k in n]
        if not hit:
            continue
        bb = None
        try:
            if o.type == 'MESH':
                pts = [o.matrix_world @ v.co for v in o.data.vertices]
                xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
                bb = [round(min(xs), 3), round(max(xs), 3), round(min(ys), 3), round(max(ys), 3), round(min(zs), 3), round(max(zs), 3)]
        except Exception:
            pass
        parent = o.parent.name if o.parent else None
        cols = [c.name for c in o.users_collection]
        out.append({"n": n, "t": o.type, "kw": hit, "p": parent, "c": cols, "bb": bb,
                    "hid": o.hide_viewport, "nobj": len(o.data.vertices) if o.type == 'MESH' else None})
    print(json.dumps({"count": len(out), "items": out}, ensure_ascii=False))
except Exception:
    print(traceback.format_exc())
