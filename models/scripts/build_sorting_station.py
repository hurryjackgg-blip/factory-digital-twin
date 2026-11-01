# -*- coding: utf-8 -*-
"""CCD 视觉分拣台（气缸剔除，小型工件）—— 按《设备1.docx》image4 重建。

参考图：D:/QQdowload/设备1.docx -> word/media/image4.png
形态：
  * 深色（近黑）40×40 型材框，四面玻璃门，浅灰顶板（两片 + 中缝 + 锁扣）
  * 顶部左前三色灯（红/黄/绿），独立节点 status_light
  * 左前灰色大箱（落地）+ 箱顶阶梯块（两级台阶 + 立柱 + 向左悬臂）
  * 右前白色工作台（深色包边、双门、侧检修口）+ 斜置面板、支架、绿色 PCB
  * 内部：相机 + 环形光源、导向立柱、控制盒、气缸剔除机构（ejector）

放置：包住主输送机 +x 末端（CONVEYOR_001 x=-0.75~+0.75）。
      电机顶面 0.747 < 带面 0.75，所以站内直通，不需要另做内部输送带。

只建进 Blender，**不导出 GLB**。每完成一段就同步 models/layout.json。

用法（在本机正在运行的 Blender 里执行）：
    python blender_bridge.py codefile build_sorting_station.py
"""
import bpy
import bmesh
import importlib
import json
import math
import os
import sys
from collections import OrderedDict

from mathutils import Matrix, Vector

HERE = r"C:\dev\chizhouxueyuan25jike2ban2\models\scripts"
LAYOUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\layout.json"
sys.path.insert(0, HERE)
import build_factory as BF  # noqa: E402
importlib.reload(BF)

CODE = "VISION_001"
DTYPE = "VISION"

# ---- 总体尺寸（three.js 坐标：x 输送方向，y 高，z 横向） ----
X0, X1 = 0.42, 1.70          # 主箱体型材外缘
Z0, Z1 = -0.42, 0.72         # 主箱体前后外缘
Y_LO, Y_HI = 0.62, 1.88      # 主箱体型材底/顶（中心线区）
Y_TOP_PANEL = 1.885          # 顶板中心
DOOR_Y0, DOOR_Y1 = 0.825, 1.655

TH = 0.53                     # 斜置面板 30.4°（自竖直面向后仰）
PANEL_C = (1.97, 1.22, -0.76)

# 灰箱/工作台放在主箱 +z 侧（操作侧，也是 ThreeScene 默认相机一侧）。
# 参考图里它们是“左灰箱、右白台”；three.js 从 +z 看时 +x 在右，
# 所以灰箱仍放低 x、工作台放高 x。Z() 把原来按 -z 侧写的坐标镜像过去，
# 同时让出 20mm 间隙（原后表面 -0.44 -> 新前表面 +0.74）。
Z_OFF = 0.30
def Z(z):
    return -z + Z_OFF

# 剔除路径（three.js 坐标）
# 推料中心 x=0.56：末端滚筒占 x 0.662~0.748，滑道最多到 x=0.62
REJ_X = 0.56
REJ_OPEN_X0, REJ_OPEN_X1 = 0.46, 0.66   # 灰箱内侧开口 / 主箱压条开口
REJ_OPEN_Y0, REJ_OPEN_Y1 = 0.64, 0.78
WIN_X0, WIN_X1 = 0.48, 0.70             # 输送机侧梁推料窗口（也给出料导料板让位）
WIN_Y0, WIN_Y1 = 0.655, 0.800
WIN_Z0, WIN_Z1 = 0.045, 0.130

# --------------------------------------------------------------------------
# 材质（先按规范名复用已有材质，避免重复建 .001）
# --------------------------------------------------------------------------

def _principled(material):
    for n in material.node_tree.nodes:
        if n.bl_idname == "ShaderNodeBsdfPrincipled":
            return n
    return None


def _sock(node, identifier):
    for s in node.inputs:
        if s.identifier == identifier:
            return s.default_value
    return None


def M(hex_str, metalness, roughness, **kw):
    """优先复用具名材质；参数不一致才新建。"""
    alpha = kw.get("alpha", 1.0)
    name = f"mat_{hex_str.lstrip('#')}_{metalness:.2f}_{roughness:.2f}_1.00"
    ex = bpy.data.materials.get(name)
    if ex is not None and ex.use_nodes:
        bsdf = _principled(ex)
        if bsdf is not None:
            want = BF.hex_to_linear_rgba(hex_str, alpha)
            col = _sock(bsdf, "Base Color")
            ok = (col is not None
                  and all(abs(col[i] - want[i]) < 2e-4 for i in range(3))
                  and abs(_sock(bsdf, "Metallic") - metalness) < 2e-3
                  and abs(_sock(bsdf, "Roughness") - roughness) < 2e-3
                  and abs(_sock(bsdf, "Alpha") - alpha) < 2e-3)
            if ok:
                return ex
    return BF.mat(hex_str, metalness, roughness, **kw)


M_DARK    = M("#1e2226", 0.55, 0.38, surface="metal")     # 深色型材
M_DARK2   = M("#2c3136", 0.45, 0.45, surface="dark")      # 深色附件
M_DOOR    = M("#b9bbb8", 0.30, 0.45, surface="painted")   # 门框灰
M_GLASS   = M("#cfe0ea", 0.02, 0.08, alpha=0.18, surface="glass")
M_TOP     = M("#c9cccb", 0.20, 0.50, surface="painted")   # 顶板/侧板浅灰
M_BOX     = M("#7d838a", 0.25, 0.55, surface="painted")   # 灰箱
M_BOX_TOP = M("#8c9298", 0.25, 0.55, surface="painted")
M_WHITE   = M("#e9eae7", 0.10, 0.50, surface="painted")   # 工作台白
M_BENCHD  = M("#8f9396", 0.25, 0.50, surface="painted")   # 工作台门板
M_PANEL   = M("#7f8588", 0.20, 0.55, surface="painted")   # 斜置面板内板
M_BLACK   = M("#16191c", 0.30, 0.55, surface="dark")
M_STEEL   = M("#b5c2c6", 0.80, 0.25, surface="metal")
M_CHROME  = M("#d5d8dc", 1.00, 0.12, surface="metal")
M_ALU     = M("#c2c6cb", 0.85, 0.34, surface="metal")
M_RUBBER  = M("#1c1e20", 0.05, 0.72, surface="rubber")
M_BLUE    = M("#2a5fa8", 0.15, 0.45, surface="painted")
M_PCB     = M("#2f7d4f", 0.10, 0.55, surface="painted")
M_SCREEN  = M("#0d1317", 0.00, 0.06, surface="glass",
              emission="#12303f", emission_strength=0.5,
              coat=1.0, coat_rough=0.02)
