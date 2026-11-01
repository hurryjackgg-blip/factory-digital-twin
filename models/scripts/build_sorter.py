# -*- coding: utf-8 -*-
"""分拣段：按 1018 图册 / 设备1.docx 的 image1 建整套分拣系统。

形态（照 image1 拆解）：
  * 两台**离心盘分拣机**：白色圆盘 + 白色机身 + 方管机架 + 可调地脚
  * 右侧**提升/倾倒上料机构**：灰色斜臂 + 料斗 + 方管机架 + 脚轮
  * 中部**带 HMI 的高柜**（触摸屏）
  * 左侧**蓝色周转料箱**阵列
  * 带**透明防护罩**的过渡输送段

放在产线**末端**（x 从 +1.20 起，沿 +x 延伸）。

用法（只建，不导出）：
    blender --background --factory-startup --python build_sorter.py
"""
import bpy
import sys
import os

HERE = r"C:\dev\chizhouxueyuan25jike2ban2\models\scripts"
sys.path.insert(0, HERE)
import build_factory as BF  # noqa: E402

X0 = 1.20          # 起点（产线末端）
L = 2.80           # 整套长度

for o in list(bpy.data.objects):
    if o.name.startswith("SORTER_"):
        bpy.data.objects.remove(o, do_unlink=True)

root = bpy.data.objects.new("SORTER_001", None)
root.empty_display_size = 0.15
bpy.context.scene.collection.objects.link(root)


def put(name, geom, mat):
    """geom_* 内部已做过 three.js -> Blender 转换，**不要再转一次**"""
    me = bpy.data.meshes.new(name)
    geom.to_mesh(me)
    geom.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    ob.parent = root
    bpy.context.view_layer.update()
    ob.matrix_parent_inverse = root.matrix_world.inverted()
    return ob


steel = BF.mat("#9aa2a8", 0.85, 0.32, surface="metal")
dark = BF.mat("#3f464c", 0.35, 0.55, surface="dark")
white = BF.mat("#eceff1", 0.20, 0.45, surface="painted")
gray = BF.mat("#b7bdc1", 0.30, 0.50, surface="painted")
blue = BF.mat("#2f5fa8", 0.20, 0.55, surface="painted")
green = BF.mat("#5cb85c", 0.15, 0.60, surface="painted")
glass = BF.mat("#cfe0ea", 0.05, 0.08, alpha=0.25, surface="glass")
screen = BF.mat("#0d1317", 0.00, 0.04, surface="glass",
                emission="#12303f", emission_strength=0.4, coat=1.0, coat_rough=0.01)

# ---------------- 底部方管机架（通长）----------------
for zz in (-0.42, 0.42):
    put(f"SORTER_rail_{zz:+.1f}",
        BF.geom_box([L, 0.06, 0.06], [X0 + L / 2, 0.52, zz], bevel=0.002), gray)
for i in range(5):
    xx = X0 + 0.12 + i * (L - 0.24) / 4
    for zz in (-0.42, 0.42):
        put(f"SORTER_leg_{i}_{zz:+.1f}",
            BF.geom_box([0.06, 0.52, 0.06], [xx, 0.26, zz], bevel=0.002), gray)
        put(f"SORTER_foot_{i}_{zz:+.1f}",
            BF.geom_cyl(0.035, 0.05, [xx, 0.025, zz], "y", 12), dark)

# ---------------- 过渡输送段 + 透明防护罩 ----------------
put("SORTER_conv_belt", BF.geom_box([1.10, 0.02, 0.30], [X0 + 0.75, 0.90, 0.0]), dark)
for zz in (-0.16, 0.16):
    put(f"SORTER_conv_side_{zz:+.2f}",
        BF.geom_box([1.10, 0.10, 0.03], [X0 + 0.75, 0.84, zz], bevel=0.001), steel)
