# -*- coding: utf-8 -*-
"""FEEDER 吸头恢复横移：料仓（取）→ 带面（放）。

背景
----
第十八轮（§0.23）把下列 4 条 location[0] 冻结到 -0.716：
    suction_head / DEMO_feeder_body / DEMO_feeder_cap / DEMO_feeder_rod
原始备份 action（*_BAK_FEEDER_FIX）里保留了横移曲线：
    x -0.990（料仓柱，取）~ -0.7158（带面，放），72 帧一循环，
    与 location[2] 的两个下探相位对齐（小下探=取料，深下探=放料）。

第十九轮（§0.24）把两件缸体从 suction_head 改挂到 FEEDER_001，
使其竖直方向不跟着下探；横移冻结后它们不需要动。
本次恢复横移，这两件必须同时跟随 x，否则细杆会与缸体脱开：
    suction_head__metal_c2c6cb / suction_head__dark_2b3339
只给它们补 location[0]，z 保持 1.05 不变（保留第十九轮结论）。

幂等：重复运行只会把 x 键值重新写回同一条曲线。
"""
import bpy

BAK = "suction_head动作_BAK_FEEDER_FIX"
TRACKED = (
    ("suction_head", "suction_head动作"),
    ("DEMO_feeder_body", "DEMO_feeder_body动作.002"),
    ("DEMO_feeder_cap", "DEMO_feeder_cap动作.002"),
    ("DEMO_feeder_rod", "DEMO_feeder_rod动作.002"),
)
FOLLOWERS = ("suction_head__metal_c2c6cb", "suction_head__dark_2b3339")


def fcurves(action):
    out = []
    try:
        for lay in action.layers:
            for st in lay.strips:
                for cb in st.channelbags:
                    out.extend(cb.fcurves)
    except Exception:
        out = list(action.fcurves)
    return out


def find_fc(action, path, index):
    for fc in fcurves(action):
        if fc.data_path == path and fc.array_index == index:
            return fc
    return None


def main():
    scene = bpy.context.scene
    prev_frame = scene.frame_current

    if BAK not in bpy.data.actions:
        raise RuntimeError("缺少备份 action：%s" % BAK)
    bak_x = find_fc(bpy.data.actions[BAK], "location", 0)
    if bak_x is None:
        raise RuntimeError("备份 action 里没有 location[0]")
    bak_map = {int(round(k.co[0])): k.co[1] for k in bak_x.keyframe_points}
    print("BAK x: %d keys, %.4f ~ %.4f" %
          (len(bak_map), min(bak_map.values()), max(bak_map.values())))

    # 1) 恢复 4 条已有 location[0]
    for oname, aname in TRACKED:
        act = bpy.data.actions.get(aname)
        if act is None:
            raise RuntimeError("缺少 action：%s" % aname)
        fc = find_fc(act, "location", 0)
        if fc is None:
            raise RuntimeError("%s 没有 location[0]" % aname)
        changed = 0
        for k in fc.keyframe_points:
            f = int(round(k.co[0]))
            if f in bak_map and abs(k.co[1] - bak_map[f]) > 1e-9:
                k.co[1] = bak_map[f]
                changed += 1
        fc.update()
        print("  %-18s -> %s : %d/%d 键改写" %
              (oname, aname, changed, len(fc.keyframe_points)))

    # 2) 两件缸体补 location[0]（仅横移，z 不动）
    for oname in FOLLOWERS:
        o = bpy.data.objects.get(oname)
        if o is None:
            raise RuntimeError("缺少对象：%s" % oname)
        if o.parent is None or o.parent.name != "FEEDER_001":
            print("  [warn] %s 父级不是 FEEDER_001（是 %s），仍按世界 x 处理" %
                  (oname, o.parent.name if o.parent else None))
        o.animation_data_create()
        # 每帧一台键，1..288 与 BAK 一致，360 帧补一个保持键
        for f in range(1, 289):
            o.location[0] = bak_x.evaluate(f)
            o.keyframe_insert(data_path="location", index=0, frame=f)
        o.location[0] = bak_x.evaluate(288)
        o.keyframe_insert(data_path="location", index=0, frame=360)
        act = o.animation_data.action
        fc = find_fc(act, "location", 0)
        print("  %-30s -> %s : %d 键" %
              (oname, act.name, len(fc.keyframe_points) if fc else -1))

    scene.frame_set(prev_frame)
    print("完成；当前帧恢复为 %d" % prev_frame)


main()
