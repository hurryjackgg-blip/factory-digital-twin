# -*- coding: utf-8 -*-
# Probe 3: dump every object of the pump-test collection with world bbox + vert count.
import bpy, traceback
from mathutils import Vector

out = []
try:
    coll = bpy.data.collections.get(u'Extension | \u6cf5\u7ec4\u6d4b\u8bd5\u4e0e\u540a\u88c5\u8054\u52a8')
    rows = []
    src = list(coll.objects) if coll else []
    for o in src:
        mn = [1e9] * 3
        mx = [-1e9] * 3
        ok = False
        try:
            for c in o.bound_box:
                wv = o.matrix_world @ Vector(c)
                ok = True
                for i in range(3):
                    mn[i] = min(mn[i], wv[i])
                    mx[i] = max(mx[i], wv[i])
        except Exception:
            pass
        nv = len(o.data.vertices) if o.type == 'MESH' and o.data else 0
        rows.append((o.name, o.type, nv, mn, mx, ok))
    rows.sort()
    out.append('COUNT=%d' % len(rows))
    for (n, t, nv, mn, mx, ok) in rows:
        if ok:
            out.append(u'%-46s %-6s v=%-6d min=(%7.3f,%7.3f,%7.3f) max=(%7.3f,%7.3f,%7.3f) sz=(%.3f,%.3f,%.3f)'
                       % (n, t, nv, mn[0], mn[1], mn[2], mx[0], mx[1], mx[2],
                          mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]))
        else:
            out.append(u'%-46s %-6s v=%-6d bbox=? (no data)' % (n, t, nv))

    # also list every object using the process-pipe material
    mat = None
    for m in bpy.data.materials:
        if m.name.startswith(u'\u5de5\u827a\u7ba1\u9053 \u00b7 '):
            mat = m
            break
    if mat is not None:
        users = [o.name for o in bpy.data.objects if o.type == 'MESH' and mat.name in [mm.name for mm in o.data.materials if mm]]
        out.append('MATERIAL %s used by %d objects: %s' % (mat.name, len(users), ' | '.join(sorted(users))))
except Exception:
    out.append('ERROR ' + traceback.format_exc())
print('\n'.join(out))
