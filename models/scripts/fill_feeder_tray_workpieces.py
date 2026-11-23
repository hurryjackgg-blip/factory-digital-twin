# -*- coding: utf-8 -*-
"""把 1:1 机加工法兰件按孔阵摆进自动上料机（GG-ASM_AF0_ASM）的托盘孔板里，每个小格一件。

幂等：每次运行先删掉上一次由本脚本生成的对象，再按实测孔位重建。
不改动孔板本身、不改动模板工件、不存盘、不导出 GLB。

实测基线（2026-11-21，世界坐标，单位米）
  - 托盘孔板 = 上料机子树里的 `15MM_BAOLILONG_1_0` 系列（1.0215 × 1.0215 × 0.1021）
      `_009`  x -9.7155…-8.6940  y -3.0046…-1.9831  z 0.5617…0.6639（最左、最低）
      `_008`  x -8.5020…-7.4805  y -3.0046…-1.9831  z 0.7068…0.8089（中间）
      `_0`…`_006` x -7.3048…-6.2834  y -3.0046…-1.9831  z 0.6966…1.2645（7 层叠放，顶上那层是 _006）
  - 三块**可用**的板 = `_009` / `_008` / `_007`（`_0`…`_006` 是叠垛里被压住的层，孔被上一层的板体盖住，不填）
    垛共 8 层 `_0`…`_007`，**顶层是 `_007`**（z 1.2400…1.3421），不是 `_006`
  - 每块板 10 × 10 = 100 个孔：间距 89.85 mm，孔口 Ø67.1，孔深 28 mm（板面到孔底）
  - 各板层位：`_009` 孔底 0.6067 / 板面 0.635 / 唇边 0.664
              `_008` 孔底 0.7517 / 板面 0.780 / 唇边 0.809
              `_007` 孔底 1.2849 / 板面 1.314 / 唇边 1.342
  - 三块板的 300 个孔实测**全部空闲**（场景射线复核）
  - 工件 `Workpiece · 机加工法兰件`（mesh `workpiece_machined_flange`，Ø85 × 75，原点在底面中心）
      局部径向轮廓：z 0~0.011 r31 / z 0.02~0.038 r20 / z 0.042~0.055 r31 / z 0.058~0.075 r42.5
      即底部 Ø62 凸台可插入 Ø67 孔，顶盘 Ø85 高出唇边约 17.8 mm，相邻件间隙 4.8 mm

用法（桥里直接跑本文件即可；也可 blender -b --python 本文件）
    改 CONFIG["sheets"] 可增减要填的板，默认三块全填：
        ["15MM_BAOLILONG_1_009", "15MM_BAOLILONG_1_008", "15MM_BAOLILONG_1_007"]
    注意：叠垛只能填**最上面那一层**（`_007`）；填下面的层会被上层的板体包住、看不见（孔口遮挡检查会拦下来）。
"""

import bpy
import json
import math
import traceback
from mathutils import Vector, Matrix

GEN_TAG = "fill_feeder_tray_workpieces"

CONFIG = {
    # 要填满的托盘孔板对象名（可多块）
    "sheets": [
        "15MM_BAOLILONG_1_009",
        "15MM_BAOLILONG_1_008",
        "15MM_BAOLILONG_1_007",
    ],
    # 孔里已经站了东西就跳过（场景射线检测）
    "check_occupied": True,
    # 孔口被别的板压住就整块跳过（叠垛只能填最上层）
    "check_covered": True,
    # 工件来源：优先用已有对象（保持与场景里其它工件同 mesh / 同材质）
    "template_object": "Workpiece \u00b7 \u673a\u52a0\u5de5\u6cd5\u5170\u4ef6",
    "template_mesh": "workpiece_machined_flange",
    # 落位基准：hole_floor = 工件底面贴在孔底；face = 贴在板面（会与孔壁干涉，仅调试用）
    "seat": "hole_floor",
    # 额外抬升（毫米）
    "z_offset_mm": 0.0,
    # 生成物所在集合
    "collection": "Product | \u6599\u76d8\u4e0a\u6599\u4ef6\uff08\u4e0a\u6599\u673a\uff09",
    # 射线扫描分辨率（每边采样点）；320 → 每格约 3.2 mm
    "scan": 320,
    # 判定孔洞的最小像素连通块
    "min_hole_px": 40,
    # 孔中心聚类的容差（毫米）
    "cluster_tol_mm": 30.0,
    # 孔阵期望行列；实测不到这么多时会补空位并报警
    "expect_cols": 10,
    "expect_rows": 10,
    # 幂等清理
    "clean": True,
    # 生成物命名
    "name_fmt": "Workpiece \u00b7 \u6599\u76d8\u4ef6 {sheet}-R{row:02d}C{col:02d}",
    "root_fmt": "TRAY_FEED_{sheet} \u00b7 \u5de5\u4ef6\u9635\u5217",
}


