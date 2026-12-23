# 精密机电连续制造线 · 三维资产

当前网页使用 **v46 / S49 全量烘焙版**。产线包括上料、输送、加工、视觉复核、出料、托盘补料和 AMR 入库。网页以方案 B 厂房为基底，与 v46 产线、新版外立面和金属屋面组合加载，并补齐车间和仓库的屋面交接。后墙开孔、安全标语和消防附件随厂房显示。

在 `apps/web` 执行 `npm run models:prepare`，把 `models/gltf/factory-v46.7z` 解压为 `models/continuous-factory-web/releases/v46/factory.glb` 及 `manifest.json`。随后运行 `npm run dev`，从系统总览进入三维工作台。生产构建自动执行模型准备。

| 交付物 | 字节 | SHA-256 |
| --- | ---: | --- |
| `gltf/factory-v46.7z` | 49,753,721 | `f7cd459f1d2edb19d89a3bbfedb2e9c9e67124e57473e912a7a0fd6dc8211ca6` |
| 解压后的 `factory.glb` | 190,625,100 | `9467e3c61424e104c61531a1dd1d7c54b34563f8e9a88b5ffb0ee6fb09f27dc1` |
| `gltf/完整厂房_连续工艺联动1_机械臂取放_全流程_v46_animations.json` | 3,005,728 | `3d3a45e040d639289afa349752e0e4af3042f32eded5a794b1f7a727aae71dd9` |

GLB 内嵌贴图，使用米制、Y 轴向上。模型包含 69 条动画、90 条轨道、14,319 个节点及 304 张贴图。网页以 `PART_009-R10C05_全流程` 作为工件主时间轴。入库相关节点为 `AMR_001`、`TRAY_OUT_001`、`TRAY_LIFT_001` 和 `WAREHOUSE_001`。设备状态和产线时钟通过 [三维实时桥接](../docs/twin-live-state.md) 提供。

## 建模与维护

| 目录 | 内容 |
| --- | --- |
| [continuous-factory-web](continuous-factory-web/README.md) | 网页场景、运行资源、厂房可编辑工程及仓储机器人的 STEP/DXF |
| [continuous-factory-handoff](continuous-factory-handoff/00_交接说明.md) | 建模基线分卷、设备 CAD 与厂房 DWG、工艺和来源校验 |
| [cad](cad/README.md) | 机器图纸与 CAD 源文件（滚筒输送线、数控机床、六轴机械手、立式铣削中心 BT40、机器人抓手；来源与许可见 README） |
| [scripts](scripts/) | 当前模型烘焙、GLB 导出、动画提取、CAD 生成和校验 |
| [docs](docs/) | 建模交接原件、设备维护记录和各阶段验收依据 |
| [textures](textures/) | Blender 工程使用的墙面及地面贴图 |
| [preview](preview/README.md) | 验收图和安装对照 |

`blender/`、`layout.json`、`LINE_001_demo.glb`、`gltf/` 中的独立设备 GLB 与 v43/v44 压缩包保留作建模和交接参考。网页构建只打包当前 v46 场景所需资源。

网页运行与答辩以 v46 GLB 为最终交付。需要继续编辑整线时，可向建模方获取 `v46.blend`，再用 Blender 5.2.2 LTS 和 `scripts/s38_bake_export.py` 重导。它调用 `export_v46_clean_v2.py` 和共用的 `export_v43_glb.py`。归档和节点校验见 [v46 交付还原与校验](docs/整理记录_2026-12-15-S34-交付还原SOP.md)。

## 模型接入参考

### 坐标 / 单位 / 结构（S49 实测）

