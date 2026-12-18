# 全流程机械臂加工工件传送带流水线 · 三维资产（v46 交付版，S49 全量烘焙）

数字孪生课程项目（大二）的 Blender 建模 / CAD 资产转换模块。
旧项目 **LINE_001 已推翻**，本目录只保留坐标契约与脚本经验，资产全部为重做版本。

> **当前交付模型 = v46**（2026-12-18，S49 全量烘焙，沿用 S38 方案 C 管线）：69 条动画（含 S44 装回的两条 CNC 动作），97 个程序化材质 + 墙 + 地已全部烘成内嵌图集，单文件自包含（304 张贴图，190.6 MB）。
> 前端 / 后端 / 演示各取所需，见 §0。
>
> **路径契约**：`apps/web/vite.config.mjs` 里 `publicDir = ../../models`，
> 浏览器里的 `/gltf/safety-console/index.html` 就是 `models/gltf/safety-console/index.html`。

---

## 0. 使用流程（先看这里）

### A. 只想看动画 / 交作业演示（不需要 Blender 工程）

1. 解压 `models/gltf/factory-v46.7z`（**49,753,721 B**，sha256 `f7cd459f1d2edb19d89a3bbfedb2e9c9e67124e57473e912a7a0fd6dc8211ca6`）
   → 得到 `完整厂房_连续工艺联动1_机械臂取放_全流程_v46.glb`（**190,625,100 B**）
   ```powershell
   mkdir $env:TEMP\v46
   Start-Process 'D:\EnUES\7-Zip\7z.exe' -ArgumentList 'x -y "C:\dev\chizhouxueyuan25jike2ban2\models\gltf\factory-v46.7z" -o"$env:TEMP\v46"' -NoNewWindow -Wait
   ```
   （`7z.exe` 不在 PATH；也可以用 WinRAR / 7-Zip 图形界面解压。）
2. 校验：解压出的 GLB sha256 必须是
   `9467e3c61424e104c61531a1dd1d7c54b34563f8e9a88b5ffb0ee6fb09f27dc1`
3. 拖进 Blender 5.2.2 或任意 glTF 查看器 / 在线查看器。
   - **Blender 里按空格不动是正常的**：glTF 导入器把动画全部放进了**静音 NLA 轨道**（S38 实测 67/67 静音，S49 现 69 条）。
     修法任选：NLA 编辑器里逐条取消静音；或用 `models/scripts/fix_gltf_import_anim.py`（原为 v43 写，适用 v46 需自己确认帧范围）；
     或者直接按 §0-B 在网页里看。
   - Blender 里 **Solid 视图不显示贴图**，要按 `Z` 切 Material Preview / Rendered。
4. 不需要 `.blend`，也不需要 `models/textures/`：GLB 自带全部 304 张图（内嵌 packed）。
5. 一键核对交付物：`powershell -ExecutionPolicy Bypass -File models\scripts\verify_v46_delivery.ps1`
   → 输出 `SUMMARY pass=82 fail=0`、exit 0（只读；需要 `D:\nodejs\node.exe`、`D:\Blender\blender.exe`）。

### B. 前端接入（three.js / 网页）

GLB 就是普通的 glTF 2.0 Binary，**不用 Draco**（未启用压缩扩展），贴图已内嵌，`GLTFLoader` 直接加载：

```js
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const gltf = await new GLTFLoader().loadAsync('…/完整厂房_连续工艺联动1_机械臂取放_全流程_v46.glb');
scene.add(gltf.scene);
const mixer = new THREE.AnimationMixer(gltf.scene);
// 69 条 clip，按名挑：
const clip = gltf.animations.find(c => c.name === 'PART_009-R10C05_全流程'); // 工件全流程，网页主时间轴就是它
mixer.clipAction(clip).play();
// 渲染循环里 mixer.update(dt)
```

#### B-1. 坐标 / 单位 / 结构（S49 实测）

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

#### B-2. 按设备拾取：读 `userData`（`export_extras=True` 写入）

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

#### B-3. 动画数据（67 条 clip）

