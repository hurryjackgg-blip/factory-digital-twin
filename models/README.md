# 全流程机械臂加工工件传送带流水线 · 三维资产

数字孪生课程项目（大二）的 Blender 建模 / CAD 资产转换模块。
旧项目 **LINE_001 已推翻**，本目录只保留坐标契约与脚本经验，资产全部为重做版本。

> **路径契约**：`apps/web/vite.config.mjs` 里 `publicDir = ../../models`，
> 浏览器里的 `/gltf/safety-console/index.html` 就是 `models/gltf/safety-console/index.html`。

---

## 0. 使用流程（先看这里）

按你的目的选一条，三条互不依赖。

### A. 只想看动画 / 交作业演示

1. 解压 `models/gltf/factory-v43.7z` → 得到 `完整厂房_连续工艺联动1_机械臂取放_全流程_v43.glb`（115,749,540 B）
   ```powershell
   mkdir $env:TEMP\v43
   C:\Windows\System32\tar.exe -xf "模型仓库\models\gltf\factory-v43.7z" -C $env:TEMP\v43
   ```
2. 校验（可选）：sha256 应为 `A0FF6BC3A4DA2FCF985D73EEA4E95ADDFEB72AFDA0115AD51758BB2C76692AB9`
3. 拖进 Blender 5.2 或任意 glTF 查看器
4. **Blender 里按播放不动**是正常的：导入器把 44 条动画放进了静音 NLA 轨道。
   在 Blender 里打开 `models/scripts/fix_gltf_import_anim.py` 跑一次（Scripting → Text Editor → Run Script）即可，
   输出 `NLA tracks=44, unmuted now=44, muted left=0`，场景自动设成 24 fps / 帧 1–1900。

### B. 要改模型

1. 用 Blender 5.2.2 打开 `models/完整厂房_连续工艺联动1_机械臂取放_全流程_v43.blend`（77.5 MB，约 3 s）
   —— 45 条 action 直接在场景里，没有 NLA 静音问题
2. 改完重新导出 GLB：
   ```powershell
   & .\models\scripts\export_v43_oneclick.ps1 -CheckOnly   # 先体检，3~4 s
   & .\models\scripts\export_v43_oneclick.ps1              # 再导出，约 75 s
   ```
3. `-CheckOnly` 会打印 `needs_bake_before`。**只要它不是 0**，说明新改的动画结构又触发了导出器
   逐帧烘焙（单条 20 分钟起、内存 17 GB），先看本文档 §3「必须知道的导出器坑」再动手。

### C. 跑前端三维大屏

1. `cd apps/web`
2. `npm install`
3. `npm run models:prepare`
   —— 从 `models/continuous-factory-handoff/01_主模型/*.part-001..006` 还原旧主工程 blend，
   再用 Blender 跑 `models/scripts/export_latest_web.py`，生成 7 组网页 GLB 到
   `models/continuous-factory-web/releases/20261120/`（该目录被 `.gitignore` 排除）
   - 需要 Blender 在 PATH 里，或设 `BLENDER_EXECUTABLE=D:\Blender\blender.exe`
   - 依赖 `models/continuous-factory-handoff/分卷校验_SHA256.json`（仓库里有）
4. `npm run dev`
5. 注意：**v43 整线 GLB 目前没有接进前端**，大屏显示的还是旧厂房那套
   （`factory-hall-active.glb` 等）。要用 v43 得改 `cell.js` / Vue 组件。

---

## 1. 当前主工程

| 项 | 值 |
|---|---|
| 文件 | `models/完整厂房_连续工艺联动1_机械臂取放_全流程_v43.blend` |
| 体积 / 时间 | **81,223,809 B（77.5 MiB）** / 2026-11-23 20:32:50 |
| Blender | 5.2.2 LTS（`D:\Blender\blender.exe`），无头打开约 3 s |
| 场景 | `Scene`，EEVEE，**24 fps，帧 1–1900**，unit_scale 1.0 |
| 规模 | 12,886 对象（场景内 **12,628**）/ 3,136 mesh 数据 / 232 材质 / **18,281,671 三角面** |
| 动画 | **45 条 action**，44 个对象有 animation_data，无骨骼、无形态键 |
| 坐标 | 米制；厂房 42×12 m，柱网 x=-12/-6/0/6、y=±6，产线本体 x=-11.1…9.3 |

导出后的成品 GLB 见第 3 节；历史版本（v5…v42 + 未命名）堆在
`models/continuous-factory-handoff/01_主模型/`，约 3.4 GB。

