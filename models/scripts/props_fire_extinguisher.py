# -*- coding: utf-8 -*-
"""PROPS_002 / fire extinguisher — merge the imported CADNav model into two clean
meshes (body + small details), 6 materials, 4 linked instances on the old places, and
archive BOTH the old 20 rough cylinders and the raw import.

rev 4:
  * archives 灭火器筒体/肩盖/软管/提把/标签 (+ .001..003) — rev 1-3 silently left them
    in the scene, so the white label plate and black bracket showed through
  * decimate only the heavy body parts (>1500 tris); thin details keep their polys
    (a single collapse pass turned the handle linkage into torn fragments)
  * short body is decimated to ~20 k total, shared by 4 instances

Idempotent via root["props_rev"]; archived objects go to the un-linked
"Archive | 旧道具（可删）" collection. Never saves the .blend.
"""
import bpy
import bmesh
import math
import traceback
import mathutils

REV = 5
SRC_ROOT = "FIRE_EXTINGUISHER_CADNAV_001"
BODY_NAME = "extinguisher_body"
DETAIL_NAME = "extinguisher_detail"
INSTANCES = [
    ("FIRE_EXTINGUISHER_001", (-10.22, 5.20)),
    ("FIRE_EXTINGUISHER_002", (-9.78, 5.20)),
    ("FIRE_EXTINGUISHER_003", (7.78, 5.20)),
    ("FIRE_EXTINGUISHER_004", (8.22, 5.20)),
]
BASE_Z = 0.020
YAW_DEG = 180.0
TARGET_COLL = "Hall | 机电消防与照明"
ARCHIVE = "Archive | 旧道具（可删）"
HEAVY_TRIS = 1500
BODY_TARGET_TRIS = 14000
OLD_PREFIX = "灭火器"

PALETTE = {
    "红": ((0.62, 0.045, 0.035, 1.0), 0.25, 0.42),
    "白": ((0.86, 0.86, 0.84, 1.0), 0.05, 0.45),
    "卡其": ((0.72, 0.66, 0.42, 1.0), 0.20, 0.55),
    "黑": ((0.030, 0.030, 0.033, 1.0), 0.15, 0.55),
    "灰": ((0.35, 0.35, 0.36, 1.0), 0.60, 0.38),
    "黄绿": ((0.62, 0.72, 0.05, 1.0), 0.05, 0.50),
}


def classify(rgb):
    r, g, b = rgb[0], rgb[1], rgb[2]
    mx, mn = max(r, g, b), min(r, g, b)
    if mx < 0.08:
        return "黑"
    if mx - mn < 0.05:
        return "白" if mx > 0.75 else "灰"
    if r > 0.4 and g < 0.25 and b < 0.2:
        return "红"
    if g > 0.55 and r > 0.45 and b < 0.2:
        return "黄绿"
    if r > 0.55 and g > 0.5 and b > 0.3:
        return "卡其"
    return "灰"


def get_palette_material(key):
    name = "道具 · 灭火器%s" % key
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = None
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                bsdf = n
                break
        col, metal, rough = PALETTE[key]
        bsdf.inputs['Base Color'].default_value = col
        bsdf.inputs['Metallic'].default_value = metal
        bsdf.inputs['Roughness'].default_value = rough
        m.diffuse_color = col
    return m


def get_archive():
    coll = bpy.data.collections.get(ARCHIVE)
    if coll is None:
        coll = bpy.data.collections.new(ARCHIVE)
    return coll


def archive_object(o, tag="replace_props_2026-11-19"):
    coll = get_archive()
    if not o.name.startswith("OLD_"):
        o["OLD_original_collections"] = [c.name for c in o.users_collection]
        o["OLD_archived_at"] = tag
        o.name = "OLD_" + o.name
    o.hide_render = True
    o.hide_viewport = True
    for c in list(o.users_collection):
        if c != coll:
            c.objects.unlink(o)
    if o.name not in coll.objects:
        coll.objects.link(o)


