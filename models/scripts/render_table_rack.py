# -*- coding: utf-8 -*-
"""TABLE_001 成品收料台预览渲染（孤立视图，临时相机，不保存 .blend）。

输出：models/preview/table_rack_<view>.png
"""
import bpy
import os
from mathutils import Vector

OUT = os.environ.get(
    "TABLE_PREVIEW_OUT",
    r"C:\dev\chizhouxueyuan25jike2ban2\models\preview",
)
os.makedirs(OUT, exist_ok=True)

ROOT = "TABLE_001"
TARGET = Vector((7.85, -0.21, 0.80))
VIEWS = {
    "3q": Vector((1.30, 1.60, 0.90)),
    "3q_rear": Vector((-1.30, 1.60, 0.90)),
    "front": Vector((0.0, 2.30, 0.70)),
    "front_low": Vector((0.35, 2.20, 0.45)),
    "front_hi": Vector((0.20, 2.00, 1.30)),
    "back": Vector((0.0, -2.20, 0.80)),
    "right": Vector((2.35, -0.10, 0.75)),
    "left": Vector((-2.35, -0.10, 0.75)),
    "top": Vector((0.80, 1.00, 2.00)),
    "joint": Vector((-0.55, 0.65, 0.35)),
    "door": Vector((0.55, 0.55, 0.15)),
    "belt": Vector((-0.70, 0.90, 0.30)),
    "deck": Vector((0.40, 0.90, 0.80)),
}
DETAIL_TARGET = {
    "joint": Vector((7.12, 0.00, 0.95)),
    "door": Vector((7.27, 0.13, 0.95)),
    "belt": Vector((7.60, -0.20, 0.45)),
    "deck": Vector((7.85, -0.20, 1.35)),
}
FILTER = [v.strip() for v in os.environ.get("TABLE_VIEWS", "").split(",") if v.strip()]

scene = bpy.context.scene
old_cam = scene.camera
old_res = (scene.render.resolution_x, scene.render.resolution_y,
           scene.render.resolution_percentage)
old_path = scene.render.filepath
old_engine = scene.render.engine
old_samples = scene.eevee.taa_render_samples

root = bpy.data.objects[ROOT]
keep = set()
keep.add(root.name)
for ob in root.children_recursive:
    keep.add(ob.name)

hidden = []
for ob in bpy.data.objects:
    if ob.type in {"MESH", "CURVE", "SURFACE", "FONT"} and ob.name not in keep \
            and not ob.hide_render:
        ob.hide_render = True
        hidden.append(ob)

cam_data = bpy.data.cameras.new("TMP_table_cam")
cam_data.lens = 50.0
cam = bpy.data.objects.new("TMP_table_cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 48
scene.render.resolution_x = 900
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

try:
    for name, offset in VIEWS.items():
        if FILTER and name not in FILTER:
            continue
        tgt = DETAIL_TARGET.get(name, TARGET)
        cam.location = tgt + offset
        direction = tgt - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(OUT, f"table_rack_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("WROTE", scene.render.filepath)
finally:
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data)
    scene.camera = old_cam
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
    scene.render.filepath = old_path
    scene.render.engine = old_engine
    scene.eevee.taa_render_samples = old_samples
    for ob in hidden:
        ob.hide_render = False
    print("DONE")
