# -*- coding: utf-8 -*-
# Render the floor process-pipe area (before/after). Stage from scripts/_pipe_stage.txt
import bpy, os, math, traceback
from mathutils import Vector

ROOT = r'C:\dev\chizhouxueyuan25jike2ban2\models'
o_dir = os.path.join(ROOT, 'preview', 'pipe_route')
stage_file = os.path.join(ROOT, 'scripts', '_pipe_stage.txt')
out = []
try:
    tag = 'before'
    if os.path.exists(stage_file):
        t = open(stage_file, 'r').read().strip()
        if t:
            tag = t
    if not os.path.isdir(o_dir):
        os.makedirs(o_dir)

    sc = bpy.context.scene
    prev_engine = sc.render.engine
    prev_x, prev_y = sc.render.resolution_x, sc.render.resolution_y
    prev_pct = sc.render.resolution_percentage
    prev_fp = sc.render.filepath
    prev_fmt = sc.render.image_settings.file_format
    prev_cam = sc.camera
    try:
        prev_taa = sc.eevee.taa_render_samples
    except Exception:
        prev_taa = None

    try:
        bpy.ops.screen.animation_cancel(restore_frame=False)
    except Exception:
        pass
    prev_frame = sc.frame_current
    sc.frame_set(1)

    cam_data = bpy.data.cameras.new('__pipe_cam')
    cam = bpy.data.objects.new('__pipe_cam', cam_data)
    sc.collection.objects.link(cam)

    shots = [
        ('A_overview', (9.2, -5.3, 4.4), (-1.2, 0.4, 0.30), 17.0),
        ('B_west', (2.2, -2.2, 1.55), (-4.9, 0.6, 0.45), 24.0),
        ('C_close', (1.6, -4.4, 0.85), (-1.6, -2.4, 0.30), 30.0),
    ]

    sc.render.engine = 'BLENDER_EEVEE'
    try:
        sc.eevee.taa_render_samples = 64
    except Exception:
        pass
    sc.render.resolution_x = 1600
    sc.render.resolution_y = 900
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.camera = cam

    for (name, pos, tgt, lens) in shots:
        cam.location = Vector(pos)
        cam_data.lens = lens
        d = Vector(tgt) - Vector(pos)
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        fp = os.path.join(o_dir, 'plumbing_%s_%s.png' % (tag, name))
        sc.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        out.append('WROTE ' + fp)

    # restore
    sc.render.engine = prev_engine
    sc.render.resolution_x = prev_x
    sc.render.resolution_y = prev_y
    sc.render.resolution_percentage = prev_pct
    sc.render.filepath = prev_fp
    sc.render.image_settings.file_format = prev_fmt
    sc.camera = prev_cam
    if prev_taa is not None:
        try:
            sc.eevee.taa_render_samples = prev_taa
        except Exception:
            pass
    sc.frame_set(prev_frame)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data)
    out.append('STAGE=%s DONE' % tag)
except Exception:
    out.append('ERROR ' + traceback.format_exc())
print('\n'.join(out))
