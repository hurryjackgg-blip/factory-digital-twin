"""Inspect the animation sampler data inside the exported GLB.

For every animation channel we report the sampler input accessor (time) count and the
output accessor count/type, so a channel that carries no usable keyframes is obvious.
"""
import json
import os
import struct

NEW = r"C:\dev\chizhouxueyuan25jike2ban2\models\gltf\完整厂房_连续工艺联动1_机械臂取放_全流程_v43.glb"
OLD = r"C:\Users\GoodLuck\AppData\Local\Temp\v43_glb_backup_20261123_2111.glb"


def load(path):
    with open(path, "rb") as fh:
        struct.unpack("<4sII", fh.read(12))
        clen, ctype = struct.unpack("<II", fh.read(8))
        return json.loads(fh.read(clen).decode("utf-8"))


def summarise(gltf):
    acc = gltf["accessors"]
    out = {}
    for a in gltf.get("animations", []):
        chans = []
        total_in = 0
        for c in a.get("channels", []):
            s = a["samplers"][c["sampler"]]
            ia = acc[s["input"]]
            oa = acc[s["output"]]
            total_in += ia["count"]
            chans.append({
                "path": c["target"]["path"],
                "interp": s.get("interpolation", "LINEAR"),
                "in_n": ia["count"],
                "in_range": [ia.get("min"), ia.get("max")],
                "out_n": oa["count"],
                "out_type": oa["type"],
                "out_has_values": "bufferView" in oa and oa.get("count", 0) > 0,
            })
        out[a.get("name")] = {"channels": chans, "total_in": total_in,
                             "max_in": max([c["in_n"] for c in chans], default=0),
                             "interps": sorted({c["interp"] for c in chans})}
    return out


new = summarise(load(NEW))
old = summarise(load(OLD))

rows = []
for name in sorted(set(new) | set(old)):
    n = new.get(name, {})
    o = old.get(name, {})
    rows.append({
        "name": name,
        "old_max_in": o.get("max_in"),
        "new_max_in": n.get("max_in"),
        "old_interps": o.get("interps"),
        "new_interps": n.get("interps"),
        "new_channel_detail": n.get("channels"),
    })

suspicious = [r for r in rows if not r["new_max_in"] or r["new_max_in"] < 2]

out = {
    "rows": rows,
    "suspicious_animations": [r["name"] for r in suspicious],
    "new_interp_histogram": {},
}
hist = {}
for r in rows:
    for i in (r["new_interps"] or []):
        hist[i] = hist.get(i, 0) + 1
out["new_interp_histogram"] = hist

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_verify_anim_data.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=str)

lines = ["interp_histogram(new)=%s" % hist,
         "suspicious=%d %s" % (len(suspicious), [r["name"] for r in suspicious])]
for r in rows:
    lines.append("%-42s old_max_in=%-6s new_max_in=%-6s old_int=%-22s new_int=%-22s ch=%s" % (
        r["name"], r["old_max_in"], r["new_max_in"], r["old_interps"], r["new_interps"],
        [(c["path"], c["in_n"], c["out_n"], c["out_type"]) for c in (r["new_channel_detail"] or [])]))
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_verify_anim_data.txt"),
     "w", encoding="utf-8").write("\n".join(lines))
print("WROTE", path)
