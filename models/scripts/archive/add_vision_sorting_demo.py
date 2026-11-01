# -*- coding: utf-8 -*-
"""补 VISION_001 的 1~96 帧分拣交接演示（活场景，幂等）。

背景（2026-10-29 实测）：
- 基础段本身已有剔除：product_001_18 在帧 193~226 被 ejector/flap
  推入收料箱，ejector 192~211 伸、flap 189~226 摆。
- 但 DEMO_CAMERA 的 VISION/OUTFEED 分镜只到帧 90，看不到这段剔除，
  所以 1~90 帧里 VISION 只有空动作。

本脚本补的是 1~96 帧的近景演示：
- `DEMO_vision_reject`：x0.413 -> 检测位 x0.56 -> 被推 -y ->
  沿 y-0.76 滑道下落 -> 收料箱底 z0.323、y-0.88 -> 隐藏；
- `DEMO_vision_pass`：x0.532 -> x0.66 -> 转到出料带 y-0.20 ->
  沿 OUTFEED 走到 CHECKWEIGH 起点 x2.76 -> 隐藏；
- ejector 在 14~34 帧追加一次伸出（现有 192~211 动作保留）；
- DEMO_vision_flap_root 在 18~52 帧追加一次摆开（现有 189~226 保留）。

为了让演示件不与主线铭牌重叠，`product_001_19/21` 全程隐藏
（原 animate_packaging.py 也是这么做的）。重复运行不会叠件。

用法：
    python models\\scripts\\blender_bridge.py codefile models\\scripts\\add_vision_sorting_demo.py
"""
import bpy

F0, F1 = 1, 360
COLL_NAME = "DEMO_ANIM"
HIDE_PRODUCTS = ("product_001_19", "product_001_21")
NAMES = ("DEMO_vision_reject", "DEMO_vision_pass")

# 先回到帧 1，保证下面读取 ejector/flap 的静止位姿，而不是动画中间值
try:
    bpy.ops.screen.animation_cancel(restore_frame=False)
except Exception:
    pass
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()

coll = bpy.data.collections.get(COLL_NAME)
if coll is None:
    coll = bpy.data.collections.new(COLL_NAME)
    bpy.context.scene.collection.children.link(coll)

# ---- 0. 幂等清理 ----
for nm in NAMES:
    o = bpy.data.objects.get(nm)
    if o is not None:
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)

src = bpy.data.objects.get("product_001_0")
if src is None:
    print("### 找不到 product_001_0")
    raise SystemExit


def new_part(name):
    me = src.data.copy()
    me.name = name
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.rotation_mode = "XYZ"
    return ob


def kf(ob, frame, loc=None, scale=None):
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert(data_path="location", frame=frame)
    if scale is not None:
        ob.scale = (scale, scale, scale)
        ob.keyframe_insert(data_path="scale", frame=frame)


def linear(ob):
    ad = ob.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


# ---- 1. 剔除件：检测位 -> 推下 -> 滑道 -> 收料箱 ----
rej = new_part("DEMO_vision_reject")
kf(rej, F0, (0.413, 0.0, 0.751), 1.0)
kf(rej, 16, (0.560, 0.0, 0.751))
# f22 料片中心 -0.06：+y 侧 -0.045，与 ejector 推板前端 -0.042 留 3mm，
# 不重叠（原 -0.05 会插进推板 7mm）
# 剔除轨迹沿用基础段 product_001_18 帧 193~226 的实测 y/z 序列，
# 前段按推板行程对齐：f20 推板前端到 -0.03，料片 +y 侧 -0.03，刚好贴合。
kf(rej, 16, (0.560, 0.000, 0.751))
kf(rej, 20, (0.560, -0.045, 0.751))
kf(rej, 26, (0.560, -0.150, 0.740))
kf(rej, 32, (0.560, -0.380, 0.715))
kf(rej, 38, (0.560, -0.620, 0.678))
kf(rej, 44, (0.560, -0.800, 0.560))
kf(rej, 52, (0.560, -0.880, 0.323))
kf(rej, 58, None, 1.0)
kf(rej, 59, None, 0.0)
linear(rej)

# ---- 2. 放行件：检测位 -> 出料带 -> OUTFEED -> CHECKWEIGH 起点 ----
pas = new_part("DEMO_vision_pass")
kf(pas, F0, (0.532, 0.0, 0.751), 1.0)
kf(pas, 14, (0.560, 0.0, 0.751))
# 横移必须在进入 OUTFEED（x0.611 处有侧挡板 c9ced2）之前完成，
# 否则会横穿挡板。x0.60 仍在 VISION 内。
kf(pas, 18, (0.560, -0.200, 0.756))
# OUTFEED 皮带面 z0.75、带下金属件顶 0.752，料片中心取 0.754（底面 0.752）
kf(pas, 22, (0.660, -0.200, 0.754))
kf(pas, 52, (1.400, -0.200, 0.754))
# OUTFEED 出口滑道板顶 0.7535：到滑道起点 x2.58 时抬到中心 0.757（底面 0.755）
kf(pas, 78, (2.580, -0.200, 0.757))
kf(pas, 90, (2.760, -0.200, 0.757))
kf(pas, 96, None, 1.0)
kf(pas, 97, None, 0.0)
linear(pas)

# ---- 3. 隐藏被替代的两片主线铭牌（全程）----
for nm in HIDE_PRODUCTS:
    o = bpy.data.objects.get(nm)
    if o is None:
        print("### 缺少", nm)
        continue
    # 若之前有 hide_* 关键帧，先清掉，避免属性被动画覆盖
    ad = o.animation_data
    if ad and ad.action:
        for fc in list(ad.action.fcurves):
            if fc.data_path.startswith("hide_"):
                ad.action.fcurves.remove(fc)
    o.hide_viewport = True
    o.hide_render = True
    print("### 隐藏", nm)

# ---- 4. ejector / 翻板：追加 1~52 帧演示动作，保留 189~226 ----
ej = bpy.data.objects.get("ejector")
if ej:
    base_y = ej.location.y
    # 推板前端世界 y = 0.0545 + dy；dy=-0.0845 时前端到 -0.030，
    # 正好贴住 f20 料片的 +y 侧（-0.045 + 0.015 = -0.030），不穿入
    for f, dy in ((14, 0.0), (20, -0.0845), (28, -0.0845), (34, 0.0)):
        ej.location.y = base_y + dy
        ej.keyframe_insert(data_path="location", index=1, frame=f)
    ej.location.y = base_y
    if ej.animation_data and ej.animation_data.action:
        for fc in ej.animation_data.action.fcurves:
            if fc.data_path == "location" and fc.array_index == 1:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"

flap = bpy.data.objects.get("DEMO_vision_flap_root")
if flap:
    for f, ang in ((18, 0.0), (24, -0.55), (44, -0.55), (52, 0.0)):
        flap.rotation_euler[0] = ang
        flap.keyframe_insert(data_path="rotation_euler", index=0, frame=f)
    flap.rotation_euler[0] = 0.0
    if flap.animation_data and flap.animation_data.action:
        for fc in flap.animation_data.action.fcurves:
            if fc.data_path == "rotation_euler" and fc.array_index == 0:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"

bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
print("### VISION 1~96 帧分拣交接演示完成："
      "reject/pass + ejector+flap 追加动作，19/21 已隐藏")
