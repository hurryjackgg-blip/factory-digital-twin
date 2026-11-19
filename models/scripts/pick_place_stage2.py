# -*- coding: utf-8 -*-
"""阶段 2：在取件/放件姿态下放临时工件，渲染近景判断干涉与观感。
只读（临时物体渲染后删除，关节归零）。
"""
import bpy
import os
import json
import math
import bmesh
from mathutils import Vector, Quaternion

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\robot_pickplace\pp_stage2"
os.makedirs(OUT, exist_ok=True)
VL = bpy.context.view_layer
scene = bpy.context.scene

J1 = bpy.data.objects.get("CHX3_J1_AZIMUTH")
J2 = bpy.data.objects.get("CHX3_J2_BOOM")
J3 = bpy.data.objects.get("CHX3_J3_FOREARM")
WR = bpy.data.objects.get("CHX3_J6_WRIST")
A2 = Vector(tuple(J2["joint_axis"])).normalized()
A3 = Vector(tuple(J3["joint_axis"])).normalized()
O1 = J1.matrix_world.translation.copy()
O2 = J2.matrix_world.translation.copy()
O3 = J3.matrix_world.translation.copy()
xs = []; ys = []; zs = []
for d in WR.children_recursive:
    if d.type == "MESH" and d.data and d.name.startswith("CHK-3"):
        mw = d.matrix_world
        for v in d.data.vertices:
            p = mw @ v.co
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
E0 = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))
L1 = (O3 - O2).length
L2 = (E0 - O3).length
u0 = Vector((A2.y, -A2.x, 0.0)).normalized()
w0 = Vector((0, 0, 1))
base_az = math.atan2(u0.y, u0.x)
th1_0 = math.atan2((O3 - O2).dot(w0), (O3 - O2).dot(u0))
th2_0 = math.atan2((E0 - O3).dot(w0), (E0 - O3).dot(u0))
LOC_E = WR.matrix_world.inverted() @ E0

PICK = Vector((-9.196, -2.174, 1.02))
PLACE = Vector((-9.88, 1.67, 1.06))


def ik(P):
    pv = Vector((P.x - O1.x, P.y - O1.y, 0.0))
    tgt_az = math.atan2(pv.y, pv.x)
    j1 = tgt_az - base_az
    o2rel = O2 - O1
    c, s = math.cos(j1), math.sin(j1)
    O2p = O1 + Vector((c * o2rel.x - s * o2rel.y, s * o2rel.x + c * o2rel.y, o2rel.z))
    u = Vector((math.cos(tgt_az), math.sin(tgt_az), 0.0))
    d = P - O2p
    Dd = math.hypot(d.dot(u), d.dot(w0))
    Dd = min(Dd, L1 + L2 - 1e-4)
    inner = math.acos(max(-1.0, min(1.0, (L1 * L1 + L2 * L2 - Dd * Dd) / (2 * L1 * L2))))
    alpha = math.acos(max(-1.0, min(1.0, (L1 * L1 + Dd * Dd - L2 * L2) / (2 * L1 * Dd))))
    aim = math.atan2(d.dot(w0), d.dot(u))
    th1 = aim + alpha
    th2 = th1 - (math.pi - inner)
    return (j1, -(th1 - th1_0), (th2 - th1) - (th2_0 - th1_0))


def apply(j):
    J1.rotation_quaternion = Quaternion((0, 0, 1), j[0])
    J2.rotation_quaternion = Quaternion(A2, j[1])
    J3.rotation_quaternion = Quaternion(A3, j[2])
    VL.update()


def mat(rgb):
    m = bpy.data.materials.get("PP_PART_MAT")
    if m is None:
        m = bpy.data.materials.new("PP_PART_MAT")
        m.use_nodes = True
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                n.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
                n.inputs["Roughness"].default_value = 0.4
                n.inputs["Metallic"].default_value = 0.1
    m.diffuse_color = (rgb[0], rgb[1], rgb[2], 1.0)
    return m


temps = []
me = bpy.data.meshes.new("PP_PART")
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28,
                      radius1=0.09, radius2=0.09, depth=0.26)
bm.to_mesh(me)
me.materials.append(mat((0.62, 0.34, 0.10)))
part = bpy.data.objects.new("PP_PART", me)
scene.collection.objects.link(part)
temps.append(part)


def add_cam(loc, look, lens):
    cd = bpy.data.cameras.new("PP_CAM")
    cam = bpy.data.objects.new("PP_CAM", cd)
    scene.collection.objects.link(cam)
    cd.lens = lens
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    temps.append(cam)
    return cam


old_cam = scene.camera
old_engine = scene.render.engine
old_res = (scene.render.resolution_x, scene.render.resolution_y,
           scene.render.resolution_percentage)
old_fp = scene.render.filepath
try:
    bpy.ops.screen.animation_cancel(restore_frame=False)
except Exception:
    pass
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.resolution_x = 1400
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.display.shading.light = 'STUDIO'
scene.display.shading.color_type = 'MATERIAL'
scene.display.shading.show_shadows = True
scene.display.shading.show_cavity = True

# ---- 取件姿态 ----
apply(ik(PICK))
part.location = PICK
for name, loc, look, lens in [
        ("s1_pick_close", (-8.05, -2.75, 2.05), (-9.25, -2.15, 1.05), 50),
        ("s2_pick_above", (-9.2, -2.2, 3.1), (-9.25, -2.18, 1.05), 50)]:
    cam = add_cam(loc, look, lens)
    scene.camera = cam
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)

# ---- 放件姿态 ----
apply(ik(PLACE))
part.location = PLACE
for name, loc, look, lens in [
        ("s3_place_close", (-8.5, 0.2, 2.1), (-9.92, 1.62, 1.10), 50),
        ("s4_place_front", (-9.9, -0.4, 1.5), (-9.9, 1.7, 1.05), 50),
        ("s5_place_iso", (-11.6, 0.6, 2.6), (-9.9, 1.5, 1.05), 45),
        ("s6_wide", (-6.9, -4.3, 3.6), (-9.7, -0.2, 1.2), 30)]:
    cam = add_cam(loc, look, lens)
    scene.camera = cam
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)

apply((0, 0, 0))
scene.camera = old_cam
scene.render.engine = old_engine
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
scene.render.filepath = old_fp
for o in temps:
    d = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if isinstance(d, bpy.types.Mesh):
        bpy.data.meshes.remove(d)
    elif isinstance(d, bpy.types.Camera):
        bpy.data.cameras.remove(d)
print(json.dumps({"ok": True}))