# ---------------------------------------------------------------- 工具
def ensure_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        # 挂到场景根集合下，保证存盘不会被丢弃
        bpy.context.scene.collection.children.link(col)
    else:
        linked = False
        for ch in bpy.context.scene.collection.children:
            if ch == col:
                linked = True
                break
        if not linked:
            bpy.context.scene.collection.children.link(col)
    return col


def purge_previous():
    removed = []
    for o in list(bpy.data.objects):
        if o.get("GEN_SCRIPT") == GEN_TAG:
            removed.append(o.name)
            bpy.data.objects.remove(o, do_unlink=True)
    # 空的生成集合也清掉
    return removed


def bbox_world(o):
    ws = [o.matrix_world @ v.co for v in o.data.vertices]
    mn = [min(w[i] for w in ws) for i in range(3)]
    mx = [max(w[i] for w in ws) for i in range(3)]
    return mn, mx


def cluster(vals, tol):
    vals = sorted(vals)
    groups = []
    for v in vals:
        if groups and (v - groups[-1][-1]) <= tol:
            groups[-1].append(v)
        else:
            groups.append([v])
    return [sum(g) / len(g) for g in groups]


def probe_occupied(scene, dg, x, y, z_face, z_floor, distance=0.09):
    """孔里是否已经站了东西：从孔口下沿 2 mm 处沿 -Z 打场景射线。

    返回 None = 空闲；否则返回占用者名字。
    """
    origin = Vector((x, y, z_face - 0.002))
    hit, loc, _nor, _idx, obj, _mtx = scene.ray_cast(
        dg, origin, Vector((0.0, 0.0, -1.0)), distance=distance)
    if not hit:
        return None
    if loc.z <= z_floor + 0.005:          # 直接打到孔底 → 空
        return None
    if obj is not None and obj.get("GEN_SCRIPT") == GEN_TAG:   # 自己上一批生成的，会被清理掉
        return None
    return obj.name if obj is not None else "unknown"


def probe_covered(scene, dg, sheet, x, y, z_lip, distance=0.5):
    """孔口上方是否被别的板/零件压住（叠垛的下层就是这样）。

    从唇边上方 0.3 m 沿 -Z 打一条：第一个命中的应当是这块板自己（孔底）；
    命中别的对象 = 孔口被盖住，填了也看不见。返回 None = 没被盖住。
    """
    origin = Vector((x, y, z_lip + 0.30))
    hit, loc, _nor, _idx, obj, _mtx = scene.ray_cast(
        dg, origin, Vector((0.0, 0.0, -1.0)), distance=distance)
    if not hit:
        return None
    if obj == sheet:
        return None
    return "%s@z=%.3f" % (obj.name if obj is not None else "unknown", loc.z)


