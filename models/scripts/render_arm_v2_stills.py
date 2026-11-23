# -*- coding: utf-8 -*-
"""把已烘焙的取放动画渲成验收图（Workbench，快）。

用法（桥里跑）：默认渲 overview 机位的 12 帧 + 取料/落料两个特写。
"""
import bpy, os, math, importlib, sys, json
from mathutils import Vector

SCRIPTS = r"C:\dev\chizhouxueyuan25jike2ban2\models\scripts"
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import chx3_rig
importlib.reload(chx3_rig)

V = Vector
OUTDIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\arm_v2_anim"
os.makedirs(OUTDIR, exist_ok=True)

FRAMES = [1, 40, 65, 78, 95, 125, 148, 170, 185, 196, 215, 240]
SHOTS = {
    # name: (eye, target, lens)
    "ov": ((-6.15, -6.55, 4.75), (-8.95, -0.85, 1.15), 32),
    "pick": ((-8.15, -4.25, 2.45), (-9.25, -2.54, 0.95), 50),
    "place": ((-7.55, -1.05, 3.35), (-9.30, 0.95, 1.95), 50),
}
CLOSE_FRAMES = {65: "pick", 78: "pick", 95: "pick", 170: "place", 185: "place"}

scn = bpy.context.scene
st = {"engine": scn.render.engine, "rx": scn.render.resolution_x, "ry": scn.render.resolution_y,
      "cam": scn.camera, "frame": scn.frame_current, "pct": scn.render.resolution_percentage,
      "color": scn.display.shading.color_type}
cam_data = bpy.data.cameras.new("TMP_ARM_CAM")
cam = bpy.data.objects.new("TMP_ARM_CAM", cam_data)
scn.collection.objects.link(cam)
scn.camera = cam
scn.render.engine = 'BLENDER_WORKBENCH'
scn.display.shading.light = 'STUDIO'
scn.display.shading.color_type = 'MATERIAL'
scn.display.shading.show_shadows = True
scn.display.shading.show_cavity = True
scn.render.resolution_x = 1000
scn.render.resolution_y = 760
scn.render.resolution_percentage = 100

made = []
try:
    for fr in FRAMES:
        scn.frame_set(fr)
        for name in (["ov"] + ([CLOSE_FRAMES[fr]] if fr in CLOSE_FRAMES else [])):
            eye, tgt, lens = SHOTS[name]
            cam_data.lens = lens
            cam.matrix_world = chx3_rig.look_at_matrix(V(eye), V(tgt))
            fn = "%s_f%03d.png" % (name, fr)
            scn.render.filepath = os.path.join(OUTDIR, fn)
            bpy.ops.render.render(write_still=True)
            made.append(fn)
finally:
    scn.render.engine = st["engine"]
    scn.display.shading.color_type = st["color"]
    scn.render.resolution_x = st["rx"]
    scn.render.resolution_y = st["ry"]
    scn.render.resolution_percentage = st["pct"]
    if st["cam"]:
        scn.camera = st["cam"]
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data)
    scn.frame_set(st["frame"])

print("SHOTS>>" + json.dumps({"n": len(made), "files": made[:4], "dir": OUTDIR}, ensure_ascii=False))
