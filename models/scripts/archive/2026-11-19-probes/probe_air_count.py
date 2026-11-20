# -*- coding: utf-8 -*-
"""探测 6：对象数分解（按名字前缀归类 / 场景内 vs 库内 / 有无 TMP 残留）。"""
import bpy, json, traceback
from collections import Counter

out = {}
try:
    in_scene = set()
    def walk(coll):
        for o in coll.objects:
            in_scene.add(o.name)
        for ch in coll.children:
            walk(ch)
    walk(bpy.context.scene.collection)

    out['objects_total'] = len(bpy.data.objects)
    out['objects_in_scene'] = len(in_scene)
    out['objects_out_of_scene'] = len(bpy.data.objects) - len(in_scene)

    pref = Counter()
    for o in bpy.data.objects:
        n = o.name
        key = n.split('.')[0].split(' ')[0][:14]
        pref[key] += len(n) * 0  # 占位，避免无意义
    air = [o.name for o in bpy.data.objects if o.name.startswith('air_')]
    tmp = [o.name for o in bpy.data.objects if o.name.startswith('TMP')]
    roots = [o.name for o in bpy.data.objects if o.name.startswith('AIR_STATION_')]
    old = [o.name for o in bpy.data.objects if o.name.startswith('OLD_')]
    out['air_parts'] = len(air)
    out['tmp_left'] = tmp
    out['roots'] = roots
    out['old_total'] = len(old)

    # 场景内 air_* 数量
    out['air_in_scene'] = len([n for n in air if n in in_scene])
    # 类型分布
    types = Counter(o.type for o in bpy.data.objects)
    out['types'] = dict(types)
    # 无用户 mesh / 孤立数据
    out['meshes_users0'] = len([m for m in bpy.data.meshes if m.users == 0])
    out['meshes_total'] = len(bpy.data.meshes)
    # 是否有重名可疑（air_ 里 .003 以上）
    out['air_over2'] = sorted([n for n in air if n.endswith('.003') or '.004' in n or '.005' in n])[:20]
except Exception:
    out['error'] = traceback.format_exc()
print('PROBE_JSON_BEGIN')
print(json.dumps(out, ensure_ascii=False, indent=1))
print('PROBE_JSON_END')
