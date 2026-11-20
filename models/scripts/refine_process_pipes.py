# -*- coding: utf-8 -*-
# Rebuild the seven floor process pipes of the pump-test area:
#   * orthogonal routing (no 3D slants)
#   * 24-gon tube with real swept elbows
#   * welded flanges + hex bolts at both ends
#   * standard floor supports (base plate + post + saddle + U-clamp)
# Old pipes / supports / flanges are archived as OLD_* (hidden, movable back).
import bpy, bmesh, math, traceback
from mathutils import Vector, Quaternion

TAG = 'pipes v2'
SEG = 24
R_OUT = 0.030          # pipe outer radius -> DN50-ish (OD 60)
BEND_R = 0.085
FLG_R_OUT = 0.082      # flange OD 164
FLG_R_IN = 0.030
FLG_T = 0.020
BOLT_R = 0.011
BOLT_PCD = 0.060
BOLT_N = 8
SUP_SPAN = 1.60
SUP_BASE = 0.160
SUP_BASE_T = 0.012
SUP_POST_R = 0.019
SUP_SADDLE_W = 0.050

PIPES = [
    (u'\u5de5\u827a\u7ba1\u8def \u00b7 supply', [
        (-4.580, -1.600, 0.380),
        (-5.050, -1.600, 0.380),
        (-5.050, -3.120, 0.380),
        (0.910, -3.120, 0.380),
        (0.910, -2.300, 0.380),
    ]),
    (u'\u5de5\u827a\u7ba1\u8def \u00b7 return', [
        (2.800, -0.710, 0.560),
        (2.600, -0.710, 0.560),
        (2.600, -0.710, 0.300),
        (2.600, -3.300, 0.300),
        (-5.280, -3.300, 0.300),
        (-5.280, -1.600, 0.300),
        (-5.280, -1.600, 0.840),
        (-4.580, -1.600, 0.840),
    ]),
    (u'\u5de5\u827a\u7ba1\u8def \u00b7 pressure', [
        (0.910, -2.940, 0.380),
        (4.620, -2.940, 0.380),
        (4.620, -0.710, 0.380),
        (3.390, -0.710, 0.380),
        (3.390, -0.710, 0.560),
        (3.150, -0.710, 0.560),
    ]),
    (u'\u5de5\u827a\u7ba1\u8def \u00b7 circulation', [
        (-4.500, -1.350, 0.650),
        (-5.120, -1.350, 0.650),
        (-5.120, -1.350, 0.420),
        (-5.120, 3.430, 0.420),
        (-0.320, 3.430, 0.420),
        (-0.320, 2.340, 0.420),
        (-0.320, 2.340, 0.220),
        (-0.100, 2.340, 0.220),
    ]),
    (u'\u5de5\u827a\u7ba1\u8def \u00b7 circulation_return', [
        (0.650, 2.340, 0.220),
        (0.950, 2.340, 0.220),
        (0.950, 2.340, 0.580),
        (0.950, 3.640, 0.580),
        (-5.430, 3.640, 0.580),
        (-5.430, -1.300, 0.580),
        (-5.430, -1.300, 0.860),
        (-4.580, -1.300, 0.860),
    ]),
    (u'\u5de5\u827a\u7ba1\u8def \u00b7 horizontal_feed', [
        (-0.100, 2.840, 0.220),
        (-0.480, 2.840, 0.220),
        (-0.480, 2.840, 0.380),
        (-0.480, 3.050, 0.380),
        (-4.900, 3.050, 0.380),
        (-4.900, 2.624, 0.380),
        (-4.900, 2.624, 0.824),
        (-4.379, 2.624, 0.824),
        (-4.379, 2.624, 1.104),
    ]),
    (u'\u5de5\u827a\u7ba1\u8def \u00b7 horizontal_return', [
        (-4.379, 2.624, 1.104),
        (-4.379, 2.624, 1.350),
        (-5.580, 2.624, 1.350),
        (-5.580, -1.500, 1.350),
        (-5.580, -1.500, 1.150),
        (-4.580, -1.500, 1.150),
    ]),
]