# ---------------------------------------------------------------- 测孔
def scan_sheet(o, n):
    """沿 -Z 打射线扫过板面，返回 {"cells":[(x,y,floor_z)], "lip","face","floor","cols","rows"}"""
    mw = o.matrix_world
    inv = mw.inverted()
    dloc = (inv.to_3x3() @ Vector((0, 0, -1))).normalized()

    mn, mx = bbox_world(o)
    x0, x1 = mn[0], mx[0]
    y0, y1 = mn[1], mx[1]
    sx = (x1 - x0) / n
    sy = (y1 - y0) / n

    grid = [[None] * n for _ in range(n)]
    for j in range(n):
        wy = y0 + (j + 0.5) * sy
        row = grid[j]
        for i in range(n):
            wx = x0 + (i + 0.5) * sx
            hit, loc, _nor, _idx = o.ray_cast(inv @ Vector((wx, wy, 5.0)), dloc)
            if hit:
                row[i] = (mw @ loc).z

    hits = [v for row in grid for v in row if v is not None]
    if not hits:
        raise RuntimeError("射线没打到板 %s" % o.name)

    hist = {}
    for v in hits:
        hist[round(v, 3)] = hist.get(round(v, 3), 0) + 1
    levels = sorted(hist.items(), key=lambda kv: -kv[1])
    z_lip = max(hist.keys())
    z_floor = min(hist.keys())
    # 板面 = 出现次数最多的那一层（孔之间的筋格）
    z_face = levels[0][0]
    if z_face == z_lip and len(levels) > 1:
        z_face = levels[1][0]

    thr = (z_face + z_floor) / 2.0

    seen = [[False] * n for _ in range(n)]
    holes = []
    for j in range(n):
        for i in range(n):
            v = grid[j][i]
            if v is None or v > thr or seen[j][i]:
                continue
            stack = [(j, i)]
            seen[j][i] = True
            pts = []
            while stack:
                cj, ci = stack.pop()
                pts.append((ci, cj))
                for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nj, ni = cj + dj, ci + di
                    if 0 <= nj < n and 0 <= ni < n and not seen[nj][ni]:
                        vv = grid[nj][ni]
                        if vv is not None and vv <= thr:
                            seen[nj][ni] = True
                            stack.append((nj, ni))
            if len(pts) < CONFIG["min_hole_px"]:
                continue
            cx = sum(p[0] for p in pts) / float(len(pts))
            cy = sum(p[1] for p in pts) / float(len(pts))
            holes.append({
                "x": x0 + (cx + 0.5) * sx,
                "y": y0 + (cy + 0.5) * sy,
                "floor_z": min(grid[p[1]][p[0]] for p in pts),
                "px": len(pts),
                "area": len(pts) * sx * sy,
            })

    if not holes:
        raise RuntimeError("板 %s 上一个孔都没测到" % o.name)

    tol = CONFIG["cluster_tol_mm"] / 1000.0
    col_xs = cluster([h["x"] for h in holes], tol)
    row_ys = cluster([h["y"] for h in holes], tol)

    # 把散点吸附到网格
    cells = {}
    for h in holes:
        ci = min(range(len(col_xs)), key=lambda k: abs(col_xs[k] - h["x"]))
        ri = min(range(len(row_ys)), key=lambda k: abs(row_ys[k] - h["y"]))
        key = (ri, ci)
        acc = cells.setdefault(key, {"xs": [], "ys": [], "zs": [], "n": 0})
        acc["xs"].append(h["x"])
        acc["ys"].append(h["y"])
        acc["zs"].append(h["floor_z"])
        acc["n"] += 1

    out_cells = []
    for ri, ri_y in enumerate(row_ys):
        for ci, ci_x in enumerate(col_xs):
            acc = cells.get((ri, ci))
            if acc:
                out_cells.append({
                    "row": ri + 1, "col": ci + 1,
                    "x": sum(acc["xs"]) / len(acc["xs"]),
                    "y": sum(acc["ys"]) / len(acc["ys"]),
                    "floor_z": sum(acc["zs"]) / len(acc["zs"]),
                    "measured": True,
                })
            else:
                out_cells.append({
                    "row": ri + 1, "col": ci + 1,
                    "x": ci_x, "y": ri_y,
                    "floor_z": z_floor,
                    "measured": False,
                })

    return {
        "cells": out_cells,
        "lip": z_lip, "face": z_face, "floor": z_floor,
        "cols": len(col_xs), "rows": len(row_ys),
        "missing": sum(1 for c in out_cells if not c["measured"]),
        "pitch_x_mm": round((col_xs[-1] - col_xs[0]) / max(1, len(col_xs) - 1) * 1000, 2) if len(col_xs) > 1 else None,
        "pitch_y_mm": round((row_ys[-1] - row_ys[0]) / max(1, len(row_ys) - 1) * 1000, 2) if len(row_ys) > 1 else None,
        "bbox_min": [round(v, 4) for v in mn],
        "bbox_max": [round(v, 4) for v in mx],
        "hole_dia_mm": round(2.0 * math.sqrt(sum(h["area"] for h in holes) / len(holes) / math.pi) * 1000, 1),
    }


