# -*- coding: utf-8 -*-
"""清场：删掉 2026-11-21 旧版取放动画的全部残余（动作 / 关键帧 / 爪位移 / 帧范围）。

对照主人要求「删除旧模型残余动画代码，完全推翻重来」。

做四件事（幂等，重跑无副作用）：
  1. 跳到第 1 帧再删动作 —— 这样被动画系统写回对象的属性值回到静止位
  2. 删掉所有 ANIM_ARM_A_* 动作，并断开关节 / 爪指 / 工件上的 animation_data
  3. 爪指从「被平移过的位置」退回记录的基准位置（anim_jaw_base_y），然后删掉旧标记属性
  4. 把关节与爪指的静止位写进自定义属性 rig_rest_*（新骨架模块 chx3_rig.py 认这套记录）

不存盘、不导出。
"""
import bpy, json, re
import importlib, sys

SCRIPTS = r"C:\dev\chizhouxueyuan25jike2ban2\models\scripts"
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import chx3_rig
importlib.reload(chx3_rig)

out = {"removed_actions": [], "cleared_anim": [], "jaw_reset": [], "rest": []}

try:
    scn = bpy.context.scene
    # 1. 先回到第 1 帧：动画系统会把第 1 帧求值写回属性，等于恢复静止位
    scn.frame_set(1)
    bpy.context.view_layer.update()

    targets = []
    for base in ("CHX3_J1_AZIMUTH", "CHX3_J2_BOOM", "CHX3_J3_FOREARM", "CHX3_J6_WRIST"):
        for suf in ("", ".001", ".002"):
            o = bpy.data.objects.get(base + suf)
            if o:
                targets.append(o)
    for n in ("末端夹头 · 平行气爪", "末端夹头 · 平行气爪 · A机", "末端夹头 · 平行气爪 · C机",
              "Part5-1", "Part5-2", "Part5-1.001", "Part5-2.001", "Part5-1.002", "Part5-2.002"):
        o = bpy.data.objects.get(n)
        if o:
            targets.append(o)
    for o in bpy.data.objects:
        if o.name.startswith("Workpiece · 料盘件"):
            targets.append(o)

    # 2. 断开动画并删动作
    doomed = set()
    for o in targets:
        ad = o.animation_data
        if ad:
            if ad.action:
                doomed.add(ad.action)
            if ad.nla_tracks:
                for tr in list(ad.nla_tracks):
                    ad.nla_tracks.remove(tr)
            o.animation_data_clear()
            out["cleared_anim"].append(o.name)
    for a in list(bpy.data.actions):
        if a.name.startswith("ANIM_ARM_A_"):
            doomed.add(a)
    for a in list(doomed):
        nm = a.name
        try:
            bpy.data.actions.remove(a)
            out["removed_actions"].append(nm)
        except Exception as e:
            out["removed_actions"].append(nm + " (fail: %s)" % e)

    # 3. 爪指退回基准位置
    for n in ("Part5-1.001", "Part5-2.001"):
        o = bpy.data.objects.get(n)
        if o is None:
            continue
        if "anim_jaw_base_y" in o.keys():
            y0 = float(o["anim_jaw_base_y"])
            o.location = (o.location.x, y0, o.location.z)
            out["jaw_reset"].append({"n": n, "y": round(y0, 6)})
            del o["anim_jaw_base_y"]
        for k in [k for k in o.keys() if k.startswith("anim_")]:
            del o[k]
    bpy.context.view_layer.update()

    # 4. 记录静止位（关节 / 夹头 / 爪指）
    rig = chx3_rig.ArmRig("A", gripper_name="末端夹头 · 平行气爪 · A机")
    for o in list(rig.obj.values()) + [rig.gripper, bpy.data.objects.get("Part5-1.001"),
                                       bpy.data.objects.get("Part5-2.001")]:
        if o is None:
            continue
        chx3_rig.capture_rest(o, force=True)
        out["rest"].append({"n": o.name,
                            "quat": [round(v, 5) for v in tuple(o["rig_rest_quat"])],
                            "loc": [round(v, 5) for v in tuple(o["rig_rest_loc"])]})

    # 5. 帧范围恢复成场景原值
    scn.frame_start = 1
    scn.frame_end = 6337
    scn.frame_set(1)

    out["rig"] = {
        "P": {k: [round(v, 5) for v in p] for k, p in rig.P.items()},
        "A": {k: [round(v, 5) for v in a] for k, a in rig.A.items()},
        "L1": round(rig.reach_L1, 5),
        "wrist_center": [round(v, 5) for v in rig.wrist_center],
        "tcp_rest": [round(v, 5) for v in rig.tcp().copy()],
    }
    out["leftover_anim_objects"] = sorted([o.name for o in bpy.data.objects
                                           if o.animation_data and o.animation_data.action
                                           and ("CHX3" in o.name or "夹头" in o.name
                                                or "Part5" in o.name)])
    out["info"] = "ok"
except Exception:
    import traceback
    out["error"] = traceback.format_exc()

print("CLEAN>>" + json.dumps(out, ensure_ascii=False))
