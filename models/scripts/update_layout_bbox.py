# -*- coding: utf-8 -*-
"""从当前场景重算各设备的世界包围盒，更新 models/layout.json 的 bbox。

用法（无头，打开活场景）：
    blender.exe -b "D:\\blender-workspace\\工厂传送带2.blend" \\
        --python models/scripts/update_layout_bbox.py

只改 bbox 数值；displayName / components / movableNodes / product / animation 保留。
坐标按 layout.json 的约定转成 three.js：x=Blender x，y=Blender z，z=-Blender y。
"""
import bpy
import json
import os

ROOT = r"C:\dev\chizhouxueyuan25jike2ban2\models"
LAYOUT = os.path.join(ROOT, "layout.json")


def world_bbox(objs):
    mn = [1e9, 1e9, 1e9]
    mx = [-1e9, -1e9, -1e9]
    n = 0
    for o in objs:
        if o.type != "MESH" or o.hide_viewport or o.hide_render:
            continue
        # 演示道具/标记不属于设备几何（如 DEMO_sealer_roll1_mark 游离在 z=4.07）
        if o.name.startswith("DEMO_") or o.name == "carry_001":
            continue
        mw = o.matrix_world
        for v in o.data.vertices:
            p = mw @ v.co
            vals = (p.x, p.z, -p.y)  # three.js
            for i in range(3):
                mn[i] = min(mn[i], vals[i])
                mx[i] = max(mx[i], vals[i])
            n += 1
    return mn, mx, n


data = json.load(open(LAYOUT, encoding="utf-8"))
print("LAYOUT", LAYOUT, "devices", len(data["devices"]))
changed = 0
for code, dev in data["devices"].items():
    root = bpy.data.objects.get(code)
    if root is None:
        print("MISSING", code)
        continue
    mn, mx, vcount = world_bbox(list(root.children_recursive))
    size = [mx[i] - mn[i] for i in range(3)]
    new = {"min": [round(v, 4) for v in mn],
           "size": [round(v, 4) for v in size]}
    old = dev.get("bbox")
    dev["bbox"] = new
    dmax = 0.0
    if old:
        for key in ("min", "size"):
            for a, b in zip(old.get(key, []), new[key]):
                dmax = max(dmax, abs(a - b))
    if dmax > 1e-4:
        changed += 1
    print("%-16s verts=%-6d old=%s new=%s maxdiff=%.4f" % (
        code, vcount, old, new, dmax))

data["generatedBy"] = "models/scripts/update_layout_bbox.py (from 工厂传送带2.blend)"
with open(LAYOUT, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print("UPDATED", LAYOUT, os.path.getsize(LAYOUT), "bytes, changed_devices", changed)
