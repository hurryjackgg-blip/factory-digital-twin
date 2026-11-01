# -*- coding: utf-8 -*-
"""包装段演示动画（活场景，不烘焙进 GLB）。

做四件事：
1. 给已有可动节点加关键帧：
   - PACKER film_roll / SEALER film_roll.001 绕自身轴旋转；
   - PACKER bag_jaw 升降 + scale.z 开合；
   - CHECKWEIGH reject_pusher 剔除伸缩。
2. 在独立集合 DEMO_ANIM 里生成料片与成品袋，走 A 袋线：
   料片经进料通道进入 PACKER -> 袋在成型筒内生成 -> 底封/切断 ->
   落到出料带 -> SEALER 顶封 -> 收料台。
3. 内部工作动画：各段皮带接缝标记、光电眼闪烁、膜路定位标、
   废料盒盖开合、封箱压带。
   **DEMO_ 对象不挂在任何设备根节点下，导出设备子树时不会带入。**
4. 设置帧范围 1~360、24 fps；DEMO_CAMERA 走 4 段分镜。

用法：
    python models\\scripts\\blender_bridge.py codefile models\\scripts\\animate_packaging.py

可重复运行：会先清掉这些节点上的旧动画，并重建 DEMO_ANIM 集合。
"""
import bpy
import bmesh
import math
from mathutils import Vector

FPS = 24
F0, F1 = 1, 360

# ---------- 工具 ----------
def clear_anim(obj):
    if obj.animation_data:
        obj.animation_data_clear()


def key(obj, path, frame, value, index=-1):
    if index >= 0:
        getattr(obj, path)[index] = value
        obj.keyframe_insert(data_path=path, index=index, frame=frame)
    else:
        setattr(obj, path, value)
        obj.keyframe_insert(data_path=path, frame=frame)


def setup_interp(linear=True):
    try:
        prefs = bpy.context.preferences.edit
        prefs.keyframe_new_interpolation_type = "LINEAR" if linear else "BEZIER"
    except Exception:
        pass


def mat(name):
    return bpy.data.materials.get(name)


def make_box(name, size_js, mat_name, coll):
    """size_js=(x,y,z) 为 three.js 尺寸；网格按 Blender 轴建立。"""
    sx, sy, sz = size_js
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sz   # Blender Y = js z
        v.co.z *= sy   # Blender Z = js y
    bm.to_mesh(me)
    bm.free()
    m = mat(mat_name)
    if m:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def make_pouch(name, size_js, mat_name, coll):
    """开口袋：五面体（无顶面），袋口留给 SEALER 封。"""
    sx, sy, sz = size_js
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sz
        v.co.z *= sy
    top = max(bm.faces, key=lambda f: f.calc_center_median().z)
    bmesh.ops.delete(bm, geom=[top], context="FACES")
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    m = mat(mat_name)
    if m:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def make_ribbon_x(name, pts, half, mat_name, coll):
    """沿 js 折线的窄带；宽度沿 js x（SEALER 的 Teflon 带路）。"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rows = []
    for (x, y, z) in pts:
        rows.append((bm.verts.new((x - half, y, z)),
                     bm.verts.new((x + half, y, z))))
    for i in range(len(rows) - 1):
        a0, a1 = rows[i]
        b0, b1 = rows[i + 1]
        bm.faces.new((a0, a1, b1, b0))
    for v in bm.verts:
        x, y, z = v.co
        v.co = Vector((x, -z, y))
    bm.to_mesh(me)
    bm.free()
    m = mat(mat_name)
    if m:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def make_cyl(name, radius, depth, pos_js, mat_name, coll, segments=20):
    """独立圆柱（轴沿 js z，映射后绕 Blender y 自转）。"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                          segments=segments, radius1=radius,
                          radius2=radius, depth=depth)
    for v in bm.verts:
        x, y, z = v.co
        v.co = Vector((x, -z, y))
    bm.to_mesh(me)
    bm.free()
    m = mat(mat_name)
    if m:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.location = (pos_js[0], -pos_js[2], pos_js[1])
    return ob


