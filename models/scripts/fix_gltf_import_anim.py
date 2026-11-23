"""
fix_gltf_import_anim.py -- make animation visible after importing the factory GLB.

Blender's glTF importer parks every imported animation in a *muted* NLA track, so the
scene looks frozen right after import. This script unmutes them, wires each object's
action back, and sets a sane frame range.

How to use
  1. Import the GLB (File > Import > glTF 2.0).
  2. Switch one editor to Scripting / Text Editor, open this file, press Run Script.
     (or: blender --background scene.blend --python fix_gltf_import_anim.py)
Repeatable: running it twice is harmless.

Pure ASCII on purpose (this machine's PowerShell/Blender console mangles non-ASCII).
"""
import bpy

FPS = 24
FRAME_START = 1
FRAME_END = 1900

sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start = FRAME_START
sc.frame_end = FRAME_END

unmuted = 0
assigned = 0
skipped = []

for obj in bpy.data.objects:
    ad = obj.animation_data
    if ad is None:
        continue

    # 1) unmute every NLA track (the importer mutes them all)
    for tr in ad.nla_tracks:
        if tr.mute:
            tr.mute = False
            unmuted += 1
        # strips must be able to evaluate
        for st in tr.strips:
            if st.mute:
                st.mute = False
                if st.action and st.action.use_fake_user is False:
                    st.action.use_fake_user = True

    # 2) if the object has no active action but exactly one track, mirror it into
    #    animation_data.action so the Action Editor / playback always shows it
    if ad.action is None and len(ad.nla_tracks) == 1:
        strip = ad.nla_tracks[0].strips[0] if len(ad.nla_tracks[0].strips) else None
        if strip is not None and strip.action is not None:
            ad.action = strip.action
            assigned += 1
    elif ad.action is not None:
        ad.action.use_fake_user = True
    else:
        skipped.append(obj.name)

# make sure actions survive a save even if no object points at them
for act in bpy.data.actions:
    act.use_fake_user = True

# report
total_tracks = sum(len(o.animation_data.nla_tracks) for o in bpy.data.objects
                   if o.animation_data)
muted_left = sum(1 for o in bpy.data.objects if o.animation_data
                 for t in o.animation_data.nla_tracks if t.mute)

print("=" * 62)
print("fix_gltf_import_anim: NLA tracks=%d, unmuted now=%d, muted left=%d"
      % (total_tracks, unmuted, muted_left))
print("  actions=%d, objects with animation_data=%d, actions re-assigned=%d"
      % (len(bpy.data.actions),
         sum(1 for o in bpy.data.objects if o.animation_data), assigned))
print("  scene: fps=%d frames=%d..%d" % (sc.render.fps, sc.frame_start, sc.frame_end))
if skipped:
    print("  objects with animation_data but no action/track: %s" % skipped[:10])

# quick proof that something actually moves
moved = []
for name in ("RIG_YAW", "RIG_SHOULDER", "RIG_C_YAW", "Workpiece \u00b7 \u6599\u76d8\u4ef6 009-R10C05"):
    obj = bpy.data.objects.get(name)
    if obj is None:
        continue
    sc.frame_set(1)
    bpy.context.view_layer.update()
    a = obj.matrix_world.copy()
    sc.frame_set(120)
    bpy.context.view_layer.update()
    b = obj.matrix_world.copy()
    d = max(abs(x - y) for x, y in zip(sum([list(r) for r in a], []), sum([list(r) for r in b], [])))
    moved.append((name, round(d, 4)))
if moved:
    print("  motion check (max matrix delta frame1 vs frame120):")
    for name, d in moved:
        print("    %-46s %.4f" % (name, d))
print("=" * 62)
