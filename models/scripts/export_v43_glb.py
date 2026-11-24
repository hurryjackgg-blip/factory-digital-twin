"""Export the v43 factory scene to GLB for the twin front end.

Why this script is not a one-line bpy.ops call
------------------------------------------------
Blender 5.2's glTF exporter bakes an action as soon as one channel group (the
three location fcurves of one object, etc.) is "irregular": different keyframe
counts, different keyframe positions, or mixed interpolation inside one group
(see io_scene_gltf2/blender/exp/animation/fcurves/channels.py :: needs_baking).

Baking goes through blender/exp/animation/sampled/sampling_cache.py :: get_cache_data,
which loops over *every node of the scene* (12,628 objects) for *every frame of the
whole scene range* (1..6337 here, taken as the union of all action ranges). That is
~8e7 node-frame evaluations per baked action: measured as >20 min per action with
memory climbing past 17 GB, so a straight export never finishes on this scene.

Only 5 actions are irregular. This script first aligns those 5 actions in memory
(insert the missing keyframe times with fcurve.evaluate values, unify interpolation
inside each group), verifies that the exporter no longer needs any bake, and only
then exports. The .blend file is never saved.

Headless usage:
  blender.exe -b <blend> --python export_v43_glb.py -- <out.glb> [--check-only]
"""
import bpy
import json
import os
import sys
import time
from collections import Counter

argv = sys.argv
rest = argv[argv.index("--") + 1:] if "--" in argv else []
check_only = "--check-only" in rest
rest = [a for a in rest if not a.startswith("--")]
out_path = rest[0] if rest else r"C:\dev\chizhouxueyuan25jike2ban2\models\gltf\v43_export.glb"
out_path = os.path.abspath(out_path)

report = {"blend": bpy.data.filepath, "out": out_path, "steps": []}


def log(msg):
    report["steps"].append(msg)
    print("[v43]", msg)


def action_fcurves(act):
    """All fcurves of an action, de-duplicated by object id (5.2 slotted API)."""
    seen = {}
    try:
        for fc in act.fcurves:
            seen[id(fc)] = fc
    except Exception:
        pass
    try:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        seen[id(fc)] = fc
    except Exception:
        pass
    return list(seen.values())


def groups_of(act):
    """{data_path: [fcurves sorted by array_index]} -- a glTF channel group."""
    per = {}
    for fc in action_fcurves(act):
        per.setdefault(fc.data_path, {})[fc.array_index] = fc
    return {dp: [chs[i] for i in sorted(chs)] for dp, chs in per.items()}


def bake_needed(fcs):
    """Mirror of needs_baking() in the exporter."""
    real = [f for f in fcs if f is not None]
    if not real:
        return False, "empty"
    interps = set()
    for f in real:
        for k in f.keyframe_points:
            interps.add(k.interpolation)
    counts = {len(f.keyframe_points) for f in real}
    locs = {tuple(round(k.co[0], 6) for k in f.keyframe_points) for f in real}
    if len(interps) > 1:
        return True, "mixed interpolation %s" % sorted(interps)
    if len(counts) > 1:
        return True, "keyframe counts %s" % sorted(counts)
    if len(real[0].keyframe_points) <= 1:
        return True, "single keyframe"
    if len(locs) > 1:
        return True, "different keyframe positions"
    return False, "ok"


def scan(report_key):
    rows = []
    for act in bpy.data.actions:
        for dp, fcs in groups_of(act).items():
            need, why = bake_needed(fcs)
            if need:
                rows.append({"action": act.name, "data_path": dp, "why": why,
                             "counts": [len(f.keyframe_points) for f in fcs]})
    report[report_key] = rows
    return rows


def sample_curves(fcs, lo, hi, step):
    vals = {}
    for f in fcs:
        key = "f%x_%d" % (id(f), f.array_index)
        for t in range(lo, hi + 1, step):
            vals[(key, t)] = f.evaluate(t)
    return vals


def align_action(act):
    """Make every channel group regular: identical keyframe times + interpolation."""
    changed = []
    for dp, fcs in groups_of(act).items():
        need, why = bake_needed(fcs)
        if not need:
            continue
        lo = min(min(k.co[0] for k in f.keyframe_points) for f in fcs)
        hi = max(max(k.co[0] for k in f.keyframe_points) for f in fcs)
        before = sample_curves(fcs, int(lo), int(hi), 5)
        interps = Counter(k.interpolation for f in fcs for k in f.keyframe_points)
        target_interp = interps.most_common(1)[0][0]
        times = sorted({round(k.co[0], 6) for f in fcs for k in f.keyframe_points})
        for f in fcs:
            have = {round(k.co[0], 6) for k in f.keyframe_points}
            missing = {t: f.evaluate(t) for t in times if t not in have}
            for t, v in missing.items():
                f.keyframe_points.insert(t, v, options={"FAST"})
            for k in f.keyframe_points:
                k.interpolation = target_interp
            f.update()
        # dev = max |new - old| over the sampled grid
        dev = 0.0
        worst = None
        for (key, t), old in before.items():
            fidx = key.split("_")[1]
            f = next(x for x in fcs if x.array_index == int(fidx))
            d = abs(f.evaluate(t) - old)
            if d > dev:
                dev, worst = d, t
        changed.append({"action": act.name, "data_path": dp, "why": why,
                        "interp": target_interp, "keyframes": len(times),
                        "max_dev": dev, "at_frame": worst})
    return changed


