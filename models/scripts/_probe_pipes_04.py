# -*- coding: utf-8 -*-
# Probe 4: recover path polylines of the 7 process pipes + nearest-fittings gap check.
import bpy, re, traceback
from mathutils import Vector


def wverts(o):
    mw = o.matrix_world
    return [mw @ v.co for v in o.data.vertices]


def aabb(pts):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for p in pts:
        for i in range(3):
            mn[i] = min(mn[i], p[i])
            mx[i] = max(mx[i], p[i])
    return mn, mx


def aabb_dist(p, mn, mx):
    d = 0.0
    for i in range(3):
        if p[i] < mn[i]:
            d += (mn[i] - p[i]) ** 2
        elif p[i] > mx[i]:
            d += (p[i] - mx[i]) ** 2
    return d ** 0.5


out = []
try:
    pipes = sorted([o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(u'\u5de5\u827a\u7ba1\u8def \u00b7 ')], key=lambda x: x.name)
    pat = re.compile(u'\u6cd5\u5170|\u9600\u4f53|\u7ba1\u5939|\u843d\u5730\u652f\u6491|^Flow_|\u6cf5\u53e3|\u5bfc\u538b\u7ba1|\u5faa\u73af\u6cf5 \u00b7 |\u6d4b\u8bd5 \u00b7 \u7ba1\u9053\u63a5\u53e3\u8865\u63a5|\u4f20\u611f\u5668')
    fits = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith(u'\u5de5\u827a\u7ba1\u8def \u00b7 '):
            continue
        if not pat.search(o.name):
            continue
        pts = wverts(o)
        if not pts:
            continue
        mn, mx = aabb(pts)
        fits.append((o.name, mn, mx, (mn + mx) / 2.0))
    out.append('FITTINGS=%d' % len(fits))

    for o in pipes:
        pts = wverts(o)
        n = len(pts)
        seg = 10
        nring = n // seg if n % seg == 0 else None
        out.append(u'== %s verts=%d ring=%s' % (o.name, n, str(nring)))
        if nring is None:
            continue
        ctrs = []
        for r in range(nring):
            ring = pts[r * seg:(r + 1) * seg]
            c = Vector((0, 0, 0))
            for p in ring:
                c += p
            c /= seg
            rad = sum((p - c).length for p in ring) / seg
            ctrs.append((c, rad))
        for i, (c, rad) in enumerate(ctrs):
            out.append(u'   P%d (%.3f,%.3f,%.3f) r=%.3f' % (i, c.x, c.y, c.z, rad))
        for tag, c in ((u'START', ctrs[0][0]), (u'END', ctrs[-1][0])):
            best = []
            for (nm, mn, mx, cc) in fits:
                d = aabb_dist(c, mn, mx)
                best.append((d, nm))
            best.sort()
            txt = ', '.join([u'%.3f:%s' % (d, nm) for (d, nm) in best[:4]])
            out.append(u'   %s tip=(%.3f,%.3f,%.3f) nearest -> %s' % (tag, c.x, c.y, c.z, txt))
except Exception:
    out.append('ERROR ' + traceback.format_exc())
print('\n'.join(out))
