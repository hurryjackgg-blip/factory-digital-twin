import bpy, json, traceback

# 1) 给已归档对象补 OLD_ 前缀，2) 修正 OLD_original_collections（首轮脚本崩溃前被覆盖）
PAIRS = [
    ("Flow_Pallet_Fork", "OLD_Flow_Pallet_Fork"),
    ("Fork_backplate", "OLD_Fork_backplate"),
    ("Fork_tine", "OLD_Fork_tine"),
    ("Fork_tine.001", "OLD_Fork_tine001"),
    ("25", "OLD_25.stl_原始未归一化"),
]
ORIG = {
    "OLD_Flow_Pallet_Fork": "Continuous | 连续工单与桁架交接 · 项目适配",
    "OLD_Fork_backplate": "Continuous | 连续工单与桁架交接 · 项目适配",
    "OLD_Fork_tine": "Continuous | 连续工单与桁架交接 · 项目适配",
    "OLD_Fork_tine001": "Continuous | 连续工单与桁架交接 · 项目适配",
    "OLD_25.stl_原始未归一化": "Scene Collection",
}

try:
    log = []
    for old, new in PAIRS:
        o = bpy.data.objects.get(old)
        if o is None:
            log.append({"old": old, "state": "not found"})
            continue
        if o.name != new:
            o.name = new
        o["OLD_original_collections"] = ORIG[new]
        o.hide_viewport = True
        o.hide_render = True
        log.append({"old": old, "new": o.name,
                    "colls": [c.name for c in o.users_collection],
                    "scene": len(o.users_scene)})
    print(json.dumps({"log": log}, ensure_ascii=False))
except Exception:
    print("ERR " + traceback.format_exc())
