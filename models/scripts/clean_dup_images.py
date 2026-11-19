# -*- coding: utf-8 -*-
"""Drop duplicate lambert1_* image datablocks left by repeated GLB imports; keep only
the ones actually wired into the bin material."""
import bpy

body = bpy.data.objects.get("trash_bin_body")
used = set()
if body:
    for m in body.data.materials:
        if not m or not m.use_nodes:
            continue
        for n in m.node_tree.nodes:
            for sock in getattr(n, "inputs", []):
                for l in sock.links:
                    if l.from_node.type in {"TEX_IMAGE"} and l.from_node.image:
                        used.add(l.from_node.image.name)
print("images referenced by bin material:", sorted(used))

removed = []
for im in list(bpy.data.images):
    if im.name == "Render Result":
        continue
    if "lambert1" in im.name and im.name not in used:
        removed.append(im.name)
        bpy.data.images.remove(im)
for me in list(bpy.data.meshes):
    if me.users == 0:
        print("orphan mesh:", me.name)
print("removed images:", removed)
print("remaining lambert1 images:", [i.name for i in bpy.data.images if "lambert1" in i.name])
print("DONE_CLEAN_IMG")
