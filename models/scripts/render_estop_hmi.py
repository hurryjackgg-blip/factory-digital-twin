# -*- coding: utf-8 -*-
"""急停立柱 / HMI 操作台 近景渲染（临时相机 + EEVEE，渲完全部还原，不保存 .blend）。

stage 从 models/scripts/_eh_stage.txt 读取（"before" / "after"）：
  before → 临时把 OLD_ 旧件从 Archive 挂回场景、隐藏新件，渲完原样收回
  after  → 直接渲当前场景
输出 models/preview/人机急停_v1/<stage>/*.png
"""
import bpy
import os
import traceback
from mathutils import Vector

STAGE_FILE = r"C:\dev\chizhouxueyuan25jike2ban2\models\scripts\_eh_stage.txt"
STAGE = "after"
try:
    with open(STAGE_FILE, "r", encoding="utf-8") as f:
        STAGE = f.read().strip() or "after"
except Exception:
    pass

OUT = os.path.join(r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\人机急停_v1", STAGE)
os.makedirs(OUT, exist_ok=True)

TARGET_COLL = "Supplement | 工艺与安全设施 · 补建"
ARCHIVE = "Archive | 旧道具（可删）"
OLD_PREFIXES = ("OLD_安全 · 急停", "OLD_操作台 · ")
NEW_ROOTS = ("ESTOP_POST_001", "ESTOP_POST_002", "HMI_STAND_001")

sc = bpy.context.scene
keep = {"engine": sc.render.engine, "rx": sc.render.resolution_x, "ry": sc.render.resolution_y,
        "pct": sc.render.resolution_percentage, "cam": sc.camera,
        "path": sc.render.filepath, "fmt": sc.render.image_settings.file_format}

cam_data = bpy.data.cameras.new("TMP_EH_CAM")
cam = bpy.data.objects.new("TMP_EH_CAM", cam_data)
sc.collection.objects.link(cam)
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
try:
    sc.eevee.taa_render_samples = 96
except Exception:
    pass
sc.camera = cam


def look_at(o, t):
    o.rotation_euler = (Vector(t) - o.location).to_track_quat('-Z', 'Y').to_euler()


# 急停柱 A：(-2.55, -0.98)，正面朝 -y；HMI：(-0.38, -1.20)
SHOTS = [
    ("estop_3q",     (-3.42, -2.42, 1.62), (-2.55, -0.98, 0.60), 50, 1200, 900),
    ("estop_front",  (-2.55, -2.95, 0.80), (-2.55, -0.98, 0.66), 55, 1100, 900),
    ("estop_head",   (-2.92, -1.60, 1.30), (-2.55, -1.00, 1.02), 62, 1350, 1000),
    ("estop_base",   (-2.96, -1.74, 0.58), (-2.55, -0.99, 0.16), 55, 1350, 1000),
    ("estop_sign",   (-2.55, -1.58, 0.54), (-2.55, -1.00, 0.48), 58, 1350, 1000),
    ("estop_pair",   (0.10, -3.60, 1.55), (0.40, -0.95, 0.55), 50, 1200, 900),
    ("hmi_3q",       (-1.42, -2.62, 1.66), (-0.42, -1.20, 1.05), 45, 1200, 900),
    ("hmi_front",    (-0.38, -2.52, 1.16), (-0.38, -1.20, 1.13), 50, 1100, 900),
    ("hmi_screen",   (-0.38, -1.98, 1.24), (-0.38, -1.25, 1.19), 55, 1400, 1000),
    ("hmi_buttons",  (-0.46, -1.70, 1.06), (-0.38, -1.25, 1.05), 58, 1400, 1000),
    ("hmi_base",     (-1.06, -2.10, 0.62), (-0.40, -1.20, 0.28), 52, 1200, 1000),
    ("hmi_side",     (0.62, -2.02, 1.34), (-0.38, -1.20, 1.02), 50, 1200, 900),
]

saved = []
hidden_new = []
try:
    if STAGE == "before":
        coll = bpy.data.collections.get(TARGET_COLL)
        arch = bpy.data.collections.get(ARCHIVE)
        for o in bpy.data.objects:
            if not o.name.startswith(OLD_PREFIXES):
                continue
            saved.append((o, list(o.users_collection), o.hide_render, o.hide_viewport))
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
            o.hide_render = False
            o.hide_viewport = False
            try:
                o.hide_set(False)
            except Exception:
                pass
        for o in bpy.data.objects:
            is_new = (o.name in NEW_ROOTS or
                      (o.parent is not None and o.parent.name in NEW_ROOTS))
            if is_new:
                hidden_new.append((o, o.hide_render, o.hide_viewport))
                o.hide_render = True
                o.hide_viewport = True
                try:
                    o.hide_set(True)
                except Exception:
                    pass
        print("before-mode: relinked %d old objects, hid %d new objects"
              % (len(saved), len(hidden_new)))

    bpy.context.view_layer.update()
    for name, pos, tgt, lens, rx, ry in SHOTS:
        sc.render.resolution_x = rx
        sc.render.resolution_y = ry
        cam.location = Vector(pos)
        cam_data.lens = lens
        look_at(cam, tgt)
        sc.render.filepath = os.path.join(OUT, "%s.png" % name)
        bpy.ops.render.render(write_still=True)
        print("rendered", name)

    if STAGE == "before":
        arch = bpy.data.collections.get(ARCHIVE)
        for o, cols, hr, hv in saved:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            arch.objects.link(o)
            o.hide_render = hr
            o.hide_viewport = hv
        for o, hr, hv in hidden_new:
            o.hide_render = hr
            o.hide_viewport = hv
            try:
                o.hide_set(hv)
            except Exception:
                pass
        print("before-mode: restored", len(saved), "old objects")
except Exception:
    print("ERROR")
    print(traceback.format_exc())
finally:
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)
    sc.render.engine = keep["engine"]
    sc.render.resolution_x = keep["rx"]
    sc.render.resolution_y = keep["ry"]
    sc.render.resolution_percentage = keep["pct"]
    sc.camera = keep["cam"]
    sc.render.filepath = keep["path"]
    sc.render.image_settings.file_format = keep["fmt"]
print("DONE_RENDER_ESTOP_HMI", STAGE)
