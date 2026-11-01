# -*- coding: utf-8 -*-
"""整线演示 GLB 导出（带 DEMO 工件与动画），供查看器直接看效果。

在无头 Blender 中对活场景文件运行：
    blender.exe -b "D:\\blender-workspace\\工厂传送带2.blend" --python export_line001_demo_glb.py

与 export_line001_glb.py 的区别：
  * 不按 deviceCode 拆分，整线一个文件；
  * export_animations=True，保留 1~360 帧全部动画；
  * export_animation_mode="ACTIVE_ACTIONS"：所有 action 合并成 1 个 glTF
    animation。实测这样 Blender 重新导入后每个对象都拿到 active action，
    不依赖取消 NLA 静音即可直接播放（分开成 78 段时导入器会把它们全部
    放进 muted NLA，播放不动）；
  * 带 DEMO_CAMERA（9 段分镜相机动画）；
  * 排除灯、非分镜相机、隐藏件（carry_001 / DEMO_pusher_rod）。
契约用的 models/gltf/*.glb 不受影响。

可直接经 blender_bridge.py 在活场景（含未保存微调）里运行；会恢复帧号与选择。
"""
import bpy
import os
import json
import struct

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\LINE_001_demo.glb"
KEEP_CAMERA = "DEMO_CAMERA"
# 靠 hide_viewport/hide_render 关键帧控制显隐的演示件：glTF 不支持可见性动画，
# 导出时临时转成 scale 动画（隐藏帧 scale=0，显示帧 scale=1），导出后剥掉。
VIS_SCALE_OBJ = "carry_001"

scene = bpy.context.scene
prev_frame = scene.frame_current
prev_sel = [o for o in bpy.data.objects if o.select_get()]
prev_active = bpy.context.view_layer.objects.active
prev_fps = scene.render.fps
prev_fps_base = scene.render.fps_base
prev_start = scene.frame_start
prev_end = scene.frame_end
# 动画按 12 fps 建模；导出必须用同一帧率，否则时长会错（24 fps 会压成 15 秒）
scene.render.fps = 12
scene.render.fps_base = 1.0
scene.frame_start = 1
scene.frame_end = 360
scene.frame_set(1)

included = []
seen = set()


def collect(o):
    if o.name in seen:
        return
    if (o.hide_viewport or o.hide_render) and o.name != VIS_SCALE_OBJ:
        return
    if o.type == "LIGHT":
        return
    if o.type == "CAMERA" and o.name != KEEP_CAMERA:
        return
    seen.add(o.name)
    included.append(o)
    for c in o.children:
        collect(c)


_vis_state = None


def action_fcurves(a):
    """5.2 的 slotted action：a.fcurves 只覆盖当前 slot，必须再遍历 channelbags。"""
    out = []
    try:
        out = list(a.fcurves)
    except Exception:
        out = []
    seen_fc = set(fc.as_pointer() for fc in out)
    if hasattr(a, "layers"):
        for layer in a.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        if fc.as_pointer() not in seen_fc:
                            out.append(fc)
                            seen_fc.add(fc.as_pointer())
    return out


def enable_visibility_scale(o):
    """把 hide_render 关键帧转成等价的 scale 关键帧（临时，导出后删除）。

    返回本次新增的 scale fcurve 列表；没有 hide_render 通道时返回 None。
    同时临时取消隐藏，否则导出器构建节点树时会把该对象整个过滤掉。
    """
    global _vis_state
    ad = o.animation_data
    if not ad or not ad.action:
        return None
    a = ad.action
    fcs = action_fcurves(a)
    hide_fc = next((fc for fc in fcs if fc.data_path == "hide_render"), None)
    if hide_fc is None:
        return None

    # 记录插入前已有的 scale 通道，避免误删对象自带的 scale 动画
    before = set(fc.as_pointer() for fc in fcs if fc.data_path == "scale")
    for kp in hide_fc.keyframe_points:
        frame, hidden = kp.co[0], kp.co[1]
        o.scale = (0.0, 0.0, 0.0) if hidden > 0.5 else (1.0, 1.0, 1.0)
        o.keyframe_insert(data_path="scale", frame=frame)
    o.scale = (1.0, 1.0, 1.0)

    # 显隐必须是阶跃，否则关键帧之间会逐渐放大/缩小
    added = []
    for layer in a.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                if getattr(cb, "slot", None) != ad.action_slot:
                    continue
                for fc in cb.fcurves:
                    if fc.data_path != "scale" or fc.as_pointer() in before:
                        continue
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"
                    try:
                        fc.update()
                    except Exception:
                        pass
                    added.append(fc)

    muted = []
    for fc in fcs:
        if fc.data_path in ("hide_viewport", "hide_render"):
            fc.mute = True
            muted.append(fc)
    _vis_state = (o, (o.hide_viewport, o.hide_render), muted)
    o.hide_viewport = False
    o.hide_render = False
    return added


def disable_visibility_scale(o, added):
    """只删除本次插入的 scale fcurve，恢复对象 scale 与隐藏状态。"""
    global _vis_state
    removed = 0
    ad = o.animation_data
    if ad and ad.action:
        ptrs = set(fc.as_pointer() for fc in added)
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in list(cb.fcurves):
                        if fc.as_pointer() in ptrs:
                            cb.fcurves.remove(fc)
                            removed += 1
    if _vis_state is not None and _vis_state[0] is o:
        o.hide_viewport, o.hide_render = _vis_state[1]
        for fc in _vis_state[2]:
            fc.mute = False
        _vis_state = None
    o.scale = (1.0, 1.0, 1.0)
    return removed


