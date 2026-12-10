"""Export the live v44 factory scene to GLB (materials + animation).

Differences from export_v43_glb.py
----------------------------------
v43 ran headless, so hiding the building shell permanently was harmless.
This one runs inside the LIVE Blender session (bridge 127.0.0.1:9876), so every
mutation (object hide_viewport/hide_render, layer-collection hide_viewport,
current frame, the keyframes inserted by the alignment step) is snapshotted
first and restored afterwards. The .blend is never saved.

Same anti-bake guard as v43: Blender 5.2 bakes an action when any channel group
is irregular, and baking is O(scene nodes x all frames) -- measured >20 min per
action / 17 GB on this scene. Align the irregular groups in memory instead.

Bridge usage:
  & bridge_pwsh.ps1 codefile models\\scripts\\export_v44_glb.py
"""
import bpy
import json
import os
import time
import traceback
from collections import Counter

OUT_PATH = r"C:\dev\chizhouxueyuan25jike2ban2\models\gltf\完整厂房_连续工艺联动1_机械臂取放_全流程_v44.glb"
REPORT_PATH = r"C:\dev\chizhouxueyuan25jike2ban2\models\incoming\_export_v44_report.json"
STRIP_HALL = True

report = {"blend": bpy.data.filepath, "out": OUT_PATH, "steps": []}


def log(msg):
    report["steps"].append(msg)
    print("[v44]", msg)


def action_fcurves(act):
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
    per = {}
    for fc in action_fcurves(act):
        per.setdefault(fc.data_path, {})[fc.array_index] = fc
    return {dp: [chs[i] for i in sorted(chs)] for dp, chs in per.items()}


def bake_needed(fcs):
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


def scan(key):
    rows = []
    for act in bpy.data.actions:
        for dp, fcs in groups_of(act).items():
            need, why = bake_needed(fcs)
            if need:
                rows.append({"action": act.name, "data_path": dp, "why": why})
    report[key] = rows
    return rows


def sample_curves(fcs, lo, hi, step):
    vals = {}
    for f in fcs:
        key = "f%x_%d" % (id(f), f.array_index)
        for t in range(lo, hi + 1, step):
            vals[(key, t)] = f.evaluate(t)
    return vals


def align_action(act):
    changed = []
    for dp, fcs in groups_of(act).items():
        need, why = bake_needed(fcs)
        if not need:
            continue
        lo = min(min(k.co[0] for k in f.keyframe_points) for f in fcs)
        hi = max(max(k.co[0] for k in f.keyframe_points) for f in fcs)
        before = sample_curves(fcs, int(lo), int(hi), 5)
        interps = Counter(k.interpolation for f in fcs for k in f.keyframe_points)
        target = interps.most_common(1)[0][0]
        times = sorted({round(k.co[0], 6) for f in fcs for k in f.keyframe_points})
        for f in fcs:
            have = {round(k.co[0], 6) for k in f.keyframe_points}
            for t in times:
                if t not in have:
                    f.keyframe_points.insert(t, f.evaluate(t), options={"FAST"})
            for k in f.keyframe_points:
                k.interpolation = target
            f.update()
        dev = 0.0
        for (key, t), old in before.items():
            idx = int(key.split("_")[1])
            f = next(x for x in fcs if x.array_index == idx)
            d = abs(f.evaluate(t) - old)
            if d > dev:
                dev = d
        changed.append({"action": act.name, "data_path": dp, "why": why,
                        "interp": target, "keyframes": len(times), "max_dev": dev})
    return changed


def find_lc(name, lc=None):
    lc = lc or bpy.context.view_layer.layer_collection
    if lc.name == name:
        return lc
    for ch in lc.children:
        r = find_lc(name, ch)
        if r is not None:
            return r
    return None


DROP_COLLECTIONS = ("Hall | 墙体门窗与屋面", "Hall | CAD柱网与梁板", "Hall | 机电消防与照明")
KEEP_PREFIXES = ("AIR_STATION", "FIRE_EXTINGUISHER", "FIRE_HYDRANT", "TRASH_BIN", "ESTOP")

sc = bpy.context.scene
t_all = time.time()

