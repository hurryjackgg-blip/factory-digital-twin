# -*- coding: utf-8 -*-
"""整线检查渲染：LINE01 集合里的所有设备（皮带 + 滚筒）+ 与现有臂/上料机的对位关系。
只读渲染：hide_render 全部临时改，finally 恢复；临时相机显式删除。"""
import bpy, os, json, sys
from mathutils import Vector

SCRIPTS = r"C:\dev\chizhouxueyuan25jike2ban2\models\scripts"
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import chx3_rig

OUTDIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\line_layout"
os.makedirs(OUTDIR, exist_ok=True)
V = Vector
COL = "LINE01 | 复刻流水线"

scn = bpy.context.scene
st = {"engine": scn.render.engine, "rx": scn.render.resolution_x, "ry": scn.render.resolution_y,
      "cam": scn.camera, "frame": scn.frame_current, "pct": scn.render.resolution_percentage,
      "color": scn.display.shading.color_type, "light": scn.display.shading.light,
      "shadows": scn.display.shading.show_shadows,
      "bg": scn.display.shading.background_type}
cam_data = bpy.data.cameras.new("TMP_LINE_CAM")
cam = bpy.data.objects.new("TMP_LINE_CAM", cam_data)
scn.collection.objects.link(cam)
scn.camera = cam
scn.render.engine = 'BLENDER_WORKBENCH'
scn.display.shading.light = 'STUDIO'
scn.display.shading.color_type = 'MATERIAL'
scn.display.shading.show_shadows = False
scn.display.shading.show_cavity = True
scn.display.shading.background_type = 'VIEWPORT'
scn.display.shading.background_color = (0.24, 0.255, 0.28)
scn.render.resolution_x = 1500
scn.render.resolution_y = 720
scn.render.resolution_percentage = 100

SHOTS = {
    # name: (eye, target, len_or_scale, is_ortho)
    "line_iso":   ((-8.0, -11.5, 6.2), (2.6, 0.0, 0.7), 24, False),
    "line_top":   ((2.4, -0.001, 14.0), (2.4, 0.0, 0.8), 15.0, True),
    "line_side":  ((2.4, -10.0, 1.30), (2.4, 0.0, 0.80), 16.0, True),
    "joint_e":    ((9.6, -3.4, 1.85), (9.3, 0.0, 0.62), 45, False),
    "joint_w":    ((-3.4, -3.2, 1.70), (-4.4, 0.0, 0.72), 45, False),
}

orig = {}
made = []
try:
    for o in scn.objects:
        orig[o.name] = o.hide_render
    # 只显示 LINE01 集合 + 两台臂 + 上料机（看对位），其它厂房隐藏
    keep_roots = ("六轴机械手装配体", "六轴机械手装配体.003", "GG-ASM_AF0_ASM")

    def keep(o):
        col = None
        for c in o.users_collection:
            if c.name == COL:
                col = c
                break
        if col is not None:
            return True
        top = o
        while top.parent is not None:
            top = top.parent
        return top.name in keep_roots

    for o in scn.objects:
        o.hide_render = not keep(o)
    for name, (eye, tgt, lns, is_ortho) in SHOTS.items():
        cam_data.type = 'ORTHO' if is_ortho else 'PERSP'
        if is_ortho:
            cam_data.ortho_scale = lns
        else:
            cam_data.lens = lns
        cam.matrix_world = chx3_rig.look_at_matrix(V(eye), V(tgt))
        fn = name + ".png"
        scn.render.filepath = os.path.join(OUTDIR, fn)
        bpy.ops.render.render(write_still=True)
        made.append(fn)
finally:
    for o in scn.objects:
        if o.name in orig:
            o.hide_render = orig[o.name]
    scn.render.engine = st["engine"]
    scn.display.shading.color_type = st["color"]
    scn.display.shading.light = st["light"]
    scn.display.shading.show_shadows = st["shadows"]
    scn.display.shading.background_type = st["bg"]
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

print("LINE>>" + json.dumps(made, ensure_ascii=False))
