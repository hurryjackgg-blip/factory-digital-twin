# -*- coding: utf-8 -*-
"""修复「现代机房控制柜」modelNew.blend 的材质：贴图路径丢失 + 缺两张图 + 单位是厘米。

诊断（2026-11-15 实测）：
  - 材质本身存在，名为 texture_model，11 个网格共用 1 个槽，UV0 齐全
  - 材质里有 5 个 TEX_IMAGE 节点，指向 //textures\\electric_panels_set_{AO,D,G,N,S}.jpg
  - 但下载包里这 5 张图在 **3D\\** 子目录，且只有 D / N / S 三张，AO 和 G 没有
  - AO 那张本来就没接到任何输入（废节点）
  - G（glossiness）经 Invert 接 Roughness —— 缺图时粗糙度采样成黑色，材质看起来「没有材质」
  - 场景单位 METRIC/1.0，但几何是**厘米**（柜体高 180）→ 需要 ×0.01 才是米

本脚本做四件事（幂等，可反复跑）：
  1. 把能找回的贴图重新链接到实际文件，并设定正确色彩空间
  2. 找不回的贴图（G）断开链路，粗糙度改用常数；AO 废节点删除
  3. 把贴图打包进 .blend，避免再丢路径
  4. 顶层空物体 scale ×0.01，柜体变成 1.8 m 高

用法：
  A) 在 Blender 里打开该文件，Scripting 面板粘贴运行 → 直接改当前会话，不自动保存
  B) 无头批量：在 C:\\Users\\<你>\\AppData\\Local\\Temp\\cabinet_fix.json 里写
     {"src": "…modelNew.blend", "dst": "…输出.blend", "render": "…预览.png"}
     然后 blender -b --python 本脚本
"""
import bpy
import os
import json

TEMP = os.environ.get("TEMP", r"C:\Users\GoodLuck\AppData\Local\Temp")
CFG = os.path.join(TEMP, "cabinet_fix.json")

TEX_NAMES = {          # 后缀 -> (色彩空间, 用途)
    "D": ("sRGB", "Base Color"),
    "N": ("Non-Color", "Normal"),
    "S": ("Non-Color", "Specular"),
    "G": ("Non-Color", "Glossiness → Roughness"),
    "AO": ("Non-Color", "Ambient Occlusion（本包里没有此图）"),
}


def log(msg):
    print("[cabinet] " + msg)


