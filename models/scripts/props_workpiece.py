# -*- coding: utf-8 -*-
"""PROPS_003 / machined workpiece — swap the two CAD motor parts (端盖 + 鳍片电机) and
their vacuum adapter plate on every carrier for the new golden machined flange part.

Layout contract kept intact:
  * the carrier roots (Workpiece_CAD_Template, Motor_Cycle, Motor_Buffer_0..3) are not
    moved or renamed, so Motor_Cycle's action and the pick/place targets still match
  * the new part is a single object per root, base sitting on the carrier top plate
    (local z = -0.009 compensates the 9 mm offset the old origin used)

The STL is authored in centimetres (8.499 x 7.5 x 8.499) -> scaled to a real
Ø85 x 75 mm part. Idempotent via root["props_workpiece_rev"]; old parts are archived,
not deleted. Never saves the .blend.
"""
import bpy
import math
import traceback
import mathutils

REV = 1
STL = r"C:\dev\chizhouxueyuan25jike2ban2\models\incoming\PROPS_001\WORKPIECE_001.stl"
MESH_NAME = "workpiece_machined_flange"
PART_NAME = "Workpiece · 机加工法兰件"
TARGET_D = 0.085          # target flange diameter (m)
MAT_NAME = "道具 · 金色机加工件"
CARRIER_TOP = {           # carrier root -> top surface z of its aluminium plate
    "Workpiece_CAD_Template": 0.000,
    "Motor_Cycle": 0.550,
    "Motor_Buffer_0": 0.744,
    "Motor_Buffer_1": 0.744,
    "Motor_Buffer_2": 0.744,
    "Motor_Buffer_3": 0.744,
}
ROOTS = ["Workpiece_CAD_Template", "Motor_Cycle",
         "Motor_Buffer_0", "Motor_Buffer_1", "Motor_Buffer_2", "Motor_Buffer_3"]
OLD_TOKENS = ("Workpiece · CAD", "真空取放适配盘", "适配盘紧固件")
ARCHIVE = "Archive | 旧道具（可删）"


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


def get_mat():
    m = bpy.data.materials.get(MAT_NAME)
    if m is None:
        m = bpy.data.materials.new(MAT_NAME)
        m.use_nodes = True
        bsdf = None
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                bsdf = n
                break
        bsdf.inputs['Base Color'].default_value = (0.72, 0.52, 0.16, 1.0)
        bsdf.inputs['Metallic'].default_value = 1.0
        bsdf.inputs['Roughness'].default_value = 0.30
        m.diffuse_color = (0.72, 0.52, 0.16, 1.0)
    return m


roots = [bpy.data.objects.get(r) for r in ROOTS]
if all(r is not None and r.get("props_workpiece_rev") == REV for r in roots):
    print("SKIP: workpiece already at rev", REV)
else:
    try:
        # ---------- wipe a previous attempt ----------
        for o in list(bpy.data.objects):
            if o.name.startswith(MESH_NAME):
                me = o.data
                bpy.data.objects.remove(o, do_unlink=True)
                if me is not None and me.users == 0:
                    bpy.data.meshes.remove(me)
        for rn in ROOTS:
            r = bpy.data.objects.get(rn)
            if r is None:
                raise RuntimeError("carrier root missing: " + rn)
            for ch in list(r.children):
                if PART_NAME in ch.name:
                    bpy.data.objects.remove(ch, do_unlink=True)
        for me in list(bpy.data.meshes):
            if me.users == 0 and me.name.startswith("workpiece"):
                bpy.data.meshes.remove(me)
        bpy.context.view_layer.update()

        # ---------- import + orient + scale ----------
        before = set(bpy.data.objects.keys())
        try:
            bpy.ops.wm.stl_import(filepath=STL)
        except AttributeError:
            bpy.ops.import_mesh.stl(filepath=STL)
        new_names = [n for n in bpy.data.objects.keys() if n not in before]
        src = [bpy.data.objects[n] for n in new_names if bpy.data.objects[n].type == 'MESH'][0]
        me = src.data
        # bake object matrix, stand the part up (STL y = height), convert cm -> m
        me.transform(src.matrix_world)
        me.transform(mathutils.Matrix.Rotation(math.radians(90.0), 4, 'X'))
        co = [v.co for v in me.vertices]
        mn = mathutils.Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
        mx = mathutils.Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
        diam = max(mx.x - mn.x, mx.y - mn.y)
        s = TARGET_D / diam
        me.transform(mathutils.Matrix.Diagonal((s, s, s, 1.0)))
        me.transform(mathutils.Matrix.Translation(
            (-(mn.x + mx.x) / 2 * s, -(mn.y + mx.y) / 2 * s, -mn.z * s)))
        me.name = MESH_NAME
        me.materials.clear()
        me.materials.append(get_mat())
        bpy.data.objects.remove(src, do_unlink=True)

        co = [v.co for v in me.vertices]
        mn = mathutils.Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
        mx = mathutils.Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
        print("part local bbox size=(%.4f, %.4f, %.4f) base z=%.4f verts=%d tris=%d"
              % (mx.x - mn.x, mx.y - mn.y, mx.z - mn.z, mn.z, len(me.vertices),
                 sum(len(p.vertices) - 2 for p in me.polygons)))

        # ---------- one object per carrier root, sharing the mesh ----------
        made = []
        for i, rn in enumerate(ROOTS):
            root = bpy.data.objects[rn]
            ob = bpy.data.objects.new(PART_NAME if i == 0 else "%s.%03d" % (PART_NAME, i), me)
            coll = root.users_collection[0] if root.users_collection else bpy.context.scene.collection
            coll.objects.link(ob)
            ob.parent = root
            ob.matrix_parent_inverse = mathutils.Matrix.Identity(4)
            ob.location = (0.0, 0.0, CARRIER_TOP[rn] - root.matrix_world.translation.z)
            ob.rotation_euler = (0, 0, 0)
            ob.scale = (1, 1, 1)
            ob["props_workpiece_rev"] = REV
            ob["Asset_Origin"] = ("爱给网 aigei.com《金色机加工件4 Golden machined part 4》25.stl，"
                                  "2026-11-19 下载；原单位 cm，按 Ø%.0f mm 归一" % (TARGET_D * 1000))
            made.append((ob.name, round(ob.location.z, 4)))

            # archive the old CAD parts under this root
            for ch in list(root.children):
                if ch is ob:
                    continue
                if any(t in ch.name for t in OLD_TOKENS):
                    archive_object(ch)
            root["props_workpiece_rev"] = REV
            root["Workpiece_Note"] = "旧 CAD 电机件已归档，改为单个金色机加工法兰件"

        print("instances:", made)
        print("mesh users:", me.users)

        # ---------- world z sanity ----------
        root = bpy.data.objects["Motor_Cycle"]
        top = max((root.matrix_world @ v.co).z for v in me.vertices) + 0.0
        base = min((root.matrix_world @ v.co).z for v in me.vertices)
        print("Motor_Cycle part world base z=%.4f top z=%.4f (carrier top 0.550)" % (base, top))
        root2 = bpy.data.objects["Workpiece_CAD_Template"]
        print("template part world base z=%.4f" % min((root2.matrix_world @ v.co).z for v in me.vertices))
    except Exception:
        print("FAILED:\n" + traceback.format_exc())

print("DONE_WORKPIECE_REV", REV)
