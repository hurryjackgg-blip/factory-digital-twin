import bpy, sys, os
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
mode, src, outdir, prefix = argv[0], argv[1], argv[2], argv[3]
if mode == "glb":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
scene = bpy.context.scene
try:
    scene.render.engine = "BLENDER_EEVEE"
except Exception as e:
    print("engine err", e)
scene.render.resolution_x = 1280
scene.render.resolution_y = 860
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
except Exception as e:
    print("view err", e)
w = bpy.data.worlds.new("S38W")
scene.world = w
w.use_nodes = True
nt = w.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld")
bg = nt.nodes.new("ShaderNodeBackground")
env = nt.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(r"D:\Blender\5.2\datafiles\studiolights\world\forest.exr")
nt.links.new(env.outputs["Color"], bg.inputs["Color"])
nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
bg.inputs["Strength"].default_value = 1.0
try:
    scene.frame_set(331)
except Exception:
    pass
os.makedirs(outdir, exist_ok=True)
cd = bpy.data.cameras.new("S38Cam")
co = bpy.data.objects.new("S38Cam", cd)
scene.collection.objects.link(co)


def look_at(cam, target):
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()


def shot_scene_cam(name):
    c = bpy.data.objects.get(name)
    if not c:
        print("MISSING_CAM", name, flush=True)
        return
    scene.camera = c
    try:
        scene.frame_set(331)
    except Exception:
        pass
    scene.render.filepath = os.path.join(outdir, prefix + "_" + name + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name, flush=True)


def shot(loc, target, tag, lens):
    cd.lens = lens
    co.location = Vector(loc)
    look_at(co, Vector(target))
    scene.camera = co
    scene.render.filepath = os.path.join(outdir, prefix + "_" + tag + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", tag, flush=True)


for cname in ("U_CAM", "WIDE_CAM"):
    shot_scene_cam(cname)

CUSTOM = [
    ("WALL_CLOSE", (-15, -4.2, 1.3), (-15, -6.0, 1.0), 35),
    ("FLOOR_CLOSE", (-15, -4.2, 1.3), (-14.3, -2.2, 0.0), 35),
    ("INT_WIDE", (-19, -4.0, 2.2), (-2, 1.0, 1.0), 35),
    ("LOADER_CLOSE", (-6.5, -5.2, 2.3), (-3.6, -2.5, 1.2), 32),
    ("VISION_CLOSE", (6.0, 0.4, 3.4), (5.9, 3.3, 1.6), 28),
    ("ROBOT_CLOSE", (2.8, -0.4, 2.0), (0.1, 2.3, 1.1), 30),
    ("AC_CLOSE", (24.2, -2.0, 2.5), (21.2, -4.75, 2.5), 20),
    ("CAM_CLOSE", (11.8, -9.0, 4.3), (12.85, -6.19, 3.66), 50),
]
for tag, loc, tgt, lens in CUSTOM:
    shot(loc, tgt, tag, lens)
print("RENDER_DONE", prefix, flush=True)