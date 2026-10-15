# -*- coding: utf-8 -*-
"""给三条铭牌压印线做运行动画（间歇步进式，各工位有因果耦合）。

**为什么要"步进"而不是"匀速跑"**
    压印必须压静止工件。匀速带 + 固定压印头 = 压印机大概率压在空带上，
    这就是"各动各的"。文档里列了**挡料气缸 SDA32×25**，真实产线是
    「工件到位 → 挡停 → 压印 → 放行」的间歇节拍。所以这里皮带是
    **走一段、停一段**，压印/打孔只在停止段动作。

运动参数全部取自《设备选取.docx》：
    线速度 33 mm/s（变频器降下来的值）   节拍 1线 3s/件、2·3线 4s/件

一个节拍内的相位（p ∈ [0,1)）：
    0.00-0.60  皮带运行（工件随带前进一个步距）
    0.60-1.00  皮带停止 —— 压印/打孔/取放料都在这个窗口内完成
    0.64-0.72  压印头下压         0.80-0.88  压印头回升
    0.16-0.28  取料头下探到料垛      0.28-0.40  抬起带料
    0.34-0.52  横移到带面            0.52-0.60  下探放料
    **放料在 p=0.60 完成**，与皮带停住、工件绕回带首是同一时刻

步距 P = v × 0.60 × T（一个节拍里皮带真正走的那段）。

用法：
    blender --background --factory-startup --python animate_lines.py -- [fps] [秒数]
"""

import bpy
import math
import re
import sys
from mathutils import Matrix, Vector

# 产品尺寸的**唯一来源**。三条线的工件必须真的不一样 ——
# 几何那边已经按产品尺寸改过模具了，这里不跟上的话大模具压小料片，等于没压。
from build_factory import (LINE_SPEC, LINES_ENABLED, belt_w as _belt_w,
                           SUCTION_CUP_BOTTOM, CUP_LIP_LOCAL, EJECT_BIN_FLOOR)


def plate_bl(suffix):
    """产品尺寸 (长, 宽, 厚)，Blender 空间（y 是横向）"""
    return LINE_SPEC[f"LINE_{suffix}"]["plate"]


def eject_stroke(suffix):
    """推板行程：把料片整体推离带面还要多出一点"""
    p = plate_bl(suffix)
    return _belt_w(f"LINE_{suffix}") / 2.0 + p[1] / 2.0 + 0.030


def eject_bin_y(suffix):
    """废品盒中心（Blender y = 横向），与 build_vision 的 bz0/bz1 对应"""
    return -(_belt_w(f"LINE_{suffix}") / 2.0 + 0.112)

# ---------------------------------------------------------------------------
# 文档规格
# ---------------------------------------------------------------------------

BELT_SPEED = 0.033          # m/s，文档：变频器降到 33mm/s
BELT_TOP = 0.75
CONV_LEN = {"LINE_001": 1.50, "LINE_002": 1.50, "LINE_003": 1.80}
CYCLE = {"LINE_001": 3.0, "LINE_002": 4.0, "LINE_003": 4.0}   # 节拍 s/件
PULLEY_R = 0.026

BELT_RUN_END = 0.60         # 一个节拍里皮带运行所占比例，其余时间停住等加工

PRESS_X = -0.30             # 压印工位（与 build_factory.py 的 ANCHOR 一致）
PUNCH_X = 0.12
VISION_X = 0.42

PRESS_STROKE = 0.030        # 下压量：压到工件表面（气缸行程 100/120mm 内）
PUNCH_STROKE = 0.030
# 吸盘底面静止时在 rail_y - 0.159 = 0.891。
# 取料要够到料垛顶面 0.795，放料要够到带面 0.750 —— 按几何倒推，不是估的。
# 下探量**按几何倒推**，不写死。原来写死的 0.096/0.1394 是按旧上料机的
# 吸盘位置算的，上料机按实物图重做之后吸盘低了 35mm，直接扎进皮带里。
SUCTION_PICK_DROP = SUCTION_CUP_BOTTOM - (BELT_TOP + 0.045)   # 够到料垛顶面
SUCTION_PLACE_DROP = SUCTION_CUP_BOTTOM - (BELT_TOP + 0.002)  # 停在带面上方
LIFT_PER_CYCLE = 0.0016     # 每取一片，料垛上升一个板厚

# 产线在 y（横向）方向的排开距离。**只给启用的线铺** ——
# 之前写死三条，只做 1 号线时 2/3 线的工件没有对应设备，
# 会变成一堆飘在空中的残留件（用户看到的就是这个）。
_ACTIVE = [l[-3:] for l in LINES_ENABLED]
LINE_OFFSET_Y = {s: i * -1.10 for i, s in enumerate(_ACTIVE)}