---

## 2. 目录结构

| 路径 | 内容 | 体积 | git |
|---|---|---|---|
| `完整厂房_…_v43.blend` | **当前主工程** | 77.5 MiB | 已跟踪 |
| `gltf/` | `safety-console/` 安全大屏网页 + **v43 整线 GLB 压缩包** | 约 15 MiB（压缩包） | 压缩包已跟踪 |
| `continuous-factory-handoff/` | 交接包：历史 blend、CAD 源、工艺参考、分卷脚本 | **6.77 GB** | 文本+分卷已跟踪 |
| `continuous-factory-web/` | 三维前端运行包（`cell.html/js` + 本地生成的 GLB） | 生成后按本地文件计 | 代码及厂房模型已跟踪 |
| `preview/` | 全部出图（`arm_v2_anim/`、`arm_v2_pose/`、`连续工艺_验收图/` …） | 730 MB | 部分跟踪 |
| `scripts/` | Blender 脚本 137 个 + 桥客户端；一次性探针在 `archive/` | 6.9 MB | 已跟踪 |
| `docs/` | 整理记录 / 交接文档（按 `整理记录_<日期>-<主题>.md` 命名） | 0.2 MB | 已跟踪 |
| `incoming/` | 外部素材原件（许可待核） | 27.9 MB | 不进版本库 |
| `layout.json`、`LINE_001_demo.glb` | 旧项目坐标契约与演示 GLB，**前端仍在引用，不能挪** | 12 MB | 已跟踪 |

**三条不许动的路径**：
1. `models/gltf/safety-console/` —— 前端 `publicDir` 下的固定 URL；
2. `models/LINE_001_demo.glb`、`models/layout.json` —— `ThreeScene.vue` 直接引用；
3. `models/continuous-factory-web/`、`models/continuous-factory-handoff/` —— 前端模型加载及生成脚本依赖这些相对路径。

---

## 3. 导出 GLB

### 下载现成的 GLB

解压 `models/gltf/factory-v43.7z`，即可得到完整 v43 GLB（115,749,540 B，44 条动画）。解压后的 GLB 可放在 `models/gltf/` 目录；Git 跟踪压缩包和 Blender 源文件。

解压后可用 SHA-256 `A0FF6BC3A4DA2FCF985D73EEA4E95ADDFEB72AFDA0115AD51758BB2C76692AB9` 校验。

> **旧厂房的建筑壳不在里面**：blend 里 `Hall | 墙体门窗与屋面`、`Hall | CAD柱网与梁板`、
> `Hall | 机电消防与照明` 三个集合（墙体、门窗玻璃、卷帘门、屋面女儿墙/次梁、框架柱、柱网轴号、
> 桥架、风管、喷淋、灯具、排水篦子等，共 754 个对象）在导出前整批剔除；
> 而 **工艺与安全设施保留**：气源站 `AIR_STATION_001..003`、灭火器 `FIRE_EXTINGUISHER_*`（11）、
> 消火栓、垃圾桶、地坪、安全轮廓、人员疏散通道。
> 需要建筑壳时设 `V43_STRIP_HALL=0` 重导。

现有三维大屏继续使用网页运行包。生成运行包请在 `apps/web` 执行 `npm run models:prepare`。

### 从 Blender 源文件导出

```powershell
# 完整体检 + 导出（约 75 s），自动覆盖 models/gltf/ 下的同名 GLB
& C:\dev\chizhouxueyuan25jike2ban2\models\scripts\export_v43_oneclick.ps1

# 只体检（3~4 s）：报告有几条 action 会被 Blender 导出器强制烘焙
& ...\export_v43_oneclick.ps1 -CheckOnly
```

### 当前成品

`models/gltf/完整厂房_连续工艺联动1_机械臂取放_全流程_v43.glb`

| 项 | 值 |
|---|---|
| 体积 | **115,749,540 B** |
| sha256 | `A0FF6BC3A4DA2FCF985D73EEA4E95ADDFEB72AFDA0115AD51758BB2C76692AB9`（压缩包同名文件） |
| 节点 / mesh / 材质 | 11,869 / 2,877 / 174 |
| 三角面 | 4,208,454（`export_apply=True` 应用了 Decimate，原始 18.28 M） |
| 动画 | **44 条，名称 = action 名**，最长 264.04 s（6337 帧循环） |
| 相机 / extras 节点 | 10 / 1,360 |
| 参数 | `yup + apply + extras + ACTIONS + 无 Draco + 相机导出 + 不裁剪帧范围 + 剔除建筑壳` |