- 全部是**对象级 TRS 关键帧**（无骨骼、无形态键），名称 = Blender action 名，中文名要按 UTF-8 处理。
- 主工序时间轴：`PART_009-R10C05_全流程`（工件 009-R10C05 走完整线，79.1667 s；网页 `models/continuous-factory-web/v43.js` 里 `WORKPIECE_CLIP` 常量就是这个名字，找不到会报错）。
- 清单见 §2。glTF 只存数据，**必须在渲染循环里自己 `mixer.update(dt)`**；做进度联动 / 暂停 / 跳帧就用 `action.time`。
- 配套还有一份**离线动画 JSON**（给不方便解 GLB 的后端 / 工具 / 校验用）：
  `models/gltf/完整厂房_连续工艺联动1_机械臂取放_全流程_v46_animations.json`
  **3,004,283 B**，sha256 `f066657f19119c17e5d63de2a54ed902d8e442aa06eb6b2a50ea434df7465524`（与 GLB 逐条一致，67 clips / 88 tracks）：

  ```json
  {
    "source": "完整厂房_连续工艺联动1_机械臂取放_全流程_v46.glb",
    "clipCount": 67,
    "nodeCount": 14356,
    "clips": [
      {
        "name": "PART_009-R10C05_全流程",
        "duration": 79.1667,
        "tracks": [
          { "node": "Workpiece · 料盘件 009-R10C05", "path": "scale|translation|rotation",
            "interpolation": "LINEAR", "times": [ …秒… ], "values": [ … ] }
        ]
      }
    ]
  }
  ```

  （实测：该 clip 3 条轨道都作用在同一个工件节点 `Workpiece · 料盘件 009-R10C05` 上；67 条 clip 时长 10 s ~ 264.0417 s。）

  重新抽取（GLB 一变就要重跑）：
  `D:\nodejs\node.exe models\scripts\split_glb_animations.mjs <in.glb> <out_animations.json>`
  （`tracks[].node` 用的是节点**名字**而不是下标，所以节点重排不影响读取。）

#### B-4. 网页加载 v46

在 `apps/web` 执行 `npm run models:prepare`。命令从已跟踪的 `models/gltf/factory-v46.7z` 解压网页模型到 `models/continuous-factory-web/releases/v46/`，并按压缩包指纹更新缓存。生成的 GLB 和资源清单由 Git 忽略。

网页同时加载 `factory-hall-active.glb` 作为方案 B 厂房。产线和物流设备使用 v46，搬运与补盘由网页按产线时钟连续驱动。

### C. 后端 / 模拟器对接（遥测与命令）

- **模型只提供几何 + 动画 + 节点命名**，不含遥测数据；遥测 / 命令走 MQTT，主题与指令集见仓库根 `README.md`「MQTT 约定」「设备控制命令」。
- 后端 → 前端的状态映射接口就是上面 §B-2 的 `deviceCode`（`userData.deviceCode`）；设备台账、三方一致性清单在 `catalog/`、`services/backend/`、`services/device-simulator/`。
- 模型里目前带 `deviceCode` 的设备只有 7 个（`WAREHOUSE_001`、`AMR_001`、`TRAY_LIFT_001`、`TRAY_OUT_001`、`ROBOT_001`、`ESTOP_POST_001`、`ESTOP_POST_002`）；如果后端要驱动上料机 / 视觉检测 / 机床，需要约定节点名（目前按名字找：`GS-260MS_机床`、`滚筒输送带_模块01…16`、`滚筒输送线_16段` 等）。
- 模型里已经做好的动画是"离线演示轨迹"；实时数字孪生按约定不直接用动画，而是按遥测驱动关节 / 状态（rig 基准位姿见 §B-2）。

### D. 要改模型 / 重导 GLB（需要 Blender 5.2.2 LTS）

- 源工程：`models/完整厂房_连续工艺联动1_机械臂取放_全流程_v46.blend`（**429,360,981 B**，sha256 `c4645066cc9dee3ef94513d0abb316703d9f2c0bf3c1e9ce23dc085240ac95f2`）。**目前不在仓库里**（>100 MB，只有主人本机 `models/` 下有），分卷入库方案见 `docs/整理记录_2026-12-15-S34-交付还原SOP.md` §4-2。
- **现行交付 GLB 的唯一构建入口 = `scripts/s38_bake_export.py`**（方案 C 全量烘焙，约 1026 s ≈ 17 min，幂等）：
  ```powershell
  $env:PYTHONIOENCODING='utf-8'; $env:PYTHONUTF8='1'
  $out='C:\dev\chizhouxueyuan25jike2ban2\models\gltf\完整厂房_连续工艺联动1_机械臂取放_全流程_v46.glb'
  Start-Process 'D:\Blender\blender.exe' -ArgumentList ('-b "C:\dev\chizhouxueyuan25jike2ban2\models\完整厂房_连续工艺联动1_机械臂取放_全流程_v46.blend" --python-exit-code 1 --python "C:\dev\chizhouxueyuan25jike2ban2\models\scripts\s38_bake_export.py" -- "'+$out+'" "'+$env:TEMP+'\s38_baketmp2"') -NoNewWindow
  ```
  它只读 blend、不保存 blend；烘 97 个程序化材质 1206 对 + 墙 7 对象 + 地 2 对象 → per-material 图集 → 尾部调 `export_v46_clean_v2.py`（内含 `export_v43_glb.py` + `patch_glb_basecolor`）。完整命令 / 踩坑 / 指纹见 `docs/整理记录_2026-12-16-S38-方案C全量烘焙.md` 与 `docs/整理记录_2026-12-15-S34-交付还原SOP.md`（R3）。
