"""Import the GLB, run fix_gltf_import_anim.py on it, then prove motion by evaluating
matrix_world on a few frames (no action re-assignment tricks: only what the fix does)."""
import bpy
import importlib.util
import json
import os

GLB = r"C:\dev\chizhouxueyuan25jike2ban2\models\gltf\完整厂房_连续工艺联动1_机械臂取放_全流程_v43.glb"
FIX = r"C:\dev\chizhouxueyuan25jike2ban2\models\scripts\fix_gltf_import_anim.py"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

def motion_snapshot(frames):
    sc = bpy.context.scene
    names = ["RIG_YAW", "RIG_SHOULDER", "RIG_ELBOW", "RIG_C_YAW", "RIG_C_ELBOW",
             "Workpiece \u00b7 \u6599\u76d8\u4ef6 009-R10C05", "GATE_Blade", "DOOR_Pivot",
             "Flow_horizontal_return_1"]
    out = {}
    for f in frames:
        sc.frame_set(f)
        bpy.context.view_layer.update()
        snap = {}
        for n in names:
            o = bpy.data.objects.get(n)
            if o is None:
                continue
            m = o.matrix_world
            snap[n] = [round(m[i][j], 5) for i in range(4) for j in range(4)]
        out[f] = snap
    return out

before = motion_snapshot([1, 120])

spec = importlib.util.spec_from_file_location("fixmod", FIX)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

after = motion_snapshot([1, 120])

def deltas(snap):
    res = {}
    for n in snap[1]:
        a = snap[1][n]
        b = snap[120][n]
        res[n] = round(max(abs(x - y) for x, y in zip(a, b)), 5)
    return res

report = {
    "muted_before": sum(1 for o in bpy.data.objects if o.animation_data
                        for t in o.animation_data.nla_tracks if t.mute),
    "muted_after": sum(1 for o in bpy.data.objects if o.animation_data
                       for t in o.animation_data.nla_tracks if t.mute),
    "delta_before_fix": deltas(before),
    "delta_after_fix": deltas(after),
    "frame_range_after": [bpy.context.scene.frame_start, bpy.context.scene.frame_end],
    "fps_after": bpy.context.scene.render.fps,
}
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_verify_fix_result.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=1)
print("WROTE", path)