def merge_group(objs, name, materials, dissolve_deg=None):
    """Merge objects into one mesh datablock, remapping material slots to `materials`."""
    bm = bmesh.new()
    for ob in objs:
        me = ob.data
        mw = ob.matrix_world
        idx_map = {}
        for i, m in enumerate(me.materials):
            if m is None:
                continue
            rgb = tuple(m.diffuse_color)
            if m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == 'BSDF_PRINCIPLED':
                        rgb = tuple(n.inputs['Base Color'].default_value)
                        break
            pm = get_palette_material(classify(rgb))
            if pm not in materials:
                materials.append(pm)
            idx_map[i] = materials.index(pm)
        vmap = [bm.verts.new(mw @ v.co) for v in me.vertices]
        bm.verts.ensure_lookup_table()
        for p in me.polygons:
            try:
                f = bm.faces.new([vmap[i] for i in p.vertices])
            except ValueError:
                continue
            f.material_index = idx_map.get(p.material_index, 0)
            f.smooth = p.use_smooth
    bm.normal_update()
    if dissolve_deg:
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(dissolve_deg),
                                 verts=bm.verts, edges=bm.edges)
        bm.normal_update()
    tris = sum(len(f.verts) - 2 for f in bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for pm in materials:
        me.materials.append(pm)
    print("%s: %d objects -> %d tris" % (name, len(objs), tris))
    return me, tris


done = all(bpy.data.objects.get(nm) is not None and bpy.data.objects.get(nm).get("props_rev") == REV
           for nm, _ in INSTANCES)
if done:
    print("SKIP: all instances at rev", REV)
else:
    try:
        # ---------- wipe previous attempt ----------
        for nm, _ in INSTANCES:
            o = bpy.data.objects.get(nm)
            if o is not None:
                for ch in list(o.children):
                    bpy.data.objects.remove(ch, do_unlink=True)
                bpy.data.objects.remove(o, do_unlink=True)
        for o in list(bpy.data.objects):
            if o.name.startswith(BODY_NAME) or o.name.startswith(DETAIL_NAME):
                me = o.data
                bpy.data.objects.remove(o, do_unlink=True)
                if me is not None and me.users == 0:
                    bpy.data.meshes.remove(me)
        for me in list(bpy.data.meshes):
            if me.users == 0 and me.name.startswith((BODY_NAME, DETAIL_NAME)):
                bpy.data.meshes.remove(me)
        bpy.context.view_layer.update()

        src = bpy.data.objects.get(SRC_ROOT) or bpy.data.objects.get("OLD_" + SRC_ROOT)
        if src is None:
            raise RuntimeError("source root missing: " + SRC_ROOT)
        src_meshes = [c for c in src.children_recursive if c.type == 'MESH']
        if not src_meshes:
            # the archive step un-parents everything, so fall back to the CADNav names
            src_meshes = [o for o in bpy.data.objects
                          if o.type == 'MESH' and 'Obj3d66' in o.name]
        if not src_meshes:
            raise RuntimeError("no source geometry found for " + SRC_ROOT)
        print("source meshes:", len(src_meshes))

        heavy = [m for m in src_meshes if len(m.data.polygons) > HEAVY_TRIS]
        light = [m for m in src_meshes if len(m.data.polygons) <= HEAVY_TRIS]
        print("heavy parts:", len(heavy), "light parts:", len(light))

        materials = []
        body_me, body_tris = merge_group(heavy, BODY_NAME, materials, dissolve_deg=3.0)
        detail_me, detail_tris = merge_group(light, DETAIL_NAME, materials, dissolve_deg=1.0)

        coll_t = bpy.data.collections.get(TARGET_COLL) or bpy.context.scene.collection
        body = bpy.data.objects.new(BODY_NAME, body_me)
        coll_t.objects.link(body)
        bpy.context.view_layer.update()

        # ---------- decimate the heavy body only ----------
        if body_tris > BODY_TARGET_TRIS:
            ratio = max(0.05, BODY_TARGET_TRIS / float(body_tris))
            mod = body.modifiers.new("dec", 'DECIMATE')
            mod.decimate_type = 'COLLAPSE'
            mod.ratio = ratio
            mod.use_collapse_triangulate = True
            try:
                with bpy.context.temp_override(object=body, active_object=body,
                                               selected_editable_objects=[body]):
                    bpy.ops.object.modifier_apply(modifier=mod.name)
                print("body decimated %.3f -> %d tris" % (
                    ratio, sum(len(p.vertices) - 2 for p in body.data.polygons)))
            except Exception as ex:
                print("modifier_apply failed:", ex)
                if mod.name in [m.name for m in body.modifiers]:
                    body.modifiers.remove(mod)

        # ---------- normalise both meshes together (base z=0, xy centred) ----------
        all_me = [body_me, detail_me]
        mn = mathutils.Vector((1e9,) * 3)
        mx = mathutils.Vector((-1e9,) * 3)
        for me in all_me:
            for v in me.vertices:
                for i in range(3):
                    mn[i] = min(mn[i], v.co[i])
                    mx[i] = max(mx[i], v.co[i])
        # export_normalise uses body's own bbox; use the merged bbox so both line up
        off = mathutils.Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
        for me in all_me:
            me.transform(mathutils.Matrix.Translation(off))
        for o in list(body.users_collection):
            o.objects.unlink(body)

        # ---------- instances ----------
        made = []
        for i, (nm, (x, y)) in enumerate(INSTANCES):
            root = bpy.data.objects.new(nm, None)
            root.empty_display_type = 'PLAIN_AXES'
            root.empty_display_size = 0.15
            root.location = (x, y, BASE_Z)
            root.rotation_euler = (0.0, 0.0, math.radians(YAW_DEG))
            root["props_rev"] = REV
            root["Prop_Type"] = "fire_extinguisher"
            root["Asset_Origin"] = ("CADNav 灭火器素材（原始导入对象已归档为 "
                                    "OLD_FIRE_EXTINGUISHER_CADNAV_001）")
            root["Note"] = "4 个实例共享 2 个 Mesh（罐体 14k + 细节 6.3k 面）；材质 40 -> 6"
            coll_t.objects.link(root)
            made.append(root.name)

            b = body if i == 0 else bpy.data.objects.new("%s.%03d" % (BODY_NAME, i), body_me)
            if i:
                b.name = "%s.%03d" % (BODY_NAME, i)
            d = bpy.data.objects.new("%s.%03d" % (DETAIL_NAME, i), detail_me)
            for ob in (b, d):
                coll_t.objects.link(ob)
                ob.parent = root
                ob.matrix_parent_inverse = mathutils.Matrix.Identity(4)
                ob.location = (0, 0, 0)
                ob.rotation_euler = (0, 0, 0)
                ob.scale = (1, 1, 1)
        print("body mesh users:", body_me.users, "detail mesh users:", detail_me.users)

        # ---------- archive old rough pieces + raw import ----------
        n_arc = 0
        for o in list(bpy.data.objects):
            if o.type == 'MESH' and o.name.startswith(OLD_PREFIX) and not o.name.startswith("OLD_"):
                archive_object(o)
                n_arc += 1
        for ob in src_meshes:
            archive_object(ob)
            n_arc += 1
        for o in list(src.children):
            if o.type != 'MESH':
                archive_object(o)
                n_arc += 1
        archive_object(src)
        n_arc += 1
        print("archived objects:", n_arc)

        bpy.context.view_layer.update()
        print("polys: body=%d detail=%d" % (
            len(body_me.polygons), len(detail_me.polygons)))
        print("materials:", [m.name for m in body_me.materials])
        print("instances:", made)
        mn2 = mathutils.Vector((1e9,) * 3); mx2 = mathutils.Vector((-1e9,) * 3)
        for v in body_me.vertices:
            p = body.matrix_world @ v.co
            for i in range(3):
                mn2[i] = min(mn2[i], p[i]); mx2[i] = max(mx2[i], p[i])
        print("body world bbox min=(%.3f, %.3f, %.3f) max=(%.3f, %.3f, %.3f)"
              % (mn2.x, mn2.y, mn2.z, mx2.x, mx2.y, mx2.z))
    except Exception:
        print("FAILED:\n" + traceback.format_exc())

print("DONE_EXTINGUISHER_REV", REV)