- 不要用 GUI 手动导出 / 覆盖：导出参数不同会得到不同文件（比如 2 scenes）。

---

## 1. 当前交付物（S49，2026-12-18，origin/main 见 git log）

| 文件（相对仓库根） | 字节 | sha256 | Git |
|---|---|---|---|
| `models\gltf\完整厂房_…_v46.glb` | 190,625,100 | `9467e3c61424e104c61531a1dd1d7c54b34563f8e9a88b5ffb0ee6fb09f27dc1` | 🚫 `.gitignore`（由 7z 交付） |
| `models\gltf\factory-v46.7z` | 49,753,721 | `f7cd459f1d2edb19d89a3bbfedb2e9c9e67124e57473e912a7a0fd6dc8211ca6` | ✅ tracked（`7z x` 解压 sha 一致） |
| `models\gltf\…_v46_animations.json` | 3,005,728 | `3d3a45e040d639289afa349752e0e4af3042f32eded5a794b1f7a727aae71dd9` | ✅ tracked（69 clips / 90 tracks） |
| `models\完整厂房_…_v46.blend` | 430,101,000 | `980ff07f41be085d2154de260d051591466c774577f75cefe5a9143aa4abfa87` | ❌ 未入库（>100 MB，本地） |
| `models\scripts\s38_bake_export.py` | 42,835 | `26dc457a…f9a106f` | ✅ tracked（现行构建入口） |
| `models\scripts\verify_v46_delivery.ps1` | — | 见文件 | ✅ tracked（`pass=82 fail=0`） |

GLB 结构实测（`verify_glb_v46.mjs`）：scenes 1 / nodes 14,319 / meshes 4,080 / prims 4,275 / tris 5,218,965 / materials 269 / texturedMats 103 / noBaseColorNoTex 2 / images 304 / textures 304 / animations 69（translation 35 / rotation 44 / scale 11）。
场景标志：`hall_roof` `hall_back` `hall_front` `floor_slab` 在；`AIR_STATION_001` `TRAY_Plate` `slat` `外围护实墙` `完整屋面防水层` `框架柱` 不在；含 `PART_009-R10C05` 动画；`has_cnc_motion_clips` / `has_gate_swing_clips` / `has_slogan_boards` / `has_gate_pivot_parts` / `has_warehouse_logistics` 均 PASS。

v46.blend 结构实测：场景对象 15,238 / 全部对象 15,496 / mesh 4,252 / 材质 338 / 集合 40 / action 150 / 帧 1–3005 fps 24 / images 10（packed 8）/ hide_viewport 83 / hide_render 209 / 相机 11 / 灯 3 / 空物体 3,633 / unit_scale 1.0 / Blender 5.2.2 LTS。

---

## 2. 动画清单（69 条，名称 = GLB `animations[].name`）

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

---

## 3. 目录结构