HMI_BOX = "PACKER_001__detail_pk_hmi_box"
HMI_BASE = "PACKER_001__detail_pk_hmi_base"


def _make_box(name, center, size, mat, root, bevel=0.002):
    import bmesh
    from mathutils import Matrix
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    cx, cy, cz = center
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x = v.co.x * sx + cx
        v.co.y = v.co.y * sy + cy
        v.co.z = v.co.z * sz + cz
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel,
                    segments=2, affect="EDGES")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if mat:
        mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = root
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj["deviceCode"] = "PACKER_001"
    return obj


def ensure_hmi_box():
    """HMI 面板安装盒 + 底部托板。

    盒体：背面贴机柜结构 x=5.06，前面对接面板 x=5.145。
    托板：从机柜顶面 frame_seal（x≤5.055）伸到盒子底，消除俯视悬空；
    y 中间留 30 mm 让电缆穿过。
    """
    src = bpy.data.objects.get("PACKER_001__metal_c9ced2")
    root = bpy.data.objects.get("PACKER_001")
    if src is None or root is None:
        return False
    mat = src.data.materials[0] if src.data.materials else None
    added = False

    if not bpy.data.objects.get(HMI_BOX):
        _make_box(HMI_BOX, (5.1025, -0.550, 1.1375),
                  (0.085, 0.140, 0.577), mat, root, 0.002)
        added = True

    for name, center in [
        (HMI_BASE + "_0", (5.0725, -0.5925, 0.8405)),
        (HMI_BASE + "_1", (5.0725, -0.5075, 0.8405)),
    ]:
        if not bpy.data.objects.get(name):
            _make_box(name, center, (0.145, 0.055, 0.017),
                      mat, root, 0.001)
            added = True
    return added


print("HMI_BOX_ADDED", ensure_hmi_box())

vis_obj = bpy.data.objects.get(VIS_SCALE_OBJ)
vis_added = None
if vis_obj is not None:
    vis_added = enable_visibility_scale(vis_obj)
    print("VIS_SCALE_ADDED", len(vis_added) if vis_added else 0)

for o in list(scene.objects):
    if o.parent is None:
        collect(o)

# scene.objects 的成员校验（对象必须可被选中）
included = [o for o in included if o.name in scene.objects]

print("INCLUDED", len(included))
print("TOP_LEVEL", [o.name for o in included if o.parent is None])
print("CAMERAS", [o.name for o in included if o.type == "CAMERA"])
print("HIDDEN_SKIPPED", [o.name for o in scene.objects
                         if o.name.startswith(("carry_001", "DEMO_pusher_rod"))])

for o in bpy.data.objects:
    try:
        o.select_set(False)
    except Exception:
        pass
for o in included:
    o.select_set(True)
bpy.context.view_layer.objects.active = (
    bpy.data.objects.get("CONVEYOR_001") or included[0])

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=OUT, export_format="GLB", use_selection=True,
    export_yup=True, export_extras=True, export_apply=True,
    export_materials="EXPORT", export_cameras=True, export_lights=False,
    export_animations=True, export_animation_mode="ACTIVE_ACTIONS",
    export_frame_range=True, export_force_sampling=True,
    export_optimize_animation_size=False,
    export_skins=False, export_morph=False,
)
print("EXPORTED", OUT, os.path.getsize(OUT))

if vis_added:
    print("VIS_SCALE_REMOVED", disable_visibility_scale(vis_obj, vis_added))

# 恢复用户的帧率、帧范围、帧号与选择状态
scene.render.fps = prev_fps
scene.render.fps_base = prev_fps_base
scene.frame_start = prev_start
scene.frame_end = prev_end
scene.frame_set(prev_frame)
for o in bpy.data.objects:
    try:
        o.select_set(False)
    except Exception:
        pass
for o in prev_sel:
    try:
        o.select_set(True)
    except Exception:
        pass
bpy.context.view_layer.objects.active = prev_active
print("RESTORED frame=%s active=%s" % (
    scene.frame_current, getattr(prev_active, "name", None)))


def read_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, ver, length = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67:
        raise ValueError("not a GLB")
    off = 12
    js = None
    while off < length:
        clen, ctype = struct.unpack_from("<II", data, off)
        chunk = data[off + 8: off + 8 + clen]
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode("utf-8"))
        off += 8 + clen + ((4 - clen % 4) % 4)
    return js, len(data)


g, size = read_glb(OUT)
anims = g.get("animations", [])
durations = []
channels = 0
for a in anims:
    channels += len(a.get("channels", []))
    for s in a.get("samplers", []):
        acc = g["accessors"][s["input"]]
        if "max" in acc:
            durations.append(acc["max"][0])
print("GLB nodes=%d meshes=%d materials=%d cameras=%d animations=%d channels=%d max_time=%.3f"
      % (len(g.get("nodes", [])), len(g.get("meshes", [])),
         len(g.get("materials", [])), len(g.get("cameras", [])),
         len(anims), channels, max(durations) if durations else -1))
print("GLB lights_ext=%s required=%s" % (
    g.get("extensionsUsed"), g.get("extensionsRequired")))
print("CAMERA_NODES", [n.get("name") for n in g.get("nodes", []) if "camera" in n])
print("ANIM_NAMES", [a.get("name") for a in anims][:30])
