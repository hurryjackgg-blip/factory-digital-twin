"""S31 wrapper: bake procedural Base Color to plain baseColorFactor, then run export_v43_glb.py.

Why: 57 materials (视觉检测/上料机/机械臂 · mat_* family) drive Principled Base Color from
Object Info -> Mix -> Noise nodes. glTF cannot represent that network, so the exporter
writes no baseColorFactor and the parts render white. We replace the linked Base Color
with the material's viewport diffuse_color (in memory only) and drop the link.

Scope: strip the old factory shell (3 Hall collections, keep process/safety prefixes)
and export visible objects only (same as the S30 clean export).

Usage:
  blender.exe -b <v46.blend> --python export_v46_clean.py -- <out.glb> [--check-only]
"""
import bpy
import os
import runpy

os.environ.setdefault("V43_STRIP_HALL", "1")
os.environ.setdefault("V43_INCLUDE_HIDDEN", "0")


def has_image_upstream(inp, seen=None):
    if seen is None:
        seen = set()
    for link in inp.links:
        node = link.from_node
        if node.name in seen:
            continue
        seen.add(node.name)
        if node.type == "TEX_IMAGE":
            return True
        for sub in node.inputs:
            if has_image_upstream(sub, seen):
                return True
    return False


def bake_base_colors():
    baked = []
    for m in bpy.data.materials:
        if not m.use_nodes or not m.node_tree:
            continue
        for nd in m.node_tree.nodes:
            if nd.type != "BSDF_PRINCIPLED":
                continue
            bc = nd.inputs.get("Base Color")
            if bc is None or not bc.is_linked:
                continue
            if has_image_upstream(bc):
                continue
            col = m.diffuse_color
            bc.default_value = (col[0], col[1], col[2], 1.0)
            for link in list(bc.links):
                m.node_tree.links.remove(link)
            baked.append(m.name)
    print("[s31] procedural base colors baked from diffuse_color:", len(baked))
    return baked


bake_base_colors()
script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "export_v43_glb.py")
runpy.run_path(script, run_name="__main__")