PRODUCT_MARGIN = 0.03            # 皮带两端留边
PLATE_LIFT = 0.0005              # 工件抬离带面，避免与带面共面闪烁

# ---- 剔料（视觉检测站的执行端）----
EJECT_DX = 0.120        # 与 build_factory 的 EJECT_DX 一致：工位下游 120mm
EJECT_EVERY = 3         # 每 3 个节拍剔一片（演示用；真实不良率远低于此）
# 落料终点**不再用写死的深度**：盒底抬高后 0.742 会直接穿到盒子外面去。
# 终点高度直接取盒内底面 + 半个料厚（料片落到盒底上），只在下面这一处算。


def suction_traverse(suffix):
    """取料头从料仓到落料点的横移距离。

    **落点必须正好等于工件回绕后的落点 x_lo**。原来取 0.310 固定在 x=-0.68，
    而回绕点算出来是 -0.716 —— 差 36mm，视觉上就是"往已经放着料的位置
    再放一片"，取料头也就显得在空比划。
    """
    L = CONV_LEN[f"LINE_{suffix}"]
    P = pitch(suffix)
    x_lo = -L / 2 + PRODUCT_MARGIN
    x_lo = PRESS_X - math.floor((PRESS_X - x_lo) / P) * P
    return x_lo - feeder_x(L)


def feeder_x(conv_len):
    """上料机中心到带体起点的距离（与 build_factory.py 的 feeder_x 一致）"""
    return -(conv_len / 2.0 + 0.24)


def product_x(i, t, suffix):
    """第 i 片料在第 t 秒的位置（含回绕）。

    **build_products / animate / 剔料三处共用这一个**。
    各算一遍就是"改了一处忘了另一处"的温床 —— 之前 product_layout
    就是这么被拆成两份然后对不上的。
    """
    x_lo, P, _k, span = product_layout(suffix)
    x = x_lo + i * P + advance(t, suffix)
    # **必须是 >= 而不是 >**。用严格大于的话，处在 x_lo+span 那一位置的料片
    # 不会回绕，于是整排料的最左端永远停在 x_lo+P —— x_lo 那个位置是空的。
    # 取料头把料放在空位上，那片料就凭空消失，下一拍才有一片"闪"回带首。
    # **判据要带容差**：x_lo + 23P + P 和 x_lo + 24P 在浮点下差约 1e-12，
    # 不带容差时第一拍的最后一片**不回绕**，卡在 x_lo+span —— 带首 x_lo 空着，
    # 取料头把料放到空位上，那片料就凭空消失（实测第一拍最近的料正好差
    # 一整个步距 59.4mm，第二拍起才正常）。加 1e-9 的容差。
    while x >= x_lo + span - 1e-9:
        x -= span
    return x


def eject_offset(p):
    """推板伸出量 0..1。只在皮带停止段（p>=0.60）动作。"""
    return _ramp(p, 0.66, 0.74) - _ramp(p, 0.82, 0.90)


def _line_of(o):
    """取产线后缀（"001"/"002"/"003"）。

    **必须用 deviceCode 或根节点名，不能用名字末尾的 .001/.002** ——
    三个 GLB 导进同一场景时，那个后缀是 Blender 的导入去重编号，不是产线号：
    第 2 条线的对象会拿到 .001、第 3 条拿到 .002，于是"001 号"出现两次、
    第 2 条线被套上第 1 条线的节拍和步距。
    """
    name = o if isinstance(o, str) else None
    if name is None:
        code = o.get("deviceCode") if hasattr(o, "get") else None
        if isinstance(code, str) and code[-3:].isdigit():
            return code[-3:]
        node = o
        while node.parent:
            node = node.parent
        name = node.name
    # 工件名是 product_<线号>_<序号> / carry_<线号>，**线号不在末尾**。
    # 只按末尾 3 位取的话 "product_002_7" 会取到 "2_0" -> 判成 001，
    # 于是三条线的工件全部套用 1 号线的步距和回绕区间。
    m = re.match(r"^(?:product|carry)_(\d{3})", name)
    if m:
        return m.group(1)
    return name[-3:] if name[-3:].isdigit() else "001"


