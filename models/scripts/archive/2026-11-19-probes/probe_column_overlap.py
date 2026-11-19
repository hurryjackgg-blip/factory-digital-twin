# -*- coding: utf-8 -*-
"""检查；柱帽（含倒角）体积里是否撞进了别的构件。只读。"""
import bpy, json
from mathutils import Vector

OUT = r"C:\Users\GoodLuck\AppData\Local\Temp\overlap.json"
OWN = ('框架柱', '柱脚承台', '柱角防护', '柱角警示带')


def bbox(o):
    if o.type != 'MESH' or not o.data or len(o.data.vertices) == 0:
        return None
    mw = o.matrix_world
    mn = [1e18]*3; mx = [-1e18]*3
    for c in o.bound_box:
        w = mw @ Vector(c)
        for i in range(3):
            mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
    return mn, mx


def base(n):
    h, _, t = n.rpartition('.')
    return h if (h and t.isdigit()) else n


hits = []
for o in bpy.data.objects:
    if base(o.name) in OWN:
        continue
    bb = bbox(o)
    if bb is None:
        continue
    mn, mx = bb
    # 柱帽空间：x -12.25..-11.75, y -6.25..-5.75, z 4.55..5.55
    if mx[0] > -12.25 and mn[0] < -11.75 and mx[1] > -6.25 and mn[1] < -5.75 and mx[2] > 4.55 and mn[2] < 5.55:
        vol = (mx[0]-mn[0])*(mx[1]-mn[1])*(mx[2]-mn[2])
        hits.append({"name": o.name, "verts": len(o.data.vertices),
                     "bb": [[round(v, 3) for v in mn], [round(v, 3) for v in mx]],
                     "vol": round(vol, 3),
                     "colls": [c.name for c in o.users_collection]})

# 柱身/护套空间（z 0.20..1.15）里有没有别的东西（地面、墙面、标识）
low = []
for o in bpy.data.objects:
    if base(o.name) in OWN:
        continue
    bb = bbox(o)
    if bb is None:
        continue
    mn, mx = bb
    if mx[0] > -12.25 and mn[0] < -11.75 and mx[1] > -6.25 and mn[1] < -5.75 and mx[2] > 0.20 and mn[2] < 1.15:
        low.append({"name": o.name, "bb": [[round(v, 3) for v in mn], [round(v, 3) for v in mx]]})

with open(OUT, "w", encoding="utf-8") as f:
    json.dump({"capital_overlaps": hits, "base_overlaps": low}, f, ensure_ascii=False, indent=1)
print("OK capital=%d base=%d -> %s" % (len(hits), len(low), OUT))