def basis(axis):
    a = axis.normalized()
    up = Vector((0.0, 0.0, 1.0))
    if abs(a.dot(up)) > 0.95:
        up = Vector((1.0, 0.0, 0.0))
    u = a.cross(up).normalized()
    v = a.cross(u).normalized()
    return u, v


def circle(bm, c, u, v, r, seg):
    return [bm.verts.new(c + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * r)
            for k in range(seg)]


def add_tube(bm, pts, radius, seg, mat, cap_start=False, cap_end=False):
    n = len(pts)
    tg = []
    for i in range(n):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        if t.length < 1e-9:
            t = Vector((0, 0, 1))
        tg.append(t.normalized())
    up = Vector((0, 0, 1))
    if abs(tg[0].dot(up)) > 0.95:
        up = Vector((1, 0, 0))
    nrm = tg[0].cross(up).normalized()
    rings = []
    for i in range(n):
        if i > 0:
            q = tg[i - 1].rotation_difference(tg[i])
            nrm = q @ nrm
            nrm = nrm - tg[i] * nrm.dot(tg[i])
            if nrm.length < 1e-9:
                nrm = tg[i].cross(Vector((0, 0, 1)))
            nrm.normalize()
        bino = tg[i].cross(nrm).normalized()
        rings.append(circle(bm, pts[i], nrm, bino, radius, seg))
    for i in range(n - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
            f.material_index = mat
    if cap_start:
        f = bm.faces.new(list(reversed(rings[0])))
        f.material_index = mat
    if cap_end:
        f = bm.faces.new(rings[-1])
        f.material_index = mat
    return rings


def add_flange(bm, center, axis, mat, blind=False):
    u, v = basis(axis)
    a = axis.normalized()
    c0 = center - a * (FLG_T * 0.5)
    c1 = center + a * (FLG_T * 0.5)
    o0 = circle(bm, c0, u, v, FLG_R_OUT, SEG)
    i0 = circle(bm, c0, u, v, FLG_R_IN, SEG)
    o1 = circle(bm, c1, u, v, FLG_R_OUT, SEG)
    i1 = circle(bm, c1, u, v, FLG_R_IN, SEG)
    for k in range(SEG):
        k2 = (k + 1) % SEG
        f = bm.faces.new((o0[k], o0[k2], i0[k2], i0[k]))
        f.material_index = mat
        f = bm.faces.new((o0[k], o1[k], o1[k2], o0[k2]))
        f.material_index = mat
        if blind:
            pass
        else:
            f = bm.faces.new((i1[k], i0[k], i0[k2], i1[k2]))
            f.material_index = mat
    if blind:
        f = bm.faces.new(i1)
        f.material_index = mat
        f = bm.faces.new(i0)
        f.material_index = mat
    else:
        for k in range(SEG):
            k2 = (k + 1) % SEG
            f = bm.faces.new((i1[k], i1[k2], o1[k2], o1[k]))
            f.material_index = mat
    # bolts
    for b in range(BOLT_N):
        ang = 2 * math.pi * b / BOLT_N + math.pi / BOLT_N
        off = (u * math.cos(ang) + v * math.sin(ang)) * BOLT_PCD
        add_prism(bm, center + off - a * (FLG_T * 0.5 + 0.016), a, BOLT_R, BOLT_R, 0.034, 6, mat)
    return


def add_prism(bm, base, axis, r0, r1, h, seg, mat, cap=True):
    u, v = basis(axis)
    a = axis.normalized()
    c0 = base
    c1 = base + a * h
    R0 = circle(bm, c0, u, v, r0, seg)
    R1 = circle(bm, c1, u, v, r1, seg)
    for k in range(seg):
        k2 = (k + 1) % seg
        f = bm.faces.new((R0[k], R0[k2], R1[k2], R1[k]))
        f.material_index = mat
    if cap:
        f = bm.faces.new(list(reversed(R0)))
        f.material_index = mat
        f = bm.faces.new(R1)
        f.material_index = mat


def add_box(bm, c, sx, sy, sz, mat):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    p = []
    for dz in (-hz, hz):
        for dy in (-hy, hy):
            for dx in (-hx, hx):
                p.append(bm.verts.new(c + Vector((dx, dy, dz))))
    # index: (dz,dy,dx) -> 0..7
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    for q in quads:
        f = bm.faces.new((p[q[0]], p[q[1]], p[q[2]], p[q[3]]))
        f.material_index = mat


def add_band(bm, center, axis, r_in, r_out, a0, a1, width, mat, seg=12):
    """Arc band (partial ring) around axis, for the U-clamp."""
    u, v = basis(axis)
    a = axis.normalized()
    c0 = center - a * (width * 0.5)
    c1 = center + a * (width * 0.5)
    ang = [a0 + (a1 - a0) * i / float(seg) for i in range(seg + 1)]
    rows = []
    for (cc, rr) in ((c0, r_in), (c0, r_out), (c1, r_in), (c1, r_out)):
        rows.append([bm.verts.new(cc + (u * math.cos(t) + v * math.sin(t)) * rr) for t in ang])
    ri0, ro0, ri1, ro1 = rows
    for i in range(seg):
        for (A, B) in ((ri0, ro0), (ri1, ro1), (ri0, ri1), (ro0, ro1)):
            f = bm.faces.new((A[i], A[i + 1], B[i + 1], B[i]))
            f.material_index = mat
    f = bm.faces.new((ri0[0], ro0[0], ro1[0], ri1[0]))
    f.material_index = mat
    f = bm.faces.new((ri0[seg], ro0[seg], ro1[seg], ri1[seg]))
    f.material_index = mat


def fillet(pts, radius, arc_seg=8):
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = pts[i - 1], pts[i], pts[i + 1]
        d1 = p1 - p0
        l1 = d1.length
        d2 = p2 - p1
        l2 = d2.length
        if l1 < 1e-6 or l2 < 1e-6:
            continue
        d1 = d1 / l1
        d2 = d2 / l2
        cs = max(-1.0, min(1.0, d1.dot(d2)))
        ang = math.acos(cs)
        if ang < 1e-3:
            out.append(p1)
            continue
        half = ang * 0.5
        T = radius * math.tan(half)
        T = min(T, l1 * 0.45, l2 * 0.45)
        rr = T / math.tan(half)
        A = p1 - d1 * T
        B = p1 + d2 * T
        perp = d2 - d1 * cs
        if perp.length < 1e-9:
            out.append(p1)
            continue
        perp.normalize()
        O = A + perp * rr
        vA = A - O
        vB = B - O
        ax = vA.cross(vB)
        if ax.length < 1e-9:
            out.append(p1)
            continue
        ax.normalize()
        for k in range(1, arc_seg):
            t = k / float(arc_seg)
            out.append(O + (Quaternion(ax, ang * t) @ vA))
        out.append(B)
    out.append(pts[-1])
    return out


def support_positions(pts):
    """Evenly spaced floor-support anchors on horizontal runs."""
    res = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        if abs(b[2] - a[2]) > 1e-6:
            continue
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 0.9:
            continue
        n = max(1, int(round(L / SUP_SPAN)))
        for k in range(n):
            t = (k + 0.5) / n
            # keep clear of elbows
            if min(t, 1.0 - t) * L < 0.22:
                continue
            res.append(Vector((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2])))
    return res


