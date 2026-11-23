# -*- coding: utf-8 -*-
"""验收出图：地上黄色安全轮廓框（框 1）圈住新替换的上料机 GG-ASM_AF0_ASM。

出两张：
  after_top.png     俯视正交，覆盖 x -12.2..-4.1 / y -5.6..1.8
  after_oblique.png 透视斜视，从南侧看整台设备与地面框
临时相机、临时染色都会复原，不保存 .blend。
"""

import bpy
import json
import os
import traceback
from mathutils import Vector

OUTDIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\loader_mark"
if not os.path.isdir(OUTDIR):
    os.makedirs(OUTDIR)

scene = bpy.context.scene
STATE = {"engine": scene.render.engine, "rx": scene.render.resolution_x,
         "ry": scene.render.resolution_y, "pct": scene.render.resolution_percentage,
         "camera": scene.camera.name if scene.camera else None, "frame": scene.frame_current}
CAMS = []
TINTED = []
TMP_MAT = None


def make_cam(name, loc, target, ortho=None, lens=45.0):
    cd = bpy.data.cameras.new(name)
    if ortho:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho
    else:
        cd.lens = lens
    ob = bpy.data.objects.new(name, cd)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(ob)
    CAMS.append(ob)
    return ob


def tint_device():
    """给上料机的网格套一层半透明橙色，便于看出范围。"""
    global TMP_MAT
    root = bpy.data.objects.get("GG-ASM_AF0_ASM")
    if root is None:
        return
    TMP_MAT = bpy.data.materials.new("TMP_LOADER_TINT")
    TMP_MAT.use_nodes = True
    for n in TMP_MAT.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            n.inputs['Base Color'].default_value = (1.0, 0.45, 0.05, 1.0)
    TMP_MAT.diffuse_color = (1.0, 0.45, 0.05, 1.0)
    stack = list(root.children)
    while stack:
        o = stack.pop()
        stack.extend(o.children)
        if o.type != 'MESH':
            continue
        TINTED.append((o.name, [ms.material.name if ms.material else None for ms in o.material_slots]))
        if o.material_slots:
            for ms in o.material_slots:
                ms.material = TMP_MAT
        else:
            o.data.materials.append(TMP_MAT)


def untint():
    for name, mats in TINTED:
        o = bpy.data.objects.get(name)
        if not o:
            continue
        for i, ms in enumerate(o.material_slots):
            if i < len(mats):
                ms.material = bpy.data.materials.get(mats[i]) if mats[i] else None


out = {}
try:
    scene.render.engine = 'BLENDER_WORKBENCH'
    sh = scene.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'MATERIAL'
    sh.show_shadows = True
    sh.show_cavity = True
    sh.show_object_outline = True
    scene.render.resolution_percentage = 100

    # 1. top view
    scene.render.resolution_x = 1300
    scene.render.resolution_y = 1000
    c1 = make_cam("TMP_TOP", (-8.15, -1.9, 30.0), (-8.15, -1.9, 0.0), ortho=9.0)
    scene.camera = c1
    scene.render.filepath = os.path.join(OUTDIR, "after_top.png")
    bpy.ops.render.render(write_still=True)

    # 2. oblique, from the south-east, looking at the loader
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 900
    c2 = make_cam("TMP_OBL", (-4.6, -8.6, 4.6), (-8.4, -2.4, 0.7), lens=32.0)
    scene.camera = c2
    scene.render.filepath = os.path.join(OUTDIR, "after_oblique.png")
    bpy.ops.render.render(write_still=True)

    # 3. oblique with the loader tinted (shows what the frame encloses)
    tint_device()
    scene.render.filepath = os.path.join(OUTDIR, "after_oblique_tint.png")
    bpy.ops.render.render(write_still=True)

    out["ok"] = True
    out["outdir"] = OUTDIR
finally:
    untint()
    if TMP_MAT:
        bpy.data.materials.remove(TMP_MAT, do_unlink=True)
    scene.render.engine = STATE["engine"]
    scene.render.resolution_x = STATE["rx"]
    scene.render.resolution_y = STATE["ry"]
    scene.render.resolution_percentage = STATE["pct"]
    if STATE["camera"]:
        scene.camera = bpy.data.objects.get(STATE["camera"])
    scene.frame_set(STATE["frame"])
    for c in CAMS:
        cd = c.data
        bpy.data.objects.remove(c, do_unlink=True)
        bpy.data.cameras.remove(cd, do_unlink=True)

print("<<<JSON>>>")
print(json.dumps(out, ensure_ascii=False))
