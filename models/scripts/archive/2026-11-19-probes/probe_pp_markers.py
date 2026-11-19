# -*- coding: utf-8 -*-
"""只读探测 3：在候选取/放点放临时标记球 + 试样工件，渲染三张诊断图。

标记/试样都在渲染后删除，不保存文件。DRY_RUN=False。
输出：models/preview/robot_pickplace/pp_probe/*.png
"""
import bpy
import os
import json
import math
from mathutils import Vector

DRY_RUN = False
OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\robot_pickplace\pp_probe"
os.makedirs(OUT, exist_ok=True)

PICK = Vector((-9.196, -2.174, 0.95))      # 料仓最近工位料面
PLACE = Vector((-9.30, 0.90, 1.05))        # 加工部分靠臂侧接料面
PLACE_B = Vector((-9.60, 1.72, 0.90))      # 另一候选：靠臂侧滚道
PICK_HOVER = PICK + Vector((0, 0, 0.30))

scene = bpy.context.scene
report = {}
temps = []


def sphere(name, p, r, color):
    me = bpy.data.meshes.new(name + "_me")
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=r)
    bm.to_mesh(me)
    me.materials.append(mat(color))
    ob = bpy.data.objects.new(name, me)
    ob.location = p
    scene.collection.objects.link(ob)
    temps.append(ob)
    return ob


_mats = {}


def mat(color):
    key = tuple(color)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.get("PROBE_MAT_%s" % ("_".join(str(c) for c in color)))
    if m is None:
        m = bpy.data.materials.new("PROBE_MAT_%s" % ("_".join(str(c) for c in color)))
        m.use_nodes = True
        bsdf = None
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                bsdf = n
                break
        if bsdf is None:
            bsdf = m.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
            outn = None
            for n in m.node_tree.nodes:
                if n.type == 'OUTPUT_MATERIAL':
                    outn = n
                    break
            if outn is not None:
                m.node_tree.links.new(bsdf.outputs[0], outn.inputs[0])
        bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        bsdf.inputs["Roughness"].default_value = 0.6
    _mats[key] = m
    return m


def add_cam(loc, look, lens=35.0):
    cd = bpy.data.cameras.new("PROBE_CAM")
    cam = bpy.data.objects.new("PROBE_CAM", cd)
    scene.collection.objects.link(cam)
    cd.lens = lens
    cam.location = loc
    cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    temps.append(cam)
    return cam


if not DRY_RUN:
    # 试样工件：Ø120×70 的法兰衬套（示意）
    import bmesh
    me = bpy.data.meshes.new("PROBE_PART")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24,
                          radius1=0.06, radius2=0.06, depth=0.07)
    bm.to_mesh(me)
    me.materials.append(mat((0.85, 0.42, 0.10)))
    part = bpy.data.objects.new("PROBE_PART", me)
    part.location = PICK + Vector((0, 0, 0.035))
    scene.collection.objects.link(part)
    temps.append(part)

    # 标记
    sphere("MARK_PICK", PICK, 0.035, (0.9, 0.05, 0.05))
    sphere("MARK_PLACE", PLACE, 0.035, (0.05, 0.9, 0.05))
    sphere("MARK_PLACE_B", PLACE_B, 0.035, (0.05, 0.2, 0.9))
    sphere("MARK_PICK_HOVER", PICK_HOVER, 0.02, (0.9, 0.9, 0.05))

    old_cam = scene.camera
    old_engine = scene.render.engine
    old_res = (scene.render.resolution_x, scene.render.resolution_y,
               scene.render.resolution_percentage)
    old_fp = scene.render.filepath
    old_frame = scene.frame_current
    try:
        bpy.ops.screen.animation_cancel(restore_frame=False)
    except Exception:
        pass
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    try:
        scene.display.shading.light = 'STUDIO'
        scene.display.shading.color_type = 'MATERIAL'
        scene.display.shading.show_shadows = True
        scene.display.shading.show_cavity = True
    except Exception as e:
        report["shading_err"] = str(e)
    scene.frame_set(1)

    views = [
        ("v1_iso_arm", (-7.6, -4.4, 3.4), (-9.6, -0.4, 1.0), 32),
        ("v2_top_place", (-9.4, -0.2, 4.2), (-9.4, 1.1, 0.9), 40),
        ("v3_side_place", (-7.4, 2.8, 1.6), (-9.6, 1.1, 0.95), 45),
        ("v4_pick_close", (-8.2, -3.4, 2.2), (-9.3, -2.1, 1.0), 50),
    ]
    for name, loc, look, lens in views:
        cam = add_cam(loc, look, lens)
        scene.camera = cam
        scene.render.filepath = os.path.join(OUT, name + ".png")
        bpy.ops.render.render(write_still=True)

    # 恢复
    scene.camera = old_cam
    scene.render.engine = old_engine
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
    scene.render.filepath = old_fp
    scene.frame_set(old_frame)

    for o in temps:
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if isinstance(d, bpy.types.Mesh):
            bpy.data.meshes.remove(d)
        elif isinstance(d, bpy.types.Camera):
            bpy.data.cameras.remove(d)

report["objects_left"] = len(bpy.data.objects)
print(json.dumps(report, ensure_ascii=False))
