# -*- coding: utf-8 -*-
"""把 models/gltf 里的资产全部导入，摆成三条并排的产线，存成一个 .blend 供查看。

为什么要这个脚本：资产共用**同一套整线世界坐标**（刻意的设计，让它们成为
可直接拼装的零件库）。所以直接全部导入会完全重叠，必须给每条线加查看用的
横向偏移。**这个偏移只存在于预览里，GLB 文件本身没有偏移。**

尺度：v4 起是 1:1 真实尺度（输送机 1.5/1.8m 长，带面高 0.75m）。

用法：
    blender --background --factory-startup --python preview_lines.py -- [输出.blend]
"""

import bpy
import bmesh
import os
import sys
from mathutils import Vector

_HERE = os.path.dirname(os.path.abspath(__file__))
GLTF_DIR = os.path.normpath(os.path.join(_HERE, "..", "gltf"))
DEFAULT_OUT = os.path.normpath(os.path.join(_HERE, "..", "preview_all_lines.blend"))

# 每条线的横向偏移（Blender 的 Y）。真实尺度下线深约 0.7m，留 1.1m 间距
LINE_OFFSET_Y = {"001": 0.0, "002": -1.10, "003": -2.20}

# 预览用的场景相机（真实尺度）
CAM_TARGET = Vector((0.0, -1.10, 0.45))
CAM_OFFSET = Vector((4.30, 2.70, 3.60))


def wipe():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials):
        for b in list(coll):
            if b.users == 0:
                coll.remove(b)


def import_line(suffix, y_offset):
    codes = sorted(f for f in os.listdir(GLTF_DIR)
                   if f.endswith(".glb") and f[-7:-4] == suffix)
    if not codes:
        print(f"  LINE_{suffix}: 没找到 GLB")
        return 0
    before = set(bpy.data.objects)
    for f in codes:
        bpy.ops.import_scene.gltf(filepath=os.path.join(GLTF_DIR, f))
    for o in bpy.data.objects:
        if o not in before and o.parent is None:
            o.location.y += y_offset
    print(f"  LINE_{suffix}: {len(codes)} 个文件 / "
          f"{len([o for o in bpy.data.objects if o not in before])} 个对象，"
          f"偏移 Y={y_offset:+.2f}m")
    return len(codes)


def add_view_helpers():
    import bmesh
    # 地面
    mesh = bpy.data.meshes.new("ground")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=3.2)
    bm.to_mesh(mesh)
    bm.free()
    ground = bpy.data.objects.new("ground", mesh)
    ground.location = (0.0, -1.10, 0.0)
    bpy.context.scene.collection.objects.link(ground)
    gm = bpy.data.materials.new("mat_ground")
    gm.use_nodes = True
    for n in gm.node_tree.nodes:
        if n.bl_idname == "ShaderNodeBsdfPrincipled":
            for s in n.inputs:
                if s.identifier == "Base Color":
                    s.default_value = (0.62, 0.67, 0.69, 1.0)
                elif s.identifier == "Roughness":
                    s.default_value = 0.85
    mesh.materials.append(gm)

    # 世界背景
    if bpy.context.scene.world is None:
        bpy.context.scene.world = bpy.data.worlds.new("World")
    bpy.context.scene.world.use_nodes = True
    for n in bpy.context.scene.world.node_tree.nodes:
        if n.bl_idname == "ShaderNodeBackground":
            for s in n.inputs:
                if s.identifier == "Color":
                    s.default_value = (0.55, 0.60, 0.62, 1.0)
                elif s.identifier == "Strength":
                    s.default_value = 0.75

    # 太阳光
    sd = bpy.data.lights.new("sun", type="SUN")
    sd.energy = 3.0
    sd.angle = 0.12
    sun = bpy.data.objects.new("sun", sd)
    sun.rotation_euler = (0.72, 0.16, 0.95)
    bpy.context.scene.collection.objects.link(sun)

    # 产线标注（真实尺度下字要小）
    for suffix, off in sorted(LINE_OFFSET_Y.items()):
        curve = bpy.data.curves.new(f"label_{suffix}", type="FONT")
        curve.body = f"LINE_{suffix}"
        curve.size = 0.13
        curve.align_x = "CENTER"
        obj = bpy.data.objects.new(f"label_{suffix}", curve)
        obj.location = Vector((-1.05, off - 0.28, 0.02))
        obj.rotation_euler = (1.5708, 0.0, 1.5708)
        bpy.context.scene.collection.objects.link(obj)
        lm = bpy.data.materials.new(f"mat_label_{suffix}")
        lm.use_nodes = True
        for n in lm.node_tree.nodes:
            if n.bl_idname == "ShaderNodeBsdfPrincipled":
                for s in n.inputs:
                    if s.identifier == "Base Color":
                        s.default_value = (0.05, 0.05, 0.05, 1.0)
        curve.materials.append(lm)

    # 相机
    cd = bpy.data.cameras.new("cam")
    cd.lens = 42.0
    cam = bpy.data.objects.new("cam", cd)
    cam.location = CAM_TARGET + CAM_OFFSET
    cam.rotation_euler = (CAM_TARGET - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                for space in area.spaces:
                    if space.type == "VIEW_3D":
                        space.shading.type = "MATERIAL"


def main():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    out = argv[0] if argv else DEFAULT_OUT

    wipe()
    print(f"从 {GLTF_DIR} 导入（1:1 真实尺度）\n")
    total = 0
    for suffix, off in sorted(LINE_OFFSET_Y.items()):
        total += import_line(suffix, off)
    add_view_helpers()

    bpy.ops.wm.save_as_mainfile(filepath=out)
    print(f"\n共 {total} 个 GLB -> {out} "
          f"({os.path.getsize(out) / 1024 / 1024:.2f} MB)")
    print("用 Blender 打开，按小键盘 0 看相机视角。")


if __name__ == "__main__":
    main()
