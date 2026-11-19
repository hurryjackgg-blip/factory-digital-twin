# -*- coding: utf-8 -*-
"""把活场景另存为项目内主模型文件（唯一的写盘动作）。

- 归档集合先设 fake_user：它故意不 link 到场景，不设 fake_user 会在保存时被丢弃，回滚就没了
- 只调用 save_as_mainfile，不改任何几何
"""
import bpy
import os
import time
import traceback

TARGET = r"C:\dev\chizhouxueyuan25jike2ban2\models\continuous-factory-handoff\01_主模型\完整厂房_连续工艺联动.blend"

try:
    print("before save  :", bpy.data.filepath)
    print("objects=%d materials=%d meshes=%d collections=%d"
          % (len(bpy.data.objects), len(bpy.data.materials), len(bpy.data.meshes),
             len(bpy.data.collections)))

    arc = bpy.data.collections.get("Archive | 旧道具（可删）")
    if arc is not None:
        print("archive objects=%d fake_user(before)=%s" % (len(arc.objects), arc.use_fake_user))
        arc.use_fake_user = True
        print("archive fake_user(after)=%s" % arc.use_fake_user)
    else:
        print("WARN: archive collection missing")

    print("target exists:", os.path.exists(TARGET),
          "| size:", os.path.getsize(TARGET) if os.path.exists(TARGET) else "-")

    t0 = time.time()
    bpy.ops.wm.save_as_mainfile(filepath=TARGET, copy=False)
    print("save_as_mainfile done in %.1fs" % (time.time() - t0))

    print("after save   :", bpy.data.filepath)
    print("file size    :", os.path.getsize(TARGET))
    print("file mtime   :", time.strftime("%Y-%m-%d %H:%M:%S",
                                          time.localtime(os.path.getmtime(TARGET))))
    print("objects=%d materials=%d meshes=%d"
          % (len(bpy.data.objects), len(bpy.data.materials), len(bpy.data.meshes)))
    b1 = TARGET + "1"
    print("blend1 backup:", os.path.exists(b1), os.path.getsize(b1) if os.path.exists(b1) else "-")
except Exception:
    print("ERROR")
    print(traceback.format_exc())
print("DONE_SAVE_MAINFILE")