剔除清单与保留清单见 §3「下载现成的 GLB」下方说明。

### 必须知道的导出器坑

Blender 5.2 的 glTF 导出器，**只要一条 action 里某个通道组的关键帧数量/位置/插值不一致，就对整条 action 逐帧烘焙**，而烘焙通道
（`sampled/sampling_cache.py`）会遍历**场景全部 12,628 个节点 × 全场景帧范围（1…6337）≈ 8×10⁷ 次**：

- 实测：20 分钟跑不完 1 条，内存从 4 GB 涨到 17.7 GB（本机 31.7 GB）
- `export_force_sampling=True` 会让 44 条**全部**走这条路 —— 绝对不能开
- 本场景只有 5 条 action（7 个通道组）不规则，`export_v43_glb.py` 会**先在内存里对齐关键帧**
  （时间取并集 + `fcurve.evaluate` 补点 + 组内插值统一），曲线偏差实测 **2.4e-7**，然后 70 s 出成品
- 单帧 `frame_set` 本身只要 0.023 s，瓶颈不在求值

> 导出脚本：`scripts/export_v43_glb.py`（幂等，`--check-only` 只体检不写文件）

---

## 4. 导入 GLB 后「没有动画」怎么办

**这不是文件问题**。Blender 的 glTF 导入器会把每条动画塞进**静音的 NLA 轨道**，导入后按空格当然不动。
实测导入后 `NLA 轨道 44 条 / 静音 44 条`；frame 1 vs frame 120 的世界矩阵差全为 0.0。

修复：导入 GLB 后，在 Blender 里打开 `scripts/fix_gltf_import_anim.py` 跑一次（Scripting → Text Editor → Run Script）：

```
NLA tracks=44, unmuted now=44, muted left=0
actions=44, objects with animation_data=44, actions re-assigned=43
scene: fps=24 frames=1..1900
```

跑完实测运动量（frame 1 vs 120 矩阵最大差）：RIG_YAW / RIG_SHOULDER / RIG_ELBOW **1.7198**、
工件 009-R10C05 **2.92591**、GATE_Blade 0.64469、DOOR_Pivot 0.65811。

手动等价操作：NLA Editor 里逐条取消「静音」勾选，或 Action Editor 里给对象指派 action。
要完整 264 s 循环，把脚本里 `FRAME_END` 改成 6337。

**网页/three.js** 里必须自己驱动，glTF 只提供数据：

```js
const gltf = await loader.loadAsync(url);
scene.add(gltf.scene);
const mixer = new THREE.AnimationMixer(gltf.scene);
gltf.animations.forEach(c => mixer.clipAction(c).play()); // 44 条，可按名挑
// 渲染循环里 mixer.update(dt)
```

> 目前前端**没有**引用这份 GLB（`ThreeScene.vue` 加载的还是 `LINE_001_demo.glb` /
> `factory-hall-active.glb`），要接进去得改 Vue 组件。

---

## 5. 动画清单（44 条）

| 分组 | action | 帧范围 |
|---|---|---|
| 机械臂 A（取放） | `ARM_A_RIG_YAW/SHOULDER/ELBOW/WRIST.003`、`ARM_A_Part5-1/2.004` | 1–240 |
| 机械臂 C（1–1900 全流程） | `RIG_C_YAW/SHOULDER/ELBOW/ROLL/WRIST.001_动作` | 1–1900 |
| 机械臂 C（加工段） | `RIG_C_YAW/SHOULDER/ELBOW/ROLL/WRIST动作` | 340–1358 |
| 夹头 | `GRIP_SPIN_V25` | 340–1450 |
| 工件 | `PART_009-R10C05_全流程`（1019 关键帧） | 1–1900 |
| 加工单元 | `21-300 Spindle Assembly动作`、`21-410-001 Table动作`、`DOOR_Pivot动作`、`FIX_Jaw_1/2/3动作`、`HOOD_SLIDE_V25.001` | 1–1450 |
| 输送 / 检测 | `GATE_Blade动作`、`GATE_Blade.001动作`、`VIS_SCAN_LINE动作.013` | 520 / 1900 / 1900 |
| 车间长循环（264 s） | `Flow_horizontal_return_1/2/3动作.001`、`Hall_Fan_排风机轮毂动作.001`、`Hall_Fan_排风机轮毂.001动作.001`、`Service_Piston_Part__Feature044/082动作`、`Valve_4动作.001` | 1–6337 |