M_RED     = M("#c0392b", 0.10, 0.26, surface="glass")
M_AMBER   = M("#d68910", 0.10, 0.26, surface="glass")
M_GREEN   = M("#1e8449", 0.10, 0.26, surface="glass")

# --------------------------------------------------------------------------
# 分段资产：每 flush 一次就落成网格对象，便于每段同步 layout
# --------------------------------------------------------------------------

class Staged(BF.Asset):
    def __init__(self, code, dtype):
        super().__init__(code, dtype)
        self._used = set(bpy.data.objects.keys())

    def flush(self):
        made = []
        for node_obj, buckets in self._buckets.items():
            for _mat_name, (bm, material) in buckets.items():
                surface = material.get("surface", "static")
                parts = material.name.split("_")
                hexbit = parts[1] if len(parts) > 1 else "x"
                base = self.code if node_obj is self.root else node_obj.name
                name = f"{base}__{surface}_{hexbit}"
                n = 1
                while name in self._used:
                    n += 1
                    name = f"{base}__{surface}_{hexbit}{n}"
                self._used.add(name)

                mesh = bpy.data.meshes.new(name)
                bm.to_mesh(mesh)
                bm.free()
                BF.autosmooth(mesh)
                mesh.materials.append(material)
                obj = bpy.data.objects.new(name, mesh)
                bpy.context.scene.collection.objects.link(obj)
                obj.parent = node_obj
                obj.matrix_parent_inverse = Matrix.Identity(4)
                obj["deviceCode"] = self.code
                made.append(obj)
        self._buckets = {obj: OrderedDict() for obj in self.nodes.values()}
        bpy.context.view_layer.update()
        return made


# --------------------------------------------------------------------------
# 通用零件
# --------------------------------------------------------------------------

def foot(a, x, z, top_y=0.045, pad_r=0.030):
    stem = top_y - 0.014
    if stem > 0.002:
        a.put(BF.geom_cyl(0.006, stem, [x, 0.014 + stem / 2.0, z],
                          axis="y", segments=10), M_STEEL)
    a.put(BF.geom_cyl(pad_r, 0.014, [x, 0.007, z], axis="y",
                      segments=16), M_RUBBER)


def handle(a, pos, size, axis="y"):
    a.put(BF.geom_box(size, pos, bevel=0.001), M_BLACK)


def door(a, cx, cy, cz, w, h, plane, handle_at=None):
    """玻璃门：灰门框 + 3mm 玻璃。玻璃边缘压进门框 5mm（搭接 >1mm）。"""
    t = 0.030
    bar = 0.040
    if plane == "z":
        for yy in (cy - h / 2.0 + bar / 2.0, cy + h / 2.0 - bar / 2.0):
            a.put(BF.geom_box([w, bar, t], [cx, yy, cz], bevel=0.001), M_DOOR)
        for xx in (cx - w / 2.0 + bar / 2.0, cx + w / 2.0 - bar / 2.0):
            a.put(BF.geom_box([bar, h - 0.074, t], [xx, cy, cz],
                              bevel=0.001), M_DOOR)
        a.put(BF.geom_box([w - 0.070, h - 0.070, 0.003],
                          [cx, cy, cz], bevel=0.0), M_GLASS)
    else:  # plane == "x"
        for yy in (cy - h / 2.0 + bar / 2.0, cy + h / 2.0 - bar / 2.0):
            a.put(BF.geom_box([t, bar, w], [cx, yy, cz], bevel=0.001), M_DOOR)
        for zz in (cz - w / 2.0 + bar / 2.0, cz + w / 2.0 - bar / 2.0):
            a.put(BF.geom_box([t, h - 0.074, bar], [cx, cy, zz],
                              bevel=0.001), M_DOOR)
        a.put(BF.geom_box([0.003, h - 0.070, w - 0.070],
                          [cx, cy, cz], bevel=0.0), M_GLASS)
    if handle_at:
        handle(a, handle_at, (0.018, 0.110, 0.020) if plane == "z"
               else (0.020, 0.110, 0.018))


# --------------------------------------------------------------------------
# 清理旧 VISION（含旧 VISION_TL_* 三色灯）
# --------------------------------------------------------------------------

def child_node(root, base):
    """找根节点下的契约节点。Blender 对象名全局唯一，其他资产已经占用
    status_light / status_light.001 ...，所以新节点可能带数字后缀。
    animate_lines._is_node 接受这种后缀；导出到独立场景时才会是精确名。"""
    for o in root.children:
        if o.type != "EMPTY":
            continue
        if o.name == base:
            return o
        if o.name.startswith(base + ".") and o.name[len(base) + 1:].isdigit():
            return o
    return None


def clear_old():
    kill = set()
    old = bpy.data.objects.get(CODE)
    if old is not None:
        kill.add(old)
        kill.update(old.children_recursive)
    for o in list(bpy.data.objects):
        if o.name.startswith(CODE + "__") or o.name.startswith("VISION_TL"):
            kill.add(o)
    for o in list(kill):
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.context.view_layer.update()
    print(f"### 已移除旧 VISION 对象 {len(kill)} 个")


# --------------------------------------------------------------------------
# 输送机侧梁推料窗口（剔除路径的唯一跨资产改动）
# --------------------------------------------------------------------------

def _remove_obj(name):
    o = bpy.data.objects.get(name)
    if o is None:
        return
    me = o.data if o.type == "MESH" else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)


