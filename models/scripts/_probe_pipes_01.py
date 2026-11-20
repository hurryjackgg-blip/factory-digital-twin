# -*- coding: utf-8 -*-
# Probe: list pipe/cable/sprinkler-like objects with world bbox.
import bpy, re, traceback
from mathutils import Vector

out = []
try:
    pat = re.compile(u'\u7ba1|\u7f51|\u7f06|\u55b7\u6dcb|\u6865\u67b6|\u6c34|\u94a2\u7ba1|\u652f\u67b6|\u652f\u540a')
    rows = []
    for o in bpy.data.objects:
        if o.type not in {'MESH', 'EMPTY'}:
            continue
        if not pat.search(o.name):
            continue
        mins = [1e9, 1e9, 1e9]
        maxs = [-1e9, -1e9, -1e9]
        ok = False
        try:
            for c in o.bound_box:
                wv = o.matrix_world @ Vector(c)
                ok = True
                for i in range(3):
                    if wv[i] < mins[i]:
                        mins[i] = wv[i]
                    if wv[i] > maxs[i]:
                        maxs[i] = wv[i]
        except Exception:
            ok = False
        colls = ','.join([c.name for c in o.users_collection])
        rows.append((o.name, o.type, o.parent.name if o.parent else '-', colls,
                     o.data.name if o.data else '-',
                     mins, maxs, ok))
    rows.sort()
    out.append('MATCH_COUNT=%d' % len(rows))
    for (n, t, p, c, m, mi, ma, ok) in rows:
        if ok:
            sz = [ma[i] - mi[i] for i in range(3)]
            out.append(u'%s | %s | par=%s | %s | mesh=%s | sz=(%.2f,%.2f,%.2f) | min=(%.2f,%.2f,%.2f) | max=(%.2f,%.2f,%.2f)'
                       % (n, t, p, c, m, sz[0], sz[1], sz[2], mi[0], mi[1], mi[2], ma[0], ma[1], ma[2]))
        else:
            out.append(u'%s | %s | par=%s | %s | mesh=%s | bbox=?'
                       % (n, t, p, c, m))
except Exception:
    out.append('ERROR ' + traceback.format_exc())
print('\n'.join(out))