| 项 | 值 |
|---|---|
| 单位 | 米（Blender `unit_scale = 1.0`） |
| 坐标 | 导出 `export_yup=True`：GLB / three.js 里是 **Y 轴向上**，直接可用；Blender 源是 Z 向上（three 的 `(x, y高, z)` ↔ Blender 的 `(x, z, −y)`） |
| 根节点 | 场景 `Scene`；**根节点是单位 TRS**，整线坐标已烘进模型，前端把 `gltf.scene` 放原点即可 |
| 规模（JSON chunk） | nodes 14,319 / meshes 4,080 / prims 4,275 / 三角面 **5,218,965** / 材质 **269**（带贴图 **103** = 99 个 `*_BAKED` 图集材质 + 4 个原贴图材质；无基色无贴图 2 个）/ images **304** / textures **304** / 动画 **69**（90 条轨道：translation 35 / rotation 44 / scale 11） / 相机 **10** |
| glTF 扩展 | 用了 `KHR_materials_clearcoat`、`KHR_materials_emissive_strength`、`KHR_materials_specular`、`KHR_materials_ior`，**均不在 `extensionsRequired`**（不认识这些扩展的加载器也能加载，只是少了对应的增强效果）；发光：`S20_cam_led` 0.08、`视觉检测 · mat_14.002` 0.6、`Slogan_Red` emissiveFactor (0.3825, 0.0225, 0.018) |
| S46/S47/S48 改动（已进 GLB） | 两台拦停从竖板改水平摆臂（`GATE_Blade` 绕 Z 轴 0→−90°）：新增 `GATE_PivotBase` `GATE_RotaryAct` `GATE_PivotPin`（各 `.001`，共 12 节点），旧竖板 52 个子件已删；材质 `GATE_SafetyYellow` / `GATE_Dark` / `GATE_Steel` 以 PBR 常量导出（值与 blend 一致：base 0.66/0.40/0.028 m0 r0.6；0.030/0.034/0.040 m0.30 r0.55；0.46/0.48/0.50 m1.0 r0.40）；S40/S42 的 `Slogan_Safety_Left/Rear` + `Slogan_Board_Left/Rear` 在 GLB 内（网页由 `prepareProduction` 正则删掉，改用 `hall-slogans.glb`） |
| 灯光 | **不导出灯**（`export_lights=False`），网页/渲染器自己打光；GLB 里只有相机没有灯 |
| 相机（10） | `_ins_cam` `CHK_CAM` `FR_CAM` `SEQ_CAM` `SIDE_CAM` `TMPCAM` `TMPCAM2` `U_CAM` `VIS_VERIFY_CAM_OBJ` `WIDE_CAM`（节点名；相机名少 `_OBJ` 后缀的那一个） |
| 体积大是正常的 | 190.1 MB = 贴图 34.8 MB + 1113 个对象的 UV 约 25 MB + 自有几何；进仓库的是 7z 压缩包（49.7 MB），别再直接 `git add` 原始 GLB（GitHub 单文件硬上限 100 MB，`.gitignore` 已排除 `…_v46.glb`） |

### 按设备拾取：读 `userData`（`export_extras=True` 写入）

每个节点都带 extras（three.js 里在 `mesh.userData` 上）。**3,945 个节点带 extras**，其中：

- `deviceCode`：**2,157 个节点**，只落在 7 个设备上

| deviceCode | 子节点 `deviceType` | 节点数 | 说明 |
|---|---|---|---|
| `WAREHOUSE_001` | `warehouse` | 1,641 | 立体库（货架/库位等都用这个码） |
| `AMR_001` | `amr` + `scanner`×2 / `chassis` / `gripper_jaw_left` / `gripper_jaw_right` / `fork_extension` / `lift_carriage` / `lift_mast` / `wheel_drive`×2 / `wheel_caster`×4 | 255 | 仓储 AMR（含可动件） |
| `TRAY_LIFT_001` | `lift_magazine` | 223 | 托盘提升 / 备盘机 |
| `TRAY_OUT_001` | `outfeed_tray` | 20 | 出料托盘 |
| `ROBOT_001` | `robotic_arm`×3（`六轴机械手装配体` / `.001` / `.003`）+ `wrist_pitch`（`CHX3_J5_WRIST_PITCH`） | 16 | 六轴机械臂 |
| `ESTOP_POST_001` / `ESTOP_POST_002` | `safety_estop_post` | 各 1 | 急停柱 |