def build_support(bm, anchor, mat_steel):
    z = anchor.z - R_OUT
    post_top = z - 0.012
    if post_top < SUP_BASE_T + 0.03:
        return
    add_box(bm, Vector((anchor.x, anchor.y, SUP_BASE_T * 0.5)), SUP_BASE, SUP_BASE, SUP_BASE_T, mat_steel)
    # anchor bolts
    for (dx, dy) in ((0.055, 0.055), (-0.055, 0.055), (0.055, -0.055), (-0.055, -0.055)):
        add_prism(bm, Vector((anchor.x + dx, anchor.y + dy, SUP_BASE_T)), Vector((0, 0, 1)),
                  BOLT_R, BOLT_R, 0.012, 6, mat_steel)
    # post
    add_prism(bm, Vector((anchor.x, anchor.y, SUP_BASE_T)), Vector((0, 0, 1)),
              SUP_POST_R, SUP_POST_R, post_top - SUP_BASE_T, SEG // 2, mat_steel)
    # gussets
    for sgn in (1, -1):
        add_box(bm, Vector((anchor.x + sgn * (SUP_POST_R + 0.010), anchor.y, SUP_BASE_T + 0.030)),
                0.020, SUP_POST_R * 2.2, 0.060, mat_steel)
    # saddle plate
    add_box(bm, Vector((anchor.x, anchor.y, post_top + 0.005)), 0.086, 0.076, 0.010, mat_steel)
    # U-clamp band + bolts
    axis = Vector((0, 0, 1))
    add_band(bm, Vector((anchor.x, anchor.y, anchor.z)), axis, R_OUT + 0.001, R_OUT + 0.008,
             math.radians(-40), math.radians(220), SUP_SADDLE_W, mat_steel, 14)
    for sgn in (1, -1):
        add_prism(bm, Vector((anchor.x, anchor.y + sgn * 0.030, z - 0.004)), axis,
                  BOLT_R * 0.85, BOLT_R * 0.85, 0.020, 6, mat_steel)


out = []
try:
    coll = bpy.data.collections.get(u'Extension | \u6cf5\u7ec4\u6d4b\u8bd5\u4e0e\u540a\u88c5\u8054\u52a8')
    if coll is None:
        raise RuntimeError('collection missing')
    arch = bpy.data.collections.get(u'Archive | \u65e7\u9053\u5177\uff08\u53ef\u5220\uff09')

    mat_pipe = None
    for m in bpy.data.materials:
        if m.name.startswith(u'\u5de5\u827a\u7ba1\u9053 \u00b7 '):
            mat_pipe = m
            break
    mat_steel = bpy.data.materials.get(u'\u5382\u623f \u00b7 \u9540\u950c\u53ca\u4e0d\u9508\u94a2')
    if mat_steel is None:
        for m in bpy.data.materials:
            if u'\u9540\u950c' in m.name:
                mat_steel = m
                break
    out.append('MAT pipe=%s steel=%s' % (mat_pipe.name if mat_pipe else None, mat_steel.name if mat_steel else None))

    for (name, raw) in PIPES:
        pts = [Vector(p) for p in raw]
        path = fillet(pts, BEND_R, 8)

        bm = bmesh.new()
        add_tube(bm, path, R_OUT, SEG, 0, cap_start=False, cap_end=False)
        a0 = (path[1] - path[0]).normalized()
        a1 = (path[-1] - path[-2]).normalized()
        add_flange(bm, path[0], -a0, 1, blind=False)
        add_flange(bm, path[-1], a1, 1, blind=False)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat_pipe)
        me.materials.append(mat_steel)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        out.append('BUILD %s verts=%d faces=%d' % (name, len(me.vertices), len(me.polygons)))

        # supports
        bm2 = bmesh.new()
        sp = support_positions(pts)
        for anchor in sp:
            build_support(bm2, anchor, 0)
        bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces[:])
        if len(bm2.faces):
            me2 = bpy.data.meshes.new(name + u' \u00b7 \u652f\u67b6')
            bm2.to_mesh(me2)
            me2.materials.append(mat_steel)
            ob2 = bpy.data.objects.new(name + u' \u00b7 \u652f\u67b6', me2)
            coll.objects.link(ob2)
            out.append('  supports=%d faces=%d' % (len(sp), len(me2.polygons)))
        bm2.free()
except Exception:
    out.append('ERROR ' + traceback.format_exc())
print('\n'.join(out))