def cut_conveyor_window():
    """在 CONVEYOR_001 的 +z 侧梁开推料窗口，并加不锈钢窗口边框。

    不切口：输送机末端滚筒在 x 0.662~0.748，工位取 x=0.56，滑道最远到 0.62。
    切窗口是为了让 95mm 行程的推板和料片能真正越过侧梁进入滑道。
    """
    root = bpy.data.objects.get("CONVEYOR_001")
    _remove_obj("CONVEYOR_001__reject_bezel")
    if root is None:
        print("### 场景无 CONVEYOR_001，跳过推料窗口（单资产预览时正常）")
        return

    if not root.get("rejectWindowCutV4", False):
        # 5.2 的 BOOLEAN 对这种多岛型材网格只加顶点、不真正切穿；改用
        # bisect + 删除窗口内面的确定性切法。
        for name in ("CONVEYOR_001__metal_c2c6cb",
                     "CONVEYOR_001__metal_8d9aa0"):
            o = bpy.data.objects.get(name)
            if o is None:
                continue
            bm = bmesh.new()
            bm.from_mesh(o.data)
            for xx in (WIN_X0, WIN_X1):
                geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
                bmesh.ops.bisect_plane(
                    bm, geom=geom, plane_co=(xx, 0.0, 0.0),
                    plane_no=(1.0, 0.0, 0.0),
                    clear_inner=False, clear_outer=False)
            bm.faces.ensure_lookup_table()
            kill = []
            for f in bm.faces:
                c = o.matrix_world @ f.calc_center_median()
                jz = -c.y
                jy = c.z
                if (WIN_X0 - 1e-6 < c.x < WIN_X1 + 1e-6
                        and WIN_Z0 - 1e-6 < jz < WIN_Z1 + 1e-6
                        and WIN_Y0 - 1e-6 < jy < WIN_Y1 + 1e-6):
                    kill.append(f)
            bmesh.ops.delete(bm, geom=kill, context="FACES")
            loose = [v for v in bm.verts if not v.link_faces]
            if loose:
                bmesh.ops.delete(bm, geom=loose, context="VERTS")
            bm.to_mesh(o.data)
            bm.free()
            o.data.update()
            print(f"### 侧梁推料窗口已切：{name} 删除面={len(kill)} "
                  f"剩余verts={len(o.data.vertices)}")
        root["rejectWindowCutV4"] = True

    # 窗口边框：属于 CONVEYOR_001，包住切口，让窗口看起来是加工出来的
    bars = (
        ([0.280, 0.020, 0.020], [0.600, 0.800, 0.095]),
        ([0.280, 0.020, 0.020], [0.600, 0.645, 0.095]),
        ([0.020, 0.185, 0.020], [0.470, 0.7275, 0.095]),
        ([0.020, 0.185, 0.020], [0.730, 0.7275, 0.095]),
    )
    bm = bmesh.new()
    for size, pos in bars:
        g = BF.geom_box(size, pos, bevel=0.001)
        tmp = bpy.data.meshes.new("_bezel_tmp")
        g.to_mesh(tmp)
        g.free()
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    mesh = bpy.data.meshes.new("CONVEYOR_001__reject_bezel")
    bm.to_mesh(mesh)
    bm.free()
    BF.autosmooth(mesh)
    mesh.materials.append(M_STEEL)
    ob = bpy.data.objects.new("CONVEYOR_001__reject_bezel", mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = root
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob["deviceCode"] = "CONVEYOR_001"
    bpy.context.view_layer.update()
    print("### 已加输送机推料窗口边框 CONVEYOR_001__reject_bezel")


def sync_conveyor_layout():
    """把推料窗口和边框记录进 CONVEYOR_001 的 layout 段。"""
    root = bpy.data.objects.get("CONVEYOR_001")
    if root is None:
        return
    bpy.context.view_layer.update()
    xs, ys, zs = [], [], []
    for o in root.children_recursive:
        if o.type != "MESH":
            continue
        for c in o.bound_box:
            v = o.matrix_world @ Vector(c)
            xs.append(v.x)
            ys.append(v.z)
            zs.append(-v.y)
    if not xs:
        return

    def r(v):
        v = round(v, 4)
        return 0.0 if abs(v) < 5e-5 else v

    with open(LAYOUT, "r", encoding="utf-8") as f:
        doc = json.load(f)
    dev = doc.setdefault("devices", {}).setdefault("CONVEYOR_001", {})
    dev["bbox"] = {
        "min": [r(min(xs)), r(min(ys)), r(min(zs))],
        "size": [r(max(xs) - min(xs)), r(max(ys) - min(ys)),
                 r(max(zs) - min(zs))],
    }
    dev["modifications"] = [{
        "type": "rejectWindow",
        "reason": "CCD 视觉分拣台气缸剔除路径",
        "windowJs": {
            "x": [WIN_X0, WIN_X1],
            "y": [WIN_Y0, WIN_Y1],
            "z": [WIN_Z0, WIN_Z1],
        },
        "bezelObject": "CONVEYOR_001__reject_bezel",
    }]
    dev["modifiedInBlender"] = True
    dev["exportNote"] = ("+z 侧梁推料窗口与窗口边框只在活场景里，"
                         "CONVEYOR_001.glb 尚未重导出。")
    with open(LAYOUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("### CONVEYOR_001 layout 已同步推料窗口")


# --------------------------------------------------------------------------
# 段 1：型材框 + 四面玻璃门 + 顶板 + 三色灯
# --------------------------------------------------------------------------

def stage_enclosure(a):
    # 底座：四根 40 型材腿 + 上下两圈横撑 + 可调地脚
    leg_x = (0.44, 1.66)
    leg_z = (-0.38, 0.68)
    for x in leg_x:
        for z in leg_z:
            # 腿下端压进地脚螺纹杆 10mm，上端与上圈横撑搭接 20mm
            a.put(BF.geom_profile(0.58, [x, 0.310, z], axis="y",
                                  size=0.04), M_DARK)
            foot(a, x, z, 0.030)
    for y in (0.16, 0.60):
        for z in leg_z:
            a.put(BF.geom_profile(1.30, [1.05, y, z], axis="x",
                                  size=0.04), M_DARK)
        for x in leg_x:
            if x < 0.5:
                # 进料侧横撑必须让开输送机/侧梁（z ±0.116），否则会穿模
                for z0, z1 in ((-0.38, -0.16), (0.16, 0.68)):
                    a.put(BF.geom_profile(z1 - z0, [x, y, (z0 + z1) / 2.0],
                                          axis="z", size=0.04), M_DARK)
            else:
                a.put(BF.geom_profile(1.10, [x, y, 0.15], axis="z",
                                      size=0.04), M_DARK)

    # 四角立柱：从底座上圈一直顶到顶框（与横撑搭接 40mm）
    for x in (0.44, 1.66):
        for z in (-0.40, 0.70):
            a.put(BF.geom_profile(1.30, [x, 1.23, z], axis="y",
                                  size=0.04), M_DARK)

    # 顶框 + 底框（底部进料侧横撑同样让开输送机）
    for y in (0.66, 1.86):
        for z in (-0.40, 0.70):
            if z > 0 and y < 1.0:
                # +z 底框横梁让开剔除滑道
                for x0, x1 in ((0.40, REJ_OPEN_X0), (REJ_OPEN_X1, 1.70)):
                    a.put(BF.geom_profile(x1 - x0, [(x0 + x1) / 2.0, y, z],
                                          axis="x", size=0.04), M_DARK)
            else:
                a.put(BF.geom_profile(1.30, [1.05, y, z], axis="x",
                                      size=0.04), M_DARK)
        for x in (0.44, 1.66):
            if x < 0.5 and y < 1.0:
                for z0, z1 in ((-0.40, -0.16), (0.16, 0.70)):
                    a.put(BF.geom_profile(z1 - z0, [x, y, (z0 + z1) / 2.0],
                                          axis="z", size=0.04), M_DARK)
            else:
                a.put(BF.geom_profile(1.14, [x, y, 0.15], axis="z",
                                      size=0.04), M_DARK)

    # 门洞上/下横梁（四面）
    for y in (0.80, 1.68):
        for z in (-0.40, 0.70):
            a.put(BF.geom_profile(1.30, [1.05, y, z], axis="x",
                                  size=0.04), M_DARK)
        for x in (0.44, 1.66):
            a.put(BF.geom_profile(1.14, [x, y, 0.15], axis="z",
                                  size=0.04), M_DARK)

    # 四面玻璃门（每面两扇，门扇宽高按面分配）
    fy = (DOOR_Y0 + DOOR_Y1) / 2.0
    fh = DOOR_Y1 - DOOR_Y0
    # 前 / 后（法向 z）
    for cz, xs in ((-0.42, (0.465, 1.045, 1.055, 1.635)),
                   (0.72, (0.465, 1.045, 1.055, 1.635))):
        door(a, (xs[0] + xs[1]) / 2.0, fy, cz, xs[1] - xs[0], fh, "z")
        door(a, (xs[2] + xs[3]) / 2.0, fy, cz, xs[3] - xs[2], fh, "z")
    # 左 / 右（法向 x）
    for cx, zs in ((0.42, (-0.395, 0.135, 0.165, 0.695)),
                   (1.70, (-0.395, 0.135, 0.165, 0.695))):
        door(a, cx, fy, (zs[0] + zs[1]) / 2.0, zs[1] - zs[0], fh, "x")
        door(a, cx, fy, (zs[2] + zs[3]) / 2.0, zs[3] - zs[2], fh, "x")

    # 门洞上/下压条灰板（3mm，中心落在型材外平面，搭接型材 >1mm）
    # 上门带：y 1.70~1.84，四面都封；下门带：y 0.69~0.82，左面留输送带入料口
    a.put(BF.geom_box([1.240, 0.140, 0.003], [1.05, 1.770, -0.42],
                      bevel=0.0), M_TOP)
    a.put(BF.geom_box([1.240, 0.090, 0.003], [1.05, 0.705, -0.42],
                      bevel=0.0), M_TOP)
    # +z 下压条让出剔除滑道的落料口 x 0.46~0.66
    a.put(BF.geom_box([1.240, 0.140, 0.003], [1.05, 1.770, 0.72],
                      bevel=0.0), M_TOP)
    for x0, x1 in ((0.43, REJ_OPEN_X0), (REJ_OPEN_X1, 1.67)):
        a.put(BF.geom_box([x1 - x0, 0.090, 0.003],
                          [(x0 + x1) / 2.0, 0.705, 0.72], bevel=0.0), M_TOP)
    a.put(BF.geom_box([0.003, 0.140, 1.100], [1.70, 1.770, 0.15],
                      bevel=0.0), M_TOP)
    # 右面下压条让出包装段出料口（z 0.08~0.32，出料带在 z=0.20）
    for z0, z1 in ((-0.42, 0.08), (0.32, 0.72)):
        a.put(BF.geom_box([0.003, 0.090, z1 - z0],
                          [1.70, 0.705, (z0 + z1) / 2.0],
                          bevel=0.0), M_TOP)
    # 左面（进料侧）：只用上门带；下门带让开 100mm 带宽，避免切断皮带
    a.put(BF.geom_box([0.003, 0.140, 1.100], [0.42, 1.770, 0.15],
                      bevel=0.0), M_TOP)
    # 输送机侧梁外缘到 z=±0.116，所以开口取 ±0.14
    for zz, ww in ((-0.270, 0.260), (0.420, 0.560)):
        a.put(BF.geom_box([0.003, 0.090, ww], [0.42, 0.705, zz],
                          bevel=0.0), M_TOP)

    # 门把手（前后各两只、左右各两只），装在门缝两侧
    for xx in (1.035, 1.065):
        # 拉手压进门框 7mm（只贴端面会被判成悬空）
        handle(a, (xx, 1.15, -0.437), (0.016, 0.110, 0.018))
        handle(a, (xx, 1.15, 0.737), (0.016, 0.110, 0.018))
    for zz in (0.128, 0.172):
        handle(a, (0.403, 1.15, zz), (0.018, 0.110, 0.016))
        handle(a, (1.717, 1.15, zz), (0.018, 0.110, 0.016))

    # 铰链小块（银）：必须同时咬住门框和上下横梁，否则整扇门算悬空
    for yy in (0.805, 1.675):
        for xx in (0.49, 1.02, 1.10, 1.61):
            a.put(BF.geom_box([0.035, 0.075, 0.030], [xx, yy, -0.42],
                              bevel=0.001), M_STEEL)
            a.put(BF.geom_box([0.035, 0.075, 0.030], [xx, yy, 0.72],
                              bevel=0.001), M_STEEL)
        for zz in (-0.36, 0.11, 0.19, 0.66):
            a.put(BF.geom_box([0.060, 0.075, 0.035], [0.42, yy, zz],
                              bevel=0.001), M_STEEL)
            a.put(BF.geom_box([0.060, 0.075, 0.035], [1.70, yy, zz],
                              bevel=0.001), M_STEEL)

    # 顶板两片 + 中缝 + 锁扣（板厚 20mm，坐在顶框上，搭接 5mm）
    for zc in (-0.1275, 0.4275):
        a.put(BF.geom_box([1.18, 0.020, 0.550], [1.05, Y_TOP_PANEL, zc],
                          bevel=0.0015), M_TOP)
    a.put(BF.geom_box([1.18, 0.006, 0.010], [1.05, 1.897, 0.15],
                      bevel=0.0), M_DARK2)
    for xx in (0.78, 1.32):
        a.put(BF.geom_box([0.070, 0.012, 0.036], [xx, 1.899, 0.15],
                          bevel=0.001), M_BLACK)
        a.put(BF.geom_cyl(0.006, 0.026, [xx, 1.910, 0.15], axis="z",
                          segments=10), M_STEEL)

    # 型材角件（浅灰小块 + 深色螺栓头）
    for x in (0.44, 1.66):
        for z in (-0.40, 0.70):
            for y in (0.66, 1.86):
                a.put(BF.geom_box([0.076, 0.060, 0.076], [x, y, z],
                                  bevel=0.001), M_STEEL)
                a.put(BF.geom_cyl(0.005, 0.010, [x, y, z], axis="y",
                                  segments=8), M_DARK2)

    # 操作侧（+z）门右侧铭牌
    a.put(BF.geom_box([0.086, 0.030, 0.003], [1.60, 1.00, 0.7335],
                      bevel=0.0), M_DARK2)
    a.put(BF.geom_box([0.100, 0.040, 0.003], [1.60, 1.00, 0.7355],
                      bevel=0.0), M_WHITE)

    # 顶部三色灯：独立空物体 status_light（操作侧左前角，+z 一侧）
    sl = a.node("status_light", a.code, [0.47, 1.895, 0.62])
    a.put(BF.geom_box([0.070, 0.012, 0.050], [0, 0, 0], bevel=0.001),
          M_STEEL, node=sl)
    a.put(BF.geom_cyl(0.007, 0.170, [0, 0.090, 0], axis="y", segments=12),
          M_CHROME, node=sl)
    a.put(BF.geom_cyl(0.024, 0.030, [0, 0.190, 0], axis="y", segments=16),
          M_BLACK, node=sl)
    # 每节镜片相互压 1~3mm（同轴圆片只靠端面贴合会被判成悬空）
    for yy, mm in ((0.226, M_RED), (0.267, M_AMBER), (0.308, M_GREEN)):
        a.put(BF.geom_cyl(0.027, 0.044, [0, yy, 0], axis="y", segments=20),
              mm, node=sl)
    a.put(BF.geom_cyl(0.028, 0.014, [0, 0.336, 0], axis="y", segments=16),
          M_BLACK, node=sl)


# --------------------------------------------------------------------------
# 段 2：左侧灰色大箱 + 阶梯块
# --------------------------------------------------------------------------

def stage_gray_box(a):
    zc = Z(-0.75)
    # ---- 空心收料箱：底板 + 四壁 + 顶盖 ----
    a.put(BF.geom_box([0.780, 0.020, 0.620], [0.75, 0.010, zc],
                      bevel=0.002), M_BOX)
    a.put(BF.geom_box([0.020, 0.980, 0.620], [0.370, 0.490, zc],
                      bevel=0.002), M_BOX)
    a.put(BF.geom_box([0.020, 0.980, 0.620], [1.130, 0.490, zc],
                      bevel=0.002), M_BOX)
    a.put(BF.geom_box([0.780, 0.980, 0.020], [0.750, 0.490, 1.350],
                      bevel=0.002), M_BOX)

    # 靠带侧（z=0.74~0.76）留落料口：x 0.46~0.66，y 0.64~0.78
    a.put(BF.geom_box([0.100, 0.980, 0.020], [0.410, 0.490, 0.750],
                      bevel=0.002), M_BOX)
    a.put(BF.geom_box([0.480, 0.980, 0.020], [0.900, 0.490, 0.750],
                      bevel=0.002), M_BOX)
    a.put(BF.geom_box([REJ_OPEN_X1 - REJ_OPEN_X0, REJ_OPEN_Y0, 0.020],
                      [REJ_X, REJ_OPEN_Y0 / 2.0, 0.750],
                      bevel=0.002), M_BOX)
    a.put(BF.geom_box([REJ_OPEN_X1 - REJ_OPEN_X0, 0.980 - REJ_OPEN_Y1, 0.020],
                      [REJ_X, (0.980 + REJ_OPEN_Y1) / 2.0, 0.750],
                      bevel=0.002), M_BOX)

    # 顶盖压进箱壁 5mm
    a.put(BF.geom_box([0.820, 0.020, 0.660], [0.75, 0.985, zc],
                      bevel=0.0015), M_BOX_TOP)
    # 箱内缓冲垫 + 导料板（导料板从落料口下沿斜向箱内）
    a.put(BF.geom_box([0.700, 0.006, 0.540], [0.750, 0.022, 1.050],
                      bevel=0.0), M_RUBBER)
    a.put(BF.geom_box([0.180, 0.003, 0.404], [0.560, 0.478, 0.885],
                      rot_js=(0.88, 0, 0), bevel=0.0), M_STEEL)

    # 两级台阶（每级都咬进下一层 10mm）
    a.put(BF.geom_box([0.480, 0.110, 0.440], [0.68, 1.045, zc],
                      bevel=0.002), M_BOX)
    a.put(BF.geom_box([0.340, 0.060, 0.340], [0.64, 1.120, zc],
                      bevel=0.002), M_BOX)
    # 立柱（底端咬进箱顶 10mm，顶端与悬臂搭接 40mm）
    a.put(BF.geom_box([0.260, 0.670, 0.380], [0.97, 1.325, zc],
                      bevel=0.002), M_BOX)
    # 悬臂向 -x（低 x 一侧）伸出，和参考图的 Γ 形一致
    a.put(BF.geom_box([0.520, 0.180, 0.420], [0.84, 1.710, zc],
                      bevel=0.002), M_BOX)
    # 台阶靠柱的小方块（与台阶、立柱都咬合）
    a.put(BF.geom_box([0.180, 0.060, 0.200], [0.81, 1.160, zc],
                      bevel=0.0015), M_BOX_TOP)
    # 悬臂下方的小导轨
    a.put(BF.geom_box([0.220, 0.030, 0.100], [0.73, 1.645, zc],
                      bevel=0.001), M_DARK2)


# --------------------------------------------------------------------------
# 段 3：右前白色工作台 + 斜置面板
# --------------------------------------------------------------------------

def tilt_pos(lx, ly, lz=0.0):
    """斜置面板局部坐标 -> three.js 世界坐标（含 +z 侧镜像）。"""
    cx, cy, cz = PANEL_C
    z0 = cz + ly * math.sin(TH) - lz * math.cos(TH)
    return [cx + lx, cy + ly * math.cos(TH) + lz * math.sin(TH), Z(z0)]


# 镜到 +z 侧后，绕 x 的倾斜方向要反号
TILT_ROT = (-TH, 0.0, 0.0)
BRACE_ROT = (-0.600, 0.0, 0.0)


def stage_bench(a):
    bx0, bx1 = 1.52, 2.42
    bz0, bz1 = -1.06, -0.46      # 原始 -z 侧坐标，统一经 Z() 镜像
    by0, by1 = 0.045, 0.88
    px = (1.5375, 2.4025)
    pz = (Z(-1.0425), Z(-0.4775))
    zc = Z(-0.76)
    post = 0.035

    # 深色包边框架
    for x in px:
        for z in pz:
            # 立柱下端压进地脚杆 10mm；上端与顶圈横撑搭接
            a.put(BF.geom_profile(by1 - 0.035, [x, (0.035 + by1) / 2.0, z],
                                  axis="y", size=post), M_DARK)
            foot(a, x, z, by0)
    # 顶圈横撑上移 12.5mm，让 30mm 台面压进横撑而不是只端面贴合
    for y in (by1 - post / 2.0 + 0.0125, by0 + post / 2.0):
        for z in pz:
            a.put(BF.geom_profile(bx1 - bx0, [1.97, y, z], axis="x",
                                  size=post), M_DARK)
        for x in px:
            a.put(BF.geom_profile(bz1 - bz0, [x, y, zc], axis="z",
                                  size=post), M_DARK)

    # 白色台面（四周各出挑 20mm，压在框上）
    a.put(BF.geom_box([bx1 - bx0 + 0.040, 0.030, bz1 - bz0 - 0.040],
                      [1.97, 0.895, zc], bevel=0.002), M_WHITE)

    # 外侧双门 + 门缝 + 拉手（镜像后门面朝 +z）
    for cx, hx in ((1.765, 1.955), (2.195, 2.005)):
        a.put(BF.geom_box([0.390, 0.795, 0.018], [cx, 0.475, Z(-1.058)],
                          bevel=0.001), M_BENCHD)
        a.put(BF.geom_box([0.014, 0.130, 0.020], [hx, 0.520, Z(-1.072)],
                          bevel=0.001), M_BLACK)
    a.put(BF.geom_box([0.052, 0.770, 0.010], [1.980, 0.475, Z(-1.070)],
                      bevel=0.0), M_DARK2)

    # 靠主箱一侧的围板 / 右侧围板 / 左侧围板
    a.put(BF.geom_box([0.860, 0.800, 0.018], [1.97, 0.465, Z(-0.462)],
                      bevel=0.001), M_BENCHD)
    a.put(BF.geom_box([0.018, 0.800, 0.560], [2.418, 0.465, zc],
                      bevel=0.001), M_BENCHD)
    a.put(BF.geom_box([0.018, 0.800, 0.580], [1.525, 0.465, zc],
                      bevel=0.001), M_BENCHD)

    # 左侧检修口：深色凹板（压在侧围板上）+ 银色护架
    a.put(BF.geom_box([0.016, 0.320, 0.300], [1.510, 0.560, Z(-0.78)],
                      bevel=0.001), M_DARK2)
    for yy in (0.415, 0.705):
        a.put(BF.geom_box([0.070, 0.022, 0.320], [1.495, yy, Z(-0.78)],
                          bevel=0.001), M_STEEL)
    for zz in (Z(-0.930), Z(-0.630)):
        a.put(BF.geom_box([0.070, 0.312, 0.022], [1.495, 0.560, zz],
                          bevel=0.001), M_STEEL)

    # ---- 斜置面板：底托板（压进台面 5mm）----
    a.put(BF.geom_box([0.560, 0.020, 0.420], [1.97, 0.915, Z(-0.78)],
                      bevel=0.0015), M_WHITE)
    a.put(BF.geom_box([0.540, 0.050, 0.040], [1.97, 0.9475, Z(-0.970)],
                      bevel=0.001), M_DARK2)

    # 面板外框（4 根）+ 内嵌板
    a.put(BF.geom_box([0.520, 0.035, 0.030], tilt_pos(0, 0.2725),
                      rot_js=TILT_ROT, bevel=0.001), M_TOP)
    a.put(BF.geom_box([0.520, 0.035, 0.030], tilt_pos(0, -0.2725),
                      rot_js=TILT_ROT, bevel=0.001), M_TOP)
    for lx in (-0.2425, 0.2425):
        a.put(BF.geom_box([0.035, 0.550, 0.030], tilt_pos(lx, 0.0),
                          rot_js=TILT_ROT, bevel=0.001), M_TOP)
    a.put(BF.geom_box([0.460, 0.520, 0.006], tilt_pos(0, 0.0),
                      rot_js=TILT_ROT, bevel=0.0), M_PANEL)

    # 两侧支撑板（从台面斜撑到面板两侧）
    for lx in (-0.255, 0.255):
        a.put(BF.geom_box([0.030, 0.340, 0.100],
                          [1.97 + lx, 1.060, Z(-0.825)],
                          rot_js=TILT_ROT, bevel=0.001), M_TOP)

    # 斜拉杆（两侧）：下端插进底托板，上端顶到面板背面
    for bx in (1.74, 2.20):
        a.put(BF.geom_cyl(0.007, 0.500, [bx, 1.1275, 1.1375],
                          axis="y", segments=12, rot_js=(-0.613, 0, 0)),
              M_STEEL)

    # 底板上的绿色 PCB + 元件（PCB 压进托板 5mm，元件压进 PCB 1mm）
    a.put(BF.geom_box([0.240, 0.006, 0.160], [1.97, 0.9265, Z(-0.80)],
                      bevel=0.0), M_PCB)
    for bx, bz in ((1.925, Z(-0.775)), (2.015, Z(-0.825))):
        a.put(BF.geom_box([0.060, 0.012, 0.040], [bx, 0.934, bz],
                          bevel=0.0), M_BLACK)
    a.put(BF.geom_box([0.080, 0.010, 0.020], [1.970, 0.934, Z(-0.735)],
                      bevel=0.0), M_STEEL)

    # 台面左侧小控制盒（底面压进台面 10mm）
    a.put(BF.geom_box([0.100, 0.080, 0.070], [1.620, 0.940, Z(-0.950)],
                      bevel=0.001), M_DARK2)
    a.put(BF.geom_box([0.086, 0.006, 0.050], [1.620, 0.982, Z(-0.950)],
                      bevel=0.0), M_SCREEN)


# --------------------------------------------------------------------------
# 段 4：内部相机、导向架、气路、剔除气缸
# --------------------------------------------------------------------------

def stage_interior(a):
    # 相机立柱 + 横臂（立柱顶端咬进顶板 5mm）
    cam_x = 0.50
    a.put(BF.geom_profile(0.780, [cam_x, 1.490, 0.30], axis="y",
                          size=0.035), M_ALU)
    a.put(BF.geom_profile(0.320, [cam_x, 1.180, 0.16], axis="z",
                          size=0.030), M_ALU)
    # 相机吊架：把相机顶部和横臂底面连起来（原来差 20mm，整台相机悬空）
    a.put(BF.geom_box([0.030, 0.060, 0.030], [cam_x, 1.155, 0.010],
                      bevel=0.001), M_ALU)
    a.put(BF.geom_box([0.050, 0.100, 0.050], [cam_x, 1.095, 0.010],
                      bevel=0.001), M_DARK2)
    a.put(BF.geom_cyl(0.014, 0.030, [cam_x, 1.040, 0.010], axis="y",
                      segments=16), M_DARK)
    a.put(BF.geom_cyl(0.036, 0.008, [cam_x, 1.023, 0.010], axis="y",
                      segments=20), M_CHROME)
    a.put(BF.geom_cyl(0.028, 0.010, [cam_x, 1.023, 0.010], axis="y",
                      segments=20), M_AMBER)
    # 相机线缆：相机 -> 横臂 -> 立柱 -> 后背板接线盒
    a.put(BF.geom_cable([[cam_x, 1.130, 0.020],
                         [cam_x, 1.180, 0.090],
                         [cam_x, 1.180, 0.300],
                         [cam_x, 1.500, 0.330],
                         [cam_x, 1.700, 0.330],
                         [cam_x, 1.700, 0.600],
                         [0.55, 1.550, 0.680]], 0.003, segments=8),
          M_RUBBER)
    a.put(BF.geom_box([0.120, 0.140, 0.060], [0.55, 1.550, 0.690],
                      bevel=0.001), M_DARK2)

    # 内部导向立柱 + 横撑（立柱顶压进顶板 5mm，否则整组悬空）
    for x in (0.50, 1.58):
        a.put(BF.geom_profile(1.240, [x, 1.260, 0.42], axis="y",
                              size=0.030), M_ALU)
    for y in (0.900, 1.260):
        a.put(BF.geom_profile(1.080, [1.04, y, 0.42], axis="x",
                              size=0.024), M_ALU)

    # 小控制盒挂在内侧左导向立柱上
    a.put(BF.geom_box([0.160, 0.220, 0.120], [0.52, 1.350, 0.420],
                      bevel=0.0015), M_DARK2)
    a.put(BF.geom_box([0.120, 0.150, 0.004], [0.52, 1.350, 0.481],
                      bevel=0.0), M_SCREEN)

    # ---- 剔除气缸：缸体固定在主箱下横梁，推板向 +z 伸出 ----
    # x=0.56：末端滚筒从 x=0.662 起，滑道最远到 x=0.62
    x_ej = REJ_X
    y_cyl = 0.795
    z_cyl = -0.195
    # 支架：竖柱咬进前下横梁，横臂托住缸体
    a.put(BF.geom_box([0.050, 0.140, 0.050], [x_ej, 0.710, -0.370],
                      bevel=0.001), M_ALU)
    a.put(BF.geom_box([0.060, 0.030, 0.220], [x_ej, 0.783, -0.250],
                      bevel=0.001), M_ALU)
    # 缸体（蓝色）+ 前后端盖（端盖压进缸体 8~10mm）
    a.put(BF.geom_cyl(0.019, 0.140, [x_ej, y_cyl, z_cyl], axis="z",
                      segments=16), M_BLUE)
    a.put(BF.geom_cyl(0.023, 0.020, [x_ej, y_cyl, z_cyl - 0.072], axis="z",
                      segments=16), M_STEEL)
    a.put(BF.geom_cyl(0.023, 0.020, [x_ej, y_cyl, z_cyl + 0.070], axis="z",
                      segments=16), M_STEEL)
    # 电磁阀 + 蓝色气管（起点在缸体后端盖内，终点在阀块内）
    a.put(BF.geom_box([0.120, 0.100, 0.080], [0.52, 0.690, 0.670],
                      bevel=0.001), M_DARK2)
    # 气管从缸体后盖绕到带面上方，避免从输送机侧梁中间穿过去
    a.put(BF.geom_cable([[x_ej, y_cyl, z_cyl - 0.080],
                         [x_ej, 0.820, -0.300],
                         [0.58, 0.850, 0.000],
                         [0.55, 0.850, 0.500],
                         [0.52, 0.720, 0.660]], 0.004, segments=8), M_BLUE)

    # 可动节点 ejector：空物体在缸体中心；前端契约要求名字精确匹配
    ej = a.node("ejector", a.code, [x_ej, y_cyl, z_cyl])
    # 活塞杆：静止时尾端在缸内 10mm，伸出 95mm 后尾端仍不脱出
    a.put(BF.geom_cyl(0.007, 0.200, [0, 0, 0.040], axis="z",
                      segments=12), M_CHROME, node=ej)
    # 推板：3mm 薄板；下缘 0.7505 高于皮带面 0.750 和侧护边顶 0.748
    # 静止前缘 -0.0535，伸出 95mm 到 +0.0415，把料片送进 z=0.05 起的滑道
    a.put(BF.geom_box([0.055, 0.052, 0.003], [0, -0.0185, 0.140],
                      bevel=0.0), M_STEEL, node=ej)


# --------------------------------------------------------------------------
# 段 5：剔除滑道 + 箱口法兰
# --------------------------------------------------------------------------

def stage_reject_path(a):
    # 滑道宽 0.10，中心 x=0.55；右侧 x 0.61~0.65 留给包装出料导料板
    ch_x = 0.55
    # 平段：地板顶面 0.750（与料片底面平齐），从 z=0.05 穿过侧梁窗口到 z=0.21
    a.put(BF.geom_box([0.100, 0.003, 0.160], [ch_x, 0.7485, 0.130],
                      bevel=0.0), M_STEEL)
    # 斜段：顶面从 z=0.155/y=0.750 降到 z=0.765/y=0.660
    L = 0.610
    ANG = 0.1465
    a.put(BF.geom_box([0.100, 0.003, L], [ch_x, 0.7035, 0.460],
                      rot_js=(ANG, 0, 0), bevel=0.0), M_STEEL)
    # 平段/斜段之间的过渡板，保证两级地板实体相交
    a.put(BF.geom_box([0.100, 0.012, 0.004], [ch_x, 0.745, 0.210],
                      bevel=0.0), M_STEEL)
    # 两侧挡边（平段 + 斜段）
    for x in (0.500, 0.600):
        a.put(BF.geom_box([0.003, 0.032, 0.160], [x, 0.7645, 0.130],
                          bevel=0.0), M_STEEL)
        a.put(BF.geom_box([0.003, 0.032, L], [x, 0.7185, 0.4578],
                          rot_js=(ANG, 0, 0), bevel=0.0), M_STEEL)
    # 箱口法兰：四条压进落料口四周的箱壁
    a.put(BF.geom_box([0.040, 0.190, 0.004], [0.480, 0.715, 0.746],
                      bevel=0.0), M_STEEL)
    a.put(BF.geom_box([0.060, 0.190, 0.004], [0.630, 0.715, 0.746],
                      bevel=0.0), M_STEEL)
    a.put(BF.geom_box([0.200, 0.035, 0.004], [0.560, 0.6375, 0.746],
                      bevel=0.0), M_STEEL)
    a.put(BF.geom_box([0.200, 0.035, 0.004], [0.560, 0.7925, 0.746],
                      bevel=0.0), M_STEEL)


# --------------------------------------------------------------------------
# layout.json 同步
# --------------------------------------------------------------------------

MOVE_SPEC = {
    "ejector": {
        "node": "ejector",
        "motion": "推板伸出/缩回",
        "axis": "z",
        "phase": [0.66, 0.90],
        "everyNCycles": 3,
        "restZ": -0.0535,
        "stroke": 0.095,
        "note": "静止时推板前缘 z=-0.0535；伸出 95mm 后到 z=+0.0415，把料片推进"
                "z=0.05 起的滑道。节点原点在缸体中心 (0.56, 0.795, -0.195)，"
                "推板下缘 0.7505，高于皮带面 0.750 和侧护边顶 0.748。",
    },
    "status_light": {
        "node": "status_light",
        "motion": "前端七色染色",
        "note": "顶部三色灯整组（红/黄/绿镜片 + 立杆）挂在空物体 status_light 下；"
                "前端按设备状态重染镜片材质。",
    },
}

COMPONENTS = {
    "enclosure": "深色 40×40 型材框、四面共 8 扇玻璃门、浅灰顶板（两片+中缝锁扣）",
    "stack_light": "顶部三色灯（红/黄/绿，独立节点 status_light）",
    "gray_box": "左前灰色大箱改成空心收料箱：0.78×0.98×0.62 m，靠带侧开落料口",
    "stepped_block": "箱顶阶梯块：两级台阶 + 0.26×0.67×0.38 立柱 + 向左悬臂",
    "reject_bin": "收料箱内部：0.20×0.14 m 落料口、不锈钢导料板、底部缓冲垫",
    "reject_chute": "3mm 滑道：带边平段 → 斜段 → 箱口法兰，穿过输送机侧梁推料窗口",
    "outfeed_port": "主箱右面 z 0.10~0.30 包装出料口，接 z=0.20 出料带",
    "workbench": "右前白色工作台 0.90×0.83×0.60 m，双门 + 侧检修口",
    "tilted_panel": "斜置面板（后仰 30.4°）+ 两侧支撑 + 斜拉杆 + 绿色 PCB",
    "camera": "内部相机、环形光源、导向立柱、接线盒",
    "ejector": "气缸剔除机构：缸体 + 活塞杆 + 推板，推板把料片送入滑道",
}


def sync_layout(stage, made_count):
    bpy.context.view_layer.update()
    root = bpy.data.objects.get(CODE)
    if root is None:
        return
    xs, ys, zs = [], [], []
    for o in root.children_recursive:
        if o.type != "MESH":
            continue
        for c in o.bound_box:
            v = o.matrix_world @ Vector(c)
            xs.append(v.x)
            ys.append(v.z)       # Blender z -> three.js y
            zs.append(-v.y)      # Blender y -> three.js -z
    if not xs:
        return
    def r(v):
        v = round(v, 4)
        return 0.0 if abs(v) < 5e-5 else v

    bbox = {
        "min": [r(min(xs)), r(min(ys)), r(min(zs))],
        "size": [r(max(xs) - min(xs)), r(max(ys) - min(ys)),
                 r(max(zs) - min(zs))],
    }

    with open(LAYOUT, "r", encoding="utf-8") as f:
        doc = json.load(f)

    dev = doc.setdefault("devices", {}).setdefault(CODE, {})
    dev["file"] = f"{CODE}.glb"
    dev["deviceType"] = DTYPE
    dev["displayName"] = "CCD视觉分拣台（气缸剔除，小型工件）"
    dev["rootTransform"] = {
        "position": [0, 0, 0],
        "rotation": [0, 0, 0, 1],
        "scale": [1, 1, 1],
    }
    dev["bbox"] = bbox
    dev["footprint"] = {
        "min": [bbox["min"][0], bbox["min"][2]],
        "max": [r(bbox["min"][0] + bbox["size"][0]),
                r(bbox["min"][2] + bbox["size"][2])],
    }
    dev["reference"] = "D:/QQdowload/设备1.docx -> word/media/image4.png"
    dev["state"] = "blender-only"
    dev["pendingExport"] = True
    dev["exportNote"] = "本轮只建入 Blender，未导出 GLB；导出等用户发话。"
    dev["knownIssues"] = [
        "剔除路径已接通：CONVEYOR_001 的 +z 侧梁在 x 0.48~0.64、"
        "y 0.655~0.800、z 0.045~0.130 开了推料窗口并加了窗口边框；"
        "输送机其余结构和可动节点未改。CONVEYOR_001.glb 尚未重导出。",
        "滑道平段从 z=0.05 起（地板顶面 0.750），位于推料窗口内；斜段到箱口"
        " z=0.76、y≈0.660。推板下缘 0.7505，高于皮带面 0.750 和侧护边顶"
        " 0.748；推板静止/伸出都不与皮带或侧梁相交。",
        "收料箱已改空心：靠带侧落料口 0.20×0.14 m，箱内有导料板和缓冲垫；"
        "箱顶阶梯块仍作为箱顶护罩。",
        "包装段出料口已开在主箱右面 z 0.10~0.30 的下压条上；出料带在 z=0.20，"
        "侧移绕过末端电机（电机在 z=0，顶 0.795），带面仍保持 0.75 m。",
    ]
    dev["buildStage"] = stage
    dev["components"] = dict(COMPONENTS)
    dev["buildSteps"] = doc.get("devices", {}).get(CODE, {}).get("buildSteps", [])

    nodes = []
    for name in ("ejector", "status_light"):
        o = child_node(root, name)
        if o is None:
            continue
        spec = dict(MOVE_SPEC[name])
        spec["node"] = name                 # 前端契约名，恒为不带后缀的名字
        if o.name != name:
            spec["blenderNode"] = o.name     # 活场景里的实际对象名（可能有 .005）
        nodes.append(spec)
    dev["movableNodes"] = nodes

    with open(LAYOUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"### layout.json 已更新：stage={stage} 新增网格={made_count} "
          f"bbox=min{bbox['min']} size{bbox['size']}")


# --------------------------------------------------------------------------
# 主流程
# --------------------------------------------------------------------------

def main():
    clear_old()
    cut_conveyor_window()
    sync_conveyor_layout()
    a = Staged(CODE, DTYPE)
    a.root["deviceCode"] = CODE
    a.root["deviceType"] = DTYPE

    steps = []
    for label, fn in (("enclosure", stage_enclosure),
                      ("gray_box", stage_gray_box),
                      ("workbench", stage_bench),
                      ("interior", stage_interior),
                      ("reject_path", stage_reject_path)):
        fn(a)
        made = a.flush()
        steps.append({"stage": label, "meshesAdded": len(made)})
        bpy.context.view_layer.update()
        # 先写入本段的步骤记录，再同步 bbox
        with open(LAYOUT, "r", encoding="utf-8") as f:
            doc = json.load(f)
        dev = doc.setdefault("devices", {}).setdefault(CODE, {})
        dev["buildSteps"] = list(steps)
        with open(LAYOUT, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
            f.write("\n")
        sync_layout(label, len(made))

    # 最终自检
    bpy.context.view_layer.update()
    root = bpy.data.objects.get(CODE)
    assert root is not None and root.type == "EMPTY", "根节点 VISION_001 缺失"
    for name in ("ejector", "status_light"):
        o = child_node(root, name)
        assert o is not None and o.type == "EMPTY", f"契约节点 {name} 缺失"
        assert o.parent is root, f"契约节点 {name} 未挂到根节点"
        print(f"### 契约节点 {name} -> 活场景对象 {o.name}")
    meshes = [o for o in root.children_recursive if o.type == "MESH"]
    assert meshes, "没有网格"
    for o in meshes:
        assert o.get("deviceCode") == CODE, f"{o.name} 缺 deviceCode"
    print(f"### {CODE} 重建完成：网格 {len(meshes)} 个，"
          f"材质 {len({m.name for o in meshes for m in o.data.materials})} 种")
    print(f"### 契约节点：ejector / status_light 均为独立空物体")
    print(f"### 未导出 GLB（按用户要求）")


main()
