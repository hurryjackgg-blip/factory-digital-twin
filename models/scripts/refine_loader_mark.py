# -*- coding: utf-8 -*-
"""把地面上的黄色设备安全轮廓框（框 1）重新圈住新替换的上料机。

背景（2026-11-21 现场测绘）：
  地面共有 4 组 `CAD设备安全轮廓`（每组 4 条边，材质「板材 / 厂房 · 安全黄」，
  单位立方体 mesh + object scale，边宽 45 mm、高 5 mm，贴地 z≈0.004）：
    框1  x -10.19..-7.01   y -2.97..-1.63   旧上料机位（3.18 × 1.34）
    框2  x -10.76..-6.24   y  0.28..3.32    圈 CAD_assembly（每边 +0.24）
    框3  x   6.25.. 7.75   y -2.84..-2.06   圈 CAD_accessories（每边 +0.25）
    框4  x   6.63.. 9.37   y  0.90..3.50    圈 CAD_belt（每边 +0.25）
  新替换的上料机是 `GG-ASM_AF0_ASM`（293 个网格，同步带 + 气缸滑台 + 工件托盘），
  世界 bbox  x -10.38..-5.92  y -3.50..-1.49  z 0..1.55，
  比旧框大一圈（右侧超 1.09 m、前侧超 0.53 m），所以旧框没圈住。

做的是：按其它 3 个框同样的「设备 bbox 每边 +0.25 m」规则，重设框 1 的四条边，
并把贴在南侧的编号牌 `CAD设备区域号` 一起平移过去。
幂等：每次都用固定目标值重算，可反复运行。

用法（桥）：codefile 本文件。不保存 .blend。
"""

import bpy
import json
import traceback
from mathutils import Vector

CONFIG = {
    "device": "GG-ASM_AF0_ASM",
    "frame": ["CAD设备安全轮廓", "CAD设备安全轮廓.001",
              "CAD设备安全轮廓.002", "CAD设备安全轮廓.003"],
    "plate": "CAD设备区域号",
    "margin": 0.25,        # 与其它 3 个框一致
    "edge_w": 0.045,       # 边框宽（沿用原值）
    "edge_h": 0.005,       # 边框高（沿用原值）
    "z_center": 0.004,     # 贴地高度（沿用原值）
    # 编号牌相对框的固定关系（原值测得）
    "plate_dx_from_cx": -0.0015,   # 牌中心 x - 框中心 x
    "plate_dy_below_south": -0.0645,  # 牌中心 y - 南沿外沿
}


def world_bbox(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    n = 0
    for o in objs:
        if o.type != 'MESH':
            continue
        mw = o.matrix_world
        for v in o.bound_box:
            p = mw @ Vector(v)
            lo.x = min(lo.x, p.x); lo.y = min(lo.y, p.y); lo.z = min(lo.z, p.z)
            hi.x = max(hi.x, p.x); hi.y = max(hi.y, p.y); hi.z = max(hi.z, p.z)
            n += 1
    return (lo, hi, n)


def descendants(root):
    out = []
    stack = list(root.children)
    while stack:
        o = stack.pop()
        out.append(o)
        stack.extend(o.children)
    return out


def main():
    cfg = CONFIG
    root = bpy.data.objects.get(cfg["device"])
    if root is None:
        raise RuntimeError("找不到设备 %s" % cfg["device"])
    lo, hi, n = world_bbox(descendants(root))
    if n == 0:
        raise RuntimeError("设备没有任何网格")
    m = cfg["margin"]
    x0, x1 = lo.x - m, hi.x + m          # 框外沿
    y0, y1 = lo.y - m, hi.y + m
    t = cfg["edge_w"]
    half = t / 2.0

    xw = x0 + half       # 西边中心 x
    xe = x1 - half       # 东边中心 x
    ys = y0 + half       # 南边中心 y
    yn = y1 - half       # 北边中心 y
    cx = (xw + xe) / 2.0
    cy = (ys + yn) / 2.0
    span_x = xe - xw
    span_y = yn - ys

    targets = {
        cfg["frame"][0]: ((cx, ys, cfg["z_center"]), (span_x, t, cfg["edge_h"])),  # 南
        cfg["frame"][1]: ((cx, yn, cfg["z_center"]), (span_x, t, cfg["edge_h"])),  # 北
        cfg["frame"][2]: ((xw, cy, cfg["z_center"]), (t, span_y, cfg["edge_h"])),  # 西
        cfg["frame"][3]: ((xe, cy, cfg["z_center"]), (t, span_y, cfg["edge_h"])),  # 东
    }

    report = {"device_bbox": [round(v, 3) for v in (lo.x, hi.x, lo.y, hi.y, lo.z, hi.z)],
              "target_frame": [round(v, 3) for v in (x0, x1, y0, y1)],
              "edges": {}, "plate": None}

    for name, (loc, scale) in targets.items():
        o = bpy.data.objects.get(name)
        if o is None:
            raise RuntimeError("找不到边框 %s" % name)
        old = (list(o.location), list(o.scale))
        if "MARK_prev_loc" not in o.keys():
            o["MARK_prev_loc"] = old[0]
            o["MARK_prev_scale"] = old[1]
        o.location = loc
        o.scale = scale
        report["edges"][name] = {
            "loc": [round(v, 4) for v in o.location],
            "scale": [round(v, 4) for v in o.scale],
            "prev_loc": [round(v, 4) for v in old[0]],
            "prev_scale": [round(v, 4) for v in old[1]],
        }

    plate = bpy.data.objects.get(cfg["plate"])
    if plate is not None:
        if "MARK_prev_loc" not in plate.keys():
            plate["MARK_prev_loc"] = list(plate.location)
        px = cx + cfg["plate_dx_from_cx"]
        py = y0 + cfg["plate_dy_below_south"]
        old_loc = list(plate.location)
        plate.location = (px, py, old_loc[2])
        report["plate"] = {"loc": [round(v, 4) for v in plate.location],
                           "prev_loc": [round(v, 4) for v in old_loc]}
    else:
        report["plate"] = "missing"

    # 复核：四条边拼出的外沿 & 设备是否都被包住
    lo2 = Vector((1e9, 1e9, 1e9))
    hi2 = Vector((-1e9, -1e9, -1e9))
    for name in cfg["frame"]:
        o = bpy.data.objects[name]
        mw = o.matrix_world
        # o.bound_box 改完 scale 后是旧缓存，必须用顶点重算
        for v in o.data.vertices:
            p = mw @ v.co
            lo2.x = min(lo2.x, p.x); lo2.y = min(lo2.y, p.y)
            hi2.x = max(hi2.x, p.x); hi2.y = max(hi2.y, p.y)
    report["frame_outer"] = [round(lo2.x, 3), round(hi2.x, 3), round(lo2.y, 3), round(hi2.y, 3)]
    report["device_inside"] = bool(lo2.x <= lo.x and hi2.x >= hi.x and lo2.y <= lo.y and hi2.y >= hi.y)
    report["gap_mm"] = {"west": round((lo.x - lo2.x) * 1000, 1), "east": round((hi2.x - hi.x) * 1000, 1),
                        "south": round((lo.y - lo2.y) * 1000, 1), "north": round((hi2.y - hi.y) * 1000, 1)}
    return report


try:
    res = main()
except Exception:
    res = {"error": traceback.format_exc()}
print("<<<JSON>>>")
print(json.dumps(res, ensure_ascii=False))
