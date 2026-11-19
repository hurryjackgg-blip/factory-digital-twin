# -*- coding: utf-8 -*-
"""PROPS_001 / trash bin — replace the 6-poly box bin with the new 240 L wheeled bin.

rev 3:
  * bake the glTF y-up rotation into the mesh before normalising (rev2 fix kept)
  * link root/mesh only into "Hall | 仓储备件与检修" (no double membership)
  * archive the loose preview copy the user had dropped outside the west wall
Idempotent via root["props_rev"]; reversible via the un-linked "Archive | 旧道具（可删）"
collection. Never saves the .blend, never exports GLB.
"""
import bpy
import math
import mathutils

REV = 4
GLB = r"C:\dev\chizhouxueyuan25jike2ban2\models\incoming\PROPS_001\TRASH_BIN_001.glb"
ROOT_NAME = "TRASH_BIN_001"
TARGET_H = 1.07
POS = (-11.15, -3.45, 0.020)
YAW_DEG = 0.0
TARGET_COLL = "Hall | 仓储备件与检修"
ARCHIVE = "Archive | 旧道具（可删）"


def get_archive():
    coll = bpy.data.collections.get(ARCHIVE)
    if coll is None:
        coll = bpy.data.collections.new(ARCHIVE)   # deliberately not linked to the scene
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
        c.objects.unlink(o)
    coll.objects.link(o)
    return o.name


root = bpy.data.objects.get(ROOT_NAME)
if root is not None and root.get("props_rev") == REV:
    print("SKIP: already at rev", REV)
else:
    # ---- wipe previous attempt ----
    for nm in ("trash_bin_body", ROOT_NAME):
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            me = ob.data if ob.type == 'MESH' else None
            bpy.data.objects.remove(ob, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
    for me in list(bpy.data.meshes):
        if me.users == 0 and me.name.startswith(("trash_bin_body", "model_0")):
            bpy.data.meshes.remove(me)
    for im in list(bpy.data.images):
        if im.users == 0 and "lambert1" in im.name:
            bpy.data.images.remove(im)
    for m in list(bpy.data.materials):
        if m.users == 0 and "垃圾桶" in m.name:
            bpy.data.materials.remove(m)

    bpy.context.view_layer.update()
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=GLB)
    new_names = [n for n in bpy.data.objects.keys() if n not in before]
    body = [bpy.data.objects[n] for n in new_names if bpy.data.objects[n].type == 'MESH'][0]
    for n in new_names:
        o = bpy.data.objects[n]
        if o.type != 'MESH':
            for ch in list(o.children):
                ch.parent = None
                ch.matrix_world = o.matrix_world @ ch.matrix_world
            bpy.data.objects.remove(o, do_unlink=True)

    # ---- bake glTF rotation into the mesh, then normalise ----
    mw = body.matrix_world.copy()
    body.parent = None
    body.matrix_world = mathutils.Matrix.Identity(4)
    body.data.transform(mw)

    co = [v.co for v in body.data.vertices]
    mn = mathutils.Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
    mx = mathutils.Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
    s = TARGET_H / (mx.z - mn.z)
    body.data.transform(mathutils.Matrix.Diagonal((s, s, s, 1.0)))
    body.data.transform(mathutils.Matrix.Translation(
        (-(mn.x + mx.x) / 2 * s, -(mn.y + mx.y) / 2 * s, -mn.z * s)))
    body.name = "trash_bin_body"
    body.data.name = "trash_bin_body"

    root = bpy.data.objects.new(ROOT_NAME, None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.3
    root.location = POS
    root.rotation_euler = (0.0, 0.0, math.radians(YAW_DEG))
    root["props_rev"] = REV
    root["Prop_Type"] = "trash_bin"
    root["Asset_Origin"] = ("爱给网 aigei.com《小垃圾桶垃圾分类》垃圾分类垃圾桶.glb（2026-11-19 下载）；"
                            "240 L 轮式分类桶，按真实高度 1.07 m 等比缩放")
    root["Source_File"] = "models/incoming/PROPS_001/TRASH_BIN_001.glb"
    root["Model_Height_m"] = TARGET_H
    root["Yaw_deg"] = YAW_DEG

    coll_t = bpy.data.collections.get(TARGET_COLL) or bpy.context.scene.collection
    # single membership: drop the import-time "Scene Collection" links first
    for o in (root, body):
        for c in list(o.users_collection):
            c.objects.unlink(o)
    coll_t.objects.link(root)
    coll_t.objects.link(body)
    body.parent = root
    body.matrix_parent_inverse = mathutils.Matrix.Identity(4)
    body.location = (0, 0, 0)
    body.rotation_euler = (0, 0, 0)
    body.scale = (1, 1, 1)
    for m in body.data.materials:
        if m:
            m.name = "道具 · 垃圾桶（贴图）"
    for img in bpy.data.images:
        if "lambert1" in img.name and img.source == 'FILE' and not img.packed_file:
            try:
                img.pack()
            except Exception as e:
                print("pack failed", img.name, e)

    # ---- archive leftovers: the rough box bin + the loose preview copy ----
    for nm in ("分类废料桶", "废料桶翻盖", "废料分类"):
        o = bpy.data.objects.get(nm)
        if o is not None:
            print("archived:", archive_object(o))
    stray = bpy.data.objects.get("model_0")
    if stray is not None and stray.type == 'MESH':
        print("archived stray preview copy:", archive_object(stray))

    bpy.context.view_layer.update()
    mn2 = mathutils.Vector((1e9,) * 3); mx2 = mathutils.Vector((-1e9,) * 3)
    for v in body.data.vertices:
        p = body.matrix_world @ v.co
        for i in range(3):
            mn2[i] = min(mn2[i], p[i]); mx2[i] = max(mx2[i], p[i])
    print("bin world bbox min=(%.3f, %.3f, %.3f) max=(%.3f, %.3f, %.3f) size=(%.3f, %.3f, %.3f)"
          % (mn2.x, mn2.y, mn2.z, mx2.x, mx2.y, mx2.z,
             mx2.x - mn2.x, mx2.y - mn2.y, mx2.z - mn2.z))
    print("polys:", len(body.data.polygons))
    print("collections:", [c.name for c in body.users_collection])
    print("imgs:", [(i.name, bool(i.packed_file)) for i in bpy.data.images if "lambert1" in i.name])
    print("clearance to drain grate (x=-10.75): %.3f m" % (-10.75 - mx2.x))

print("DONE_TRASH_BIN_REV", REV)

