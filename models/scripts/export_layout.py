# -*- coding: utf-8 -*-
"""导出**位置契约 JSON**（models/layout.json）。

为什么要它（老师指出的问题）：
    位置写死在代码里，AI 调的细节不准、人又改不动，交接时前后端各算一套，
    结果就是"模型动画错位"。把位置抽成 JSON：人改数字、脚本读它、前端也读它，
    三方共用同一份基准 -> 对齐。

里面记什么：
    1. 坐标系/单位约定
    2. **根节点必须放原点** 这条硬约定（错位的头号原因：模型自带整线偏移，
       前端再叠一次 position 就是双重偏移）
    3. 每台设备的文件、deviceType、包围盒（前端可用来做视角/拾取）
    4. 可动节点：名字、属于哪台设备、绕哪个轴动、行程范围
    5. 动画参数：节拍、带速、相位窗口（前端驱动时照这个来）

用法：
    "/d/Blender/blender.exe" --background --factory-startup --python export_layout.py
输出：
    models/layout.json
"""
import bpy          # noqa: F401  (仅为在 Blender 里跑，供 animate_lines 导入)
import os
import sys
import json
import math

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                 # models/
OUT = os.path.join(ROOT, "layout.json")
sys.path.insert(0, HERE)

import build_factory as BF
import animate_lines as AL

LINE = "LINE_001"
suf = LINE[-3:]

# deviceType -> 该设备的可动节点（与 build_factory 的 MOVABLE 契约一致）
MOVABLE = {
    "CONVEYOR": [
        {"node": "belt",          "motion": "材质滚动/UV 偏移（几何不动）"},
        {"node": "pulley_drive",  "motion": "绕自身轴自转", "axis": "z"},
        {"node": "pulley_idle",   "motion": "绕自身轴自转", "axis": "z"},
        {"node": "status_light",  "motion": "前端七色染色"},
    ],
    "MOTOR": [
        {"node": "shaft", "motion": "绕自身轴自转", "axis": "x"},
        {"node": "status_light", "motion": "前端七色染色"},
    ],
    "FEEDER": [
        {"node": "suction_head", "motion": "下探/抬起/横移/落料"},
        {"node": "lift_plate",   "motion": "逐片顶升", "perCycle": 0.0016},
        {"node": "status_light", "motion": "前端七色染色"},
    ],
    "PRESS": [
        {"node": "press_head", "motion": "下压/回升", "axis": "y",
         "phase": [0.64, 0.88]},
        {"node": "status_light", "motion": "前端七色染色"},
    ],
    "VISION": [
        {"node": "ejector", "motion": "推板伸出/缩回", "axis": "z",
         "phase": [0.66, 0.90], "everyNCycles": 3},
        {"node": "status_light", "motion": "前端七色染色"},
    ],
    "PLC": [
        {"node": "status_light", "motion": "前端七色染色"},
    ],
}

devices = {}
for (dtype, line), exp in BF.EXPECT_BBOX.items():
    if line != LINE:
        continue
    code = f"{dtype}_{suf}"
    devices[code] = {
        "file": f"{code}.glb",
        "deviceType": dtype,
        # 根节点恒为单位 TRS —— 模型里已经带了整线偏移
        "rootTransform": {"position": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": [1, 1, 1]},
        "bbox": {"min": [round(v, 4) for v in exp["min"]],
                 "size": [round(v, 4) for v in exp["size"]]},
        "movableNodes": MOVABLE.get(dtype, []),
    }

T = AL.CYCLE[f"LINE_{suf}"]
p = AL.plate_bl(suf)
x_lo, pitch, count, span = AL.product_layout(suf)

payload = {
    "version": "1.0",
    "generatedBy": "models/scripts/export_layout.py",
    "coordinate": {
        "frame": "three.js (glTF 默认 Y-up)",
        "unit": "m",
        "axes": {"x": "输送方向（由进料端指向出料端）",
                 "y": "高度（向上为正，地面 y=0）",
                 "z": "横向（输送带两侧）"},
    },
    "conventions": {
        "rootAtOrigin": True,
        "rootTransformUnit": True,
        "note": "根节点（空物体，名字=设备编号）恒为单位 TRS。"
                "模型自带整线坐标偏移；前端加载时**根节点必须放原点**，"
                "再叠加 position 会造成双重偏移 —— 这就是上一轮动画错位的原因。",
        "unitScale": BF.EXPECT_BBOX_TOL and 1.0,
        "noDraco": True,
    },
    "line": LINE,
    "devices": devices,
    "product": {
        "plateSize": [round(v * 1000, 2) for v in p],   # mm: 长/宽/厚（three.js 次序）
        "pitch": round(pitch, 4),
        "count": count,
        "span": round(span, 4),
        "xStart": round(x_lo, 4),
        "note": "每片料都是独立根节点 product_<线号>_<序号>，位置随动画变化；"
                "本表只给基准，实际位置由动画通道驱动。",
    },
    "animation": {
        "fps": 24,
        "cycleSeconds": T,
        "beltSpeedMmPerSec": 33,
        "beltDuty": 0.60,
        "phases": {
            "beltRunning": [0.00, 0.60],
            "pressDown": [0.64, 0.72],
            "pressUp": [0.80, 0.88],
            "suctionPick": [0.16, 0.28],
            "suctionPlace": [0.50, 0.64],
            "ejectorOut": [0.66, 0.74],
            "ejectorIn": [0.82, 0.90],
        },
        "ejectEveryNCycles": 3,
        "note": "节拍内相位 p∈[0,1)。前端按同一组相位驱动可动节点，"
                "才能和 Blender 里看到的一致。",
    },
}

os.makedirs(ROOT, exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, indent=2)
print(f"### layout.json -> {OUT}  ({os.path.getsize(OUT)} 字节)")
print(f"### 设备 {len(devices)} 台: {list(devices)}")
print(f"### 产品 {count} 片 / 步距 {pitch*1000:.1f}mm / 起点 x={x_lo:+.4f}")
