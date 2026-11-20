# -*- coding: utf-8 -*-
# Archive the legacy pipe parts (old water pipes, loose clamps, thin floor posts,
# thin flanges + tiny bolts) so the rebuilt geometry can be judged on its own.
import bpy, traceback

out = []
try:
    arch = bpy.data.collections.get(u'Archive | \u65e7\u9053\u5177\uff08\u53ef\u5220\uff09')
    if arch is None:
        arch = bpy.data.collections.new(u'Archive | \u65e7\u9053\u5177\uff08\u53ef\u5220\uff09')
        bpy.context.scene.collection.children.link(arch)
    arch.use_fake_user = True

    legacy = []
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        n = o.name
        nv = len(o.data.vertices) if o.data else 0
        if n.startswith(u'\u5de5\u827a\u7ba1\u8def \u00b7 ') and nv < 400:
            legacy.append(o)          # old 10-gon open tubes
            continue
        if u'\u00b7 \u7528\u6237' in n:
            continue
        for key in (u'\u843d\u5730\u652f\u6491', u'\u7ba1\u5939', u'\u63a5\u53e3 \u00b7 \u6cd5\u5170',
                    u'\u63a5\u53e3 \u00b7 \u516d\u89d2\u87ba\u9489', u'\u63a5\u53e3 \u00b7 \u87ba\u9489'):
            if key in n and n.startswith(tuple([u'supply', u'return', u'pressure', u'circulation',
                                               u'circulation_return', u'horizontal_feed', u'horizontal_return'])):
                legacy.append(o)
                break

    out.append('LEGACY=%d' % len(legacy))
    names = []
    for o in legacy:
        names.append(o.name)
        if not o.name.startswith('OLD_'):
            o.name = 'OLD_' + o.name
        o.hide_viewport = True
        o.hide_render = True
        o.hide_set(True)
        if arch.name not in [c.name for c in o.users_collection]:
            arch.objects.link(o)
        for c in list(o.users_collection):
            if c.name != arch.name:
                c.objects.unlink(o)
    out.append('ARCHIVED: ' + ' | '.join(sorted(names)))

    # tag the rebuilt ones
    newp = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith(u'\u5de5\u827a\u7ba1\u8def \u00b7 '):
            if len(o.data.vertices) >= 400:
                o['pipe_v2'] = True
                newp.append(o.name)
    out.append('V2=%d: %s' % (len(newp), ' | '.join(sorted(newp))))
except Exception:
    out.append('ERROR ' + traceback.format_exc())
print('\n'.join(out))