def load_cfg():
    if not os.path.exists(CFG):
        return None
    with open(CFG, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def find_tex(base_dir, suffix):
    """在 3D\\ / textures\\ / 同级目录里找 electric_panels_set_<suffix>.jpg"""
    cands = [os.path.join(base_dir, "3D"), os.path.join(base_dir, "textures"),
             os.path.join(os.path.dirname(base_dir), "3D"), base_dir,
             os.path.join(os.path.dirname(base_dir), "textures")]
    for d in cands:
        for ext in (".jpg", ".jpeg", ".png", ".JPG"):
            p = os.path.join(d, "electric_panels_set_%s%s" % (suffix, ext))
            if os.path.exists(p):
                return p
    return None


def suffix_of(img):
    stem = os.path.splitext(os.path.basename(img.filepath or img.name))[0]
    if not stem:
        stem = os.path.splitext(img.name)[0]
    for s in ("AO", "D", "G", "N", "S"):
        if stem.endswith("_" + s):
            return s
    return None


def fix_textures(base_dir):
    report = {"relinked": [], "missing": [], "dropped_nodes": []}
    for img in list(bpy.data.images):
        s = suffix_of(img)
        if s is None:
            continue
        got = find_tex(base_dir, s)
        if got:
            img.filepath = got
            img.colorspace_settings.name = TEX_NAMES[s][0]
            try:
                img.reload()
            except Exception as e:
                log("reload 失败 %s: %r" % (img.name, e))
            report["relinked"].append("%s ← %s" % (s, got))
        else:
            report["missing"].append(s)

    # 断开/删除仍然缺图的节点
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        nt = mat.node_tree
        for node in list(nt.nodes):
            if node.type != 'TEX_IMAGE':
                continue
            if node.image is not None and os.path.exists(bpy.path.abspath(node.image.filepath)):
                continue
            # 缺图节点：追踪它下游接到 BSDF 的哪个口
            touched = []
            stack = [node]
            seen = set()
            while stack:
                n = stack.pop()
                if n.name in seen:
                    continue
                seen.add(n.name)
                for out in n.outputs:
                    for lk in out.links:
                        if lk.to_node.type == 'BSDF_PRINCIPLED':
                            touched.append((lk.to_socket.name, lk.to_node))
                        else:
                            stack.append(lk.to_node)
            for socket_name, bsdf in touched:
                for lk in list(nt.links):
                    if lk.to_node == bsdf and lk.to_socket.name == socket_name:
                        nt.links.remove(lk)
                if socket_name == 'Roughness':
                    bsdf.inputs['Roughness'].default_value = 0.35
                    log("缺图 → Roughness 改用常数 0.35")
                report["dropped_nodes"].append("%s.%s 的缺图链路" % (mat.name, socket_name))
            # 移除这条孤立链条上的中间节点
            for n in list(seen):
                nd = nt.nodes.get(n)
                if nd and nd.type in ('INVERT', 'TEX_IMAGE') and not any(o.links for o in nd.outputs):
                    nt.nodes.remove(nd)
                    report["dropped_nodes"].append("%s.%s" % (mat.name, n))
    return report


def scale_to_metres():
    """顶层空物体若把场景撑到 180 单位高，就按 0.01 缩到米。"""
    roots = [o for o in bpy.data.objects if o.parent is None]
    from mathutils import Vector
    mn = [1e18] * 3
    mx = [-1e18] * 3
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.data or len(o.data.vertices) == 0:
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                mn[i] = min(mn[i], w[i])
                mx[i] = max(mx[i], w[i])
    height = mx[2] - mn[2]
    if 50.0 < height < 500.0:          # 判定为厘米
        for r in roots:
            r.scale = tuple(s * 0.01 for s in r.scale)
        bpy.context.view_layer.update()
        log("单位修正：场景高 %.1f → %.2f m（根物体 scale ×0.01）" % (height, height * 0.01))
        return True
    log("单位看起来已经是米（场景高 %.2f），不缩放" % height)
    return False


def pack_images():
    # 先把「0 用户 + 文件不存在」的图片数据块删掉，否则 pack_all 会整批失败
    for img in list(bpy.data.images):
        if img.users == 0 and img.packed_file is None:
            p = bpy.path.abspath(img.filepath) if img.filepath else ""
            if not p or not os.path.exists(p):
                log("移除无用的图片数据块: %s" % img.name)
                bpy.data.images.remove(img)
    try:
        bpy.ops.file.pack_all()
        log("贴图已打包进 .blend")
    except Exception as e:
        log("打包失败（不影响当前显示）：%r" % e)


def render_preview(path):
    from mathutils import Vector
    sc = bpy.context.scene
    cam_data = bpy.data.cameras.new("__tmp_cam_data")
    cam = bpy.data.objects.new("__tmp_cam", cam_data)
    sc.collection.objects.link(cam)
    old_cam = sc.camera
    sc.camera = cam
    cam_data.lens = 35.0
    cam.location = Vector((3.6, -5.4, 2.0))
    d = Vector((1.7, 0.0, 0.95)) - cam.location
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = d.to_track_quat('-Z', 'Y')

    sun_data = bpy.data.lights.new("__tmp_sun", 'SUN')
    sun_data.energy = 3.5
    sun = bpy.data.objects.new("__tmp_sun", sun_data)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (0.9, 0.1, 0.6)

    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = 1400, 900
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

    sc.camera = old_cam
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)
    bpy.data.objects.remove(sun, do_unlink=True)
    bpy.data.lights.remove(sun_data, do_unlink=True)
    log("预览图: " + path)


def main():
    cfg = load_cfg()
    if cfg and cfg.get("src"):
        bpy.ops.wm.open_mainfile(filepath=cfg["src"])
        log("已打开 " + cfg["src"])

    base = os.path.dirname(bpy.data.filepath) if bpy.data.filepath else os.getcwd()
    rep = fix_textures(base)
    for k in ("relinked", "missing", "dropped_nodes"):
        log("%s: %s" % (k, rep[k]))

    scale_to_metres()
    pack_images()

    if cfg and cfg.get("render"):
        render_preview(cfg["render"])
    if cfg and cfg.get("dst"):
        bpy.ops.wm.save_as_mainfile(filepath=cfg["dst"])
        log("已另存 " + cfg["dst"])
    else:
        log("未保存（在 Blender 里运行时请自行 Ctrl+S 确认）")


main()
