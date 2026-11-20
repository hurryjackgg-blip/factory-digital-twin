# -*- coding: utf-8 -*-
"""气源站近景渲染（临时相机 / EEVEE，渲完全部还原，不保存 .blend）。

stage 从 models/scripts/_air_stage.txt 读取（"before" / "after"）：
  before → 临时把 OLD_ 旧件从 Archive 集合挂回场景、隐藏新气源站，渲完原样收回
  after  → 直接渲当前场景
输出 models/preview/气源站/<stage>/*.png
"""
import bpy
import os
import traceback
from mathutils import Vector

STAGE_FILE = r"C:\dev\chizhouxueyuan25jike2ban2\models\scripts\_air_stage.txt"
STAGE = "after"
try:
    with open(STAGE_FILE, "r", encoding="utf-8") as f:
        STAGE = f.read().strip() or "after"
except Exception:
    pass

OUT = os.path.join(r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\气源站", STAGE)
os.makedirs(OUT, exist_ok=True)

TARGET_COLL = "Hall | 机电消防与照明"
ARCHIVE = "Archive | 旧道具（可删）"
OLD_PREFIXES = ("OLD_气源安装背板", "OLD_气源压力表", "OLD_气源表盘",
                "OLD_压力指针", "OLD_气源支管", "OLD_过滤减压阀杯")

sc = bpy.context.scene
keep = {"engine": sc.render.engine, "rx": sc.render.resolution_x, "ry": sc.render.resolution_y,
        "pct": sc.render.resolution_percentage, "cam": sc.camera,
        "path": sc.render.filepath, "fmt": sc.render.image_settings.file_format}

cam_data = bpy.data.cameras.new("TMP_AIR_CAM")
cam = bpy.data.objects.new("TMP_AIR_CAM", cam_data)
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


# 站点 1 中心 x=-8.0；立管轴 y=5.65；压力表中心 z=1.60
SHOTS = [
    ("3q",       (-7.02, 4.58, 1.78), (-8.00, 5.60, 1.56), 50, 1100, 800),
    ("front",    (-8.00, 4.05, 1.60), (-8.00, 5.62, 1.56), 60, 1100, 800),
    ("closeup",  (-7.32, 4.72, 1.74), (-7.97, 5.60, 1.56), 62, 1200, 900),
    ("macro",    (-7.72, 5.02, 1.66), (-7.96, 5.56, 1.56), 60, 1200, 900),
    ("wide",     (-5.10, 2.30, 2.45), (-8.10, 5.58, 1.55), 32, 1200, 800),
    ("station2", (-0.05, 4.05, 1.60), (-1.00, 5.62, 1.56), 60, 1100, 800),
    ("station3", (7.95, 4.05, 1.60), (7.00, 5.62, 1.56), 60, 1100, 800),
    ("valve",    (-7.52, 4.86, 2.10), (-7.97, 5.62, 1.99), 65, 1200, 900),
    ("bracket",  (-7.24, 4.20, 3.12), (-8.00, 5.70, 2.99), 55, 1200, 900),
    ("tube_end", (-7.50, 4.55, 1.02), (-7.82, 5.86, 0.80), 55, 1200, 900),
]

saved = []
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
        hidden_new = []
        for o in bpy.data.objects:
            is_new = (o.name.startswith("AIR_STATION_") or
                      (o.parent is not None and o.parent.name.startswith("AIR_STATION_")))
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
    else:
        hidden_new = []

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
        for o, cols, hr, hv in saved:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            arch = bpy.data.collections.get(ARCHIVE)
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
print("DONE_RENDER_AIR_STATION", STAGE)
