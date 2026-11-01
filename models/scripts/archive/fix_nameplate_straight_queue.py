# -*- coding: utf-8 -*-
"""删两处黄色导板 + 铭牌全程单车道直队（活场景，幂等，不保存 .blend）。

用户 2026-10-31：
- “这个斜坡不要了”：只删 OUTFEED/PACKER 两侧 4 根黄色导板；
  灰色过渡板/斜坡板、PACKER 斜进料带保留。
- “铭牌排成一条直队输入输出，前后动画对应”：单车道 y=-0.20，
  VISION 放行 → OUTFEED → CHECKWEIGH → 斜坡板 → PACKER 进料带，
  全程等间距、同速、连续循环。

实现：
- 12 件队列 = 现有 8 件 + 新建 4 件 `DEMO_line_part_0..3`；
- 周期 120 帧，跨度 x0.66→3.80（3.14 m），相位差 10 帧（间距 0.262 m）；
- 第 0 件在 f22 位于 x0.66，正好接 `DEMO_vision_pass`（f22 到 0.66 后隐藏）；
- 队列在 x2.76~3.80 覆盖 CHECKWEIGH/斜坡板，到 3.80 隐藏；
  斜带→进料口由 `DEMO_part_0/1` 在 x4.06 接手（fix_packer_feed_handoff.py）；
- 回卷点隐藏，避免关键帧插值“飞回去”。
"""
import bpy

F0, F1 = 1, 360
LANE_Y = -0.20
X0, SPAN = 0.66, 3.14
CYCLE = 120.0
COUNT = 12

# ---- 0. 删黄色导板（保留灰色过渡/斜坡板）----
for nm in ("OUTFEED_001__fix_exit_slide_rail_0",
           "OUTFEED_001__fix_exit_slide_rail_1",
           "PACKER_001__fix_feed_slide_rail_0",
           "PACKER_001__fix_feed_slide_rail_1"):
    o = bpy.data.objects.get(nm)
    if o is not None:
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
        print("### 删除导板", nm)

# ---- 1. 新建 4 件（若不存在）----
coll = bpy.data.collections.get("DEMO_ANIM")
if coll is None:
    coll = bpy.data.collections.new("DEMO_ANIM")
    bpy.context.scene.collection.children.link(coll)
src = bpy.data.objects.get("product_001_0")
for i in range(4):
    nm = f"DEMO_line_part_{i}"
    if bpy.data.objects.get(nm) is None:
        me = src.data.copy()
        me.name = nm
        ob = bpy.data.objects.new(nm, me)
        coll.objects.link(ob)
        print("### 新建", nm)


def path_z(x):
    """按现行带面/过渡板取铭牌中心高度（料厚 4 mm）。"""
    # OUTFEED 过渡板 x2.58~2.735，板顶 0.7535，比带面高 1.5 mm
    if x <= 2.55:
        return 0.7522
    if x < 2.76:
        return 0.7555
    # CHECKWEIGH 带面；秤台段抬到 0.7534
    if x <= 3.44:
        return 0.7534 if 3.08 < x < 3.18 else 0.7522
    # PACKER 斜坡板：提前抬高，避免铭牌前端先碰到板头
    if x <= 3.84:
        return 0.759 + (x - 3.50) * 0.058
    return 0.7747 + (x - 3.84) * 0.7448


def linear(ob):
    ad = ob.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def rebind_action(ob):
    """每个件独立 action。Blender 5.2 的共享 action 会让 scale 写不进去。"""
    ob.animation_data_clear()
    old = bpy.data.actions.get(ob.name + "_queue")
    if old is not None and old.users == 0:
        bpy.data.actions.remove(old)
    ad = ob.animation_data_create()
    act = bpy.data.actions.new(ob.name + "_queue")
    ad.action = act
    return act


# ---- 2. 12 件单车道队列 ----
parts = ([bpy.data.objects.get(f"DEMO_checkweigh_part_{i}") for i in range(4)] +
         [bpy.data.objects.get(f"DEMO_feed_part_{i}") for i in range(4)] +
         [bpy.data.objects.get(f"DEMO_line_part_{i}") for i in range(4)])
parts = [p for p in parts if p is not None]
if len(parts) != COUNT:
    print("### 队列件数量不对：", len(parts))
    raise SystemExit

for i, ob in enumerate(parts):
    rebind_action(ob)
    ob.rotation_mode = "XYZ"
    ob.rotation_euler = (0.0, 0.0, 0.0)
    phase = i * (CYCLE / COUNT)
    for f in range(F0, F1 + 1):
        # +99 让 f22 时 0 号件在 x0.66，接 DEMO_vision_pass
        u = (f - 1 + 99.0 + phase) % CYCLE
        x = X0 + (u / CYCLE) * SPAN
        sc = 1.0 if (0.5 <= u <= CYCLE - 0.5) else 0.0
        # PACKER 斜进料带坡度 0.75，铭牌要跟着倾斜 -0.64 rad
        ang = -0.64 if x > 3.86 else 0.0
        ob.location = (x, LANE_Y, path_z(x))
        ob.scale = (sc, sc, sc)
        ob.rotation_euler = (0.0, ang, 0.0)
        ob.keyframe_insert(data_path="location", frame=f)
        ob.keyframe_insert(data_path="scale", frame=f)
        ob.keyframe_insert(data_path="rotation_euler", index=1, frame=f)
    linear(ob)
print("### 12 件直队完成（x0.66~3.80，y=-0.20，周期 120 帧）")

# ---- 3. VISION 放行件只负责检测位→x0.66 转向 ----
pas = bpy.data.objects.get("DEMO_vision_pass")
if pas is not None:
    rebind_action(pas)
    pas.rotation_mode = "XYZ"
    pas.rotation_euler = (0.0, 0.0, 0.0)
    keys = [(1, (0.532, 0.0, 0.751), 1.0),
            (14, (0.560, 0.0, 0.751), 1.0),
            (18, (0.560, -0.200, 0.756), 1.0),
            (22, (0.660, -0.200, 0.754), 1.0),
            (23, None, 0.0)]
    for f, loc, sc in keys:
        if loc is not None:
            pas.location = loc
            pas.keyframe_insert(data_path="location", frame=f)
        pas.scale = (sc, sc, sc)
        pas.keyframe_insert(data_path="scale", frame=f)
    linear(pas)
    print("### DEMO_vision_pass 到 x0.66 后交给直队（f23 隐藏）")

bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
print("### 完成：黄色导板已删，铭牌 12 件单车道直队")