for i in range(3):                                    # 透明防护罩
    xx = X0 + 0.45 + i * 0.30
    put(f"SORTER_guard_{i}",
        BF.geom_box([0.012, 0.42, 0.34], [xx, 1.11, 0.0]), glass)
put("SORTER_guard_top", BF.geom_box([1.10, 0.012, 0.34], [X0 + 0.75, 1.32, 0.0]), glass)

# ---------------- 离心盘分拣机 ×2 ----------------
for k, dx in enumerate((1.05, 1.55)):
    cx = X0 + dx
    put(f"SORTER_bowl_base{k}", BF.geom_cyl(0.26, 0.42, [cx, 0.73, 0.0], "y", 24), white)
    put(f"SORTER_bowl{k}", BF.geom_cyl(0.32, 0.20, [cx, 1.04, 0.0], "y", 32), white)
    put(f"SORTER_bowl_lip{k}", BF.geom_cyl(0.34, 0.03, [cx, 1.15, 0.0], "y", 32), steel)
    for a in range(6):                                # 盘内绿色零件出口
        import math
        ang = a * math.pi / 3
        put(f"SORTER_out_{k}_{a}",
            BF.geom_box([0.10, 0.02, 0.05],
                        [cx + 0.26 * math.cos(ang), 1.10, 0.26 * math.sin(ang)]),
            green)
    for zz in (-0.30, 0.30):
        for xx2 in (-0.30, 0.30):
            put(f"SORTER_bstand_{k}_{xx2:+.2f}_{zz:+.2f}",
                BF.geom_box([0.05, 0.52, 0.05], [cx + xx2, 0.26, zz], bevel=0.002), gray)

# ---------------- 右侧提升/倾倒上料机构 ----------------
ex = X0 + 2.35
put("SORTER_elev_hopper", BF.geom_box([0.60, 0.36, 0.46], [ex, 0.86, 0.0], bevel=0.004), gray)
put("SORTER_elev_arm", BF.geom_box([0.16, 1.05, 0.42], [ex - 0.34, 1.44, 0.0],
                                   rot_js=(0, 0.55, 0), bevel=0.004), gray)
put("SORTER_elev_head", BF.geom_box([0.30, 0.26, 0.40], [ex - 0.66, 1.82, 0.0], bevel=0.004), gray)
for zz in (-0.34, 0.34):
    put(f"SORTER_eframe_{zz:+.2f}",
        BF.geom_box([0.06, 0.86, 0.06], [ex, 0.43, zz], bevel=0.002), gray)
    put(f"SORTER_ecaster_{zz:+.2f}",
        BF.geom_cyl(0.045, 0.06, [ex, 0.06, zz], "y", 12), dark)

# ---------------- HMI 高柜 ----------------
hx = X0 + 0.30
put("SORTER_hmi_cab", BF.geom_box([0.42, 1.72, 0.34], [hx, 0.86, -0.52], bevel=0.003), gray)
put("SORTER_hmi_screen", BF.geom_box([0.28, 0.20, 0.02], [hx, 1.50, -0.70], bevel=0.002), screen)
put("SORTER_hmi_bezel", BF.geom_box([0.32, 0.24, 0.015], [hx, 1.50, -0.695], bevel=0.002), dark)

# ---------------- 蓝色周转料箱阵列 ----------------
for i in range(5):
    bx = X0 + 0.35 + i * 0.42
    put(f"SORTER_bin_{i}", BF.geom_box([0.38, 0.26, 0.30], [bx, 0.68, 0.62], bevel=0.004), blue)
    put(f"SORTER_bin_rim{i}", BF.geom_box([0.40, 0.03, 0.32], [bx, 0.81, 0.62], bevel=0.002), blue)

bpy.context.view_layer.update()
print(f"### SORTER_001 建好：{len([o for o in bpy.data.objects if o.name.startswith('SORTER_')])} 个物体")
print(f"### 范围 x={X0:.2f}~{X0+L:.2f} m（产线末端）")
