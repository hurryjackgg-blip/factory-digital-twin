"""S37 prototype: bake wall + floor procedural materials to texture maps (Cycles, headless,
never saves the .blend), then export a temp GLB through export_v43_glb.py.

Scope of this prototype: only the 7 visible wall objects + 2 floor objects.
All other materials keep the S36 behaviour (v2 constant folding via export_v46_clean_v2).
Goal: verify the bake pipeline, timings and render parity against the .blend.

Usage:
  blender.exe -b <v46.blend> --python s37_bake_export.py -- <out.glb> <tmpdir>
"""
import bpy
import os
import sys
import time
import math
import runpy
import numpy as np

t_start = time.time()
argv = sys.argv[sys.argv.index("--") + 1:]
out_path = os.path.abspath(argv[0])
tmp_dir = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(os.environ.get("TEMP", "/tmp"), "s37_baketmp")
os.makedirs(tmp_dir, exist_ok=True)
os.environ["V43_STRIP_HALL"] = "0"
os.environ["V43_INCLUDE_HIDDEN"] = "0"

WALL_MAT = "厂房 · 墙面_贴图"
FLOOR_MAT = "厂房 · 车间地面_贴图"
RES_WALL_BC = 4096
RES_WALL_OTHER = 2048
RES_FLOOR_N_W = 4096
RES_FLOOR_N_H = 2048
WALL_COLS, WALL_ROWS = 3, 3

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 1
try:
    scene.cycles.use_denoising = False
except Exception:
    pass


LOG_PATH = os.environ.get("S37_BAKE_LOG", "")


def log(*a):
    s = " ".join(str(x) for x in a)
    print("[s37]", s, flush=True)
    if LOG_PATH:
        with open(LOG_PATH, "a", encoding="utf-8") as fh:
            fh.write("[s37] %s\n" % s)


def export_visible(o):
    try:
        return o.visible_get() and not o.hide_render
    except Exception:
        return False


def active_render_uv_name(obj):
    for l in obj.data.uv_layers:
        if l.active_render:
            return l.name
    return obj.data.uv_layers[0].name


def ensure_bake_uv(obj, name="S37_BAKE"):
    me = obj.data
    if name in me.uv_layers:
        me.uv_layers.remove(me.uv_layers[name])
    lay = me.uv_layers.new(name=name)
    me.uv_layers.active = lay
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    return lay


def place_cell(lay, col, row, cols, rows, pad=0.01):
    su = 1.0 / cols
    sv = 1.0 / rows
    inner_u = (1.0 - 2 * pad) * su
    inner_v = (1.0 - 2 * pad) * sv
    for i in range(len(lay.data)):
        u, v = lay.data[i].uv
        lay.data[i].uv = (col * su + pad * su + u * inner_u, row * sv + pad * sv + v * inner_v)


def set_active_uv(obj, name):
    me = obj.data
    lay = me.uv_layers[name]
    me.uv_layers.active = lay
    for l in me.uv_layers:
        l.active_render = (l.name == name)


