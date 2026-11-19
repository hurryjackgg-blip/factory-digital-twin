# -*- coding: utf-8 -*-
"""门前人行横线调整 v2

基线（2026-11-19 autosave 25745）：
  门前人行横线 ×6，每条 8 顶点板 0.13(x)×2.60(y)×0.004(z)
  x -7.665..-6.435（净距 90 mm），y -8.30..-5.70（末端伸进墙里 0.37 m）
  材质 厂房 · 瓷白 (0.76,0.81,0.82)
  问题：条纹过细过密（130 宽 / 90 缝，标准约 450 / 600），整体只占 1.23 m 宽，
        像并排白板；末端顶到墙脚和柱脚承台；纯白漆面过亮；与地坪共面有 z-fighting 风险。

本脚本：
  1. 6 条 → 8 条
  2. 每条纹宽 0.45、长 2.60、净距 0.3375（8 条共 5.96 m 宽）
  3. y 区间收到 -9.20..-6.60，避开外墙（-6.19）与柱脚承台（-6.31..-5.69）
  4. 厚度降到 2 mm，底面抬 0.8 mm，不做共面
  5. 新建材质 厂房 · 道路标线 (0.70,0.70,0.66) organic rough 0.85，替掉发白的瓷白

幂等：mesh 名带 _横线v2；重跑按 base_name 归并后统一重排。
不保存 .blend、不导出 GLB。

用法（经桥）：& bridge_pwsh.ps1 codefile <repo>\\models\\scripts\\adjust_crosswalk_v2.py
"""
import bpy
import bmesh
import json
import traceback

SUFFIX = "_横线v2"
GROUP = "门前人行横线"

STRIP_W = 0.45
STRIP_L = 2.60
STRIP_T = 0.002
STRIP_LIFT = 0.0008
GAP = 0.3375
COUNT = 8
CENTER_X = -7.05
CENTER_Y = -7.90


def ensure_material(name, color, rough):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = None
    for n in nt.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            bsdf = n
            break
    if bsdf is None:
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        for n in nt.nodes:
            if n.type == 'OUTPUT_MATERIAL':
                nt.links.new(bsdf.outputs[0], n.inputs[0])
                break
    bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    try:
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = rough
    except Exception:
        pass
    return m


def unit_box(mat, name):
    verts = [(-0.5, -0.5, -0.5), (0.5, -0.5, -0.5), (0.5, 0.5, -0.5), (-0.5, 0.5, -0.5),
             (-0.5, -0.5, 0.5), (0.5, -0.5, 0.5), (0.5, 0.5, 0.5), (-0.5, 0.5, 0.5)]
    faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate(verbose=False)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    me.materials.clear()
    me.materials.append(mat)
    me["Hall_Adjust"] = "crosswalk" + SUFFIX
    return me


def base_name(o):
    head, _, tail = o.name.rpartition('.')
    return head if (head and tail.isdigit()) else o.name


def main():
    mat = ensure_material("厂房 · 道路标线", (0.70, 0.70, 0.66), 0.85)

    objs = [o for o in bpy.data.objects
            if o.type == 'MESH' and base_name(o) == GROUP]
    objs.sort(key=lambda o: o.name)
    if len(objs) < 1:
        raise RuntimeError("没找到 门前人行横线")

    coll = objs[0].users_collection[0] if objs[0].users_collection else None

    mesh = unit_box(mat, GROUP + SUFFIX)

    # 补齐到 COUNT 条
    while len(objs) < COUNT:
        n = len(objs)
        o = bpy.data.objects.new("%s.%03d" % (GROUP, n), mesh)
        if coll is not None:
            coll.objects.link(o)
        else:
            bpy.context.scene.collection.objects.link(o)
        objs.append(o)

    span = COUNT * STRIP_W + (COUNT - 1) * GAP
    x0 = CENTER_X - span / 2.0 + STRIP_W / 2.0

    for i, o in enumerate(objs[:COUNT]):
        o.data = mesh
        o.location = (round(x0 + i * (STRIP_W + GAP), 4),
                      round(CENTER_Y, 4),
                      round(STRIP_LIFT + STRIP_T / 2.0, 5))
        o.rotation_mode = 'XYZ'
        o.rotation_euler = (0.0, 0.0, 0.0)
        o.scale = (STRIP_W, STRIP_L, STRIP_T)

    # 超出 COUNT 的多余对象（历史遗留）归档隐藏
    extra = objs[COUNT:]
    for o in extra:
        o.hide_viewport = True
        o.hide_render = True

    bpy.context.view_layer.update()

    for me in list(bpy.data.meshes):
        if SUFFIX in me.name and me.users == 0:
            bpy.data.meshes.remove(me)

    print(json.dumps({
        "count": len(objs),
        "used": min(len(objs), COUNT),
        "hidden_extra": len(extra),
        "span_x": [round(CENTER_X - span / 2, 3), round(CENTER_X + span / 2, 3)],
        "y": [round(CENTER_Y - STRIP_L / 2, 3), round(CENTER_Y + STRIP_L / 2, 3)],
        "strip": [STRIP_W, STRIP_L, STRIP_T],
        "mesh v/f": [len(mesh.vertices), len(mesh.polygons)],
        "material": mat.name,
    }, ensure_ascii=True))


try:
    main()
except Exception:
    print("ERR " + traceback.format_exc())