| 路径 | 内容 | git |
|---|---|---|
| `完整厂房_…_v46.blend` | **当前主工程**（S49 状态：S40-48 全部改动，430.1 MB） | 未入库（本地） |
| `gltf/` | `factory-v46.7z`（交付 GLB）、`…_v46_animations.json`、`safety-console/` 安全大屏网页 | 交付文件已跟踪 |
| `gltf/factory-v43.7z`、`…_v43.blend`、`…_v44.glb` | 历史版本（保留） | v43.7z / v43.blend tracked（勿删），v44.glb 未跟踪 |
| `continuous-factory-web/` | 三维前端运行包（`v43.js`、`cell.js`、`cnc-motion.mjs`、`warehouse-motion.js`、方案 B 厂房 `factory-hall-active.glb`、`releases/v46/` 由 `npm run models:prepare` 本地生成） | 代码已跟踪，release 排除 |
| `scripts/` | Blender / node / PowerShell 脚本（导出、烘焙、校验、渲染对比、桥） | 已跟踪 |
| `docs/` | 整理记录 / 交接文档（`整理记录_<日期>-<主题>.md`） | 已跟踪 |
| `preview/` | 出图（验收图等），`S38_方案C探测/` 等过程图只在本地 | 部分跟踪 |
| `incoming/` | 外部素材原件（许可待核） | 不进库 |
| `layout.json`、`LINE_001_demo.glb` | 旧项目坐标契约与演示 GLB，**前端仍在引用，不能挪** | 已跟踪 |

**三条不许动的路径**：
1. `models/gltf/safety-console/` —— 前端 `publicDir` 下的固定 URL；
2. `models/LINE_001_demo.glb`、`models/layout.json` —— `ThreeScene.vue` 直接引用；
3. `models/continuous-factory-web/`、`models/continuous-factory-handoff/` —— 前端模型加载及生成脚本依赖这些相对路径。

---

## 4. 关键脚本

| 脚本 | 用途 |
|---|---|
| `scripts/s38_bake_export.py` | **现行交付 GLB 构建入口**：方案 C 全量烘焙 + 导出（本机 2026-12-18 实测 3201.7 s ≈ 53 min，只读 blend） |
| `scripts/s37_bake_export.py` | S37 墙/地烘焙原型（历史；逻辑已并入 s38） |
| `scripts/export_v46_clean_v2.py` | S36 版导出包装（常量折叠 + `patch_glb_basecolor`），现被 s38 尾部调用 |
| `scripts/export_v43_glb.py` | 底层 glTF 导出器（`--check-only` 体检 3.6 s，环境变量 `V43_STRIP_HALL` / `V43_INCLUDE_HIDDEN`） |
| `scripts/split_glb_animations.mjs` | 从 GLB 抽动画到 `…_animations.json`（node，只读） |
| `scripts/verify_v46_delivery.ps1` | 一键校验交付物（82 项：文件 hash + GLB 结构 + blend 结构，只读；文本脚本按 LF 归一化哈希，不受 autocrlf CRLF 影响） |
| `scripts/verify_glb_v46.mjs` / `verify_v46_blend.py` | 上面校验用到的 GLB / blend 统计器 |
| `scripts/s38_render_all.py` / `s38_imgdiff.py` | 同机位渲染对比 + 差值统计（验收用） |
| `scripts/export_v43_oneclick.ps1`、`fix_gltf_import_anim.py`、`chx3_rig.py` 等 | v43 时期的建模 / 导出 / 导入脚本（历史） |
| `scripts/bridge_pwsh.ps1` | Blender 活场景桥客户端（`127.0.0.1:9876`） |

---

## 5. 文档（`models/docs/`）

| 文档 | 内容 |
|---|---|
| `整理记录_2026-12-18-S49-存盘烘焙导出并推送.md` | **最新交接**：S49 存盘（含 S44-48）+ 全量烘焙导出 + 合并远端动画/网页脚本 + 推送 |
| `整理记录_2026-12-18-S48…S44-*.md`、`整理记录_2026-12-17-交接-网页渲染材质标语.md`、`整理记录_2026-12-18-S43-屋面金属度与精细化.md` | 拦截器材质 / 摆臂时序 / CNC 两动作 / 屋面金属度 / 网页渲染升级与标语（S49 已全部进 blend+GLB） |
| `整理记录_2026-12-16-S38-方案C全量烘焙.md` | 方案 C 全量烘焙流程、实测耗时/体积、渲染验收、步 5 交付记录 |
| `整理记录_2026-12-15-S34-交付还原SOP.md` | **百分百还原 SOP**：资产指纹、R1/R2/R3 还原步骤、一键校验、踩坑 |
| `整理记录_2026-12-16-S37-墙地贴皮排查.md` | 墙/地贴皮根因与原型 |
| `整理记录_2026-12-16-S35/S36-…md` | 材质烘焙根因、v2 材质重导（历史） |
| `整理记录_2026-12-15-S33-GLB与v46blend现状一致.md` 及更早 | v46 现状与历史记录 |

---

## 6. 已知问题 / 待办

