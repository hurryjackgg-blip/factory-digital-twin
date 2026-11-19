# 三维模型资产（连续工艺厂房 · 数字孪生）

> 本目录是前端的静态根：`apps/web/vite.config.mjs` 里 `publicDir = ../../models`，
> 所以浏览器里的 `/gltf/safety-console/index.html` 就是 `models/gltf/safety-console/index.html`。
> **详细索引（目录地图 / 资产清单 / 脚本清单 / 出图对照）见 `文件夹索引.md`。**
> 旧 LINE_001 版 README 原文存档在 `docs/历史_README_LINE001.md`（已推翻重做，仅留作历史）。

## 当前状态

- 唯一主工程：`continuous-factory-handoff/01_主模型/完整厂房_连续工艺联动.blend`
  **已于 2026-11-19 20:51 保存**（449 MB / 6 593 对象 / 153 材质 / 2 453 万三角面）
- 阶段：11-12 拿到整厂交接模型 → 11-15 起做「连续工艺」精细化（立柱 / 风管 / 人行横道 / 道具 / 消火栓箱）
- 未做：新的设备级 GLB 导出（旧 LINE_001 的 11 台设备 GLB 已于 2026-11-19 删除，见 `文件夹索引.md` §8）
- 仓库提醒：Gitee 免费配额 1 GB 已超（推送后显示 1.26 GB），只剩 3 次推送机会。
  **删工作区文件不会缩小历史占用**，要真腾空间得重写历史剔掉旧分卷（约 422 MB）或走后台 GC / 升级套餐。

## 目录地图

| 目录 / 文件 | 内容 | 体积 | git |
|---|---|---|---|
| `continuous-factory-handoff/` | 交接包：主模型 .blend、CAD 源图、工艺参考、来源与校验、分卷 | 1.66 GB | 文本 + 分卷已跟踪；`.blend` / 合并后的 `.step` 被忽略 |
| `continuous-factory-web/` | 三维前端运行包（`cell.html` / `cell.js` / 大 GLB 分卷） | 1.13 GB | 代码已跟踪；恢复出来的大 GLB 被忽略 |
| `preview/` | 全部出图：`line001/` 旧项目、`props/`、`hydrant/`、`hall_columns/`、`连续工艺_验收图/` … | 325 MB | 只跟踪验收图 + 两次道具替换对照；旧项目与过程图被忽略 |
| `scripts/` | Blender 脚本 + 桥客户端；一次性探测在 `scripts/archive/` | 1.1 MB | 已跟踪 |
| `gltf/` | 只剩 `safety-console/` 安全大屏网页（`SafetyView.vue` 用 iframe 加载）；旧 LINE_001 的 11 台设备 GLB 已删 | 2.5 MB | 已跟踪 |
| `incoming/` | 外部素材原件（`PROPS_001` 垃圾桶/工件、`PLC_001` 柜） | 28 MB | 不进版本库（体积大、许可待核） |
| `docs/` | 整理记录 3 份 + 设备搜寻清单 + 历史 README | — | 已跟踪 |
| `layout.json` / `LINE_001_demo.glb` | 旧项目的坐标契约与演示 GLB，**前端仍在引用，不能挪** | 12.5 MB | 已跟踪 |

## 三条不许动的路径

1. `models/gltf/safety-console/`——前端 `publicDir` 下的固定 URL；
2. `models/LINE_001_demo.glb`、`models/layout.json`——`ThreeScene.vue` 直接 import / 测试脚本读取；
3. `models/continuous-factory-web/`、`continuous-factory-handoff/` —— 交接包，动目录会破坏 `恢复*.ps1` 的相对路径。

## 快速上手

```powershell
# 1) 打开主工程（Blender 5.2.2 LTS）
& 'D:\Blender\blender.exe' 'C:\dev\chizhouxueyuan25jike2ban2\models\continuous-factory-handoff\01_主模型\完整厂房_连续工艺联动.blend'

# 2) 连接活场景的桥（127.0.0.1:9876）跑脚本
& 'C:\dev\chizhouxueyuan25jike2ban2\models\scripts\bridge_pwsh.ps1' codefile 'C:\...\models\scripts\props_fire_hydrant.py'

# 3) 起三维前端
cd C:\dev\chizhouxueyuan25jike2ban2\models\continuous-factory-web
.\恢复前端资源.ps1     # 首次：把分卷 GLB 还原（约 +502 MB）
.\启动前端.cmd         # 8766 端口
```

## 文档

| 文档 | 内容 |
|---|---|
| `文件夹索引.md` | 本次整理后的完整索引：目录、资产、脚本、出图对照、待办 |
| `docs/整理记录_2026-11-19-消火栓箱替换.md` | 消火栓箱 950×700×240 明装单栓箱替换 |
| `docs/整理记录_2026-11-19-道具替换.md` | 垃圾桶 / 灭火器 / 加工工件替换 |
| `docs/整理记录_2026-11-12.md` | 11-12 拿到交接模型时做的目录整理 |
| `docs/设备搜寻清单.md` | 新项目设备 CAD 来源与许可证核对清单 |
| `HANDOVER*.md` / `PROGRESS.md` | LINE_001 时代的交接文档（history，路径已随整理变化） |
| `AGENT_SYSTEM_PROMPT.md` | 建模 agent 的角色与硬约束副本 |