def _is_node(name, base):
    """精确匹配可动节点（可带 .001/.002 的产线副本后缀）。

    不能用 startswith —— 网格子对象名形如 `press_head__dark_xxx`，
    前缀匹配会连子对象一起 animate，而它又继承父级变换，等于动两倍。
    """
    if name == base:
        return True
    if name.startswith(base + "."):
        return name[len(base) + 1:].isdigit()
    return False


def _iter_fcurves(action):
    """兼容取 Action 的 F-Curve：Blender 4.4 起换成了 layer/strip/channelbag 结构。"""
    if hasattr(action, "fcurves"):
        yield from action.fcurves
        return
    for layer in getattr(action, "layers", []):
        for strip in getattr(layer, "strips", []):
            for bag in getattr(strip, "channelbags", []):
                yield from bag.fcurves


def _set_interp(obj, mode="LINEAR"):
    if not obj.animation_data or not obj.animation_data.action:
        return
    for fc in _iter_fcurves(obj.animation_data.action):
        fc.extrapolation = mode
        for kp in fc.keyframe_points:
            kp.interpolation = mode


def _ramp(p, a, b):
    """相位 p 在 [a,b] 内线性 0->1，区间外夹住。用来拼运动曲线。"""
    if b <= a:
        return 0.0
    if p <= a:
        return 0.0
    if p >= b:
        return 1.0
    return (p - a) / (b - a)


# ---------------------------------------------------------------------------
# 运动曲线
# ---------------------------------------------------------------------------

def pitch(suffix):
    """一个节拍里的步距（m）"""
    return BELT_SPEED * BELT_RUN_END * CYCLE[f"LINE_{suffix}"]


def advance(t, suffix):
    """到时刻 t 为止皮带累计前进的距离，单位是"步距"的倍数。

    关键：一个节拍里只有前 BELT_RUN_END 段在走，其余停住 ——
    工件在加工窗口里是静止的。
    """
    T = CYCLE[f"LINE_{suffix}"]
    n = math.floor(t / T)
    p = (t - n * T) / T
    return (n + min(p / BELT_RUN_END, 1.0)) * pitch(suffix)


def press_offset(p):
    """压印头下压量（0=上位，1=压到底）。只在皮带停止段动作。"""
    return _ramp(p, 0.64, 0.72) - _ramp(p, 0.80, 0.88)


def suction_phase(p):
    """取料头的 (横移比例 0=料仓 1=带面, 取料下探, 放料下探)。

    回料仓取件 → 抬起 → 送到带面 → 放下 → 抬起待机。
    放料落在皮带停止段内，工件才不会"边放边走"。
    """
    traverse = 1.0 - _ramp(p, 0.00, 0.16) + _ramp(p, 0.34, 0.50)
    pick = _ramp(p, 0.16, 0.28) - _ramp(p, 0.28, 0.40)
    # 0.58~0.64 保持在带面上不动（放料停顿），料片正是在这段里松开的
    place = _ramp(p, 0.50, 0.58) - _ramp(p, 0.64, 0.76)
    return traverse, pick, place


# ---------------------------------------------------------------------------
# 工件
# ---------------------------------------------------------------------------

def _plate_mesh(name, material, size, stamp_material=None):
    """铭牌网格：正面带**真实几何压痕**。

    规格里 ABS 铭牌是浅压印 0.2~0.3mm。硬约束"不加贴图、纯 PBR 基础色"，
    所以不做 normal map —— 直接把压痕做成几何：正面内缩一圈留边框，
    中间整块下沉 d，是一个真的凹台，侧看有台阶、有阴影。
    凹区单独给一个材质（压印面比未压区略深、略亮），两块桶分开。
    """
    import bmesh
    L, Wd, th = size
    d = min(0.00025, th * 0.40)          # 压痕深度 0.25mm
    m = min(L, Wd) * 0.12                # 边框宽
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    def _box(sx, sy, sz, px, py, pz, mi):
        vs = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=vs)
        bmesh.ops.translate(bm, vec=(px, py, pz), verts=vs)
        s_ = set(vs)
        for f in bm.faces:
            if all(v in s_ for v in f.verts):
                f.material_index = mi

    # 直接在 Blender 空间：X=沿带, Y=横向, Z=竖直 -> 尺寸是 (长, 宽, 厚)
    _box(L - 2 * m, Wd - 2 * m, th - d, 0, 0, -d / 2, 1)      # 凹区底板
    _box(m, Wd, th, -(L - m) / 2, 0, 0, 0)                    # 四边留框
    _box(m, Wd, th, (L - m) / 2, 0, 0, 0)
    _box(L - 2 * m, m, th, 0, -(Wd - m) / 2, 0, 0)
    _box(L - 2 * m, m, th, 0, (Wd - m) / 2, 0, 0)

    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    mesh.materials.append(stamp_material or material)
    return mesh


