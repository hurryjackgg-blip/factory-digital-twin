# Read-only probe of the live Blender scene. Writes JSON to a file (bridge replies get truncated).
import bpy, json, traceback, os

out = {}
def safe(k, fn):
    try:
        out[k] = fn()
    except Exception:
        out[k] = "ERR: " + traceback.format_exc().splitlines()[-1]

safe("filepath", lambda: bpy.data.filepath)
safe("is_dirty", lambda: bpy.data.is_dirty)
safe("blender_version", lambda: bpy.app.version_string)
safe("scene_names", lambda: [s.name for s in bpy.data.scenes])
safe("scene", lambda: bpy.context.scene.name)
safe("frame_range", lambda: [bpy.context.scene.frame_start, bpy.context.scene.frame_end, bpy.context.scene.frame_current])
safe("fps", lambda: [bpy.context.scene.render.fps, bpy.context.scene.render.fps_base])
safe("engine", lambda: bpy.context.scene.render.engine)
safe("unit_scale", lambda: bpy.context.scene.unit_settings.scale_length)


def counts():
    d = {}
    for attr in ("objects", "meshes", "materials", "actions", "images", "node_groups",
                 "armatures", "cameras", "lights", "collections", "texts", "curves"):
        try:
            d[attr] = len(getattr(bpy.data, attr))
        except Exception as e:
            d[attr] = "ERR"
    d["scene_objects"] = len(bpy.context.scene.objects)
    return d
safe("datablock_counts", counts)


def tris():
    n = 0
    for me in bpy.data.meshes:
        try:
            n += sum(len(p.vertices) - 2 for p in me.polygons)
        except Exception:
            pass
    return n
safe("approx_tris", tris)


def top_collections():
    sc = bpy.context.scene
    res = []
    for c in sc.collection.children:
        res.append({"name": c.name, "children": len(c.children), "objects": len(c.objects)})
    res.append({"name": "<scene root objects>", "children": 0, "objects": len(sc.collection.objects)})
    return res
safe("top_collections", top_collections)


def actions():
    res = []
    for a in bpy.data.actions:
        item = {"name": a.name, "users": a.users}
        try:
            fr = a.frame_range
            item["range"] = [round(fr[0], 3), round(fr[1], 3)]
        except Exception:
            item["range"] = "ERR"
        try:
            nk = 0
            for lay in a.layers:
                for st in lay.strips:
                    for cb in st.channelbags:
                        for fc in cb.fcurves:
                            nk += len(fc.keyframe_points)
            item["keys"] = nk
        except Exception:
            item["keys"] = "ERR"
        res.append(item)
    res.sort(key=lambda x: (x["name"]))
    return res
safe("actions_list", actions)


def rigged():
    res = []
    for o in bpy.context.scene.objects:
        if o.animation_data and o.animation_data.action:
            res.append(o.name)
    return res
safe("animated_objects", rigged)


def flags():
    d = {"hide_viewport_obj": 0, "hide_render_obj": 0, "no_parent": 0, "empty_no_parent": 0}
    for o in bpy.context.scene.objects:
        if o.hide_viewport:
            d["hide_viewport_obj"] += 1
        if o.hide_render:
            d["hide_render_obj"] += 1
        if o.parent is None:
            d["no_parent"] += 1
            if o.type == 'EMPTY':
                d["empty_no_parent"] += 1
    return d
safe("flags", flags)


def mods():
    from collections import Counter
    c = Counter()
    for o in bpy.context.scene.objects:
        for m in o.modifiers:
            c[m.type] += 1
    return dict(c)
safe("modifiers", mods)


def viewlayer_hidden_colls():
    res = []
    def walk(lc, depth=0):
        if lc.hide_viewport:
            res.append({"name": lc.collection.name, "depth": depth, "objects": len(lc.collection.all_objects)})
        for ch in lc.children:
            walk(ch, depth + 1)
    walk(bpy.context.view_layer.layer_collection)
    return res
safe("excluded_collections", viewlayer_hidden_colls)


def images_detail():
    res = []
    for im in bpy.data.images:
        res.append({"name": im.name, "size": list(im.size), "packed": im.packed_file is not None,
                    "source": im.source, "filepath": os.path.basename(im.filepath) if im.filepath else ""})
    return res
safe("images_detail", images_detail)


def mat_summary():
    res = {"with_nodes": 0, "texture_nodes": 0, "names_sample": []}
    for m in bpy.data.materials:
        if m.use_nodes and m.node_tree:
            res["with_nodes"] += 1
            tn = sum(1 for n in m.node_tree.nodes if n.type in ('TEX_IMAGE', 'TEX_ENVIRONMENT'))
            if tn:
                res["texture_nodes"] += 1
                if len(res["names_sample"]) < 15:
                    res["names_sample"].append(m.name)
    return res
safe("materials_summary", mat_summary)


def texts():
    return [t.name for t in bpy.data.texts][:50]
safe("texts", texts)


def custom_props():
    res = {}
    for o in bpy.context.scene.objects:
        for k in o.keys():
            if k == "_RNA_UI" or k in ("_RNA_UI",):
                continue
            res[k] = res.get(k, 0) + 1
    return res
safe("custom_prop_keys", custom_props)

path = os.path.join(os.environ.get("TEMP", "C:/Windows/Temp"), "scene_probe.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("PROBE_OK", path, len(json.dumps(out)))
