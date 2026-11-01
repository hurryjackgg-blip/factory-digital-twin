# -*- coding: utf-8 -*-
"""VISION 分拣交接——孤立视图验证渲染（活场景，不保存 .blend）。

只保留：主带 belt、OUTFEED belt.001、ejector 子树、剔除滑道/收料箱、
翻板、DEMO_vision_reject/pass。其余网格临时隐藏。
演示件临时换红色材质，渲染后全部恢复。

输出：models/preview/vision_sorting_iso_001/020/032/045/060/078.png
"""
import bpy
import os
from mathutils import Vector

OUT_DIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT_DIR, exist_ok=True)
FRAMES = (1, 20, 32, 45, 60, 78)

sc = bpy.context.scene
old = {
    "engine": sc.render.engine,
    "res": (sc.render.resolution_x, sc.render.resolution_y,
            sc.render.resolution_percentage),
    "fmt": sc.render.image_settings.file_format,
    "cam": sc.camera,
    "samples": getattr(sc.eevee, "taa_render_samples", None),
    "frame": sc.frame_current,
}

KEEP = {
    "belt", "belt.001",
    "DEMO_vision_reject", "DEMO_vision_pass",
    "DEMO_vision_flap_root", "DEMO_vision_bin_flap",
    "VISION_001__metal_b5c2c65",   # 剔除滑道
    "VISION_001__metal_b5c2c62",   # 收料箱内胆
    "VISION_001__painted_7d838a",  # 收料箱外壳
    "VISION_001__dark_2c31364",    # 滑道侧壁
    "ground", "PACK_FLOOR",
}


def keep_obj(o):
    if o.name in KEEP:
        return True
    p = o
    while p is not None:
        if p.name == "ejector":
            return True
        p = p.parent
    return False


hidden = []
for o in bpy.data.objects:
    if o.type == "MESH" and not keep_obj(o):
        hidden.append((o, o.hide_render))
        o.hide_render = True

# 调试红色材质
debug_mat = bpy.data.materials.new("_vs_debug_red")
debug_mat.use_nodes = True
for _n in debug_mat.node_tree.nodes:
    if _n.bl_idname == "ShaderNodeBsdfPrincipled":
        for _s in _n.inputs:
            if _s.identifier == "Base Color":
                _s.default_value = (0.9, 0.05, 0.05, 1.0)
            elif _s.identifier == "Roughness":
                _s.default_value = 0.35
mat_backup = {}
for nm in ("DEMO_vision_reject", "DEMO_vision_pass"):
    _o = bpy.data.objects.get(nm)
    if _o:
        mat_backup[nm] = list(_o.data.materials)
        _o.data.materials.clear()
        _o.data.materials.append(debug_mat)

# 灯光
lights = []
for nm, pos, en, sz in [("_vs_key", (2.0, 1.5, 3.0), 900.0, 4.0),
                        ("_vs_fill", (-0.5, 0.5, 2.0), 400.0, 4.0)]:
    d = bpy.data.lights.new(nm, type="AREA")
    d.energy = en
    d.size = sz
    o = bpy.data.objects.new(nm, d)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector((0.56, -0.4, 0.7)) - o.location).to_track_quat("-Z", "Y").to_euler()
    lights.append((o, d))

cam_d = bpy.data.cameras.new("_vs_iso_cam")
cam_d.lens = 30
cam_obj = bpy.data.objects.new("_vs_iso_cam", cam_d)
sc.collection.objects.link(cam_obj)
cam_obj.location = Vector((1.55, 1.00, 1.80))
cam_obj.rotation_mode = "QUATERNION"
cam_obj.rotation_quaternion = (
    Vector((0.55, -0.50, 0.55)) - cam_obj.location
).to_track_quat("-Z", "Y")
sc.camera = cam_obj

sc.render.engine = "BLENDER_EEVEE"
if old["samples"] is not None:
    sc.eevee.taa_render_samples = 24
sc.render.resolution_x = 960
sc.render.resolution_y = 540
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"

for f in FRAMES:
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT_DIR, f"vision_sorting_iso_{f:03d}.png")
    print(f"### render {f} -> {sc.render.filepath}")
    bpy.ops.render.render(write_still=True)

# 恢复
sc.render.engine = old["engine"]
(sc.render.resolution_x, sc.render.resolution_y,
 sc.render.resolution_percentage) = old["res"]
sc.render.image_settings.file_format = old["fmt"]
sc.camera = old["cam"]
if old["samples"] is not None:
    sc.eevee.taa_render_samples = old["samples"]
sc.frame_set(old["frame"])
for o, hr in hidden:
    o.hide_render = hr
for o, d in lights:
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.lights.remove(d)
bpy.data.objects.remove(cam_obj, do_unlink=True)
bpy.data.cameras.remove(cam_d)
for _nm, _slots in mat_backup.items():
    _o = bpy.data.objects.get(_nm)
    if _o:
        _o.data.materials.clear()
        for _m in _slots:
            _o.data.materials.append(_m)
bpy.data.materials.remove(debug_mat)
print("### VISION 孤立视图渲染完成，设置已恢复（未保存 .blend）")
