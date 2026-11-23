"""Probe existing GLB animation durations + whether hidden objects leaked in."""
import json
import os
import struct

GLB = r"C:\dev\chizhouxueyuan25jike2ban2\models\gltf\完整厂房_连续工艺联动1_机械臂取放_全流程_v43.glb"

with open(GLB, "rb") as fh:
    magic, ver, total = struct.unpack("<4sII", fh.read(12))
    clen, ctype = struct.unpack("<II", fh.read(8))
    gltf = json.loads(fh.read(clen).decode("utf-8"))

acc = gltf["accessors"]
anims = []
for a in gltf.get("animations", []):
    dur = 0.0
    tmin = None
    for s in a["samplers"]:
        ia = acc[s["input"]]
        if "max" in ia:
            dur = max(dur, ia["max"][0])
        if "min" in ia:
            tmin = ia["min"][0] if tmin is None else min(tmin, ia["min"][0])
    anims.append({"name": a.get("name"), "start": tmin, "end": dur, "samplers": len(a["samplers"])})
anims.sort(key=lambda d: (d["end"] or 0), reverse=True)

names = [n.get("name") for n in gltf["nodes"]]
hidden_probe = ["Studio ground", "外围护实墙", "窗下墙", "C-1 5mm玻璃", "M-2 卷帘门板"]
present = {h: (h in names) for h in hidden_probe}

out = {
    "animation_durations": anims,
    "max_end": max((a["end"] or 0) for a in anims) if anims else None,
    "hidden_object_presence": present,
    "node_name_count": len(names),
    "unique_node_names": len(set(names)),
    "has_extras_deviceCode": sum(1 for n in gltf["nodes"] if "extras" in n and "deviceCode" in n["extras"]),
}
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_probe_glb_dur.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
print("WROTE", path)
