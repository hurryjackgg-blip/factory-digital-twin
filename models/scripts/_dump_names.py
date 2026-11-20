# -*- coding: utf-8 -*-
"""Dump every object name of the opened .blend (run headless) for cross-file comparison."""
import bpy
import sys

out = sys.argv[-1] if sys.argv[-1].endswith(".txt") else r"C:\Users\GoodLuck\AppData\Local\Temp\dump_names.txt"
names = sorted(o.name for o in bpy.data.objects)
with open(out, "w", encoding="utf-8") as f:
    for n in names:
        f.write(n + "\n")
print("dumped %d names -> %s" % (len(names), out))
print("DONE_DUMP_NAMES")