t_all = time.time()

# ---------------------------------------------------------------- step 1: scan
initial = scan("needs_bake_before")
log("actions needing bake before alignment: %d" % len(initial))

recovered = []
if initial:
    targets = sorted({r["action"] for r in initial})
    log("aligning %d action(s): %s" % (len(targets), targets))
    for name in targets:
        act = bpy.data.actions.get(name)
        if act is None:
            continue
        recovered.extend(align_action(act))
    report["alignment"] = recovered
    report["max_deviation"] = max([r["max_dev"] for r in recovered], default=0.0)

after = scan("needs_bake_after")
log("actions needing bake after alignment: %d" % len(after))

if after:
    report["ok"] = False
    report["error"] = "alignment failed for %d group(s); refusing a multi-hour bake" % len(after)
elif check_only:
    report["ok"] = True
    log("check-only mode, no export")
else:
    sc = bpy.context.scene

    # 旧厂房的建筑壳在场景里是可见的，会被正常导出，但交付物只要设备与流水线。
    # 规则：整个建筑集合剔除；工艺/安全设施即使原本隐藏也强制保留。
    DROP_COLLECTIONS = ("Hall | 墙体门窗与屋面", "Hall | CAD柱网与梁板", "Hall | 机电消防与照明")
    KEEP_PREFIXES = ("AIR_STATION", "FIRE_EXTINGUISHER", "FIRE_HYDRANT", "TRASH_BIN", "ESTOP")

    def _is_kept(o):
        p = o
        while p is not None:
            if p.name.startswith(KEEP_PREFIXES):
                return True
            p = p.parent
        return False

    if os.environ.get("V43_STRIP_HALL", "1") == "1":
        # 三个 Hall 集合在 view layer 层面被隐藏（layer_collection.hide_viewport=True），
        # 于是 visible_get() 全为 False，气源站/灭火器也会被 use_visible 连带排除。
        # 所以先展开集合，再按对象级别隐藏，只保留工艺/安全设施。
        def _find_lc(name, lc=None):
            lc = lc or bpy.context.view_layer.layer_collection
            if lc.name == name:
                return lc
            for _ch in lc.children:
                r = _find_lc(name, _ch)
                if r is not None:
                    return r
            return None

        for _cn in DROP_COLLECTIONS:
            _lc = _find_lc(_cn)
            if _lc is not None:
                _lc.hide_viewport = False

        kept = 0
        for _o in sc.objects:
            if _is_kept(_o):
                _o.hide_viewport = False
                _o.hide_render = False
                kept += 1
        stripped = 0
        for _o in sc.objects:
            if _is_kept(_o):
                continue
            cols = [c.name for c in _o.users_collection]
            if any(c.startswith(DROP_COLLECTIONS) for c in cols):
                # hide_set() 只是视口临时状态，导出器的 use_visible 读 hide_viewport
                _o.hide_viewport = True
                _o.hide_render = True
                stripped += 1
        bpy.context.view_layer.update()
        log("hall shell stripped: %d objects; process/safety kept visible: %d" % (stripped, kept))

    for o in bpy.context.view_layer.objects:
        o.select_set(False)

    kwargs = dict(
        filepath=out_path,
        export_format="GLB",
        check_existing=False,
        export_yup=True,
        export_apply=True,
        export_extras=True,
        export_cameras=True,
        export_lights=False,
        export_animations=True,
        export_animation_mode="ACTIONS",
        export_frame_range=False,
        # never force sampling: it bakes all 44 actions through the slow cache
        export_force_sampling=False,
        export_optimize_animation_size=False,
        export_anim_slide_to_zero=False,
        export_draco_mesh_compression_enable=False,
        export_meshopt_compression_enable=False,
        export_image_format="AUTO",
        export_materials="EXPORT",
        export_normals=True,
        export_texcoords=True,
        export_tangents=False,
        export_morph=True,
        export_skins=True,
        # 隐藏对象（旧厂房的墙体/窗/屋面构件共 128 个 + Studio 展示件）同时存在
        # hide_render 和 hide_viewport 两种状态，必须两个开关都开才能全部排除。
        # 需要全量导出时设 V43_INCLUDE_HIDDEN=1。
        use_visible=os.environ.get("V43_INCLUDE_HIDDEN", "0") != "1",
        use_renderable=os.environ.get("V43_INCLUDE_HIDDEN", "0") != "1",
        use_selection=False,
        use_active_collection=False,
        use_active_scene=True,
        export_shared_accessors=False,
        export_original_specular=False,
    )
    t0 = time.time()
    try:
        res = bpy.ops.export_scene.gltf(**kwargs)
        report["operator_result"] = list(res)
        report["ok"] = True
    except Exception as exc:
        import traceback
        report["ok"] = False
        report["error"] = repr(exc)
        report["traceback"] = traceback.format_exc()
    report["export_seconds"] = round(time.time() - t0, 1)
    report["bytes"] = os.path.getsize(out_path) if os.path.exists(out_path) else None
    log("export done in %.1fs -> %s bytes" % (report["export_seconds"], report["bytes"]))

report["total_seconds"] = round(time.time() - t_all, 1)
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_export_v43_report.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=1, default=str)
print("EXPORT_REPORT", path)