- 其余工艺设备（`GS-260MS_机床`、`滚筒输送带_模块01…16`、`滚筒输送线_16段`、上料机、视觉检测等）**没有 `deviceCode`**，需要按节点名找（`gltf.scene.getObjectByName(...)`）。
- 机械臂 rig 节点另有 `rig_rest_loc / rig_rest_quat / rig_rest_scale`（静止基准位姿，11 个节点）和 `joint_axis`（9 处）——做 MQTT 实时驱动要以这些为基准，**不要拿当前帧位姿当零位**。
- 其他 extras 是建模溯源信息（`step_source_file` / `s12_build` / `s24_win` / `s3_build` / `GEN_SCRIPT` / `cell_id` 等），前端忽略即可。

### 动画清单（69 条，名称 = GLB `animations[].name`）

| 分组 | 名称（省略统一后缀时写全名） | 条数 |
|---|---|---|
| 机械臂 A（取放段） | `ARM_A_RIG_YAW.003` `ARM_A_RIG_SHOULDER.003` `ARM_A_RIG_ELBOW.003` `ARM_A_RIG_WRIST.003` `ARM_A_Part5-1.004` `ARM_A_Part5-2.004` | 6 |
| 机械臂 C（全流程 1–3005 帧） | `RIG_C_YAW.001_动作` `RIG_C_SHOULDER.001_动作` `RIG_C_ELBOW.001_动作` `RIG_C_ROLL.001_动作` `RIG_C_WRIST.001_动作` | 5 |
| 机械臂 C（加工段） | `RIG_C_YAW动作` `RIG_C_SHOULDER动作` `RIG_C_ELBOW动作` `RIG_C_ROLL动作` `RIG_C_WRIST动作` | 5 |
| 夹头 / 夹爪 | `GRIP_SPIN_V25`、`Part5-1.002动作` `Part5-2.002动作`、`Part5-1.003动作` `Part5-2.003动作` | 5 |
| 工件 | `PART_009-R10C05_全流程`（**网页主时间轴**，3 条轨道） | 1 |
| 加工中心（铣削中心） | `DOOR_Pivot动作` `DOOR_PIVOT_S6动作.002` `FIX_Jaw_1动作.002` `FIX_Jaw_2动作.002` `FIX_Jaw_3动作.002` `HOOD_SLIDE_V25.001` | 6 |
| CNC（S44 装回） | `21-300 Spindle Assembly动作`（10 键）`21-410-001 Table动作`（10 键），各 1 条 translation 轨道 | 2 |
| 输送 / 检测 | `GATE_Blade动作`（6 键 / rotation）`GATE_Blade.001动作`（12 键 / rotation）`VIS_SCAN_LINE动作.013` | 3 |
| 车间长循环（264.04 s） | `Flow_horizontal_return_1/2/3动作.001` `Hall_Fan_排风机轮毂` `Hall_Fan_排风机轮毂.001/002/003` `Hall_Fan_排风机轮毂动作.001` `Hall_Fan_排风机轮毂.001动作.001` `Service_Piston_Part__Feature044动作` `Service_Piston_Part__Feature082动作` `Valve_4动作.001` | 12 |
| 仓储（立体库 / AMR / 备盘） | `WAREHOUSE_CYCLE_46s` `Lift_carriage动作.002` `Extension动作.002` `Jaw_Left动作.002` `Jaw_Right动作.002` `Wheel_1动作.002` `Wheel_2动作.002` `TRAY_LIFT_001_备盘1…5动作.002` `TRAY_LIFT_001_底层补货托盘动作.002` `横移滚轮_1_1…1_5动作.002` `横移滚轮_3_1…3_5动作.002` `TRAY_OUT_001动作.002` | 24 |

合计 69 条（最长 264.0417 s；合计 90 条轨道：translation 35 / rotation 44 / scale 11）。

夹爪开合指 `Part5-1 / Part5-2`（爪指原点在指块根部）；机械臂关节绕真实枢轴旋转，静止基准位在节点 extras 的 `rig_rest_loc / rig_rest_quat / rig_rest_scale` 里。
