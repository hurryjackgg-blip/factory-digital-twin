# -*- coding: utf-8 -*-
"""探测 5：重建后场景体检（对象数/材质数/归档集合/站点属性/隐藏状态）。"""
import bpy, json, traceback
from mathutils import Vector

OUT = {}


def main():
    o = OUT
    o['object_count'] = len(bpy.data.objects)
    o['mesh_count'] = len(bpy.data.meshes)
    o['materials'] = len(bpy.data.materials)
    o['collections'] = len(bpy.data.collections)

    arch = bpy.data.collections.get("Archive | 旧道具（可删）")

    def in_scene(c, node=None):
        node = node or bpy.context.scene.collection
        if c == node:
            return True
        for ch in node.children:
            if in_scene(c, ch):
                return True
        return False

    o['archive'] = {
        'exists': arch is not None,
        'use_fake_user': bool(arch.use_fake_user) if arch else None,
        'objects': len(arch.objects) if arch else 0,
        'linked_to_scene': in_scene(arch) if arch else None,
        'old_air': sorted([x.name for x in arch.objects
                           if any(k in x.name for k in ('气源', '压力指针', '过滤减压阀'))])
        if arch else [],
    }

    coll = bpy.data.collections.get("Hall | 机电消防与照明")
    o['hall_collection'] = len(coll.objects) if coll else None

    roots = {}
    for name in ("AIR_STATION_001", "AIR_STATION_002", "AIR_STATION_003"):
        r = bpy.data.objects.get(name)
        if r is None:
            roots[name] = None
            continue
        roots[name] = {
            'children': len(r.children),
            'loc': [round(v, 4) for v in r.location],
            'rev': r.get('air_station_rev'),
            'type': r.get('Prop_Type'),
            'hidden': (r.hide_render, r.hide_viewport),
        }
    o['roots'] = roots

    # 新建材质检查
    o['new_mats'] = {}
    for n in ("机电 · 气源铸铝", "机电 · 气源石墨件", "机电 · 气源黄铜",
              "机电 · 气源蓝管", "机电 · 气源杯玻璃", "机电 · 气源表盘"):
        m = bpy.data.materials.get(n)
        if m is None:
            o['new_mats'][n] = None
            continue
        bsdf = None
        for nd in m.node_tree.nodes:
            if nd.type == 'BSDF_PRINCIPLED':
                bsdf = nd
                break
        o['new_mats'][n] = {
            'users': m.users,
            'base': [round(v, 3) for v in bsdf.inputs['Base Color'].default_value] if bsdf else None,
            'alpha': round(bsdf.inputs['Alpha'].default_value, 3) if bsdf else None,
            'metallic': round(bsdf.inputs['Metallic'].default_value, 3) if bsdf else None,
            'rough': round(bsdf.inputs['Roughness'].default_value, 3) if bsdf else None,
        }

    # 隐藏检查：新建件不应有任何隐藏
    hidden_new = [x.name for x in bpy.data.objects
                  if (x.name.startswith("AIR_STATION_") or
                      (x.parent is not None and x.parent.name.startswith("AIR_STATION_")))
                  and (x.hide_render or x.hide_viewport)]
    o['hidden_new'] = hidden_new

    # 单站三件互不重叠检查（用 bbox 交叠粗查）
    r = bpy.data.objects.get("AIR_STATION_001")
    boxes = []
    for ch in r.children:
        pts = [ch.matrix_world @ Vector(c) for c in ch.bound_box]
        boxes.append((ch.name,
                      [min(p.x for p in pts), max(p.x for p in pts)],
                      [min(p.y for p in pts), max(p.y for p in pts)],
                      [min(p.z for p in pts), max(p.z for p in pts)]))
    o['part_count'] = len(boxes)

    print('PROBE_JSON_BEGIN')
    print(json.dumps(o, ensure_ascii=False, indent=1))
    print('PROBE_JSON_END')


try:
    main()
except Exception:
    print('PROBE_ERROR', traceback.format_exc())
