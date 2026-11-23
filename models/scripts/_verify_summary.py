"""Summarise old/new animation duration deltas + report light object types."""
import json
import os

base = os.path.dirname(os.path.abspath(__file__))
v = json.load(open(os.path.join(base, "_verify_glb_v43.json"), encoding="utf-8"))

rows = v["anim_compare"]
bad = [r for r in rows if r["old_end"] is not None and r["new_end"] is not None
       and abs(r["old_end"] - r["new_end"]) > 1e-3]
maxd = max((abs(r["old_end"] - r["new_end"]) for r in rows
            if r["old_end"] is not None and r["new_end"] is not None), default=0)

lines = []
lines.append("animations_total=%d" % len(rows))
lines.append("duration_deltas_over_1ms=%d max_delta=%.6f s" % (len(bad), maxd))
for r in bad:
    lines.append("  DIFF %s old=%s new=%s" % (r["name"], r["old_end"], r["new_end"]))
chbad = [r for r in rows if r["old_ch"] != r["new_ch"] or r["old_targets"] != r["new_targets"]]
lines.append("channel_target_mismatch=%d" % len(chbad))
for r in chbad:
    lines.append("  CH %s old_ch=%s new_ch=%s old_t=%s new_t=%s" %
                 (r["name"], r["old_ch"], r["new_ch"], r["old_targets"], r["new_targets"]))
lines.append("nodes old=%d new=%d missing=%s" % (v["old"]["nodes"], v["new"]["nodes"], v["diff"]["nodes_missing_in_new"]))
lines.append("triangles old=%d new=%d" % (v["old"]["triangles"], v["new"]["triangles"]))
open(os.path.join(base, "_verify_summary.txt"), "w", encoding="utf-8").write("\n".join(lines))
print("\n".join(lines))
