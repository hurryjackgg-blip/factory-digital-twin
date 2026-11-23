# -*- coding: utf-8 -*-
"""诊断 + 出图：CONVEYOR_001 建好后的自检（只读渲染，hide_render 临时改并恢复）"""
import bpy, os, json, sys
from mathutils import Vector

SCRIPTS = r"C:\dev\chizhouxueyuan25jike2ban2\models\scripts"
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import chx3_rig

OUTDIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\conveyor_001"
os.makedirs(OUTDIR, exist_ok=True)
V = Vector
CODE = "CONVEYOR_001"

REPORT = {"parts": [], "shots": []}


def world_bb(o):
    xs, ys, zs = [], [], []
    for c in o.bound_box:
        w = o.matrix_world @ V(c)
        xs.append(w.x); ys.append(w.y); zs.append(w.z)
    return [round(min(xs), 3), round(max(xs), 3), round(min(ys), 3), round(max(ys), 3),
            round(min(zs), 3), round(max(zs), 3)]


def collect():
    out = []
    for o in bpy.context.scene.objects:
        top = o
        while top.parent is not None:
            top = top.parent
        if top.name != CODE:
            continue
        if o.type != 'MESH' or o.data is None:
            continue
        o.data.calc_loop_triangles()
        out.append({"name": o.name, "tris": len(o.data.loop_triangles), "bb": world_bb(o),
                    "loc": [round(v, 3) for v in o.matrix_world.translation]})
    return sorted(out, key=lambda r: r["bb"][4])


parts = collect()
REPORT["parts"] = parts
REPORT["lowest"] = parts[:5]

scn = bpy.context.scene
st = {"engine": scn.render.engine, "rx": scn.render.resolution_x, "ry": scn.render.resolution_y,
      "cam": scn.camera, "frame": scn.frame_current, "pct": scn.render.resolution_percentage,
      "color": scn.display.shading.color_type, "light": scn.display.shading.light}
cam_data = bpy.data.cameras.new("TMP_CONV_CAM")
cam = bpy.data.objects.new("TMP_CONV_CAM", cam_data)
scn.collection.objects.link(cam)
scn.camera = cam
scn.render.engine = 'BLENDER_WORKBENCH'
scn.display.shading.light = 'STUDIO'
scn.display.shading.color_type = 'MATERIAL'
scn.display.shading.show_shadows = False
scn.display.shading.show_cavity = True
scn.render.resolution_x = 1400
scn.render.resolution_y = 700
scn.render.resolution_percentage = 100

SHOTS = {
    # name: (eye, target, lens_or_ortho_scale, is_ortho)
    "iso":    ((-4.6, -9.4, 4.4), (1.9, 0.0, 0.70), 24, False),
    "iso_e":  ((9.2, -7.0, 3.2), (4.0, 0.0, 0.80), 26, False),
    "side":   ((1.8, -9.0, 0.95), (1.8, 0.0, 0.72), 14.6, True),
    "close":  ((-2.6, -3.10, 1.75), (-2.6, 0.0, 0.78), 45, False),
    "close_e":((6.6, -3.10, 1.75), (6.6, 0.0, 0.78), 45, False),
    "stopper":((-4.6, -2.60, 1.55), (-4.6, 0.0, 0.85), 60, False),
    "cross":  ((-1.2, -3.60, 1.15), (-1.2, 0.0, 0.80), 40, False),
    "top":    ((1.8, -0.001, 12.0), (1.8, 0.0, 0.8), 14.6, True),
}

orig_hide = {}
try:
    for o in scn.objects:
        orig_hide[o.name] = o.hide_render
    for o in scn.objects:
        top = o
        while top.parent is not None:
            top = top.parent
        o.hide_render = (top.name != CODE)
    scn.display.shading.background_type = 'VIEWPORT'
    scn.display.shading.background_color = (0.22, 0.235, 0.26)
    for name, (eye, tgt, lns, is_ortho) in SHOTS.items():
        cam_data.type = 'ORTHO' if is_ortho else 'PERSP'
        if is_ortho:
            cam_data.ortho_scale = lns
        else:
            cam_data.lens = lns
        cam.matrix_world = chx3_rig.look_at_matrix(V(eye), V(tgt))
        fn = "conv_%s.png" % name
        scn.render.filepath = os.path.join(OUTDIR, fn)
        bpy.ops.render.render(write_still=True)
        REPORT["shots"].append(fn)
finally:
    for o in scn.objects:
        if o.name in orig_hide:
            o.hide_render = orig_hide[o.name]
    scn.render.engine = st["engine"]
    scn.display.shading.color_type = st["color"]
    scn.display.shading.light = st["light"]
    scn.render.resolution_x = st["rx"]
    scn.render.resolution_y = st["ry"]
    scn.render.resolution_percentage = st["pct"]
    if st["cam"]:
        scn.camera = st["cam"]
    bpy.data.objects.remove(cam, do_unlink=True)
    try:
        bpy.data.cameras.remove(cam_data)
    except Exception:
        pass
    scn.frame_set(st["frame"])

print("CONVCHECK>>" + json.dumps(REPORT, ensure_ascii=False))