# ------------------------------------------------ snapshot (live session safety)
snap_obj = [(o, o.hide_viewport, o.hide_render) for o in sc.objects]
snap_lc = []
for _cn in DROP_COLLECTIONS:
    _lc = find_lc(_cn)
    if _lc is not None:
        snap_lc.append((_lc, _lc.hide_viewport))
snap_frame = sc.frame_current
report["snapshot"] = {"objects": len(snap_obj), "collections": len(snap_lc),
                      "frame": snap_frame, "engine": sc.render.engine}
log("snapshot: %d objects, %d collections, frame %d" % (len(snap_obj), len(snap_lc), snap_frame))


def restore():
    for o, hv, hr in snap_obj:
        try:
            o.hide_viewport = hv
            o.hide_render = hr
        except ReferenceError:
            pass
    for lc, hv in snap_lc:
        lc.hide_viewport = hv
    bpy.context.view_layer.update()
    sc.frame_set(snap_frame)


try:
    # ------------------------------------------------------- step 1: bake scan
    initial = scan("needs_bake_before")
    log("actions needing bake BEFORE alignment: %d group(s) / %d action(s)"
        % (len(initial), len({r["action"] for r in initial})))

    if initial:
        targets = sorted({r["action"] for r in initial})
        log("aligning: %s" % targets)
        recovered = []
        for name in targets:
            act = bpy.data.actions.get(name)
            if act is None:
                continue
            recovered.extend(align_action(act))
        report["alignment"] = recovered
        report["max_deviation"] = max([r["max_dev"] for r in recovered], default=0.0)
        log("alignment max deviation: %.3e" % report["max_deviation"])

    after = scan("needs_bake_after")
    log("actions needing bake AFTER alignment: %d" % len(after))

    if after:
        report["ok"] = False
        report["error"] = "alignment failed for %d group(s); refusing a multi-hour bake" % len(after)
    else:
        # --------------------------------------------------- step 2: strip shell
        if STRIP_HALL:
            for lc, _ in snap_lc:
                lc.hide_viewport = False

            def is_kept(o):
                p = o
                while p is not None:
                    if p.name.startswith(KEEP_PREFIXES):
                        return True
                    p = p.parent
                return False

            kept = 0
            for o in sc.objects:
                if is_kept(o):
                    o.hide_viewport = False
                    o.hide_render = False
                    kept += 1
            stripped = 0
            for o in sc.objects:
                if is_kept(o):
                    continue
                if any(c.name.startswith(DROP_COLLECTIONS) for c in o.users_collection):
                    o.hide_viewport = True
                    o.hide_render = True
                    stripped += 1
            bpy.context.view_layer.update()
            report["stripped"] = stripped
            report["kept_facilities"] = kept
            log("hall shell stripped: %d objects; process/safety kept: %d" % (stripped, kept))

        # -------------------------------------------- step 3: texture sanity
        missing = []
        for im in bpy.data.images:
            if im.source != 'FILE' or im.packed_file is not None:
                continue
            try:
                p = bpy.path.abspath(im.filepath)
            except Exception:
                p = im.filepath
            if not os.path.exists(p):
                missing.append({"name": im.name, "filepath": im.filepath, "abs": p,
                                "size": list(im.size)})
        report["missing_images"] = missing
        log("images that cannot be resolved on disk: %d" % len(missing))

        # ------------------------------------------------ step 4: the export
        kwargs = dict(
            filepath=OUT_PATH,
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
            use_visible=True,
            use_renderable=True,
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
            report["ok"] = False
            report["error"] = repr(exc)
            report["traceback"] = traceback.format_exc()
        report["export_seconds"] = round(time.time() - t0, 1)
        report["bytes"] = os.path.getsize(OUT_PATH) if os.path.exists(OUT_PATH) else None
        log("export done in %.1fs -> %s bytes" % (report["export_seconds"], report["bytes"]))
finally:
    restore()
    report["restored"] = True
    log("scene restored (objects/collections/frame)")

report["total_seconds"] = round(time.time() - t_all, 1)
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=1, default=str)
print("EXPORT_REPORT", REPORT_PATH, "ok=", report.get("ok"), "bytes=", report.get("bytes"))