def product_layout(suffix):
    """一条线上铭牌的排布：(起点 x_lo, 步距 P, 片数 k, 回绕跨度 span)。

    **build_products 和 animate 必须共用这一份**。两边各算一次，就是
    "改了一处忘了另一处"那类 bug 的温床：floor 对齐改过之后这里也要跟着改。
    """
    L = CONV_LEN[f"LINE_{suffix}"]
    P = pitch(suffix)
    # 起点对齐到压印工位：工位停下的那一刻必须正好有一片在压印头下。
    # 用 floor 不用 ceil —— ceil 会把起点推到带体之外（-0.775 < -0.725）
    x_lo = PRESS_X - math.floor((PRESS_X - (-L / 2 + PRODUCT_MARGIN)) / P) * P
    # 片数按**对齐之后**的起点重算。按对齐前的起点算会多出一片，
    # 最右那片伸到带体外面（2 号线多伸 5.6mm）
    k = int((L / 2 - PRODUCT_MARGIN - x_lo) // P)
    return x_lo, P, k, k * P


def build_products():
    """按步距沿带面铺满铭牌。

    位置经过设计：**每个节拍停下的那一刻，恰好有一片正好在压印工位下**。
    这是"压印机不再压空带"的前提。
    """
    for o in list(bpy.data.objects):
        if o.name.startswith("product_"):
            bpy.data.objects.remove(o, do_unlink=True)

    made = []
    materials, stamps = {}, {}
    for suffix, y_off in sorted(LINE_OFFSET_Y.items()):
        tint = {"001": (0.66, 0.64, 0.58, 1.0),
                "002": (0.70, 0.62, 0.46, 1.0),
                "003": (0.50, 0.53, 0.55, 1.0)}.get(suffix, (0.6, 0.6, 0.6, 1.0))
        material = bpy.data.materials.new(f"mat_plate_{suffix}")
        material.use_nodes = True
        for n in material.node_tree.nodes:
            if n.bl_idname == "ShaderNodeBsdfPrincipled":
                for s in n.inputs:
                    if s.identifier == "Base Color":
                        s.default_value = tint
                    elif s.identifier == "Roughness":
                        s.default_value = 0.6
                    elif s.identifier == "Metallic":
                        s.default_value = 0.0
        materials[suffix] = material
        # 压印面材质：压过的地方材料被压实，比未压区略深、略亮。
        stamp = bpy.data.materials.new(f"mat_stamp_{suffix}")
        stamp.use_nodes = True
        for n in stamp.node_tree.nodes:
            if n.bl_idname == "ShaderNodeBsdfPrincipled":
                for s_ in n.inputs:
                    if s_.identifier == "Base Color":
                        s_.default_value = tuple(c * 0.80 for c in tint[:3]) + (1.0,)
                    elif s_.identifier == "Roughness":
                        s_.default_value = 0.42
                    elif s_.identifier == "Metallic":
                        s_.default_value = 0.0
        stamps[suffix] = stamp

        x_lo, P, n_span, _span = product_layout(suffix)

        th = plate_bl(suffix)[2]
        for i in range(n_span):
            obj = bpy.data.objects.new(f"product_{suffix}_{i}",
                                       _plate_mesh(f"product_{suffix}_{i}", material,
                                                   plate_bl(suffix),
                                                   stamps.get(suffix)))
            bpy.context.scene.collection.objects.link(obj)
            # 抬 0.5mm：原来工件底面正好等于皮带顶面，24 片料全都和皮带
            # 贴死在同一个高度，整条带面都在闪
            obj.location = (product_x(i, 0.0, suffix), y_off,
                            BELT_TOP + PLATE_LIFT + th / 2)
            made.append(obj)
    return made, materials


def build_carried(plate_materials):
    """取料头**手里夹着的那片料**。

    没有它，取放动作就是空手比划 —— 上去下来一趟，什么也没拿。
    挂在取料头节点下，只在"取到件→放下件"这段显示出来。
    """
    # 先清后建，否则重复执行会留下 carry_001.001 这种残件
    for o in list(bpy.data.objects):
        if o.name.startswith("carry_"):
            bpy.data.objects.remove(o, do_unlink=True)
    made = []
    for suffix, _y in sorted(LINE_OFFSET_Y.items()):
        sh = next((o for o in bpy.data.objects
                   if _is_node(o.name, "suction_head")
                   and _line_of(o) == suffix), None)
        if sh is None or suffix not in plate_materials:
            continue
        obj = bpy.data.objects.new(f"carry_{suffix}",
                                   _plate_mesh(f"carry_{suffix}",
                                               plate_materials[suffix],
                                               plate_bl(suffix)))
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = sh
        obj.matrix_parent_inverse = Matrix.Identity(4)
        # 吸盘底面在节点局部 z = -0.159，料片就贴在它正下方
        # 挂在**吸盘唇口下方**。原来写死的 -0.159 是按旧上料机的吸盘位置算的，
        # 上料机按实物图重做后唇口移到了 -0.1955，这片料就整块埋进气缸和活塞杆里了。
        obj.location = (0.0, 0.0, CUP_LIP_LOCAL - plate_bl(suffix)[2] / 2)
        made.append(obj)
    return made


def _animate_carry_visibility(carried, total, fps, seconds):
    """按节拍开关"手里那片料"的可见性。

    用 CONSTANT 插值 + 只在相位拐点打关键帧；线性插值会让料片淡出。
    """
    for c in carried:
        suffix = _line_of(c)
        T = CYCLE.get(f"LINE_{suffix}", 3.0)
        c.animation_data_clear()
        marks = []
        for k in range(int(seconds / T) + 2):
            for p, vis in ((0.00, False), (0.28, True), (0.63, False)):
                f = 1 + int(round((k + p) * T * fps))
                if 1 <= f <= total:
                    marks.append((f, vis))
        for f, vis in sorted(set(marks)):
            c.hide_viewport = not vis
            c.hide_render = not vis
            c.keyframe_insert("hide_viewport", frame=f)
            c.keyframe_insert("hide_render", frame=f)
        if c.animation_data and c.animation_data.action:
            for fc in _iter_fcurves(c.animation_data.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


# ---------------------------------------------------------------------------
# 主驱动
# ---------------------------------------------------------------------------

def animate(fps=24, seconds=12.0):
    sc = bpy.context.scene
    sc.render.fps = fps
    total = int(fps * seconds)
    sc.frame_start = 1
    sc.frame_end = total

    products, plate_materials = build_products()
    carried = build_carried(plate_materials)

    movable_bases = ("pulley_drive", "pulley_idle", "press_head", "punch_head",
                     "suction_head", "lift_plate", "shaft", "status_light")
    for o in bpy.data.objects:
        if any(_is_node(o.name, b) for b in movable_bases):
            o.animation_data_clear()
    for p in products:
        p.animation_data_clear()
    _animate_carry_visibility(carried, total, fps, seconds)

    counts = {}

    for o in bpy.data.objects:
        suffix = _line_of(o)
        T = CYCLE.get(f"LINE_{suffix}", 3.0)

        # ---- 滚筒：只在皮带运行段转（停顿时不转，否则等于带子还在动）----
        if _is_node(o.name, "pulley_drive") or _is_node(o.name, "pulley_idle"):
            omega = BELT_SPEED / PULLEY_R
            o.rotation_mode = "XYZ"
            last = 0.0
            ang = 0.0
            # 沿每个节拍的运行段线性推进，停段保持不变
            pts = [(1, 0.0)]
            f = 1
            while f <= total:
                t = (f - 1) / fps
                n = math.floor(t / T)
                p = (t - n * T) / T
                ang = omega * (n + min(p / BELT_RUN_END, 1.0)) * BELT_RUN_END * T
                pts.append((f, ang))
                f += max(1, int(T * fps / 6))
            pts.append((total, omega * (seconds / T) * BELT_RUN_END * T))
            prev = None
            for f, a in pts:
                if prev is not None and a < prev:
                    a = prev
                o.rotation_euler = (0.0, a, 0.0)
                o.keyframe_insert("rotation_euler", frame=min(f, total))
                prev = a
            _set_interp(o)
            counts["pulley"] = counts.get("pulley", 0) + 1

        # ---- 压印头：只在皮带停止段下压 ----
        elif _is_node(o.name, "press_head"):
            rest = o.location.copy()
            o.rotation_mode = "XYZ"
            for f in range(1, total + 1):
                t = (f - 1) / fps
                d = press_offset((t % T) / T)
                # 竖直方向是 Blender Z（这些节点直接在 Blender 空间）
                o.location = (rest.x, rest.y, rest.z - PRESS_STROKE * d)
                o.keyframe_insert("location", index=2, frame=f)
            _set_interp(o)
            counts["press"] = counts.get("press", 0) + 1

        # ---- 冲头：与压印同窗口（两个工位同时加工两片料）----
        elif _is_node(o.name, "punch_head"):
            rest = o.location.copy()
            o.rotation_mode = "XYZ"
            for f in range(1, total + 1):
                t = (f - 1) / fps
                d = press_offset((t % T) / T)
                o.location = (rest.x, rest.y, rest.z - PUNCH_STROKE * d)
                o.keyframe_insert("location", index=2, frame=f)
            _set_interp(o)
            counts["punch"] = counts.get("punch", 0) + 1

        # ---- 取料头：横移 + 分别下探到料垛/带面 ----
        elif _is_node(o.name, "suction_head"):
            rest = o.location.copy()
            o.rotation_mode = "XYZ"
            for f in range(1, total + 1):
                t = (f - 1) / fps
                trav, pick, place = suction_phase((t % T) / T)
                drop = SUCTION_PICK_DROP * pick + SUCTION_PLACE_DROP * place
                o.location = (rest.x + suction_traverse(suffix) * trav, rest.y,
                              rest.z - drop)
                o.keyframe_insert("location", index=0, frame=f)
                o.keyframe_insert("location", index=2, frame=f)
            _set_interp(o)
            counts["suction"] = counts.get("suction", 0) + 1

        # ---- 剔料气缸：只在皮带停止段伸出，且不是每个节拍都剔 ----
        elif _is_node(o.name, "ejector"):
            rest = o.location.copy()
            o.rotation_mode = "XYZ"
            for f in range(1, total + 1):
                t = (f - 1) / fps
                n = math.floor(t / T)
                ph = (t - n * T) / T
                s = (eject_offset(ph)
                     if n % EJECT_EVERY == EJECT_EVERY - 1 else 0.0)
                # 推板朝 three.js +z 推出 -> Blender 空间是 -y
                o.location = (rest.x, rest.y - eject_stroke(suffix) * s, rest.z)
                o.keyframe_insert("location", index=1, frame=f)
            _set_interp(o)
            counts["eject"] = counts.get("eject", 0) + 1

        # ---- 料垛顶升板：每取一片上升一个板厚 ----
        elif _is_node(o.name, "lift_plate"):
            rest = o.location.copy()
            o.rotation_mode = "XYZ"
            n_cycles = seconds / T
            for f, t in ((1, 0.0), (total, seconds)):
                o.location = (rest.x, rest.y,
                              rest.z + LIFT_PER_CYCLE * n_cycles * (t / seconds))
                o.keyframe_insert("location", index=2, frame=f)
            _set_interp(o)
            counts["lift"] = counts.get("lift", 0) + 1

        # ---- 电机转子：1450rpm 太快会频闪，按可视速度缩放 ----
        elif _is_node(o.name, "shaft"):
            o.rotation_mode = "XYZ"
            for f, t in ((1, 0.0), (total, seconds)):
                # **绕 Blender X 转**。电机轴在 Blender 空间就是沿 X 的，
                # 原来写的是 rotation_euler.z —— 那是让轴绕竖直方向"翻滚"，
                # 不是自转，转起来看着像卡住。
                o.rotation_euler = (math.radians(180) * t, 0.0, 0.0)
                o.keyframe_insert("rotation_euler", frame=f)
            _set_interp(o)
            counts["shaft"] = counts.get("shaft", 0) + 1

    # ---- 工件：随皮带步进；逐帧打点，回绕才是单帧跳变而不是倒着滑 ----
    for p in products:
        suffix = _line_of(p)
        idx = int(p.name.rsplit("_", 1)[-1])
        _x_lo, P, _k, _span = product_layout(suffix)
        T = CYCLE[f"LINE_{suffix}"]
        x_ej = VISION_X + EJECT_DX
        base_y, base_z = p.location.y, p.location.z
        ejected = None
        for f in range(1, total + 1):
            t = (f - 1) / fps
            x = product_x(idx, t, suffix)
            p.location.x = x
            p.keyframe_insert("location", index=0, frame=f)
            if ejected is None:
                n = math.floor(t / T)
                ph = (t - n * T) / T
                # 这一帧它正好停在剔料工位、且这一拍是要剔的拍
                if (n % EJECT_EVERY == EJECT_EVERY - 1
                        and abs(ph - 0.66) < 0.5 / (T * fps)
                        and abs(x - x_ej) < P / 2):
                    ejected = f
        _set_interp(p)

        if ejected is None:
            continue

        # ---- 被推下带面：横向被推出 + 垂直掉进废品盒 ----
        # 落深 = 带面 0.7516 -> 盒内底面 0.3288，约 0.42m。真实自由落体
        # 0.29s，24fps 下取 7 帧（原来 0.742m/9 帧）。落体中途越过盒口时
        # 高度还有 0.63m，远高于盒沿 0.435，不会撞到盒子侧壁。
        fall = ((0, base_y, base_z),
                (3, base_y - 0.048, base_z - 0.020),
                (7, eject_bin_y(suffix),
                 EJECT_BIN_FLOOR + plate_bl(suffix)[2] / 2.0
                 + PLATE_LIFT))   # 贴死盒底会共面闪烁，抬 0.5mm
        for d, fy, fz in fall:
            fr = min(ejected + d, total)
            p.location = (p.location.x, fy, fz)
            p.keyframe_insert("location", index=1, frame=fr)
            p.keyframe_insert("location", index=2, frame=fr)

        # ---- 找它绕回带首的那一帧：在那里复位并重新出现 ----
        wrap = None
        for f in range(ejected + 12, total + 1):
            if product_x(idx, (f - 1) / fps, suffix) < \
                    product_x(idx, (f - 2) / fps, suffix):
                wrap = f
                break
        # 演示时长内没绕回来就**一直隐藏**。用 total 兜底的话，
        # 它会在最后一帧从带子中间凭空冒出来 —— 那才是真的穿帮。
        if wrap is not None:
            p.location = (p.location.x, base_y, base_z)
            p.keyframe_insert("location", index=1, frame=wrap)
            p.keyframe_insert("location", index=2, frame=wrap)

        # 可见性：掉进盒子后隐藏，绕回带首再出现（相当于补进一片新料）。
        # **必须先在第 1 帧显式打一个"可见"**：hide_viewport 用常量外推，
        # 没有首帧关键帧的话，第一帧的值会被当成定值往前套，
        # 这片料就会从头到尾都不出现。
        p.animation_data.action.use_fake_user = True
        marks = [(1, True), (min(ejected + 11, total), False)]
        if wrap is not None:
            marks.append((wrap, True))
        for f, vis in marks:
            p.hide_viewport = not vis
            p.hide_render = not vis
            p.keyframe_insert("hide_viewport", frame=f)
            p.keyframe_insert("hide_render", frame=f)
        for fc in _iter_fcurves(p.animation_data.action):
            if fc.data_path.startswith("hide_"):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
            else:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        counts["ejected"] = counts.get("ejected", 0) + 1
    counts["product"] = len(products)
    counts["carry"] = len(carried)

    print("ANIMATE_OK " + " / ".join(f"{k}={v}" for k, v in sorted(counts.items()))
          + f"  ({total} 帧 @ {fps}fps = {seconds}s)")
    print(f"   线速度 {BELT_SPEED*1000:.0f} mm/s  皮带运行占空比 "
          f"{BELT_RUN_END*100:.0f}%  节拍 {CYCLE}")
    return counts


# ---------------------------------------------------------------------------
# 验证：不看图猜，全部用数值判据
# ---------------------------------------------------------------------------

def verify():
    sc = bpy.context.scene
    fps = sc.render.fps
    out = []

    # 1) 加工窗口里，压印头正下方是否**真的有工件且是静止的**
    T = CYCLE["LINE_001"]
    T_frames = int(T * fps)
    dwell = int(0.76 * T_frames)          # 保压相位
    sc.frame_set(dwell); bpy.context.view_layer.update()
    ps = [o for o in bpy.data.objects
          if o.name.startswith("product_001_")]
    if ps:
        near = min(ps, key=lambda o: abs(o.matrix_world.translation.x - PRESS_X))
        gap = abs(near.matrix_world.translation.x - PRESS_X)
        out.append(f"保压时刻最近的工件距压印中心 {gap*1000:.1f} mm -> "
                   f"{'压在工件上 ✓' if gap < plate_bl('001')[0]/2 else '压在空带上 ✗'}")
        # 静止性：保压窗口内工件不该移动
        xs = []
        for f in (dwell - 3, dwell, dwell + 3):
            sc.frame_set(f); bpy.context.view_layer.update()
            xs.append(near.matrix_world.translation.x)
        moved = (max(xs) - min(xs)) * 1000
        out.append(f"保压窗口内工件位移 {moved:.3f} mm -> "
                   f"{'静止 ✓' if moved < 0.05 else '还在动 ✗'}")
    else:
        out.append("LINE_001 没有工件 ✗")

    # 2) 压印头是否真压到工件表面
    ph = next((o for o in bpy.data.objects if _is_node(o.name, "press_head")), None)
    if ph:
        sc.frame_set(dwell); bpy.context.view_layer.update()
        # 压印头节点下方挂的模具，取其世界包围盒最低点
        lows = []
        for c in ph.children_recursive:
            if c.type == "MESH":
                lows += [(ph.matrix_world @ __import__("mathutils").Vector(v)).z
                         for v in c.bound_box]
        die_bottom = min(lows) if lows else None
        plate_top = BELT_TOP + PLATE_LIFT + plate_bl("001")[2]
        if die_bottom is not None:
            out.append(f"压到最底时模具底面 {die_bottom:.4f} m，工件顶面 "
                       f"{plate_top:.4f} m -> "
                       f"{'接触 ✓' if die_bottom <= plate_top + 0.004 else '悬空 ✗'}"
                       f"（差 {(die_bottom-plate_top)*1000:+.1f} mm）")

    # 3) 吸盘是否碰到料垛 / 带面
    sh = next((o for o in bpy.data.objects if _is_node(o.name, "suction_head")), None)
    if sh:
        lows = []
        for f in range(1, min(sc.frame_end, int(T * fps)) + 1, 1):
            sc.frame_set(f); bpy.context.view_layer.update()
            pts = [(sh.matrix_world @ __import__("mathutils").Vector(v)).z
                   for c in sh.children_recursive if c.type == "MESH"
                   for v in c.bound_box]
            if pts:
                lows.append(min(pts))
        if lows:
            out.append(f"吸盘最低点 {min(lows):.4f} m（料垛顶 {BELT_TOP+0.045:.4f} / "
                       f"带面 {BELT_TOP:.4f}）-> "
                       f"{'够得到 ✓' if min(lows) <= BELT_TOP + 0.05 else '够不到 ✗'}")

    # 4) 滚筒转向
    rollers = sorted([o for o in bpy.data.objects if _is_node(o.name, "pulley_drive")],
                     key=lambda o: o.name)
    if rollers:
        r = rollers[0]
        # 滚筒现在是**空节点**（几何在子网格里，这样前端才能按名字驱动它），
        # 不能再读 r.data.vertices —— 要取子网格的顶点
        mesh = next((c for c in r.children if c.type == "MESH"), None)
        if mesh is not None:
            sc.frame_set(1); bpy.context.view_layer.update()
            axis_z = r.matrix_world.translation.z
            # 挑滚筒**顶面**上的顶点（世界 z 最高），看它转起来往哪边走
            top = max(mesh.data.vertices,
                      key=lambda v: (mesh.matrix_world @ v.co).z)
            p1 = (mesh.matrix_world @ top.co).copy()
            sc.frame_set(4); bpy.context.view_layer.update()
            p2 = (mesh.matrix_world @ top.co).copy()
            above = (p1.z - axis_z) > 0
            dx = p2.x - p1.x
            good = (dx > 0) if above else (dx < 0)
            out.append(f"滚筒{'顶' if above else '底'}面 dx={dx*1000:+.3f}mm -> "
                       f"{'与工件同向 ✓' if good else '方向反了 ✗'}")

    # 5) 逐线校验产品尺寸 —— 三条线的工件现在**不一样**了，
    #    只验 1 号线等于没验
    for suf in [l[-3:] for l in LINES_ENABLED]:
        L = CONV_LEN[f"LINE_{suf}"]
        P = pitch(suf)
        pl = plate_bl(suf)
        _x, _p, k, _span = product_layout(suf)
        xs = [product_x(i, 0.0, suf) for i in range(k)]
        lo, hi = min(xs) - pl[0] / 2, max(xs) + pl[0] / 2
        fits = (lo >= -L / 2 - 0.001) and (hi <= L / 2 + 0.001)
        out.append(f"LINE_{suf} 工件 {pl[0]*1000:.0f}×{pl[1]*1000:.0f}×{pl[2]*1000:.1f}mm "
                   f"步距 {P*1000:.1f}mm 共 {k} 片，带面 x[{lo:+.3f},{hi:+.3f}] 限 ±{L/2:.2f} -> "
                   f" {'不越界、不叠料 ✓' if fits and pl[0] < P else '越界或叠料 ✗'}")

    sc.frame_set(1)
    for line in out:
        print("VERIFY " + line)
    return out


def main():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    fps = int(argv[0]) if len(argv) > 0 else 24
    seconds = float(argv[1]) if len(argv) > 1 else 12.0
    animate(fps=fps, seconds=seconds)
    verify()


if __name__ == "__main__":
    main()
