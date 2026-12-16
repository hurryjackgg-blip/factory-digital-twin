r"""S38 step 3: full-scene bake (Scheme C) for v46.blend -> temporary GLB.

Implements models/docs/整理记录_2026-12-16-S38-方案C全量烘焙.md sections 3.4 / 4:
  * 97 procedural materials (1206 visible object/material-slot pairs, 1113 objects):
    per-object Smart UV Project (UV layer "S38_BAKE", index 0) -> per-cell small image
    bake in a temporary Scene (Cycles, CPU, samples=1) -> per-material shelf-packed
    atlas (BC JPEG q92 / ORM PNG / Normal PNG, 64 px/m cell budget).
  * wall (7 objects, 3x3 atlas 4096^2 BC / 2048^2 ORM + Normal) and floor
    (2 objects, normal atlas 4096x2048, base colour keeps the original image + UV_WORLD)
    use the S37 material-copy logic, but bake per object in the temp Scene.
  * multi-slot objects (85 objects, 71 with 2+ procedural slots): one single-material
    sub-mesh bake object per slot; the shared S38_BAKE UV layer is remapped slot by
    slot into each material's atlas cell.
  * remaining textured materials go through export_v46_clean_v2.bake_procedural().
  * export goes through export_v43_glb.py + patch_glb_basecolor().

Read-only w.r.t. the .blend: the file is never saved and the official GLB / 7z are
never touched. Atlases are written to <tmpdir>, the GLB to <out.glb>.

Usage:
  blender.exe -b <v46.blend> --python s38_bake_export.py -- <out.glb> <tmpdir>

Env:
  S38_BAKE_LOG=<log file>          progress log (polled while the run is in background)
  S38_BAKE_REPORT=<json>           machine-readable report (default %TEMP%\s38_bake_report.json)
  S38_MAX_MATS=<n>                 smoke: only the first n materials (by pair count desc)
  S38_MAX_PAIRS_PER_MAT=<n>        smoke: cap pairs per material
  S38_SKIP_WALLFLOOR=1             skip wall + floor
  S38_SKIP_PROC=1                  skip the 97 procedural materials
  S38_SKIP_EXPORT=1                skip v2 constant folding + GLB export
"""
import bpy
import bmesh
import os
import sys
import time
import math
import json
import runpy
import hashlib
import traceback
import numpy as np
from mathutils import Matrix

T_START = time.time()
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_argv = sys.argv
_rest = _argv[_argv.index("--") + 1:] if "--" in _argv else []
OUT_PATH = os.path.abspath(_rest[0]) if len(_rest) > 0 else os.path.join(os.environ.get("TEMP", "/tmp"), "s38_full_v3.glb")
TMP_DIR = os.path.abspath(_rest[1]) if len(_rest) > 1 else os.path.join(os.environ.get("TEMP", "/tmp"), "s38_baketmp2")
os.makedirs(TMP_DIR, exist_ok=True)
LOG_PATH = os.environ.get("S38_BAKE_LOG", "")
REPORT_PATH = os.environ.get("S38_BAKE_REPORT", os.path.join(os.environ.get("TEMP", "/tmp"), "s38_bake_report.json"))
os.environ["V43_STRIP_HALL"] = "0"
os.environ["V43_INCLUDE_HIDDEN"] = "0"

PX_PER_M = 64.0
CELL_MIN = 16
CELL_MAX = 256
ATLAS_PAD = 2
BAKE_MARGIN = 4
UV_NAME = "S38_BAKE"

WALL_MAT = "厂房 · 墙面_贴图"
FLOOR_MAT = "厂房 · 车间地面_贴图"
RES_WALL_BC = 4096
RES_WALL_OTHER = 2048
WALL_COLS = 3
WALL_ROWS = 3
RES_FLOOR_N_W = 4096
RES_FLOOR_N_H = 2048


def log(*a):
    s = " ".join(str(x) for x in a)
    try:
        print("[s38]", s, flush=True)
    except Exception:
        pass
    if LOG_PATH:
        try:
            with open(LOG_PATH, "a", encoding="utf-8") as fh:
                fh.write("[s38] %4.1fs %s\n" % (time.time() - T_START, s))
        except Exception:
            pass


# ============================================================ node/material helpers
def has_image_upstream(sock, seen=None):
    if seen is None:
        seen = set()
    for link in sock.links:
        node = link.from_node
        if node.name in seen:
            continue
        seen.add(node.name)
        if node.type == "TEX_IMAGE":
            return True
        for sub in node.inputs:
            if has_image_upstream(sub, seen):
                return True
    return False


def principled_of(mat):
    if not (mat.use_nodes and mat.node_tree):
        return None
    for nd in mat.node_tree.nodes:
        if nd.type == "BSDF_PRINCIPLED":
            return nd
    return None


def is_proc_mat(mat):
    nd = principled_of(mat)
    if nd is None:
        return False
    bc = nd.inputs.get("Base Color")
    return bool(bc is not None and bc.is_linked and not has_image_upstream(bc))


def export_visible(o):
    try:
        return o.visible_get() and not o.hide_render
    except Exception:
        return False


def active_render_uv_name(o):
    for l in o.data.uv_layers:
        if l.active_render:
            return l.name
    if len(o.data.uv_layers):
        return o.data.uv_layers[0].name
    return None


