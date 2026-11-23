# -*- coding: utf-8 -*-
"""把取放动画渲成 PNG 序列（写到 TEMP，避免大文件进仓库）。

640×480 / Workbench / 关阴影腔体，实测 ~2.4 s/帧，240 帧约 10 分钟。
不存盘、不导出 GLB。
"""
import bpy, os, json, time, importlib, sys
from mathutils import Vector

SCRIPTS = r"C:\dev\chizhouxueyuan25jike2ban2\models\scripts"
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import chx3_rig
importlib.reload(chx3_rig)

SEQ = os.path.join(os.environ.get("TEMP", r"C:\Temp"), "arm_v2_seq")
os.makedirs(SEQ, exist_ok=True)
for f in os.listdir(SEQ):
    if f.endswith(".png"):
        os.remove(os.path.join(SEQ, f))

scn = bpy.context.scene
rig = chx3_rig.ArmRig("A", gripper_name="末端夹头 · 平行气爪 · A机")

st = {"engine": scn.render.engine, "rx": scn.render.resolution_x, "ry": scn.render.resolution_y,
      "pct": scn.render.resolution_percentage, "cam": scn.camera, "frame": scn.frame_current,
      "shadows": scn.display.shading.show_shadows, "cavity": scn.display.shading.show_cavity,
      "color": scn.display.shading.color_type, "fmt": scn.render.image_settings.file_format}

cam_data = bpy.data.cameras.new("TMP_SEQ_CAM")
cam = bpy.data.objects.new("TMP_SEQ_CAM", cam_data)
scn.collection.objects.link(cam)
scn.camera = cam
cam_data.lens = 34
cam.matrix_world = chx3_rig.look_at_matrix(Vector((-6.05, -6.75, 4.85)), Vector((-9.0, -0.9, 1.10)))

scn.render.engine = 'BLENDER_WORKBENCH'
scn.display.shading.light = 'STUDIO'
scn.display.shading.color_type = 'MATERIAL'
scn.display.shading.show_shadows = False
scn.display.shading.show_cavity = False
scn.render.resolution_x = 640
scn.render.resolution_y = 480
scn.render.resolution_percentage = 100
scn.render.image_settings.file_format = 'PNG'
scn.render.image_settings.color_mode = 'RGB'
scn.render.image_settings.compression = 60

t0 = time.time()
n = 0
try:
    for fr in range(scn.frame_start, scn.frame_end + 1):
        scn.frame_set(fr)
        scn.render.filepath = os.path.join(SEQ, "f%04d" % fr)
        bpy.ops.render.render(write_still=True)
        n += 1
finally:
    scn.render.engine = st["engine"]
    scn.display.shading.show_shadows = st["shadows"]
    scn.display.shading.show_cavity = st["cavity"]
    scn.display.shading.color_type = st["color"]
    scn.render.resolution_x = st["rx"]
    scn.render.resolution_y = st["ry"]
    scn.render.resolution_percentage = st["pct"]
    scn.render.image_settings.file_format = st["fmt"]
    if st["cam"]:
        scn.camera = st["cam"]
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data)
    scn.frame_set(st["frame"])

print("SEQ>>" + json.dumps({"n": n, "dir": SEQ, "sec": round(time.time() - t0, 1),
                            "first": sorted(os.listdir(SEQ))[:2]}, ensure_ascii=False))
