# -*- coding: utf-8 -*-
"""把 models/layout.json 里的位置**应用**到当前 Blender 场景。

工作流（老师要的那套）：
    1. 改 models/layout.json 里的数字（人眼/手感调细节，比改代码快）
    2. 跑这个脚本  ->  模型里的节点真的移过去
    3. 导出 GLB     ->  前端拿到的就是调好的位置

用法：
    # 只报告，不动场景（先看看会改什么）
    blender --background --factory-startup --python apply_layout.py -- --dry

    # 应用到当前加载的场景
    blender <你的.blend> --python apply_layout.py

    # 应用并重新导出 GLB
    blender --background --factory-startup --python apply_layout.py -- --from-glb

参数：
    --dry        只打印差异，不修改
    --from-glb   先把 models/gltf/ 下 6 个设备 GLB 组装成场景，再应用
    --export     应用完后重新导出 6 个设备 GLB

重要限制（必须知道，否则会白调）：
    * **只对"根节点"有效**。设备内部零件（护栏、气管、柜内元件…）是按材质
      合并进网格的，没有独立节点，改不到单个零件。
    * **带 location 动画的节点会被动画覆盖**：product_*、carry_*、press_head、
      suction_head、lift_plate、ejector、shaft、pulley_* 这些由
      animate_lines.py 驱动，改 JSON 里它们的 position 没有效果 —— 脚本会
      明确列出来，不静默失败。
"""
import bpy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LAYOUT = os.path.join(ROOT, "layout.json")
GLTF_DIR = os.path.join(ROOT, "gltf")

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRY = "--dry" in argv
FROM_GLB = "--from-glb" in argv
DO_EXPORT = "--export" in argv

if not os.path.exists(LAYOUT):
    print(f"!! 找不到 {LAYOUT}")
    raise SystemExit(0)

with open(LAYOUT, encoding="utf-8") as f:
    cfg = json.load(f)

if FROM_GLB:
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sys.path.insert(0, HERE)
    import animate_lines as AL
    for fn in sorted(os.listdir(GLTF_DIR)):
        if not fn.endswith(".glb") or fn.startswith("factory_line_scene"):
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(GLTF_DIR, fn))
        for o in bpy.data.objects:
            if o not in before and o.parent is None:
                o.location.y += AL.LINE_OFFSET_Y.get(fn[-7:-4], 0.0)
    print("### 已从 GLB 组装场景")


def has_loc_anim(o):
    ad = o.animation_data
    if not (ad and ad.action):
        return False
    try:
        fcs = []
        try:
            fcs = list(ad.action.fcurves)
        except AttributeError:                       # 5.2 槽位 API
            for layer in ad.action.layers:
                for strip in layer.strips:
                    for slot in ad.action.slots:
                        cb = strip.channelbag(slot)
                        if cb:
                            fcs.extend(cb.fcurves)
        return any(fc.data_path == "location" for fc in fcs)
    except Exception:
        return False


applied, missing, skipped = [], [], []
for section in ("devices", "movable", "products"):
    for name, rec in (cfg.get(section) or {}).items():
        obj = bpy.data.objects.get(name)
        if obj is None:
            missing.append(name)
            continue
        pos = rec.get("position", [0, 0, 0])
        rot = rec.get("rotation", [0, 0, 0, 1])
        scl = rec.get("scale", [1, 1, 1])
        if has_loc_anim(obj):
            skipped.append(name)
            continue
        if DRY:
            d = [(round(pos[i] - obj.location[i], 4)) for i in range(3)]
            if any(abs(v) > 1e-6 for v in d):
                applied.append(f"{name}: 位移 {d}")
            continue
        obj.location = pos
        obj.rotation_mode = "QUATERNION"
        obj.rotation_quaternion = rot
        obj.scale = scl
        applied.append(name)

print(f"### 应用 {len(applied)} 个节点" + ("（dry：仅报告方向）" if DRY else ""))
for a in applied[:20]:
    print("   ", a)
if len(applied) > 20:
    print(f"    ... 另外 {len(applied) - 20} 个")
if skipped:
    print(f"### 跳过 {len(skipped)} 个（被动画覆盖，改 JSON 无效）：")
    print("   ", ", ".join(skipped[:12]), "..." if len(skipped) > 12 else "")
if missing:
    print(f"### 场景里找不到 {len(missing)} 个：{missing[:8]}")

if DO_EXPORT and not DRY:
    for dtype in ("CONVEYOR", "FEEDER", "MOTOR", "PRESS", "VISION", "PLC"):
        # 按根节点逐个导出
        code = f"{dtype}_001"
        root = bpy.data.objects.get(code)
        if root is None:
            continue
        for o in bpy.data.objects:
            o.select_set(False)
        for o in [root] + list(root.children_recursive):
            o.select_set(True)
        bpy.context.view_layer.objects.active = root
        out = os.path.join(GLTF_DIR, f"{code}.glb")
        bpy.ops.export_scene.gltf(
            filepath=out, export_format="GLB", use_selection=True,
            export_yup=True, export_extras=True, export_apply=True,
            export_animations=False)
        print(f"### 导出 {code}.glb {os.path.getsize(out)/1024:.1f} KB")