def make_ribbon(name, pts, widths, mat_name, coll):
    """沿 js 折线的膜带；宽度沿 js z。"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rows = []
    for (x, y, z), w in zip(pts, widths):
        rows.append((bm.verts.new((x, y, z - w / 2.0)),
                     bm.verts.new((x, y, z + w / 2.0))))
    for i in range(len(rows) - 1):
        a0, a1 = rows[i]
        b0, b1 = rows[i + 1]
        bm.faces.new((a0, a1, b1, b0))
    for v in bm.verts:
        x, y, z = v.co
        v.co = Vector((x, -z, y))
    bm.to_mesh(me)
    bm.free()
    m = mat(mat_name)
    if m:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def kf_loc(ob, frame, x, y, z):
    ob.location = (x, y, z)
    ob.keyframe_insert(data_path="location", frame=frame)


def kf_scale(ob, frame, s):
    ob.scale = (s, s, s)
    ob.keyframe_insert(data_path="scale", frame=frame)


def kf_scale3(ob, frame, sx, sy, sz):
    ob.scale = (sx, sy, sz)
    ob.keyframe_insert(data_path="scale", frame=frame)


def kf_rot_y(ob, frame, angle):
    """绕 Blender y 转（对应 js z 轴）；斜进料带上的料片要跟着倾斜。"""
    ob.rotation_euler[1] = angle
    ob.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)


def wrap_x(ob, x0, x1, y, z, speed, phase):
    """皮带标记：沿 +x 匀速走，到端头回卷（x0）。phase 为错相帧数。"""
    period = max(2, int(round((x1 - x0) / speed)))
    f = F0 - phase
    while f < F1:
        a = max(F0, f)
        b = min(F1, f + period)
        xa = x0 + speed * (a - f)
        xb = x0 + speed * (b - f)
        kf_loc(ob, a, xa, y, z)
        if b < F1:
            kf_loc(ob, b, xb, y, z)
            f = b + 1
        else:
            kf_loc(ob, b, xb, y, z)
            break


def animate_path(ob, path_js, start, duration, hide_after=True):
    """沿折线移动；path_js 元素为 (x, y, z)，每段等时。"""
    n = len(path_js) - 1
    t = start
    for (xx, yy, zz) in path_js:
        kf_loc(ob, t, xx, -zz, yy)
        t += duration / n
    if hide_after:
        kf_scale(ob, start, 1.0)
        kf_scale(ob, start + duration, 1.0)
        kf_scale(ob, start + duration + 1, 0.0)


# ---------- 1. 可动节点 ----------
scene = bpy.context.scene
scene.frame_start, scene.frame_end = F0, F1
scene.render.fps = FPS

for name in ("film_roll", "film_roll.001", "bag_jaw", "reject_pusher"):
    o = bpy.data.objects.get(name)
    if o:
        clear_anim(o)

# 膜卷：绕 Blender Y（= js z）旋转，10 s 约 4 圈
setup_interp(linear=True)
fr = bpy.data.objects.get("film_roll")
if fr:
    fr.rotation_mode = "XYZ"
    key(fr, "rotation_euler", F0, 0.0, 1)
    key(fr, "rotation_euler", F1, -2.0 * math.pi * 4, 1)

sr = bpy.data.objects.get("film_roll.001")
if sr:
    sr.rotation_mode = "XYZ"
    key(sr, "rotation_euler", F0, 0.0, 1)
    key(sr, "rotation_euler", F1, 2.0 * math.pi * 5, 1)

# 封口钳：上下钳口对称闭合（scale.z 1.0 开 -> 0.30 合），两次袋口封合
bj = bpy.data.objects.get("bag_jaw")
if bj:
    setup_interp(linear=False)
    bj.scale = (1.0, 1.0, 1.0)
    bj.location.z = 1.200
    jaw_keys = [(F0, 1.00, 1.200)]
    for cf in (114, 194):          # start 70/150 的袋，封合时刻
        jaw_keys += [(cf - 2, 1.00, 1.200),
                     (cf + 2, 0.30, 1.196),
                     (cf + 8, 0.30, 1.196),
                     (cf + 12, 1.00, 1.200)]
    jaw_keys.append((F1, 1.00, 1.200))
    for f, sy, lz in jaw_keys:
        bj.scale.y = sy          # Blender y = js z：两片钳板沿 z 合拢
        bj.location.z = lz
        bj.keyframe_insert(data_path="scale", index=1, frame=f)
        bj.keyframe_insert(data_path="location", index=2, frame=f)

# 剔除推杆：在 60~100 / 140~180 帧各伸出一次
rp = bpy.data.objects.get("reject_pusher")
if rp:
    setup_interp(linear=True)
    base_y = rp.location.y
    for f, dy in ((F0, 0.0), (60, 0.0), (68, -0.080), (88, -0.080),
                  (96, 0.0), (140, 0.0), (148, -0.080), (168, -0.080),
                  (176, 0.0), (F1, 0.0)):
        rp.location.y = base_y + dy
        rp.keyframe_insert(data_path="location", index=1, frame=f)
    rp.location.y = base_y

# ---------- 2. DEMO_ANIM 纸箱 / 成品袋 ----------
coll = bpy.data.collections.get("DEMO_ANIM")
if coll is None:
    coll = bpy.data.collections.new("DEMO_ANIM")
    scene.collection.children.link(coll)
for ob in list(coll.objects):
    # 只清演示网格，保留 DEMO_CAMERA
    if ob.type != "MESH" or not ob.name.startswith("DEMO_"):
        continue
    me = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    if me.users == 0:
        bpy.data.meshes.remove(me)
for nm in ("DEMO_bin_lid_root", "DEMO_tension_arm_root",
           "DEMO_vision_flap_root"):
    old = bpy.data.objects.get(nm)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)

BAG_MAT = "mat_e9eae7_0.10_0.50_1.00"
TAPE_MAT = "mat_b99a6b_0.20_0.55_1.00"
BLUE_MAT = "mat_2a5fa8_0.15_0.45_1.00"
SEAM_MAT = "mat_16191c_0.30_0.55_1.00"
PART = (0.050, 0.004, 0.030)   # js x/y/z，与主线料片一致
BAG = (0.070, 0.180, 0.030)    # 扁袋；周长 0.20，与 0.20m 膜宽自洽

# 料片：斜进料带 -> 侧方斗 -> 立管 -> 转运管 -> 顶斗 -> 成型筒 -> 袋
setup_interp(linear=True)
PART_SCHEDULE = [(0, 3.80, 0.753), (10, 3.88, 0.801),
                 (20, 3.98, 0.876), (30, 4.06, 0.936),
                 (36, 4.06, 0.925), (80, 4.06, 1.980),
                 (88, 4.50, 2.030), (100, 4.55, 1.700),
                 (110, 4.55, 1.250), (114, 4.55, 1.040)]
for i, start in enumerate((1, 80)):
    ob = make_box(f"DEMO_part_{i}", PART, "mat_plate_001", coll)
    # 压印铭牌标记：贴在料片顶面，随料片一起动
    stamp = make_box(f"DEMO_part_stamp_{i}", (0.032, 0.0012, 0.018),
                     "mat_stamp_001", coll)
    stamp.parent = ob
    stamp.location = (0.0, 0.0, 0.0026)
    init_x = 3.80 if i == 0 else 3.55
    kf_loc(ob, F0, init_x, -0.20, 0.753)
    kf_scale(ob, F0, 1.0)
    kf_rot_y(ob, F0, 0.0)
    if start > F0:
        kf_loc(ob, start - 10, init_x, -0.20, 0.753)
        kf_loc(ob, start, 3.80, -0.20, 0.753)
        kf_rot_y(ob, start - 10, 0.0)
        kf_rot_y(ob, start, 0.0)
    for dt, xx, yy in PART_SCHEDULE:
        kf_loc(ob, start + dt, xx, -0.20, yy)
    # 斜进料带上跟着 0.64 rad 倾斜；进立管后回正
    kf_rot_y(ob, start + 10, -0.64)
    kf_rot_y(ob, start + 36, -0.64)
    kf_rot_y(ob, start + 42, 0.0)
    kf_rot_y(ob, start + 116, 0.0)
    # 铭牌进袋过渡：再落 2cm、轻摆后停稳；在袋内多留几帧才隐藏
    kf_loc(ob, start + 118, 4.55, -0.20, 1.020)
    kf_rot_y(ob, start + 118, 0.18)
    kf_loc(ob, start + 122, 4.55, -0.20, 1.015)
    kf_rot_y(ob, start + 122, 0.0)
    kf_scale(ob, start + 126, 1.0)
    kf_scale(ob, start + 127, 0.0)   # 已在袋内，隐藏点被袋体挡住

# 扁袋：开口袋（无顶面）-> 充填鼓起 -> 底封/切断 -> 出料带 -> SEALER 封口
for i, start in enumerate((70, 150)):
    ob = make_pouch(f"DEMO_bag_{i}", BAG, BAG_MAT, coll)
    lab = make_box(f"DEMO_bag_label_{i}", (0.050, 0.040, 0.003),
                   BLUE_MAT, coll)
    lab.parent = ob
    lab.location = (0.0, BAG[2] / 2.0, 0.030)   # 前表面（-z），上移避开侧带
    lab_b = make_box(f"DEMO_bag_label_back_{i}", (0.050, 0.040, 0.003),
                     BLUE_MAT, coll)
    lab_b.parent = ob
    lab_b.location = (0.0, -BAG[2] / 2.0, 0.030)  # 后表面（+z）
    # PACKER 只做底封+切断；底封线常驻，袋口保持开口，到 SEALER 才封顶
    seam = make_box(f"DEMO_bag_seam_{i}", (0.070, 0.006, 0.006),
                    SEAM_MAT, coll)
    seam.parent = ob
    seam.location = (0.0, 0.0, -BAG[1] / 2.0 + 0.001)   # 底部封口
    top_seam = make_box(f"DEMO_bag_top_seam_{i}",
                        (0.070, 0.006, 0.006), SEAM_MAT, coll)
    top_seam.parent = ob
    top_seam.location = (0.0, 0.0, BAG[1] / 2.0 - 0.001)  # 顶部袋口
    kf_scale3(top_seam, F0, 0.001, 1.0, 1.0)

    init_y = 1.40 if i == 0 else 1.58   # 初始在视窗筒内，是一条薄膜
    kf_loc(ob, F0, 4.55, -0.20, init_y)
    kf_scale3(ob, F0, 1.0, 0.20, 1.0)
    if start > F0:
        kf_loc(ob, start - 1, 4.55, -0.20, init_y)
        kf_scale3(ob, start - 1, 1.0, 0.20, 1.0)
        kf_scale3(top_seam, start, 0.001, 1.0, 1.0)
    kf_loc(ob, start, 4.55, -0.20, init_y)
    kf_loc(ob, start + 6, 4.55, -0.20, 1.10)   # 薄膜被拉到钳口
    kf_scale3(ob, start + 30, 1.0, 0.20, 1.0)
    kf_scale3(ob, start + 44, 1.0, 1.00, 1.0)  # 充填鼓起：厚度 0.006 -> 0.03
    # 顶部封口：袋到 SEALER 第一道顶封头时出现（x≈5.95，约 f172/f252）
    kf_scale3(top_seam, start + 102, 0.001, 1.0, 1.0)
    kf_scale3(top_seam, start + 110, 1.00, 1.0, 1.0)
    # 袋下落：离开筒底 -> 越过柜顶 -> 落到出料带
    kf_loc(ob, start + 58, 4.55, -0.20, 1.10)
    kf_loc(ob, start + 62, 4.55, -0.20, 1.00)
    kf_loc(ob, start + 72, 5.10, -0.20, 1.00)
    kf_loc(ob, start + 78, 5.15, -0.20, 0.84)
    kf_loc(ob, start + 92, 5.40, -0.20, 0.84)
    kf_loc(ob, start + 122, 6.80, -0.20, 0.84)
    kf_loc(ob, start + 160, 8.20, -0.20, 0.84)

# ---------- 2b. 各段内部动作（皮带标记 / 光电眼 / 膜路 / 压带 / 盒盖） ----------
DARK_MAT = "mat_1e2226_0.55_0.38_1.00"
RED_MAT = "mat_c0392b_0.10_0.26_1.00"
STEEL2_MAT = "mat_b5c2c6_0.80_0.25_1.00"
setup_interp(linear=True)

# 2026-10-26：用户要求删掉皮带表面的黑色接缝条（DEMO_cleat_*）。
# 皮带运动改由滚筒/侧带/膜路标记体现，不在带面放黑色小棒。

# 检重秤光电眼闪烁（外侧红色指示灯）
for i, xx in enumerate((2.76, 3.64)):
    eye = make_box(f"DEMO_eye_{i}", (0.012, 0.012, 0.004), RED_MAT, coll)
    eye.location = (xx, -0.334, 0.79)
    for f in range(F0, F1 + 1, 12):
        kf_scale(eye, f, 1.0)
        kf_scale(eye, min(F1, f + 6), 0.25)

# PACKER 膜路：沿导辊/成型领口移动的深色定位标
FILM_PATH = [(4.10, 1.30, -0.28), (4.10, 1.115, -0.19),
             (4.10, 1.62, -0.16), (4.25, 1.75, -0.16),
             (4.45, 1.85, -0.05), (4.55, 1.70, 0.10),
             (4.55, 1.45, 0.20)]
for i, start in enumerate((1, 31, 61, 91)):
    fm = make_box(f"DEMO_film_mark_{i}", (0.040, 0.015, 0.003),
                  DARK_MAT, coll)
    kf_scale(fm, F0, 0.0)
    for cs in range(start, F1, 120):
        animate_path(fm, FILM_PATH, cs, 120, hide_after=False)
        kf_scale(fm, cs, 1.0)
        kf_scale(fm, min(F1, cs + 120), 1.0)
        kf_scale(fm, min(F1, cs + 121), 0.0)

# SEALER 顶部压带已由真实顶封头（seal_head_1/2）替代，见 2c。

# CHECKWEIGH 废料盒盖：剔除时打开
lid_root = bpy.data.objects.new("DEMO_bin_lid_root", None)
coll.objects.link(lid_root)
lid_root.location = (3.58, -0.375, 0.19)
lid_root.rotation_mode = "XYZ"
lid = make_box("DEMO_bin_lid", (0.210, 0.004, 0.150), STEEL2_MAT, coll)
lid.parent = lid_root
lid.location = (0.0, -0.075, 0.0)
for cs in (60, 140):
    lid_root.rotation_euler[0] = 0.0
    lid_root.keyframe_insert("rotation_euler", index=0, frame=cs)
    lid_root.rotation_euler[0] = -0.55
    lid_root.keyframe_insert("rotation_euler", index=0, frame=cs + 16)
    lid_root.keyframe_insert("rotation_euler", index=0, frame=cs + 28)
    lid_root.rotation_euler[0] = 0.0
    lid_root.keyframe_insert("rotation_euler", index=0, frame=cs + 36)

# ---------- 2c. PACKER 膜幅 / 导辊 / 纵封（2026-10-26） ----------
setup_interp(linear=True)
FILM_MAT = "mat_dfe7ea_0.00_0.12_1.00"
STEEL_MAT = "mat_b5c2c6_0.80_0.25_1.00"
DARK2_MAT = "mat_16191c_0.30_0.55_1.00"
TEFLON_MAT = "mat_e8e6df_0.00_0.30_1.00"

# 膜带：膜卷 -> 导辊 -> 领口 -> 扁膜管（宽度沿 js z，末端收窄到扁袋周长）
FILM_PTS = [(4.10, 1.300, -0.280), (4.10, 1.115, -0.190),
            (4.10, 1.620, -0.160), (4.25, 1.750, -0.160),
            (4.45, 1.850, -0.050), (4.55, 1.750, 0.100),
            (4.55, 1.680, 0.200)]
FILM_W = [0.200, 0.200, 0.200, 0.180, 0.140, 0.100, 0.074]
make_ribbon("DEMO_film_web", FILM_PTS, FILM_W, FILM_MAT, coll)
EDGE_PTS = [(x, y, z - w / 2.0) for (x, y, z), w in zip(FILM_PTS, FILM_W)]
make_ribbon("DEMO_film_edge", EDGE_PTS, [0.004] * len(EDGE_PTS),
            DARK2_MAT, coll)

# 扁膜管：外 0.074 x 0.034，内腔 0.071 x 0.031，正好套住 0.07 x 0.03 扁袋
SY0, SY1 = 1.18, 1.68
SY = (SY0 + SY1) / 2.0
for nm, size, pos in (
    ("DEMO_sleeve_front", (0.074, SY1 - SY0, 0.003), (4.55, SY, 0.183)),
    ("DEMO_sleeve_back", (0.074, SY1 - SY0, 0.003), (4.55, SY, 0.217)),
    ("DEMO_sleeve_left", (0.003, SY1 - SY0, 0.034), (4.513, SY, 0.200)),
    ("DEMO_sleeve_right", (0.003, SY1 - SY0, 0.034), (4.587, SY, 0.200)),
):
    ob = make_box(nm, size, FILM_MAT, coll)
    ob.location = (pos[0], -pos[2], pos[1])

# 三只导辊：随膜走，带一个深色标记（绕 Blender y = js z 自转）
for i, (x, y, z) in enumerate(((4.10, 1.115, -0.190),
                               (4.10, 1.620, -0.160),
                               (4.25, 1.750, -0.160))):
    cyl = make_cyl(f"DEMO_guide_roll_{i}", 0.032, 0.200, (x, y, z),
                   STEEL_MAT, coll, segments=20)
    cyl.rotation_mode = "XYZ"
    mark = make_box(f"DEMO_guide_roll_{i}_mark", (0.006, 0.010, 0.010),
                    DARK2_MAT, coll)
    mark.parent = cyl
    mark.location = (0.024, 0.0, 0.0)
    for f, ang in ((F0, 0.0), (F1, -2.0 * math.pi * 8.0)):
        cyl.rotation_euler[1] = ang
        cyl.keyframe_insert(data_path="rotation_euler", index=1, frame=f)

# 张力臂：绕 js x 轻微摆动
arm_root = bpy.data.objects.new("DEMO_tension_arm_root", None)
coll.objects.link(arm_root)
arm_root.location = (4.25, 0.18, 1.90)   # js (4.25, 1.90, -0.18)
arm_root.rotation_mode = "XYZ"
arm = make_box("DEMO_tension_arm", (0.020, 0.180, 0.020), STEEL_MAT, coll)
arm.parent = arm_root
arm.location = (0.0, 0.0, -0.100)
for f, ang in ((F0, 0.0), (60, 0.04), (120, 0.0),
               (180, 0.04), (F1, 0.0)):
    arm_root.rotation_euler[0] = ang
    arm_root.keyframe_insert(data_path="rotation_euler", index=0, frame=f)

# 纵封条：向膜管背面压 15 mm；加热块在后方
vseal = make_box("DEMO_vertical_seal", (0.020, 0.400, 0.020),
                 TEFLON_MAT, coll)
vseal.location = (4.55, -0.245, 1.40)
vblock = make_box("DEMO_vertical_seal_block", (0.030, 0.420, 0.030),
                  "mat_6f7780_0.35_0.50_1.00", coll)
vblock.location = (4.55, -0.270, 1.40)
seam = make_box("DEMO_vertical_seam", (0.006, 0.360, 0.002),
                DARK2_MAT, coll)
seam.location = (4.55, -0.218, 1.40)
for cf in (70, 150):
    for f, z in ((cf + 20, 0.245), (cf + 26, 0.230),
                 (cf + 40, 0.230), (cf + 46, 0.245)):
        vseal.location.y = -z
        vseal.keyframe_insert(data_path="location", index=1, frame=f)

# ---- SEALER 顶封头：seal_head_1 @5.95（热封）/ seal_head_2 @6.35（冷却压合） ----
for nm, xx, t0 in (("seal_head_1", 5.95, 172),
                   ("seal_head_2", 6.35, 182)):
    hd = bpy.data.objects.get(nm)
    if hd is None:
        continue
    clear_anim(hd)
    hd.rotation_mode = "XYZ"
    base_z = hd.location.z          # Blender z = js y，0.975
    for t in (t0, t0 + 80):         # 第二袋在 360 帧版本里用
        for f, dz in ((t - 6, 0.0), (t, -0.027),
                      (t + 8, -0.027), (t + 14, 0.0)):
            hd.location.z = base_z + dz
            hd.keyframe_insert(data_path="location", index=2, frame=f)
    hd.location.z = base_z

# Teflon 带路：卷(z0.02) -> 导轮 -> 顶封头(z0.20) -> 回程导轮
for i, xx in enumerate((5.95, 6.35)):
    path = [(xx, 1.100, 0.020), (xx, 1.080, 0.060),
            (xx, 1.080, 0.200), (xx, 0.985, 0.200),
            (xx, 1.040, 0.260)]
    make_ribbon_x(f"DEMO_sealer_band_{i}", path, 0.010,
                  "mat_b99a6b_0.20_0.55_1.00", coll)
    for k in range(2):
        mk = make_box(f"DEMO_sealer_band_mark_{i}_{k}",
                      (0.006, 0.006, 0.004), DARK2_MAT, coll)
        for cs in range(F0 + k * 30, F1, 90):
            animate_path(mk, path, cs, 50, hide_after=False)
            kf_scale(mk, cs, 1.0)
            kf_scale(mk, min(F1, cs + 50), 1.0)
            kf_scale(mk, min(F1, cs + 51), 0.0)

# 第二卷 Teflon 带卷（film_roll.001 是第一卷，已随 build 节点转动）
roll2 = make_cyl("DEMO_sealer_roll2", 0.090, 0.060, (6.35, 1.10, 0.02),
                 "mat_b99a6b_0.20_0.55_1.00", coll, segments=24)
roll2.rotation_mode = "XYZ"
mark2 = make_box("DEMO_sealer_roll2_mark", (0.008, 0.010, 0.010),
                 DARK2_MAT, coll)
mark2.parent = roll2
mark2.location = (0.060, 0.0, 0.0)
for f, ang in ((F0, 0.0), (F1, 2.0 * math.pi * 5.0)):
    roll2.rotation_euler[1] = ang
    roll2.keyframe_insert(data_path="rotation_euler", index=1, frame=f)

# ---------- 2d. VISION_001 检测 / 剔除 / 放行（2026-10-26） ----------
setup_interp(linear=True)
PART_V = (0.050, 0.004, 0.030)

# 上一次运行可能隐藏过主线产品；先全部恢复
for i in range(24):
    o = bpy.data.objects.get(f"product_001_{i}")
    if o:
        o.hide_render = False
        o.hide_viewport = False

# f1 时 x≈0.445 / 0.565 的两片：克隆后隐藏原件
vis_specs = ((19, 0.445), (21, 0.565))
chosen = []
for idx, fallback_x in vis_specs:
    o = bpy.data.objects.get(f"product_001_{idx}")
    x = o.matrix_world.translation.x if o else fallback_x
    chosen.append((idx, x))
    if o:
        o.hide_render = True
        o.hide_viewport = True

rej = make_box("DEMO_vision_reject", PART_V, "mat_plate_001", coll)
pas = make_box("DEMO_vision_pass", PART_V, "mat_plate_001", coll)
r0 = chosen[0][1]
p0 = chosen[1][1]
kf_loc(rej, F0, r0, 0.0, 0.750)
kf_loc(pas, F0, p0, 0.0, 0.750)
kf_scale(rej, F0, 1.0)
kf_scale(pas, F0, 1.0)

# 剔除件：x r0 -> 0.56；被推 +z 到 0.05；沿滑道 z0.76/y0.66；落箱
kf_loc(rej, 30, 0.560, 0.0, 0.750)
kf_loc(rej, 40, 0.560, -0.050, 0.750)
kf_loc(rej, 64, 0.550, -0.760, 0.660)
kf_loc(rej, 78, 0.550, -0.760, 0.400)
kf_scale(rej, 78, 1.0)
kf_scale(rej, 79, 0.0)
# 放行件：x p0 -> 0.66；z0 -> +0.20；出料带 x0.70 -> 2.2
kf_loc(pas, 20, 0.660, 0.0, 0.750)
kf_loc(pas, 30, 0.660, -0.200, 0.750)
kf_loc(pas, 60, 1.400, -0.200, 0.750)
kf_loc(pas, 90, 2.200, -0.200, 0.750)

# 剔除推杆：+z 95mm（Blender y -0.095）
ej = bpy.data.objects.get("ejector")
if ej:
    clear_anim(ej)
    base = ej.location.copy()
    for f, dy in ((F0, 0.0), (24, 0.0), (32, -0.095),
                  (40, -0.095), (48, 0.0), (F1, 0.0)):
        ej.location.y = base.y + dy
        ej.keyframe_insert(data_path="location", index=1, frame=f)
    ej.location = base

# 废料箱落料口翻板：剔除时向内(+z)摆开
flap_root = bpy.data.objects.new("DEMO_vision_flap_root", None)
coll.objects.link(flap_root)
flap_root.location = (0.560, -0.750, 0.780)   # js (0.56,0.78,0.75)
flap_root.rotation_mode = "XYZ"
flap = make_box("DEMO_vision_bin_flap", (0.200, 0.140, 0.003),
                "mat_1c1e20_0.05_0.72_1.00", coll)
flap.parent = flap_root
flap.location = (0.0, 0.0, -0.070)
for f, ang in ((F0, 0.0), (36, 0.0), (44, -0.55),
               (58, -0.55), (66, 0.0), (F1, 0.0)):
    flap_root.rotation_euler[0] = ang
    flap_root.keyframe_insert(data_path="rotation_euler", index=0, frame=f)

# VISION 状态灯：给真实三色镜片单独复制材质，只动发光强度。
# 不再用“颜色面”盖住灯片；三个圆镜片还是原来的几何，只是当前状态那颗亮。
def clone_mat(src_name, new_name):
    """优先复用同名克隆材质，避免重复运行产生 .001/.002。"""
    existing = bpy.data.materials.get(new_name)
    if existing is not None:
        return existing
    src = bpy.data.materials.get(src_name)
    if src is None:
        return None
    m = src.copy()
    m.name = new_name
    return m


def principled_sock(m, ident):
    if not m or not m.use_nodes:
        return None
    for n in m.node_tree.nodes:
        if n.bl_idname == "ShaderNodeBsdfPrincipled":
            for s in n.inputs:
                if s.identifier == ident:
                    return s
    return None


# 重复运行会不断产生 .001/.002 克隆；先清掉 0 用户的旧克隆，
# 正在灯片上使用的材质 users>0，不会被删。
for _m in list(bpy.data.materials):
    if (_m.name.startswith("VISION_LED_")
            or _m.name.startswith("VISION_RING_")) and _m.users == 0:
        bpy.data.materials.remove(_m)

LED_SPECS = (
    ("red", "mat_c0392b_0.10_0.26_1.00", "status_light.005__glass_c0392b"),
    ("amber", "mat_d68910_0.10_0.26_1.00",
     "status_light.005__glass_d68910"),
    ("green", "mat_1e8449_0.10_0.26_1.00", "status_light.005__glass_1e8449"),
)
led_data = {}
for key, src, objname in LED_SPECS:
    m = clone_mat(src, f"VISION_LED_{key}")
    ob = bpy.data.objects.get(objname)
    if m is None:
        continue
    if ob is not None and ob.data.materials:
        for i in range(len(ob.data.materials)):
            ob.data.materials[i] = m
    base = principled_sock(m, "Base Color")
    emit = principled_sock(m, "Emission Color")
    strength = principled_sock(m, "Emission Strength")
    if base is None:
        continue
    # 原始颜色必须从源材质读；复用的克隆材质在运行时可能正被关键帧压成暗色。
    src_base = principled_sock(bpy.data.materials.get(src), "Base Color")
    active = tuple(src_base.default_value) if src_base else tuple(base.default_value)
    if emit is not None:
        emit.default_value = active
    if strength is not None:
        strength.default_value = 0.0
    led_data[key] = (base, emit, strength, active)

DARK = (0.008, 0.008, 0.008, 1.0)
for f, state in ((F0, "amber"), (20, "amber"), (24, "red"),
                 (55, "red"), (60, "green"), (85, "green"),
                 (90, "amber"), (F1, "amber")):
    for key, (base, emit, strength, active) in led_data.items():
        on = (key == state)
        base.default_value = active if on else DARK
        base.keyframe_insert(data_path="default_value", frame=f)
        if emit is not None:
            emit.default_value = active
        if strength is not None:
            # AgX 下发光过强会把红色压成粉白，这里只给 0.5/0.7
            strength.default_value = (0.5 if state == "amber" else 0.7) if on else 0.0
            strength.keyframe_insert(data_path="default_value", frame=f)

# 环形光：给实际镜片复制材质，做轻微亮度变化（不再用发光面）
ring_m = clone_mat("mat_d68910_0.10_0.26_1.00", "VISION_RING_AMBER")
ring_ob = bpy.data.objects.get("VISION_001__glass_d68910")
if ring_m is not None and ring_ob is not None and ring_ob.data.materials:
    for i in range(len(ring_ob.data.materials)):
        ring_ob.data.materials[i] = ring_m
    base = principled_sock(ring_m, "Base Color")
    emit = principled_sock(ring_m, "Emission Color")
    strength = principled_sock(ring_m, "Emission Strength")
    if emit is not None and base is not None:
        emit.default_value = base.default_value
    if strength is not None:
        for f, val in ((F0, 0.8), (20, 2.0), (40, 0.8),
                       (60, 2.0), (80, 0.8), (F1, 0.8)):
            strength.default_value = val
            strength.keyframe_insert(data_path="default_value", frame=f)

# 灯片换完材质后，再清一次旧克隆，防止重复运行残留 .001/.002。
for _m in list(bpy.data.materials):
    if (_m.name.startswith("VISION_LED_")
            or _m.name.startswith("VISION_RING_")) and _m.users == 0:
        bpy.data.materials.remove(_m)

# ---------- 3. 演示相机：4 段分镜（1~360） ----------
demo_cam = bpy.data.objects.get("DEMO_CAMERA")
if demo_cam is None:
    cam_d = bpy.data.cameras.new("DEMO_CAMERA")
    demo_cam = bpy.data.objects.new("DEMO_CAMERA", cam_d)
else:
    clear_anim(demo_cam)
if demo_cam.data.animation_data:
    demo_cam.data.animation_data_clear()
if coll not in demo_cam.users_collection:
    coll.objects.link(demo_cam)
demo_cam.rotation_mode = "QUATERNION"
demo_cam.data.lens = 45
for f, pos, tgt, lens in [
    # 1~90 广角：分拣台 + 顶部状态灯（灯必须在画面里）
    (1, (2.60, 2.60, 2.70), (0.95, -0.10, 1.45), 35),
    (90, (2.60, 2.60, 2.70), (0.95, -0.10, 1.45), 35),
    # 91~220 PACKER：覆盖两只袋的成型（第二只约 165 生成）
    (91, (5.55, 3.00, 2.45), (4.42, -0.20, 1.45), 45),
    (220, (5.55, 3.00, 2.45), (4.42, -0.20, 1.45), 45),
    # 221~290 SEALER：抬高机位，越过前侧黄带看到袋
    (221, (5.55, -1.55, 2.35), (6.18, -0.20, 0.86), 55),
    (290, (5.55, -1.55, 2.35), (6.18, -0.20, 0.86), 55),
    # 291~360 TABLE：从 +z 侧上方看，避免上层货架挡袋
    (291, (8.55, -1.55, 1.55), (8.15, -0.20, 0.86), 50),
    (360, (8.55, -1.55, 1.55), (8.15, -0.20, 0.86), 50),
]:
    demo_cam.location = Vector(pos)
    demo_cam.rotation_quaternion = (Vector(tgt) - Vector(pos)).to_track_quat(
        "-Z", "Y")
    demo_cam.data.lens = lens
    demo_cam.keyframe_insert("location", frame=f)
    demo_cam.keyframe_insert("rotation_quaternion", frame=f)
    demo_cam.data.keyframe_insert("lens", frame=f)
scene.camera = demo_cam

# ---------- 4. 收尾 ----------
scene.frame_set(F0)
bpy.context.view_layer.update()
print(f"### 演示动画完成：{F0}-{F1} @ {FPS}fps，"
      f"DEMO_ANIM 对象 {len(coll.objects)} 个；DEMO_CAMERA 已设为场景相机")