# ---------------------------------------------------------------- 主流程
def main():
    rep = {"sheets": [], "warnings": []}
    try:
        # 1) 幂等清理
        if CONFIG["clean"]:
            rep["removed"] = purge_previous()

        # 2) 工件模板
        tpl = bpy.data.objects.get(CONFIG["template_object"])
        mesh = tpl.data if (tpl and tpl.type == 'MESH') else None
        if mesh is None:
            mesh = bpy.data.meshes.get(CONFIG["template_mesh"])
        if mesh is None:
            raise RuntimeError("找不到工件模板 %s / mesh %s" % (CONFIG["template_object"], CONFIG["template_mesh"]))
        rep["template"] = {"object": tpl.name if tpl else None, "mesh": mesh.name,
                           "tris": len(mesh.polygons)}

        # 局部包围盒 → 底面中心偏移
        lx = [v.co.x for v in mesh.vertices]
        ly = [v.co.y for v in mesh.vertices]
        lz = [v.co.z for v in mesh.vertices]
        off = Vector(((min(lx) + max(lx)) / 2.0, (min(ly) + max(ly)) / 2.0, min(lz)))
        rep["mesh_local"] = {"bbox_min": [round(min(lx), 5), round(min(ly), 5), round(min(lz), 5)],
                            "bbox_max": [round(max(lx), 5), round(max(ly), 5), round(max(lz), 5)],
                            "offset_used": [round(v, 5) for v in off]}

        col = ensure_collection(CONFIG["collection"])
        rep["collection"] = col.name

        for sheet_name in CONFIG["sheets"]:
            sheet = bpy.data.objects.get(sheet_name)
            if sheet is None or sheet.type != 'MESH':
                rep["warnings"].append("跳过：找不到孔板 %s" % sheet_name)
                continue

            data = scan_sheet(sheet, CONFIG["scan"])
            if data["cols"] != CONFIG["expect_cols"] or data["rows"] != CONFIG["expect_rows"]:
                rep["warnings"].append("%s 实测孔阵 %d×%d，与期望 %d×%d 不符" % (
                    sheet_name, data["cols"], data["rows"], CONFIG["expect_cols"], CONFIG["expect_rows"]))
            if data["missing"]:
                rep["warnings"].append("%s 有 %d 个格没测到孔（按网格补齐）" % (sheet_name, data["missing"]))

            # 叠垛保护：孔口被上层板体压住的层整块跳过
            if CONFIG["check_covered"]:
                dgc = bpy.context.evaluated_depsgraph_get()
                blocked = None
                for cell in data["cells"][:12]:
                    blocked = probe_covered(bpy.context.scene, dgc, sheet,
                                            cell["x"], cell["y"], data["lip"])
                    if blocked:
                        break
                if blocked:
                    rep["warnings"].append("%s 的孔口被 %s 压住，整块跳过（叠垛只能填最上层）"
                                           % (sheet_name, blocked))
                    rep["sheets"].append({"sheet": sheet_name, "skipped_whole": True,
                                          "reason": blocked, "made": 0})
                    continue

            short = sheet_name.replace("15MM_BAOLILONG_1_", "")
            root_name = CONFIG["root_fmt"].format(sheet=short)
            root = bpy.data.objects.new(root_name, None)
            root.empty_display_type = 'PLAIN_AXES'
            root.empty_display_size = 0.12
            col.objects.link(root)
            root["GEN_SCRIPT"] = GEN_TAG
            root["tray_sheet"] = sheet_name
            root["cell_count"] = len(data["cells"])
            root["pitch_mm"] = [data["pitch_x_mm"], data["pitch_y_mm"]]
            root["sheet_bbox_min"] = data["bbox_min"]
            root["sheet_bbox_max"] = data["bbox_max"]

            z_bias = CONFIG["z_offset_mm"] / 1000.0
            made = 0
            skipped = []
            scene = bpy.context.scene
            dg = bpy.context.evaluated_depsgraph_get() if CONFIG["check_occupied"] else None
            for cell in data["cells"]:
                z_base = data["floor"] if CONFIG["seat"] == "hole_floor" else data["face"]
                if cell["measured"]:
                    z_base = cell["floor_z"] if CONFIG["seat"] == "hole_floor" else data["face"]
                if dg is not None:
                    busy = probe_occupied(scene, dg, cell["x"], cell["y"], data["face"], z_base)
                    if busy is not None:
                        skipped.append({"cell_id": "R%02dC%02d" % (cell["row"], cell["col"]),
                                        "occupant": busy})
                        continue
                o = bpy.data.objects.new(
                    CONFIG["name_fmt"].format(sheet=short, row=cell["row"], col=cell["col"]),
                    mesh,
                )
                col.objects.link(o)
                o.parent = root
                o.matrix_parent_inverse = Matrix.Identity(4)
                o.location = (cell["x"] - off.x, cell["y"] - off.y, z_base - off.z + z_bias)
                o.rotation_euler = (0.0, 0.0, 0.0)
                o.scale = (1.0, 1.0, 1.0)
                o["GEN_SCRIPT"] = GEN_TAG
                o["tray_sheet"] = sheet_name
                o["cell_row"] = cell["row"]
                o["cell_col"] = cell["col"]
                o["cell_id"] = "R%02dC%02d" % (cell["row"], cell["col"])
                o["cell_measured"] = bool(cell["measured"])
                o["seat"] = CONFIG["seat"]
                made += 1

            rep["sheets"].append({
                "sheet": sheet_name, "short": short, "root": root_name,
                "cells": len(data["cells"]), "made": made, "skipped": len(skipped),
                "skipped_sample": skipped[:5],
                "holes": data["cols"] * data["rows"],
                "pitch_mm": [data["pitch_x_mm"], data["pitch_y_mm"]],
                "hole_dia_mm": data["hole_dia_mm"],
                "lip_z": round(data["lip"], 4), "face_z": round(data["face"], 4),
                "floor_z": round(data["floor"], 4),
            })
            if skipped:
                rep["warnings"].append("%s 有 %d 个格已被占用，跳过" % (sheet_name, len(skipped)))

        rep["objects_in_scene"] = len(bpy.context.scene.objects)
        rep["data_objects"] = len(bpy.data.objects)
        rep["status"] = "ok"
    except Exception:
        rep["status"] = "error"
        rep["error"] = traceback.format_exc()
    return rep


if __name__ == "__main__":
    report = main()
    print(json.dumps(report, ensure_ascii=False))