1. **网页模型现由 v46 解压生成**：`apps/web/scripts/prepare-v46.mjs`（`npm run models:prepare`）把 `models/gltf/factory-v46.7z` 解到 `models/continuous-factory-web/releases/v46/`（本地生成、`.gitignore` 排除）；无 7z 的 bsdtar 时用 `SEVEN_ZIP_EXECUTABLE` 指向 7-Zip。页面已切到 `releases/v46/`。
2. **v46.blend 未入库**（430.1 MB > GitHub 100 MB），R2 还原需等 `models/handoff-v46/` 分卷入库方案落地。
3. **S44 CNC 两动作已进 GLB**（69 条 clip，translation 轨道在）；`cnc-motion.mjs` 的 `restoreCncMotion` 只在轨道缺失时才补旧 v43 关键帧，因此现在不会生效（保留作兼容）。
4. 体积（190.6 MB）可压缩项未做：88 个共享 mesh 对象共用同一图集格（可省约 25 MB）、地坪法线 4096×2048 PNG（13.18 MB）降采样、墙 BC 4096² 降分辨。
5. 程序化 Bump（strength 0.04–0.08）烘焙后法线图近中性、细纹偏软（glTF 表达不了程序化节点，S38 已尽量烘成图集）。
6. 窗玻璃在 GLB 渲染中与 blend 观感不一致（v46 之前就有，未处理）。
7. 网页 `hall-slogans.glb` 仍是 S40 的裸文字（只有 2 个文字节点），S42 的标语牌（`Slogan_Board_*`）只进 GLB/blend、未进网页贴片（网页 `prepareProduction` 会删掉 GLB 里的 `Slogan_*`）。
8. 本次（S49）未重渲染 GLB 与 blend 的对比图（S38 已验收同管线）；数值层面已核对：GATE_* / Slogan_* / 滚筒 9 个金属材质因子与 blend 一致，97 个程序化材质 + 墙 + 地 0 失败。

---

## 7. 环境事实（都踩过）

- `D:\Blender\blender.exe` = Blender 5.2.2 LTS；活场景桥 `127.0.0.1:9876`
- 无头跑脚本：`Start-Process blender.exe -ArgumentList '-b <blend> --python <script>'`，先设 `PYTHONIOENCODING=utf-8`、`PYTHONUTF8=1`
- 本机 shell 的 `pwsh` 实为 PowerShell 5.1：写含中文的 .ps1 要 UTF-8 BOM 或纯 ASCII
- `git.exe` 在 `D:\git\Git\cmd\git.exe`、`node` 在 `D:\nodejs\node.exe`、`7z.exe` 在 `D:\EnUES\7-Zip\7z.exe`，都不在 PATH，且 7z / git / taskkill 不能进 PowerShell 管道（用 `Start-Process` + 重定向）
- 探针结果一律落盘 JSON 再读，控制台中文会被 GBK 弄花
- 长任务用 `Start-Process`（不带 `-Wait`）+ 轮询日志（工具单次命令约 600 s 上限）；S38 全量烘焙实测 1026 s，S49（2026-12-18 同机）实测 3201.7 s（UV 2189.9 + 材质烘焙 763.0 + 导出 162.4）
- `core.autocrlf=true`：部分跟踪脚本 git 里是 LF、工作区检出成 CRLF → 直接取文件 sha 会和 LF 指纹对不上；`verify_v46_delivery.ps1` 已对文本脚本做 LF 归一化；`export_v43_glb.py` 仓库里存的是 CRLF，不做归一化
- **推送到 GitHub 只用 SSH 地址**：`git@github.com:hurryjackgg-blip/factory-digital-twin.git`（https 会被本机 `insteadOf` 镜像改写，镜像不能 push）；本地分支 `master` 跟踪 `origin/main`，推送写 `git push origin master:main`

---

## 8. 历史版本说明（v43 及更早，仅供查阅）

- v43 整线 GLB：`models/gltf/factory-v43.7z`（15.6 MB，解压 115,749,540 B，44 条动画），源工程 `models/…_v43.blend`（84.5 MB，tracked）；旧版说明（v43 导出器烘焙坑、44 条动画表、`export_v43_oneclick.ps1` 等）以 `docs/整理记录_2026-11-23-导出v43_GLB.md`、`docs/整理记录_2026-12-15-S33-GLB与v46blend现状一致.md` 为准。
- 网页运行包说明见 `models/continuous-factory-web/README.md`。