def new_img(name, w, h, srgb):
    img = bpy.data.images.new(name, width=w, height=h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    return img


def save_img(img, filename):
    path = os.path.join(tmp_dir, filename)
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    img.pack()
    log("saved", path, os.path.getsize(path), "bytes")
    return path


def copy_mat_for_bake(mat, uv_name, target_img, tag):
    mc = mat.copy()
    mc.name = mat.name + "_S37BAKE_" + tag
    nt = mc.node_tree
    uvn = nt.nodes.new("ShaderNodeUVMap")
    uvn.uv_map = uv_name
    uvn.name = "S37_UV"
    for l in list(nt.links):
        if l.from_node.type == "TEX_COORD" and l.from_socket.name == "UV":
            to_socket = l.to_socket
            nt.links.remove(l)
            nt.links.new(uvn.outputs["UV"], to_socket)
    for nd in nt.nodes:
        if nd.type == "TEX_IMAGE" and not nd.inputs["Vector"].is_linked:
            nt.links.new(uvn.outputs["UV"], nd.inputs["Vector"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.name = "S37_TARGET"
    tex.image = target_img
    for n in nt.nodes:
        n.select = False
    tex.select = True
    nt.nodes.active = tex
    return mc


def assign_material(obj, mat):
    for slot in obj.material_slots:
        slot.material = mat


def bake_objects(entries, kind, target_img, margin=12):
    """entries: list of (obj, material_copy). Bakes all objects in one operator call
    into target_img (same active image datablock, disjoint atlas cells)."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj, mc in entries:
        tex = mc.node_tree.nodes["S37_TARGET"]
        tex.image = target_img
        for n in mc.node_tree.nodes:
            n.select = False
        tex.select = True
        mc.node_tree.nodes.active = tex
        obj.select_set(True)
    bpy.context.view_layer.objects.active = entries[0][0]
    t0 = time.time()
    kw = dict(margin=margin, use_clear=True)
    if kind == "DIFFUSE":
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, **kw)
    elif kind == "ROUGHNESS":
        bpy.ops.object.bake(type="ROUGHNESS", **kw)
    elif kind == "NORMAL":
        bpy.ops.object.bake(type="NORMAL", **kw)
    log("bake", kind, "objects=%d" % len(entries), "%.1fs" % (time.time() - t0))


def make_pbr(name, bc=None, orm=None, normal=None, bc_uv=None, rough_const=None, metallic=0.0, normal_strength=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = 0.5 if rough_const is None else rough_const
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


# ------------------------------------------------------------------ walls
def apply_transforms(obj):
    """Apply rotation+scale into mesh data (world position unchanged) so Cycles bake
    and the exported/imported tangent basis agree for non-uniformly scaled objects."""
    me = obj.data
    if me.users > 1:
        obj.data = me.copy()
        me = obj.data
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)


def bake_wall():
    wall_mat = bpy.data.materials[WALL_MAT]
    reuse = os.environ.get("S37_REUSE_WALL", "") == "1"
    if reuse:
        objs = [o for o in scene.objects if o.type == "MESH" and export_visible(o)
                and any(s.material == wall_mat for s in o.material_slots)]
        log("wall reuse", len(objs), [o.name for o in objs])
        bc = bpy.data.images.load(os.path.join(tmp_dir, "s37_wall_bc.png"))
        bc.colorspace_settings.name = "sRGB"
        rimg = bpy.data.images.load(os.path.join(tmp_dir, "s37_wall_orm.png"))
        rimg.colorspace_settings.name = "Non-Color"
        nimg = bpy.data.images.load(os.path.join(tmp_dir, "s37_wall_normal.png"))
        nimg.colorspace_settings.name = "Non-Color"
        for i, o in enumerate(objs):
            lay = ensure_bake_uv(o)
            place_cell(lay, i % WALL_COLS, i // WALL_COLS, WALL_COLS, WALL_ROWS)
            set_active_uv(o, "S37_BAKE")
        nm = make_pbr("厂房 · 墙面_贴图_BAKED", bc=bc, orm=rimg, normal=nimg, metallic=0.0)
        for o in objs:
            assign_material(o, nm)
        return len(objs)
    objs = [o for o in scene.objects if o.type == "MESH" and export_visible(o)
            and any(s.material == wall_mat for s in o.material_slots)]
    log("wall objects", len(objs), [o.name for o in objs])
    bc = new_img("S37_wall_bc", RES_WALL_BC, RES_WALL_BC, True)
    rimg = new_img("S37_wall_orm", RES_WALL_OTHER, RES_WALL_OTHER, False)
    nimg = new_img("S37_wall_normal", RES_WALL_OTHER, RES_WALL_OTHER, False)
    entries = []
    for i, o in enumerate(objs):
        orig_uv = active_render_uv_name(o)
        lay = ensure_bake_uv(o)
        place_cell(lay, i % WALL_COLS, i // WALL_COLS, WALL_COLS, WALL_ROWS)
        mc = copy_mat_for_bake(wall_mat, orig_uv, bc, "wall%d" % i)
        assign_material(o, mc)
        set_active_uv(o, "S37_BAKE")
        entries.append((o, mc))
    bake_objects(entries, "DIFFUSE", bc)
    bake_objects(entries, "ROUGHNESS", rimg)
    bake_objects(entries, "NORMAL", nimg)
    # roughness -> ORM (R=1, G=roughness, B=0)
    arr = np.empty(RES_WALL_OTHER * RES_WALL_OTHER * 4, dtype=np.float32)
    rimg.pixels.foreach_get(arr)
    arr = arr.reshape(-1, 4)
    r = arr[:, 0].copy()
    arr[:, 0] = 1.0
    arr[:, 1] = r
    arr[:, 2] = 0.0
    arr[:, 3] = 1.0
    rimg.pixels.foreach_set(arr.ravel())
    rimg.update()
    save_img(bc, "s37_wall_bc.png")
    save_img(rimg, "s37_wall_orm.png")
    save_img(nimg, "s37_wall_normal.png")
    nm = make_pbr("厂房 · 墙面_贴图_BAKED", bc=bc, orm=rimg, normal=nimg, metallic=0.0)
    for o in objs:
        assign_material(o, nm)
    for o, mc in entries:
        try:
            bpy.data.materials.remove(mc)
        except Exception:
            pass
    return len(objs)


# ------------------------------------------------------------------ floor
def bake_floor():
    floor_mat = bpy.data.materials[FLOOR_MAT]
    objs = [o for o in scene.objects if o.type == "MESH" and export_visible(o)
            and any(s.material == floor_mat for s in o.material_slots)]
    log("floor objects", len(objs), [o.name for o in objs])
    # find original floor color image
    src_img = None
    for nd in floor_mat.node_tree.nodes:
        if nd.type == "TEX_IMAGE" and nd.image is not None:
            src_img = nd.image
            break
    log("floor source image", src_img.name if src_img else None)
    nimg = new_img("S37_floor_normal", RES_FLOOR_N_W, RES_FLOOR_N_H, False)
    entries = []
    for i, o in enumerate(objs):
        orig_uv = active_render_uv_name(o)
        apply_transforms(o)
        lay = ensure_bake_uv(o)
        place_cell(lay, i, 0, 2, 1)
        mc = copy_mat_for_bake(floor_mat, orig_uv, nimg, "floor%d" % i)
        assign_material(o, mc)
        set_active_uv(o, "S37_BAKE")
        entries.append((o, mc))
    bake_objects(entries, "NORMAL", nimg, margin=8)
    save_img(nimg, "s37_floor_normal.png")
    if src_img is not None:
        # ensure original texture is packed into glb (it is external on disk)
        try:
            if not src_img.packed_file:
                src_img.pack()
        except Exception as e:
            log("floor image pack warn", e)
    nm = make_pbr("厂房 · 车间地面_贴图_BAKED", bc=src_img, bc_uv="UV_WORLD",
                  normal=nimg, rough_const=0.3, metallic=0.0)
    for o in objs:
        assign_material(o, nm)
    for o, mc in entries:
        try:
            bpy.data.materials.remove(mc)
        except Exception:
            pass
    return len(objs)


nw = bake_wall()
nf = bake_floor()
log("wall/floor baked", nw, nf, "elapsed %.1fs" % (time.time() - t_start))

# ------------------------------------------------------------------ rest materials: S36 v2 constant folding
v2path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "export_v46_clean_v2.py")
src = open(v2path, encoding="utf-8").read()
cut = src.index("\nbake_procedural()\n")
g = {"__file__": v2path, "__name__": "s37v2"}
exec(compile(src[:cut], v2path, "exec"), g)
g["bake_procedural"]()
log("v2 bake_procedural done, elapsed %.1fs" % (time.time() - t_start))

# ------------------------------------------------------------------ export
script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "export_v43_glb.py")
runpy.run_path(script, run_name="__main__")
if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1:
    g["patch_glb_basecolor"](out_path, g["TEX_FACTORS"])
log("ALL DONE %.1fs ->" % (time.time() - t_start), out_path, os.path.getsize(out_path) if os.path.exists(out_path) else -1)
