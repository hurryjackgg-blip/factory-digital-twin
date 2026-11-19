> **历史文档（存档）**：这是 2026-11-01 的 LINE_001 版 `models/README.md` 原文。
> LINE_001 工厂传送带项目已推翻重做，其模型资产不再维护；当前目录说明见
> `../README.md` 与 `../文件夹索引.md`。
> 文中写的 `preview/xxx.png` 现在位于 `../preview/line001/xxx.png`（2026-11-19 整理）。

# 三维模型资产（LINE_001 工厂传送带）

## 当前交付

| 内容 | 路径 | 说明 |
|---|---|---|
| 设备资产 | `gltf/*.glb` | 11 台 LINE_001 设备，文件名 = deviceCode |
| 整线演示 | `LINE_001_demo.glb` | 30 s / 12 fps，1 个合并动画，含 DEMO 工件与 9 段分镜相机 |
| 位置契约 | `layout.json` | 设备 bbox、可动节点、产品布局、动画相位 |
| 源场景 | `blender/工厂传送带.blend` | Blender 5.2.2 LTS，2026-11-01 活场景副本 |
| 预览 | `preview/` | 各轮验收截图与 `line001_demo_24fps.mp4` |

活场景工作路径：`D:\blender-workspace\工厂传送带2.blend`。

## 设备清单

`CONVEYOR_001`、`MOTOR_001`、`FEEDER_001`、`VISION_001`、`PRESS_001`、
`CHECKWEIGH_001`、`PACKER_001`、`SEALER_001`、`OUTFEED_001`、`TABLE_001`、`PLC_001`

LINE_002 / LINE_003 目前没有建模产物，不要按旧版 README 的 21 个资产去找。

## 坐标与单位

- 单位：米，`unit_settings.scale_length = 1.0`
- Blender Z-up → glTF Y-up（`export_yup=True`）
- three.js 对应：x = 输送方向、y = 高度、z = 横向；Blender 对应 `(x, -z, y)`
- 每台设备根节点是空物体，名称 = deviceCode，**根恒为单位 TRS**
- 几何自带整线坐标偏移；前端加载时根节点必须放原点，**不要再叠加 position**

## 元数据

- 根节点与子节点写 `deviceCode`，根节点另有 `deviceType`（`export_extras=True`）
- 前端拾取读 `userData.deviceCode`，不要靠节点名
- 已知缺口：`PLC_UPS_*` 11 个节点没有 deviceCode；`DEMO_sealer_roll1_mark` 没有；
  `PACKER_001__detail_film_*` 12 个节点写的是 `film_roll`

## 可动节点

| 设备 | 节点 |
|---|---|
| CONVEYOR / OUTFEED / TABLE | `belt`、`pulley_drive`、`pulley_idle`、`status_light` |
| MOTOR | `shaft`、`status_light` |
| FEEDER | `suction_head`、`lift_plate`、`status_light` |
| VISION | `ejector`、`status_light` |
| PRESS | `press_head`、`status_light` |
| CHECKWEIGH | `reject_pusher`、`status_light` |
| PACKER | `film_roll`、`bag_jaw`、`feed_belt`、`belt`、`status_light` |
| SEALER | `film_roll`、`seal_head_1`、`seal_head_2`、`status_light` |
| PLC | `status_light` |

当前场景没有 `ROBOT_001`；`joint_*`、`roller_000..021` 是旧版命名，不要按它找。

## 导出规则

契约文件（`gltf/*.glb`）：

- GLB、`export_yup=True`、`export_extras=True`、`export_apply=True`
- 不 Draco、无贴图、**不烘焙动画**（速度由前端遥测驱动）
- 只导出设备根及其子级，不含灯、相机、地面、DEMO 顶层道具

演示文件（`LINE_001_demo.glb`）例外：

- `export_animation_mode="ACTIVE_ACTIONS"`，78 段动画合并成 1 个 glTF animation
- 30.0 s / 12 fps / 121 通道；含 `DEMO_CAMERA` 的 9 段分镜机位
- `carry_001` 的显隐用 scale 阶跃模拟（glTF 不支持 visibility 动画）
- 重新导入 Blender 时先把帧率设 **12**、帧范围 **1~360**，否则动画快一倍

## 脚本（`scripts/`）

| 脚本 | 用途 |
|---|---|
| `blender_bridge.py` | 连接本机 Blender 的裸 TCP 桥（127.0.0.1:9876） |
| `export_line001_glb.py` | 活场景按 deviceCode 导出 11 个契约 GLB |
| `export_line001_demo_glb.py` | 整线演示 GLB（动画 / 分镜 / HMI 安装盒） |
| `update_layout_bbox.py` | 重算设备 bbox 并写回 `layout.json` |
| `add_shot_list.py` | 9 段分镜相机 |
| `render_demo_video.py` | 719 帧 PNG 序列（24 fps 视频用） |

`check_floating.py` 会调用 `wipe_scene()`，**禁止在活场景运行**。
`build_factory.py` 是初版生成器，会重建场景，不要对活场景跑。

2026-10 及以前的一次性补丁 / 探测 / 验收渲染脚本已归档到 `scripts/archive/`（39 个）；
2026-11-01 的 `refine_*` / `render_*` / `fix_*` 仍留在 `scripts/`。

## 已知问题

- `TABLE_001__metal_1e2226`、`TABLE_001__painted_b99a6b` 是空网格
- `carry_001` 在隐藏帧的采样位置与场景有约 0.1 m 偏差，显示帧一致
- `layout.json` 的 `animation.fps` 仍写 24（前端节拍参数），Blender 场景是 12 fps
- LINE_002 / LINE_003 尚未导出
