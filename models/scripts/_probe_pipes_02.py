# -*- coding: utf-8 -*-
# Probe 2: inspect 'Extension' pump-test collection and the floor process pipes.
import bpy, bmesh, traceback
from mathutils import Vector

out = []
try:
    coll = bpy.data.collections.get(u'Extension | \u6cf5\u7ec4\u6d4b\u8bd5\u4e0e\u540a\u88c5\u8054\u52a8')
    if coll is None:
        out.append('COLLECTION MISSING')
    else:
        out.append('COLL objects=%d' % len(coll.objects))
        names = sorted([o.name for o in coll.objects])
        out.append('NAMES(%d): %s' % (len(names), ' | '.join(names)))

    targets = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(u'\u5de5\u827a\u7ba1\u8def \u00b7 ')]
    out.append('PIPE_OBJECTS=%d' % len(targets))
    for o in sorted(targets, key=lambda x: x.name):
        me = o.data
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        seen = set()
        islands = []
        for v in bm.verts:
            if v.index in seen:
                continue
            stack = [v]
            seen.add(v.index)
            vs = []
            while stack:
                cur = stack.pop()
                vs.append(cur)
                for e in cur.link_edges:
                    ov = e.other_vert(cur)
                    if ov.index not in seen:
                        seen.add(ov.index)
                        stack.append(ov)
            islands.append(vs)
        mn = [1e9] * 3
        mx = [-1e9] * 3
        for v in bm.verts:
            wv = o.matrix_world @ v.co
            for i in range(3):
                mn[i] = min(mn[i], wv[i])
                mx[i] = max(mx[i], wv[i])
        mats = [m.name if m else '-' for m in me.materials]
        out.append(u'== %s | verts=%d faces=%d islands=%d mats=%s | objmin=(%.2f,%.2f,%.2f) objmax=(%.2f,%.2f,%.2f)'
                   % (o.name, len(bm.verts), len(bm.faces), len(islands), ','.join(mats),
                      mn[0], mn[1], mn[2], mx[0], mx[1], mx[2]))
        info = []
        for vs in islands:
            imn = [1e9] * 3
            imx = [-1e9] * 3
            for v in vs:
                wv = o.matrix_world @ v.co
                for i in range(3):
                    imn[i] = min(imn[i], wv[i])
                    imx[i] = max(imx[i], wv[i])
            sz = [imx[i] - imn[i] for i in range(3)]
            info.append((max(sz), sz, imn, imx, len(vs)))
        info.sort(reverse=True, key=lambda t: t[0])
        for (l, sz, imn, imx, nv) in info[:40]:
            out.append(u'   island v=%4d sz=(%.3f,%.3f,%.3f) min=(%.2f,%.2f,%.2f) max=(%.2f,%.2f,%.2f)'
                       % (nv, sz[0], sz[1], sz[2], imn[0], imn[1], imn[2], imx[0], imx[1], imx[2]))
        if len(info) > 40:
            out.append(u'   ... %d more islands' % (len(info) - 40))
        bm.free()
except Exception:
    out.append('ERROR ' + traceback.format_exc())
print('\n'.join(out))
