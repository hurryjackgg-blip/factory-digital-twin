# -*- coding: utf-8 -*-
"""诊断：分步写进度日志，定位桥调用卡在哪一步。只读，不改场景。"""
import bpy, time
LOG = r"C:\Users\GoodLuck\AppData\Local\Temp\probe_steps.log"
f = open(LOG, "w", encoding="utf-8")
def log(msg):
    f.write("%.2f %s\n" % (time.time(), msg))
    f.flush()

log("start")
col = None
for c in bpy.data.collections:
    if '柱网' in c.name:
        col = c
log("found col %s" % (col.name if col else None))

names = [o.name for o in col.objects]
log("names %d" % len(names))

for i, o in enumerate(sorted(col.objects, key=lambda x: x.name)):
    if i % 20 == 0:
        log("iter %d %s type=%s" % (i, o.name, o.type))
    _ = o.dimensions
    _ = o.location
    _ = o.scale
    _ = o.rotation_euler
    if o.type == 'MESH' and o.data:
        _ = len(o.data.vertices)
        _ = len(o.data.polygons)
        _ = [m.name for m in o.data.materials if m]
    _ = [m.type for m in o.modifiers]
log("loop done")

cnt = 0
for o in bpy.data.objects:
    if any(k in o.name for k in ('梁', '屋面', '墙', '檩', '屋架', '板')):
        cnt += 1
log("other matched %d" % cnt)
f.close()
print("DIAG DONE")