夹爪开合指 `Part5-1/Part5-2`（爪指原点在指块根部）；机械臂关节绕真实枢轴旋转，静止位存在
自定义属性 `rig_rest_loc/quat/scale` 里（**不要读场景当前位姿当基准**）。

---

## 6. 关键脚本

| 脚本 | 用途 |
|---|---|
| `scripts/export_v43_glb.py` | GLB 导出（含关键帧自动对齐、`--check-only` 体检） |
| `scripts/export_v43_oneclick.ps1` | 一条命令体检+导出，纯 ASCII |
| `scripts/fix_gltf_import_anim.py` | 导入 GLB 后解开静音 NLA、恢复动画 |
| `scripts/chx3_rig.py` | CHX-3 六轴 rig（真实枢轴/轴、爪指开合、TCP 解算） |
| `scripts/animate_arm_v2_pick_place.py` | 机械臂取放 v2 烘焙（帧 1–240） |
| `scripts/fill_feeder_tray_workpieces.py` | 上料机孔板件阵填充（幂等，射线实测孔位） |
| `scripts/build_roller_line.py`、`build_conveyor_001/002.py` | 滚筒线 / 输送线建模 |
| `scripts/bridge_pwsh.ps1` | Blender 活场景桥客户端（127.0.0.1:9876） |

---

## 7. 文档

所有交接记录在 `docs/`，命名 `整理记录_<日期>-<主题>.md`（写实测数字，不写「应该是什么样」）。
最相关的几份：

| 文档 | 内容 |
|---|---|
| `docs/整理记录_2026-11-23-导出v43_GLB.md` | **v43 导出**：场景实测、导出器烘焙坑、新旧 GLB 逐项对比、导入无动画排查 |
| `docs/整理记录_2026-11-22-复制传送带.md` | 滚筒线方案与踩坑 |
| `docs/整理记录_2026-11-22-现场核对与设备缺口_交接04.md` | 设备缺口清单 |
| `docs/整理记录_2026-11-21-机械臂取放动画_v2_交接01/02/03.md` | 取放动画 v2 的几何限制与解算 |
| `docs/整理记录_2026-11-21-机械臂夹头挂装.md` | 夹头装配与开口实测 |
| `docs/设备搜寻清单.md` | 设备 CAD 来源与许可证核对 |

---

## 8. 已知问题 / 待办

1. **git 配额**：Gitee 上限 1024 MB，2026-11-24 瘦身 + 仓库 GC 后约 725 MiB，余量约 300 MB。
   本地 `continuous-factory-handoff/` 仍是 6.77 GB（历史 blend + CAD 源图，`.gitignore` 已排除大头）、
   `preview/` 730 MB，这些只留本地。
2. **v43 GLB 111.3 MB 超过 Gitee 单文件 100 MB 限制** → 已用 7z 压缩包入库
   （`models/gltf/factory-v43.7z`，15.6 MB，解压后 116,655,044 B），不要再试图直接提交原始 GLB。
3. 整线 v43 GLB 尚未接入前端（见 §0-C 第 5 条）。
4. `handoff/01_主模型/` 有 40+ 个历史 blend（v5…v42、未命名）约 3.4 GB，只留本地，可归档清理。
5. 消火栓箱：11-20 存档里程序化箱体被 DWG 块 `6-4消火栓.002/.003` 替换，是否恢复待定。

---

## 9. 环境事实（都踩过）

- `D:\Blender\blender.exe` = Blender 5.2.2 LTS；活场景桥 `127.0.0.1:9876`
- 无头跑脚本：`Start-Process blender.exe -ArgumentList '-b <blend> --python <script>'`，
  先设 `PYTHONIOENCODING=utf-8`、`PYTHONUTF8=1`
- 本机 shell 的 `pwsh` 实为 PowerShell 5.1：`Get-Content -Raw` 按 GBK 解码，
  **带中文内容的 .ps1 必须 UTF-8 带 BOM**，否则语法直接崩（所以 `export_v43_oneclick.ps1` 全 ASCII）
- `git.exe` 在 `D:\git\Git\cmd\git.exe`，不在 PATH、不能进管道
- 探针结果一律 `json.dump` 落盘再用 read 工具读，控制台中文会被 GBK 弄花
- 工具单次命令约 600 s 上限，长任务用 `Start-Process`（不带 `-Wait`）+ 轮询
