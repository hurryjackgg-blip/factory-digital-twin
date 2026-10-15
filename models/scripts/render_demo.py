# -*- coding: utf-8 -*-
"""渲染三条产线的运行演示动画（mp4）。

不烘焙进 GLB —— 按用户裁决保留「GLB 内不烘焙动画」的硬约束
（烘焙动画会与前端按 MQTT 遥测的驱动冲突，造成双重驱动）。
演示动画是独立产出，供答辩、README 和展示用。

驱动逻辑**复用 animate_lines.py**，与前端遥测驱动共用同一套
转速↔遥测换算（ω = v/r），避免两边各写一份而漂移。

用法：
    blender --background --factory-startup --python render_demo.py -- [选项]
选项：
    --out PATH       输出 mp4 路径
    --seconds N      时长（默认 8）
    --fps N          帧率（默认 24）
    --width N        宽度（默认 1600，高度按 16:9 自动）
    --step N         跳帧渲染，1 = 全帧（默认 1，用于快速预览）
    --engine EEVEE|WORKBENCH
"""

import bpy
import bmesh
import math
import os
import shutil
import subprocess
import sys
from mathutils import Vector

_HERE = os.path.dirname(os.path.abspath(__file__))
GLTF_DIR = os.path.normpath(os.path.join(_HERE, "..", "gltf"))
DEFAULT_OUT = os.path.normpath(os.path.join(_HERE, "..", "demo_animation.mp4"))

sys.path.insert(0, _HERE)
import animate_lines  # noqa: E402


def wipe():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials):
        for b in list(coll):
            if b.users == 0:
                coll.remove(b)


def import_lines(offsets):
    total = 0
    for fname in sorted(os.listdir(GLTF_DIR)):
        if not fname.endswith(".glb"):
            continue
        suffix = fname[-7:-4]
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(GLTF_DIR, fname))
        for o in bpy.data.objects:
            if o not in before and o.parent is None:
                o.location.y += offsets.get(suffix, 0.0)
        total += 1
    return total


def setup_scene(offsets, width):
    # 地面
    mesh = bpy.data.meshes.new("ground")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=26.0)
    bm.to_mesh(mesh)
    bm.free()
    ground = bpy.data.objects.new("ground", mesh)
    ys = list(offsets.values())
    ground.location = (0.0, (min(ys) + max(ys)) / 2.0, 0.0)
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
                    s.default_value = (0.52, 0.58, 0.60, 1.0)
                elif s.identifier == "Strength":
                    s.default_value = 0.8

    # 灯光
    sd = bpy.data.lights.new("sun", type="SUN")
    sd.energy = 3.2
    sd.angle = 0.12
    sun = bpy.data.objects.new("sun", sd)
    sun.rotation_euler = (0.70, 0.16, 0.95)
    bpy.context.scene.collection.objects.link(sun)

    # 相机：斜俯视，缓慢横移，让画面不死板
    cd = bpy.data.cameras.new("cam")
    cd.lens = 40.0
    cam = bpy.data.objects.new("cam", cd)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    sc = bpy.context.scene
    sc.render.resolution_x = width
    sc.render.resolution_y = int(width * 9 / 16)
    sc.render.resolution_percentage = 100
    return cam


def animate_camera(cam, offsets, total, fps):
    """相机沿产线缓慢推移，突出运动感"""
    ys = list(offsets.values())
    # 三条线沿 Blender Y 排开（跨 28m），中心对准它们的中间
    center = Vector((-1.0, (min(ys) + max(ys)) / 2.0, 1.4))
    for f in range(1, total + 1, max(1, total // 32)):
        t = (f - 1) / max(1, total - 1)
        # 柔和横移：两端各留余量，不把任何一条线甩出画面
        ang = -0.30 + 0.62 * math.sin(t * math.pi)
        dist = 52.0 - 3.0 * math.sin(t * math.pi)
        cam.location = center + Vector((dist * math.cos(ang) * 0.86,
                                        dist * math.sin(ang) * 0.86,
                                        30.0 + 2.5 * math.sin(t * math.pi)))
        cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)


def parse_args(argv):
    o = {"out": DEFAULT_OUT, "seconds": 8.0, "fps": 24, "width": 1600,
         "step": 1, "engine": "EEVEE", "frames": "", "ffmpeg": ""}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--out", "--seconds", "--fps", "--width", "--step", "--engine",
                 "--frames", "--ffmpeg"):
            i += 1
            key = a[2:]
            val = argv[i]
            o[key] = {"seconds": float, "fps": int, "width": int,
                      "step": int}.get(key, str)(val)
        i += 1
    return o


def main():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    o = parse_args(argv)

    wipe()
    n = import_lines(animate_lines.LINE_OFFSET_Y)
    print(f"导入 {n} 个 GLB")

    cam = setup_scene(animate_lines.LINE_OFFSET_Y, o["width"])
    animate_lines.animate(fps=o["fps"], seconds=o["seconds"])
    animate_lines.verify_direction()

    total = int(o["fps"] * o["seconds"])
    animate_camera(cam, animate_lines.LINE_OFFSET_Y, total, o["fps"])

    sc = bpy.context.scene
    sc.frame_end = total
    sc.frame_step = o["step"]
    for eng in (f"BLENDER_{o['engine']}", o["engine"]):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            continue
    # 这台 Blender 构建**设不了 FFMPEG 视频输出**：image_settings.file_format 枚举
    # 在赋值时会把 FFMPEG 过滤掉（GUI 模式也一样，codec_ffmpeg 虽为 True）。
    # 所以走「Blender 出 PNG 序列 -> 外部 ffmpeg 编码」，这条路稳定可控。
    frames_dir = o["frames"] or os.path.splitext(o["out"])[0] + "_frames"
    os.makedirs(frames_dir, exist_ok=True)
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.compression = 60
    sc.render.filepath = os.path.join(frames_dir, "frame_")

    print(f"渲染 {total} 帧 / step={o['step']} / {sc.render.resolution_x}x"
          f"{sc.render.resolution_y} / {sc.render.engine} -> {frames_dir}")
    bpy.ops.render.render(animation=True)
    print(f"FRAMES_DONE {frames_dir}")

    ffmpeg = o["ffmpeg"] or shutil.which("ffmpeg")
    if not ffmpeg:
        print("ENCODE_SKIPPED 没找到 ffmpeg；PNG 序列已生成，可手动编码：")
        print(f'  ffmpeg -framerate {o["fps"]} -i "{frames_dir}/frame_%04d.png" '
              f'-c:v libx264 -pix_fmt yuv420p -crf 20 "{o["out"]}"')
        return
    cmd = [ffmpeg, "-y", "-framerate", str(o["fps"]),
           "-i", os.path.join(frames_dir, "frame_%04d.png"),
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
           "-movflags", "+faststart", o["out"]]
    print("编码:", " ".join(cmd[:8]), "...")
    subprocess.run(cmd, check=True)
    print(f"RENDER_DONE {o['out']} ({os.path.getsize(o['out']) / 1024 / 1024:.2f} MB)")


if __name__ == "__main__":
    main()