def make_pbr(name, bc=None, orm=None, normal=None, bc_uv=None, rough_const=None,
             metallic=0.0, normal_strength=1.0, emission_color=None, emission_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = 0.5 if rough_const is None else rough_const
    try:
        if emission_color is not None:
            bsdf.inputs["Emission Color"].default_value = (emission_color[0], emission_color[1], emission_color[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = float(emission_strength)
    except Exception:
        pass
    if bc is not None:
        tb = nt.nodes.new("ShaderNodeTexImage")
        tb.image = bc
        if bc_uv:
            uvn = nt.nodes.new("ShaderNodeUVMap")
            uvn.uv_map = bc_uv
            nt.links.new(uvn.outputs["UV"], tb.inputs["Vector"])
        nt.links.new(tb.outputs["Color"], bsdf.inputs["Base Color"])
    if orm is not None:
        to = nt.nodes.new("ShaderNodeTexImage")
        to.image = orm
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(to.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    if normal is not None:
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = normal
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal_strength
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def make_proc_bake_mat(src_mat):
    """Copy of a procedural material with an (empty) image bake target node.
    The procedural source drives stay wired to TEX_COORD Object/Generated (none of the
    97 audited materials links TEX_COORD.UV or a TEX_IMAGE node)."""
    mc = src_mat.copy()
    mc.name = src_mat.name + "__S38BAKE"
    nt = mc.node_tree
    # Cycles DIFFUSE COLOR pass on a metallic Principled BSDF returns base_color*(1-M)
    # (near black for M~0.9). The 41 metallic materials are baked with Metallic forced
    # to 0 on this copy so the pass yields the plain base colour albedo; the real
    # metallic constant is stored separately into the ORM blue channel.
    # Transmission / Coat / Sheen would also divert energy out of the diffuse pass.
    for nd in nt.nodes:
        if nd.type == "BSDF_PRINCIPLED":
            for key in ("Metallic", "Transmission Weight", "Coat Weight", "Sheen Weight"):
                sock = nd.inputs.get(key)
                if sock is None:
                    continue
                for l in list(sock.links):
                    nt.links.remove(l)
                try:
                    sock.default_value = 0.0
                except Exception:
                    pass
            break
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.name = "S38_TARGET"
    tex.image = None
    for n in nt.nodes:
        n.select = False
    tex.select = True
    nt.nodes.active = tex
    return mc, tex


def make_uv_aware_bake_mat(src_mat, orig_uv, tag):
    """S37 logic: material copy whose UV-coordinate driven chains sample the object's
    ORIGINAL uv layer explicitly, plus a target image node for the bake UV layer."""
    mc = src_mat.copy()
    mc.name = src_mat.name + "__S38BAKE_" + tag
    nt = mc.node_tree
    if orig_uv:
        uvn = nt.nodes.new("ShaderNodeUVMap")
        uvn.uv_map = orig_uv
        uvn.name = "S38_UV"
        for l in list(nt.links):
            if l.from_node.type == "TEX_COORD" and l.from_socket.name == "UV":
                to_s = l.to_socket
                nt.links.remove(l)
                nt.links.new(uvn.outputs["UV"], to_s)
        for nd in nt.nodes:
            if nd.type == "TEX_IMAGE" and not nd.inputs["Vector"].is_linked:
                nt.links.new(uvn.outputs["UV"], nd.inputs["Vector"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.name = "S38_TARGET"
    tex.image = None
    for n in nt.nodes:
        n.select = False
    tex.select = True
    nt.nodes.active = tex
    return mc, tex


# ============================================================ scene / bake scene
scene = bpy.context.scene
main_vl = bpy.context.view_layer

bake_scene = bpy.data.scenes.new("S38_BAKE_SCENE")
bake_scene.render.engine = "CYCLES"
bake_scene.cycles.device = "CPU"
bake_scene.cycles.samples = 1
try:
    bake_scene.cycles.use_denoising = False
except Exception:
    pass
bake_vl = bake_scene.view_layers[0]

_scratch = {}


def get_scratch(w, h, srgb):
    key = (int(w), int(h), bool(srgb))
    img = _scratch.get(key)
    if img is None:
        img = bpy.data.images.new("S38_SCR_%dx%d_%s" % (w, h, "srgb" if srgb else "lin"),
                                  width=w, height=h, alpha=False, float_buffer=False)
        img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
        _scratch[key] = img
    return img


def read_rgba(img, w, h):
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    return buf.reshape(h, w, 4)


def prep_bake_scene_obj(bake_obj):
    for ob in list(bake_vl.objects):
        if ob is not bake_obj:
            try:
                ob.select_set(False)
            except Exception:
                pass
    try:
        bake_obj.select_set(True)
    except Exception:
        pass
    bake_vl.objects.active = bake_obj


def bake_pass(bake_obj, kind, scr_img, tex_node, margin):
    """One Cycles bake call inside the temporary Scene (the 15275-object main scene is
    never synced). bake_obj must already be linked into bake_scene."""
    tex_node.image = scr_img
    kw = dict(margin=margin, use_clear=True)
    ov = dict(scene=bake_scene, view_layer=bake_vl,
              active_object=bake_obj, object=bake_obj,
              selected_objects=[bake_obj],
              selected_editable_objects=[bake_obj])
    with bpy.context.temp_override(**ov):
        if kind == "DIFFUSE":
            bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, **kw)
        elif kind == "ROUGHNESS":
            bpy.ops.object.bake(type="ROUGHNESS", **kw)
        else:
            bpy.ops.object.bake(type="NORMAL", **kw)


_sel = [None]


def deselect_all_main():
    _sel[0] = None
    try:
        bpy.ops.object.select_all(action="DESELECT")
        return
    except Exception:
        pass
    for o in main_vl.objects:
        try:
            o.select_set(False)
        except Exception:
            pass


def select_only(o):
    prev = _sel[0]
    if prev is not None and prev is not o:
        try:
            prev.select_set(False)
        except Exception:
            pass
    if o is not None:
        try:
            o.select_set(True)
        except Exception:
            pass
        main_vl.objects.active = o
    _sel[0] = o


def smart_uv_new_layer(o):
    """Add UV layer UV_NAME to the object's (already unique) mesh and Smart UV Project."""
    me = o.data
    if UV_NAME in me.uv_layers:
        me.uv_layers.remove(me.uv_layers[UV_NAME])
    lay = me.uv_layers.new(name=UV_NAME)
    me.uv_layers.active = lay
    for l in me.uv_layers:
        l.active_render = (l.name == UV_NAME)
    select_only(o)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    # scale_to_bounds=True: default smart_project fits the longest side to 1.0 and keeps
    # the aspect ratio, so a 12 m x 1.8 m gable fills only 7.5% of its cell. Stretching
    # the (bake-only) UV layout to fill the cell uses the full cell resolution; the baked
    # pixels are sampled through the original shader coordinates, so only texel density
    # changes (normal maps reconstruct against the same bake UV basis).
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02,
                             scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    return me.uv_layers[UV_NAME]


def finalize_atlas_image(name, arr, srgb, filename, fmt, quality=None):
    h, w = int(arr.shape[0]), int(arr.shape[1])
    img = bpy.data.images.new(name, width=w, height=h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    flat = np.ascontiguousarray(arr, dtype=np.float32).ravel()
    img.pixels.foreach_set(flat)
    img.update()
    path = os.path.join(TMP_DIR, filename)
    img.filepath_raw = path
    img.file_format = fmt
    if fmt == "JPEG":
        img.save(filepath=path, quality=int(quality or 92))
    else:
        img.save(filepath=path)
    img.pack()
    return img, os.path.getsize(path)


# ============================================================ atlas planning
def mesh_area(me, cache):
    key = me.name
    if key in cache:
        return cache[key]
    a = float(sum(p.area for p in me.polygons))
    cache[key] = a
    return a


def cell_size(o, area_cache):
    sc = o.matrix_world.to_scale()
    s = (abs(sc[0]) + abs(sc[1]) + abs(sc[2])) / 3.0
    a = mesh_area(o.data, area_cache) * s * s
    px = int(round(math.sqrt(max(a, 1e-6)) * PX_PER_M))
    px = max(CELL_MIN, min(CELL_MAX, px))
    px = ((px + 3) // 4) * 4
    return px


def next_pow2(v):
    p = 1
    while p < v:
        p *= 2
    return p


def shelf_pack(cells, width, pad=ATLAS_PAD):
    """cells: list of (key, size). Rows packed from y=0 upward. Returns placements."""
    order = sorted(cells, key=lambda c: (-c[1], c[0]))
    x = pad
    y = pad
    row_h = 0
    used_w = 0
    places = []
    for key, sz in order:
        if x + sz + pad > width and x > pad:
            x = pad
            y += row_h + pad
            row_h = 0
        places.append((key, x, y, sz))
        x += sz + pad
        used_w = max(used_w, x)
        row_h = max(row_h, sz)
    used_h = y + row_h + pad
    return used_w, used_h, places


def plan_atlas(cells):
    """Same rules as s38_budget_probe.py (area48, 64 px/m) so dims match budget64."""
    area = sum(sz * sz for _, sz in cells)
    w_need = max(sz for _, sz in cells)
    w_guess = next_pow2(max(w_need + 8, int(math.ceil(math.sqrt(area * 1.15)))))
    best = None
    for width in sorted(set([w_guess, next_pow2(w_guess), max(w_need + 8, w_guess // 2)])):
        if width < w_need + 4 or width > 4096:
            continue
        uw, uh, places = shelf_pack(cells, width, pad=ATLAS_PAD)
        aw = next_pow2(uw)
        ah = next_pow2(uh)
        cost = aw * ah
        if best is None or cost < best[0]:
            best = (cost, aw, ah, places)
    if best is None:
        raise RuntimeError("plan_atlas failed (max cell %d)" % w_need)
    return best[1], best[2], best[3]


def remap_all_uv(me, uv_name, x, y, cw, ch, aw, ah):
    uvl = me.uv_layers[uv_name]
    n = len(uvl.data)
    uvs = np.empty(n * 2, dtype=np.float32)
    uvl.data.foreach_get("uv", uvs)
    uvs = uvs.reshape(n, 2)
    uvs[:, 0] = (x + uvs[:, 0] * cw) / aw
    uvs[:, 1] = (y + uvs[:, 1] * ch) / ah
    uvl.data.foreach_set("uv", uvs.ravel())


def remap_slot_uv(me, uv_name, slot_idx, x, y, cw, ch, aw, ah):
    uvl = me.uv_layers[uv_name]
    n = len(uvl.data)
    if n == 0:
        return
    uvs = np.empty(n * 2, dtype=np.float32)
    uvl.data.foreach_get("uv", uvs)
    uvs = uvs.reshape(n, 2)
    npoly = len(me.polygons)
    mi = np.empty(npoly, dtype=np.int32)
    me.polygons.foreach_get("material_index", mi)
    lt = np.empty(npoly, dtype=np.int32)
    me.polygons.foreach_get("loop_total", lt)
    loop_poly = np.repeat(np.arange(npoly, dtype=np.int32), lt)
    if loop_poly.shape[0] != n:
        # fallback: Python walk
        mi_list = list(mi)
        mask = np.zeros(n, dtype=bool)
        off = 0
        for pi in range(npoly):
            if mi_list[pi] == slot_idx:
                mask[off:off + int(lt[pi])] = True
            off += int(lt[pi])
    else:
        mask = (mi[loop_poly] == slot_idx)
    if not mask.any():
        return
    sel = uvs[mask]
    sel[:, 0] = (x + sel[:, 0] * cw) / aw
    sel[:, 1] = (y + sel[:, 1] * ch) / ah
    uvs[mask] = sel
    uvl.data.foreach_set("uv", uvs.ravel())


# ============================================================ collect pairs + plans
log("blend", bpy.data.filepath)
log("scene objects", len(scene.objects), "main vl", main_vl.name)

proc_names = sorted(m.name for m in bpy.data.materials if is_proc_mat(m))
proc_set = set(proc_names)
mat_pairs = {}
unique_objs = {}
pair_total = 0
for o in scene.objects:
    if o.type != "MESH" or not export_visible(o):
        continue
    for si, s in enumerate(o.material_slots):
        if s.material and s.material.name in proc_set:
            mat_pairs.setdefault(s.material.name, []).append((o, si))
            unique_objs[o.name] = o
            pair_total += 1
for mname in mat_pairs:
    mat_pairs[mname].sort(key=lambda p: (p[0].name, p[1]))
log("proc mats", len(proc_names), "| mats with visible objs", len(mat_pairs),
    "| pairs", pair_total, "| unique objs", len(unique_objs))

# smoke limits
MAX_MATS = int(os.environ.get("S38_MAX_MATS", "0") or "0")
MAX_PAIRS = int(os.environ.get("S38_MAX_PAIRS_PER_MAT", "0") or "0")
mat_order = sorted(mat_pairs.keys(), key=lambda k: (-len(mat_pairs[k]), k))
if os.environ.get("S38_SKIP_PROC", "") == "1":
    mat_order = []
    unique_objs = {}
    pair_total = 0
    log("skip proc materials (S38_SKIP_PROC=1)")
if MAX_MATS or MAX_PAIRS:
    if MAX_MATS:
        mat_order = mat_order[:MAX_MATS]
    if MAX_PAIRS:
        for k in list(mat_order):
            mat_pairs[k] = mat_pairs[k][:MAX_PAIRS]
    unique_objs = {}
    for k in mat_order:
        for (o, si) in mat_pairs[k]:
            unique_objs[o.name] = o
    pair_total = sum(len(mat_pairs[k]) for k in mat_order)
    log("SMOKE limits mats=%d pairs=%d objs=%d" % (len(mat_order), pair_total, len(unique_objs)))

# budget comparison (read-only reference from step 2)
budget_map = {}
try:
    bp = os.path.join(os.environ.get("TEMP", "/tmp"), "s38_budget64.json")
    if os.path.exists(bp):
        with open(bp, encoding="utf-8") as fh:
            bj = json.load(fh)
        budget_map = bj.get("report", {}).get("area48", {})
        log("budget64 reference loaded", len(budget_map))
except Exception as exc:
    log("budget load warn", exc)

area_cache = {}
PLANS = {}
mismatch = []
tot_content_px = 0
tot_atlas_px = 0
for mname in mat_order:
    cells = []
    for (o, si) in mat_pairs[mname]:
        cells.append(((o.name, si), cell_size(o, area_cache)))
    aw, ah, places = plan_atlas(cells)
    PLANS[mname] = {"aw": aw, "ah": ah, "places": places,
                    "cells": {k: sz for (k, sz) in cells},
                    "place_map": {k: (x, y, sz) for (k, x, y, sz) in places}}
    tot_content_px += sum(sz * sz for (_, sz) in cells)
    tot_atlas_px += aw * ah
    b = budget_map.get(mname)
    if b and b.get("atlas") and [aw, ah] != list(b.get("atlas")):
        mismatch.append([mname, [aw, ah], b.get("atlas")])
log("PLANS", len(PLANS), "content_px", tot_content_px, "atlas_px", tot_atlas_px,
    "budget_mismatch", len(mismatch), mismatch[:6])
log("PLANS elapsed %.1fs" % (time.time() - T_START))


# ============================================================ wall
def bake_wall():
    t0 = time.time()
    deselect_all_main()
    wall_mat = bpy.data.materials.get(WALL_MAT)
    if wall_mat is None:
        log("WALL material missing", WALL_MAT)
        return None
    objs = [o for o in scene.objects if o.type == "MESH" and export_visible(o)
            and any(s.material == wall_mat for s in o.material_slots)]
    log("wall objects", len(objs), [o.name for o in objs])
    if not objs:
        return None
    W = RES_WALL_BC
    W2 = RES_WALL_OTHER
    pad_bc = 2
    cw_bc = (W - (WALL_COLS + 1) * pad_bc) // WALL_COLS
    ch_bc = (W - (WALL_ROWS + 1) * pad_bc) // WALL_ROWS
    # 2048 atlases share the exact same normalised grid: half offset, half cell
    pad2 = pad_bc // 2
    cw2 = cw_bc // 2
    ch2 = ch_bc // 2
    ratio_ok = (abs(cw_bc / float(W) - cw2 / float(W2)) < 1e-12
                and abs(ch_bc / float(W) - ch2 / float(W2)) < 1e-12
                and abs(pad_bc / float(W) - pad2 / float(W2)) < 1e-12)
    log("wall grid bc %dx%d cell=%dx%d pad=%d | other cell=%dx%d pad=%d | ratio_ok=%s" % (
        W, W, cw_bc, ch_bc, pad_bc, cw2, ch2, pad2, ratio_ok))
    if not ratio_ok:
        raise RuntimeError("wall atlas grid ratio mismatch")

    atlas_bc = np.zeros((W, W, 4), np.float32)
    atlas_bc[..., 3] = 1.0
    atlas_orm = np.zeros((W2, W2, 4), np.float32)
    atlas_orm[..., 0] = 1.0
    atlas_orm[..., 3] = 1.0
    atlas_nrm = np.zeros((W2, W2, 4), np.float32)
    atlas_nrm[..., 0] = 1.0
    atlas_nrm[..., 1] = 1.0
    atlas_nrm[..., 2] = 0.5
    atlas_nrm[..., 3] = 1.0

    entries = []
    for i, o in enumerate(objs):
        orig_uv = active_render_uv_name(o)
        o.data = o.data.copy()
        me = o.data
        smart_uv_new_layer(o)
        col = i % WALL_COLS
        row = i // WALL_COLS
        xb = pad_bc + col * (cw_bc + pad_bc)
        yb = pad_bc + row * (ch_bc + pad_bc)
        x2 = pad2 + col * (cw2 + pad2)
        y2 = pad2 + row * (ch2 + pad2)
        mc, tex = make_uv_aware_bake_mat(wall_mat, orig_uv, "wall%d" % i)
        for s in o.material_slots:
            if s.material == wall_mat:
                s.material = mc
        scr_bc = get_scratch(cw_bc, ch_bc, True)
        scr_r = get_scratch(cw2, ch2, False)
        scr_n = get_scratch(cw2, ch2, False)
        bake_scene.collection.objects.link(o)
        try:
            prep_bake_scene_obj(o)
            t_b = time.time()
            bake_pass(o, "DIFFUSE", scr_bc, tex, 6)
            bc_arr = read_rgba(scr_bc, cw_bc, ch_bc)
            bake_pass(o, "ROUGHNESS", scr_r, tex, 4)
            r_arr = read_rgba(scr_r, cw2, ch2)
            bake_pass(o, "NORMAL", scr_n, tex, 4)
            n_arr = read_rgba(scr_n, cw2, ch2)
            t_b = time.time() - t_b
        finally:
            try:
                o.select_set(False)
            except Exception:
                pass
            try:
                bake_scene.collection.objects.unlink(o)
            except Exception:
                pass
        atlas_bc[yb:yb + ch_bc, xb:xb + cw_bc] = bc_arr
        atlas_orm[y2:y2 + ch2, x2:x2 + cw2, 1] = r_arr[..., 0]
        atlas_nrm[y2:y2 + ch2, x2:x2 + cw2] = n_arr
        remap_all_uv(me, UV_NAME, xb, yb, cw_bc, ch_bc, W, W)
        entries.append((o, mc))
        log("wall %d/%d %s orig_uv=%s bake=%.2fs elapsed=%.1fs" % (
            i + 1, len(objs), o.name, orig_uv, t_b, time.time() - t0))

    img_bc, sz_bc = finalize_atlas_image("S38_wall_bc", atlas_bc, True, "S38_wall_bc.jpg", "JPEG", quality=92)
    del atlas_bc
    img_orm, sz_orm = finalize_atlas_image("S38_wall_orm", atlas_orm, False, "S38_wall_orm.png", "PNG")
    del atlas_orm
    img_nrm, sz_nrm = finalize_atlas_image("S38_wall_normal", atlas_nrm, False, "S38_wall_normal.png", "PNG")
    del atlas_nrm
    baked = make_pbr(WALL_MAT + "_BAKED", bc=img_bc, orm=img_orm, normal=img_nrm, metallic=0.0)
    for (o, mc) in entries:
        for s in o.material_slots:
            if s.material == mc:
                s.material = baked
        try:
            bpy.data.materials.remove(mc)
        except Exception:
            pass
        me = o.data
        for l in list(me.uv_layers):
            if l.name != UV_NAME:
                me.uv_layers.remove(l)
        lay = me.uv_layers[UV_NAME]
        me.uv_layers.active = lay
        for l in me.uv_layers:
            l.active_render = (l.name == UV_NAME)
    dt = time.time() - t0
    log("WALL DONE objs=%d atlas_bc=%dx%d atlas_other=%dx%d files bc=%d orm=%d nrm=%d elapsed=%.1fs" % (
        len(entries), W, W, W2, W2, sz_bc, sz_orm, sz_nrm, dt))
    return {"objs": len(entries), "atlas_bc": [W, W], "atlas_other": [W2, W2],
            "files_bytes": {"bc": sz_bc, "orm": sz_orm, "normal": sz_nrm},
            "elapsed_s": round(dt, 1)}


# ============================================================ floor
def bake_floor():
    t0 = time.time()
    deselect_all_main()
    floor_mat = bpy.data.materials.get(FLOOR_MAT)
    if floor_mat is None:
        log("FLOOR material missing", FLOOR_MAT)
        return None
    objs = [o for o in scene.objects if o.type == "MESH" and export_visible(o)
            and any(s.material == floor_mat for s in o.material_slots)]
    log("floor objects", len(objs), [o.name for o in objs])
    if not objs:
        return None
    src_img = None
    for nd in floor_mat.node_tree.nodes:
        if nd.type == "TEX_IMAGE" and nd.image is not None:
            src_img = nd.image
            break
    log("floor source image", src_img.name if src_img else None)
    W, H = RES_FLOOR_N_W, RES_FLOOR_N_H
    pad = 2
    cols = len(objs)
    cw = (W - (cols + 1) * pad) // cols
    ch = H - 2 * pad
    log("floor normal grid %dx%d cols=%d cell=%dx%d pad=%d" % (W, H, cols, cw, ch, pad))
    atlas = np.zeros((H, W, 4), np.float32)
    atlas[..., 0] = 1.0
    atlas[..., 1] = 1.0
    atlas[..., 2] = 0.5
    atlas[..., 3] = 1.0
    entries = []
    for i, o in enumerate(objs):
        o.data = o.data.copy()
        me = o.data
        select_only(o)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        sc = o.matrix_world.to_scale()
        log("floor transform_apply %s -> scale %s" % (o.name, [round(float(v), 5) for v in sc]))
        orig_uv = active_render_uv_name(o)
        smart_uv_new_layer(o)
        x = pad + i * (cw + pad)
        y = pad
        mc, tex = make_uv_aware_bake_mat(floor_mat, orig_uv, "floor%d" % i)
        for s in o.material_slots:
            if s.material == floor_mat:
                s.material = mc
        scr_n = get_scratch(cw, ch, False)
        bake_scene.collection.objects.link(o)
        try:
            prep_bake_scene_obj(o)
            t_b = time.time()
            bake_pass(o, "NORMAL", scr_n, tex, 8)
            n_arr = read_rgba(scr_n, cw, ch)
            t_b = time.time() - t_b
        finally:
            try:
                o.select_set(False)
            except Exception:
                pass
            try:
                bake_scene.collection.objects.unlink(o)
            except Exception:
                pass
        atlas[y:y + ch, x:x + cw] = n_arr
        remap_all_uv(me, UV_NAME, x, y, cw, ch, W, H)
        entries.append((o, mc))
        log("floor %d/%d %s orig_uv=%s bake=%.2fs" % (i + 1, len(objs), o.name, orig_uv, t_b))

    img_n, sz_n = finalize_atlas_image("S38_floor_normal", atlas, False, "S38_floor_normal.png", "PNG")
    del atlas
    if src_img is not None:
        try:
            if not src_img.packed_file:
                src_img.pack()
        except Exception as exc:
            log("floor image pack warn", exc)
    baked = make_pbr(FLOOR_MAT + "_BAKED", bc=src_img, bc_uv="UV_WORLD",
                     normal=img_n, rough_const=0.3, metallic=0.0)
    for (o, mc) in entries:
        for s in o.material_slots:
            if s.material == mc:
                s.material = baked
        try:
            bpy.data.materials.remove(mc)
        except Exception:
            pass
        me = o.data
        # S38_BAKE must stay the active_render layer: the normal texture has no explicit
        # UVMap node; UV_WORLD stays as index 0 for the base colour texture.
        lay = me.uv_layers[UV_NAME]
        me.uv_layers.active = lay
        for l in me.uv_layers:
            l.active_render = (l.name == UV_NAME)
    dt = time.time() - t0
    log("FLOOR DONE objs=%d normal=%dx%d file=%d elapsed=%.1fs" % (len(entries), W, H, sz_n, dt))
    return {"objs": len(entries), "normal_atlas": [W, H], "files_bytes": {"normal": sz_n},
            "source_image": src_img.name if src_img else None, "elapsed_s": round(dt, 1)}


stage_skip_wallfloor = os.environ.get("S38_SKIP_WALLFLOOR", "") == "1"
wall_info = None
floor_info = None
if not stage_skip_wallfloor:
    try:
        wall_info = bake_wall()
    except Exception:
        log("WALL FAILED", traceback.format_exc())
    try:
        floor_info = bake_floor()
    except Exception:
        log("FLOOR FAILED", traceback.format_exc())
else:
    log("skip wall/floor (S38_SKIP_WALLFLOOR=1)")


# ============================================================ UV prep (procedural objects)
deselect_all_main()
t_uv0 = time.time()
objs_sorted = sorted(unique_objs.values(), key=lambda o: o.name)
uv_fail = []
for ui, o in enumerate(objs_sorted):
    try:
        o.data = o.data.copy()
        smart_uv_new_layer(o)
    except Exception as exc:
        uv_fail.append({"obj": o.name, "error": repr(exc), "tb": traceback.format_exc()})
        log("UV FAIL", o.name, repr(exc))
    if (ui + 1) % 25 == 0 or ui + 1 == len(objs_sorted):
        el = time.time() - t_uv0
        log("UV %d/%d %s elapsed=%.1fs (%.2fs/obj)" % (
            ui + 1, len(objs_sorted), o.name, el, el / float(ui + 1)))
t_uv = time.time() - t_uv0
log("UV DONE %d objs %.1fs fails=%d" % (len(objs_sorted), t_uv, len(uv_fail)))


# ============================================================ bake object builder
def make_bake_object(o, slot_idx, mc):
    """Single-material temp bake object: mesh copy (+ face culling by slot when the
    object has multiple material slots), object copy keeps the BEVEL modifier chain."""
    me_src = o.data
    me_tmp = me_src.copy()
    if len(o.material_slots) > 1:
        bm = bmesh.new()
        try:
            bm.from_mesh(me_tmp)
            kill = [f for f in bm.faces if f.material_index != slot_idx]
            if kill:
                bmesh.ops.delete(bm, geom=kill, context="FACES")
            bm.to_mesh(me_tmp)
        finally:
            bm.free()
    me_tmp.materials.clear()
    me_tmp.materials.append(mc)
    npoly = len(me_tmp.polygons)
    if npoly:
        me_tmp.polygons.foreach_set("material_index", np.zeros(npoly, dtype=np.int32))
    me_tmp.update()
    if UV_NAME in me_tmp.uv_layers:
        lay = me_tmp.uv_layers[UV_NAME]
        me_tmp.uv_layers.active = lay
        for l in me_tmp.uv_layers:
            l.active_render = (l.name == UV_NAME)
    bob = o.copy()
    bob.data = me_tmp
    try:
        bob.animation_data_clear()
    except Exception:
        pass
    for c in list(bob.constraints):
        try:
            bob.constraints.remove(c)
        except Exception:
            pass
    try:
        bob.parent = None
        bob.matrix_parent_inverse = Matrix.Identity(4)
        bob.delta_location = (0.0, 0.0, 0.0)
        bob.delta_rotation_euler = (0.0, 0.0, 0.0)
        bob.delta_scale = (1.0, 1.0, 1.0)
        bob.matrix_world = o.matrix_world.copy()
    except Exception:
        pass
    for s in bob.material_slots:
        s.material = mc
    try:
        bob.hide_viewport = False
        bob.hide_render = False
    except Exception:
        pass
    return bob, me_tmp


# ============================================================ procedural materials
mat_rows = []
failures = []
t_bake_all = 0.0
for mi, mname in enumerate(mat_order):
    t_mat = time.time()
    mat = bpy.data.materials.get(mname)
    plan = PLANS[mname]
    aw, ah = plan["aw"], plan["ah"]
    place_map = plan["place_map"]
    pairs = mat_pairs[mname]
    if mat is None:
        failures.append({"stage": "material", "mat": mname, "error": "material missing"})
        continue

    # per-material constants from the ORIGINAL principled shader (audit: all unlinked)
    metallic = 0.0
    emis_col = None
    emis_str = 0.0
    bsdf = principled_of(mat)
    if bsdf is not None:
        sm = bsdf.inputs.get("Metallic")
        if sm is not None and not sm.is_linked:
            metallic = max(0.0, min(1.0, float(sm.default_value)))
        sec = bsdf.inputs.get("Emission Color")
        ses = bsdf.inputs.get("Emission Strength")
        if sec is not None and not sec.is_linked:
            emis_col = tuple(float(x) for x in sec.default_value[:3])
        if ses is not None and not ses.is_linked:
            emis_str = float(ses.default_value)

    atlas_bc = np.zeros((ah, aw, 4), np.float32)
    atlas_bc[..., 3] = 1.0
    atlas_orm = np.zeros((ah, aw, 4), np.float32)
    atlas_orm[..., 0] = 1.0
    atlas_orm[..., 2] = metallic
    atlas_orm[..., 3] = 1.0
    atlas_nrm = np.zeros((ah, aw, 4), np.float32)
    atlas_nrm[..., 0] = 0.5
    atlas_nrm[..., 1] = 0.5
    atlas_nrm[..., 2] = 1.0
    atlas_nrm[..., 3] = 1.0

    mc, tex_node = make_proc_bake_mat(mat)
    mat_fails = 0
    for pi, (o, si) in enumerate(pairs):
        key = (o.name, si)
        x, y, sz = place_map[key]
        t_pair = time.time()
        bob = None
        me_tmp = None
        bake_t = 0.0
        try:
            bob, me_tmp = make_bake_object(o, si, mc)
            scr_bc = get_scratch(sz, sz, True)
            scr_r = get_scratch(sz, sz, False)
            scr_n = get_scratch(sz, sz, False)
            bake_scene.collection.objects.link(bob)
            try:
                prep_bake_scene_obj(bob)
                t_b = time.time()
                bake_pass(bob, "DIFFUSE", scr_bc, tex_node, BAKE_MARGIN)
                bc_arr = read_rgba(scr_bc, sz, sz)
                bake_pass(bob, "ROUGHNESS", scr_r, tex_node, BAKE_MARGIN)
                r_arr = read_rgba(scr_r, sz, sz)
                bake_pass(bob, "NORMAL", scr_n, tex_node, BAKE_MARGIN)
                n_arr = read_rgba(scr_n, sz, sz)
                bake_t = time.time() - t_b
            finally:
                try:
                    bob.select_set(False)
                except Exception:
                    pass
                try:
                    bake_scene.collection.objects.unlink(bob)
                except Exception:
                    pass
            atlas_bc[y:y + sz, x:x + sz] = bc_arr
            atlas_orm[y:y + sz, x:x + sz, 1] = r_arr[..., 0]
            atlas_nrm[y:y + sz, x:x + sz] = n_arr
            me = o.data
            if len(o.material_slots) > 1:
                remap_slot_uv(me, UV_NAME, si, x, y, sz, sz, aw, ah)
            else:
                remap_all_uv(me, UV_NAME, x, y, sz, sz, aw, ah)
        except Exception as exc:
            mat_fails += 1
            failures.append({"stage": "pair", "mat": mname, "obj": o.name, "slot": si,
                             "error": repr(exc), "tb": traceback.format_exc()})
            log("PAIR FAIL", mname, o.name, si, repr(exc))
        finally:
            if bob is not None:
                try:
                    bpy.data.objects.remove(bob, do_unlink=True)
                except Exception:
                    pass
            if me_tmp is not None:
                try:
                    bpy.data.meshes.remove(me_tmp)
                except Exception:
                    pass
        if (pi + 1) % 10 == 0 or pi + 1 == len(pairs):
            log("PAIR %d/%d mat[%d/%d] %s obj=%s slot=%d cell=%d bake=%.2fs pair=%.2fs mat_elapsed=%.1fs" % (
                pi + 1, len(pairs), mi + 1, len(mat_order), mname, o.name, si, sz,
                bake_t, time.time() - t_pair, time.time() - t_mat))

    # atlas stats before save
    bc_nz = float((atlas_bc[..., :3].sum(axis=2) > 0.01).mean())
    bc_mean = float(atlas_bc[..., :3].mean())
    orm_g_mean = float(atlas_orm[..., 1].mean())
    nrm_z_mean = float(atlas_nrm[..., 2].mean())

    t_save = time.time()
    img_bc, sz_bc = finalize_atlas_image("S38_m%03d_bc" % mi, atlas_bc, True, "S38_m%03d_bc.jpg" % mi, "JPEG", quality=92)
    img_orm, sz_orm = finalize_atlas_image("S38_m%03d_orm" % mi, atlas_orm, False, "S38_m%03d_orm.png" % mi, "PNG")
    img_nrm, sz_nrm = finalize_atlas_image("S38_m%03d_nrm" % mi, atlas_nrm, False, "S38_m%03d_nrm.png" % mi, "PNG")
    del atlas_bc, atlas_orm, atlas_nrm
    t_save = time.time() - t_save

    baked = make_pbr(mname + "_BAKED", bc=img_bc, orm=img_orm, normal=img_nrm,
                     metallic=metallic, emission_color=emis_col, emission_strength=emis_str)
    for (o, si) in pairs:
        try:
            o.material_slots[si].material = baked
        except Exception as exc:
            failures.append({"stage": "assign", "mat": mname, "obj": o.name, "slot": si,
                             "error": repr(exc)})
    try:
        bpy.data.materials.remove(mc)
    except Exception:
        pass
    cells = plan["cells"]
    row = {
        "idx": mi, "mat": mname, "pairs": len(pairs), "failed": mat_fails,
        "atlas": [aw, ah], "atlas_px": aw * ah,
        "cell_min": min(cells.values()), "cell_max": max(cells.values()),
        "metallic": round(metallic, 4),
        "emission": [list(emis_col), emis_str] if (emis_str and emis_str > 0) else None,
        "files_bytes": {"bc": sz_bc, "orm": sz_orm, "normal": sz_nrm},
        "bc_nonblack_frac": round(bc_nz, 4), "bc_mean": round(bc_mean, 4),
        "orm_g_mean": round(orm_g_mean, 4), "nrm_z_mean": round(nrm_z_mean, 4),
        "save_s": round(t_save, 2), "elapsed_s": round(time.time() - t_mat, 1),
    }
    mat_rows.append(row)
    t_bake_all += row["elapsed_s"]
    log("MAT DONE [%d/%d] %s pairs=%d atlas=%dx%d files=%.1fKB cell=%d..%d metallic=%.2f bc_mean=%.3f nz=%.3f orm_g=%.3f save=%.2fs elapsed=%.1fs" % (
        mi + 1, len(mat_order), mname, len(pairs), aw, ah,
        (sz_bc + sz_orm + sz_nrm) / 1024.0, row["cell_min"], row["cell_max"],
        metallic, bc_mean, bc_nz, orm_g_mean, t_save, row["elapsed_s"]))
    log("PROGRESS mats %d/%d pairs_total=%d elapsed=%.1fs" % (
        mi + 1, len(mat_order), pair_total, time.time() - T_START))

log("PROC BAKING DONE mats=%d pairs=%d elapsed=%.1fs failures=%d" % (
    len(mat_rows), pair_total, t_bake_all, len(failures)))


# ============================================================ cleanup temp objects
for img in list(_scratch.values()):
    try:
        bpy.data.images.remove(img)
    except Exception:
        pass
_scratch.clear()
try:
    bpy.data.scenes.remove(bake_scene)
except Exception as exc:
    log("bake_scene remove warn", exc)
deselect_all_main()
try:
    main_vl.objects.active = None
except Exception:
    pass
log("cleanup done (temp scene + scratch images removed); images=%d materials=%d" % (
    len(bpy.data.images), len(bpy.data.materials)))


# ============================================================ v2 residual + export
skip_export = os.environ.get("S38_SKIP_EXPORT", "") == "1"
v2_globals = None
export_info = {}
t_v2 = 0.0
t_export = 0.0
v2_log = ""
if not skip_export:
    v2path = os.path.join(SCRIPT_DIR, "export_v46_clean_v2.py")
    try:
        src = open(v2path, encoding="utf-8").read()
        cut = src.index("\nbake_procedural()\n")
        v2_globals = {"__file__": v2path, "__name__": "s38v2"}
        exec(compile(src[:cut], v2path, "exec"), v2_globals)
        t0 = time.time()
        v2_globals["bake_procedural"]()
        t_v2 = time.time() - t0
        log("v2 bake_procedural done %.2fs tex_factors=%s" % (t_v2, v2_globals.get("TEX_FACTORS")))
    except Exception:
        log("v2 bake_procedural FAILED", traceback.format_exc())
        failures.append({"stage": "v2", "error": "see log"})

    script = os.path.join(SCRIPT_DIR, "export_v43_glb.py")
    t0 = time.time()
    try:
        runpy.run_path(script, run_name="__main__")
    except Exception:
        log("export FAILED", traceback.format_exc())
        failures.append({"stage": "export", "error": "see log"})
    t_export = time.time() - t0
    if v2_globals is not None and os.path.exists(OUT_PATH):
        try:
            v2_globals["patch_glb_basecolor"](OUT_PATH, v2_globals["TEX_FACTORS"])
        except Exception:
            log("patch_glb_basecolor FAILED", traceback.format_exc())
    if os.path.exists(OUT_PATH):
        export_info = {"path": OUT_PATH, "bytes": os.path.getsize(OUT_PATH),
                       "export_s": round(t_export, 1)}
        log("EXPORT DONE %.1fs -> %s %d bytes" % (t_export, OUT_PATH, export_info["bytes"]))
    else:
        log("EXPORT produced no file at", OUT_PATH)
else:
    log("skip v2/export (S38_SKIP_EXPORT=1)")

sha256 = None
if os.path.exists(OUT_PATH) and not skip_export:
    try:
        h = hashlib.sha256()
        with open(OUT_PATH, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        sha256 = h.hexdigest()
    except Exception as exc:
        log("sha256 warn", exc)

elapsed = round(time.time() - T_START, 1)
report = {
    "script": os.path.abspath(__file__),
    "blend": bpy.data.filepath,
    "out": OUT_PATH,
    "out_bytes": export_info.get("bytes"),
    "out_sha256": sha256,
    "tmp_dir": TMP_DIR,
    "config": {"px_per_m": PX_PER_M, "cell_min": CELL_MIN, "cell_max": CELL_MAX,
               "atlas_pad": ATLAS_PAD, "bake_margin": BAKE_MARGIN, "uv_name": UV_NAME,
               "smoke_max_mats": MAX_MATS, "smoke_max_pairs": MAX_PAIRS,
               "skip_wallfloor": stage_skip_wallfloor, "skip_export": skip_export},
    "counts": {"proc_mats_all": len(proc_names), "mats_processed": len(mat_rows),
               "pairs_processed": pair_total, "objs_uv": len(objs_sorted),
               "uv_fail": len(uv_fail), "failures": len(failures),
               "content_px": tot_content_px, "atlas_px_per_map": tot_atlas_px},
    "packing_budget_mismatch": mismatch,
    "timings_s": {"uv": round(t_uv, 1), "proc_bake_total": round(t_bake_all, 1),
                  "v2": round(t_v2, 2), "export": round(t_export, 1),
                  "total": elapsed},
    "wall": wall_info,
    "floor": floor_info,
    "budget_compare_note": "packing_budget_mismatch compares atlas dims with %TEMP%\\s38_budget64.json report.area48",
    "materials": mat_rows,
    "failures": failures,
    "uv_fail": uv_fail,
}
try:
    with open(REPORT_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1, default=str)
    log("REPORT", REPORT_PATH)
except Exception as exc:
    log("report write warn", exc)
log("ALL DONE %.1fs -> %s (%s bytes)" % (elapsed, OUT_PATH, export_info.get("bytes")))
