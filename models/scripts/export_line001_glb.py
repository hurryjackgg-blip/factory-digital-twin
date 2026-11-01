# -*- coding: utf-8 -*-
"""LINE_001 活场景 -> 按 deviceCode 导出 GLB（幂等，可复跑）。

用法（经 blender_bridge.py 注入活场景）：
    python blender_bridge.py codefile models/scripts/export_line001_glb.py

规则：
  * 只导出 parent=None 且带 deviceCode 的根空物体及其后代；
  * 跳过 hide_viewport / hide_render 的对象（含其子树），避免把
    carry_001、DEMO_pusher_rod 这类隐藏演示件导出成可见节点；
  * export_animations=False —— 前端由 MQTT 遥测驱动，不烘焙动画；
  * 不导出相机 / 灯 / 地面 / DEMO_* 顶层道具；
  * 不改场景：帧号、选择、active 全部恢复。
"""
import bpy
import os
import json
import struct
import sys

OUT_DIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\gltf"
EXPECTED = [
    "CONVEYOR_001", "MOTOR_001", "FEEDER_001", "VISION_001", "PRESS_001",
    "CHECKWEIGH_001", "PACKER_001", "SEALER_001", "OUTFEED_001",
    "TABLE_001", "PLC_001",
]

scene = bpy.context.scene
prev_frame = scene.frame_current
prev_sel = [o for o in bpy.data.objects if o.select_get()]
prev_active = bpy.context.view_layer.objects.active
was_playing = bool(getattr(bpy.context.screen, "is_animation_playing", False))
if was_playing:
    bpy.ops.screen.animation_cancel(restore_frame=False)


def collect(root):
    """root + 可见后代（遇到隐藏对象整棵子树跳过）。"""
    out = [root]
    stack = list(root.children)
    while stack:
        o = stack.pop()
        if o.hide_viewport or o.hide_render:
            continue
        out.append(o)
        stack.extend(o.children)
    return out


def read_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, ver, length = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67:
        raise ValueError("not a GLB")
    off = 12
    js = None
    while off < length:
        clen, ctype = struct.unpack_from("<II", data, off)
        chunk = data[off + 8: off + 8 + clen]
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode("utf-8"))
        off += 8 + clen + ((4 - clen % 4) % 4)
    return js


def main():
    roots = sorted(
        [o for o in bpy.data.objects
         if o.parent is None and o.get("deviceCode") and o.type == "EMPTY"],
        key=lambda o: o.name)
    codes = [r.name for r in roots]
    print("FOUND_ROOTS", codes)
    missing = [c for c in EXPECTED if c not in codes]
    extra = [c for c in codes if c not in EXPECTED]
    print("MISSING_EXPECTED", missing)
    print("EXTRA_ROOTS", extra)

    os.makedirs(OUT_DIR, exist_ok=True)
    scene.frame_set(1)
    results = []
    failures = []

    for root in roots:
        code = root.name
        objs = collect(root)
        for o in bpy.data.objects:
            o.select_set(False)
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = root

        path = os.path.join(OUT_DIR, code + ".glb")
        try:
            bpy.ops.export_scene.gltf(
                filepath=path, export_format="GLB", use_selection=True,
                export_yup=True, export_extras=True, export_apply=True,
                export_materials="EXPORT", export_cameras=False,
                export_lights=False, export_animations=False,
                export_skins=False, export_morph=False,
                export_texcoords=True, export_normals=True,
            )
            g = read_glb(path)
            root_node = g["nodes"][g["scenes"][0]["nodes"][0]]
            ex = root_node.get("extras") or {}
            errs = []
            if len(g.get("animations", [])) != 0:
                errs.append("has_animations")
            req = g.get("extensionsRequired") or []
            if any("draco" in e.lower() or "meshopt" in e.lower() for e in req):
                errs.append("compressed:%s" % req)
            if root_node.get("name") != code:
                errs.append("root_name=%r" % root_node.get("name"))
            if ex.get("deviceCode") != code:
                errs.append("extras.deviceCode=%r" % ex.get("deviceCode"))
            if not ex.get("deviceType"):
                errs.append("missing_deviceType")
            if errs:
                failures.append((code, errs))
            results.append({
                "code": code, "file": code + ".glb",
                "bytes": os.path.getsize(path),
                "nodes": len(g.get("nodes", [])),
                "meshes": len(g.get("meshes", [])),
                "materials": len(g.get("materials", [])),
                "animations": len(g.get("animations", [])),
                "deviceType": ex.get("deviceType"),
                "errors": errs,
            })
            print("OK %-16s %8d B  nodes=%-4d meshes=%-4d mats=%-3d anims=%d type=%s %s" % (
                code, results[-1]["bytes"], results[-1]["nodes"],
                results[-1]["meshes"], results[-1]["materials"],
                results[-1]["animations"], ex.get("deviceType"),
                ("ERRS=" + repr(errs)) if errs else ""))
        except Exception as e:
            failures.append((code, [repr(e)]))
            print("FAIL", code, repr(e))

    # 恢复现场
    scene.frame_set(prev_frame)
    for o in bpy.data.objects:
        o.select_set(False)
    for o in prev_sel:
        try:
            o.select_set(True)
        except Exception:
            pass
    bpy.context.view_layer.objects.active = prev_active

    print("SUMMARY", json.dumps(results, ensure_ascii=False))
    print("FAILURES", json.dumps(failures, ensure_ascii=False))
    print("FRAME_RESTORED", scene.frame_current, "prev", prev_frame, "was_playing", was_playing)


main()
