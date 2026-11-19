# -*- coding: utf-8 -*-
"""清理：删掉 0 用户的 _精细v1 残留网格，并把 ..._精细v1.001 改回 ..._精细v1。只动网格数据块。"""
import bpy

SUFFIX = "_精细v1"
removed = []
for me in list(bpy.data.meshes):
    if SUFFIX in me.name and me.users == 0:
        removed.append(me.name)
        bpy.data.meshes.remove(me)

renamed = []
for me in list(bpy.data.meshes):
    if SUFFIX not in me.name or not me.name.endswith(".001"):
        continue
    want = me.name[:-4]
    if bpy.data.meshes.get(want) is None:
        me.name = want
        renamed.append(want)

print("REMOVED %s" % removed)
print("RENAMED %s" % renamed)
print("MESHES %d  ORPHAN_REFINED %d" % (
    len(bpy.data.meshes),
    len([m for m in bpy.data.meshes if SUFFIX in m.name and m.users == 0])))
