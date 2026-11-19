# -*- coding: utf-8 -*-
"""只读探测 3：柱子这批对象是否有动画/约束/多集合链接；场景里是否已有精细化的柱子标记。"""
import bpy, json

OUT = r"C:\Users\GoodLuck\AppData\Local\Temp\hall_cols3.json"
KEYS = ('框架柱', '柱脚承台', '柱角防护', '柱角警示带')

def has_anim(idblock):
    ad = getattr(idblock, "animation_data", None)
    if ad is None:
        return False, 0
    n = 0
    if ad.action:
        try:
            n += len(ad.action.fcurves)
        except Exception:
            pass
        for layer in getattr(ad.action, "layers", []):
            for strip in getattr(layer, "strips", []):
                for cbag in getattr(strip, "channelbags", []):
                    n += len(cbag.fcurves)
    return (ad.action is not None or len(getattr(ad, "nla_tracks", [])) > 0), n

data = {"objects": [], "markers": [], "collections_of_targets": {}}
for o in bpy.data.objects:
    base = o.name.rsplit('.', 1)[0] if o.name.rsplit('.', 1)[-1].isdigit() else o.name
    if base not in KEYS:
        continue
    anim, nf = has_anim(o)
    mat_anim = False
    if o.type == 'MESH' and o.data:
        mat_anim, _ = has_anim(o.data)
    data["objects"].append({
        "name": o.name,
        "data_name": o.data.name if o.data else None,
        "data_users": o.data.users if o.data else 0,
        "anim": anim, "fcurves": nf, "data_anim": mat_anim,
        "constraints": [c.type for c in o.constraints],
        "vertex_groups": len(o.vertex_groups),
        "colls": [c.name for c in o.users_collection],
        "props": {k: str(o[k]) for k in o.keys()},
        "mat_slots": [s.material.name if s.material else None for s in o.material_slots],
    })

# 有没有已经被精细化的标记
for o in bpy.data.objects:
    for k in o.keys():
        if 'refine' in k.lower() or 'detail' in k.lower():
            data["markers"].append({"object": o.name, "key": k, "value": str(o[k])})
            break

# 场景里的自定义属性（判断是否有派生物依赖对象名）
data["scene_props"] = {k: str(bpy.context.scene[k]) for k in bpy.context.scene.keys()}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
print("OK objs=%d markers=%d -> %s" % (len(data["objects"]), len(data["markers"]), OUT))
