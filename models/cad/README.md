# models/cad/ · 机器图纸与 CAD 源文件

课程项目用到的**机器设备 CAD 图纸 / 三维源文件**集中存放在这里（`models/` 下的独立子目录，与交付模型 `models/gltf/`、建模脚本 `models/scripts/` 分开）。
全部来自 **爱给网（aigei.com）**，下载日期见下表；仅用于课程学习与建模参考。
**许可证提示**：爱给网资源的商用 / 二次分发授权未逐项核实，仓库公开可见，正式对外发布或商用前请到对应素材页确认授权。

## 目录

| 目录 | 原始素材名 | 内容 | 格式 | 文件数 | 体积 | 下载日期 |
|---|---|---|---|---|---|---|
| `roller-conveyor/` | 输送机滚筒输送线-1.1.1(convayor-roller | 滚筒输送线整线：直线/转向/顶升模块装配体 + 零件 + 14 张预览图（文件名含波兰语，如 `moduł - 1.SLDASM`、`modul_zmiana_kierunku.SLDPRT`、`czytnik kodów.SLDPRT`） | SLDPRT 74 / SLDASM 14 / JPG 14 | 102 | 74.4 MB | 2026-11-22 |
| `cnc-machine/` | 工业设备 工业机床 高精度加工设备 数控机床 | 数控机床三维模型（Blender / SketchUp / 3ds Max 三版本）；**未收录** `modelNew.blend1`（Blender 自动备份） | blend 1 / skp 1 / max 1 | 3 | 40.6 MB | 2026-11-22 |
| `six-axis-manipulator/` | 六轴机械手，包含各零部件，可用于机械手制作，建模学习等。 | 六轴机械手（CHX-3 / CHK-3 系列）总装配 `六轴机械手装配体.SLDASM` + `零件/`（SLDPRT）+ `图纸/`（SLDDRW 工程图）+ 6 张预览图；**与 `models/` 的 v46 模型中 `CHX-3…` 零件同名同源** | SLDASM / SLDPRT / SLDDRW / png | 158 | 77.6 MB | 2026-11-19 |
| `vertical-milling-center-bt40/` | 立式铣削中心（BT40） | 立式加工中心整机 STEP 模型 `（立式铣削中心）BT40.STEP`（42.96 MB） | STEP | 1 | 41.0 MB | 2026-11-19 |
| `robot-gripper/` | 机器人抓手 | 二指平行连杆夹爪：`Assembly.SLDASM` + `Part1…Part13.SLDPRT` + 两张状态图（`iso.png`、`closed and open.png` 闭合/张开） | SLDASM 1 / SLDPRT 13 / png 2 | 16 | 6.0 MB | 2026-11-21 |

合计 **280 个文件 / 239.7 MB**（`.SLDPRT` 179、`.SLDDRW` 58、`.SLDASM` 17、`.JPG` 14、`.png` 8、`.STEP` 1、`.skp` 1、`.max` 1、`.blend` 1）。

## 打开方式

- `.SLDPRT` / `.SLDASM` / `.SLDDRW`：SolidWorks 打开（工程图 `.SLDDRW` 需要对应零件/装配体在同一目录结构下）
- `.STEP`：FreeCAD / SolidWorks / Blender（导入注意单位是 mm，scale 0.001）
- `.skp`：SketchUp；`.max`：3ds Max；`.blend`：Blender 5.2
- 同名零件引用依靠相对目录：`six-axis-manipulator/` 下的 `零件/`、`图纸/` 不要改层级

## 说明

- 这里的图纸是**建模参考与来源留档**，不是 `models/` 里的交付资产；交付 GLB 的生成流程见 `models/README.md`、`models/docs/整理记录_2026-12-18-S49-存盘烘焙导出并推送.md`
- 素材站点：爱给网 `https://www.aigei.com/`（按素材名搜索即可）
