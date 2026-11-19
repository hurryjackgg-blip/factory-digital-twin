import bpy, json, traceback
from datetime import datetime

DRY = False
ARCHIVE = "Archive | 旧道具（可删）"
ROOTS = ["Flow_Pallet_Fork", "25"]

try:
    arch = bpy.data.collections.get(ARCHIVE)
    if arch is None and not DRY:
        arch = bpy.data.collections.new(ARCHIVE)
    now = datetime.now().isoformat(timespec="seconds")

    objs = []
    missing = []
    for n in ROOTS:
        o = bpy.data.objects.get(n)
        if o is None:
            missing.append(n)
            continue
        stack = [o]
        seen = set()
        while stack:
            cur = stack.pop()
            if cur.name in seen:
                continue
            seen.add(cur.name)
            objs.append(cur)
            stack.extend(list(cur.children))

    plan = []
    for o in objs:
        plan.append({"name": o.name,
                     "type": o.type,
                     "parent": o.parent.name if o.parent else None,
                     "colls": [c.name for c in o.users_collection],
                     "scene": len(o.users_scene),
                     "already": o.name.startswith("OLD_")})

    done = []
    for o in objs:
        if o.name.startswith("OLD_"):
            continue
        orig = [c.name for c in o.users_collection]
        if not DRY:
            o["OLD_original_collections"] = ", ".join(orig)
            o["OLD_archived_at"] = now
            for c in list(o.users_collection):
                c.objects.unlink(o)
            if o.name not in arch.objects:
                arch.objects.link(o)
            o.hide_viewport = True
            o.hide_render = True
        done.append(o.name)

    res = {"dry": DRY, "missing": missing, "plan": plan, "archived": done,
           "archive_linked_to_scene": bool(arch and arch.users_scene)}
    print(json.dumps(res, ensure_ascii=False))
except Exception:
    print("ERR " + traceback.format_exc())
