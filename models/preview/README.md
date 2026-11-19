# preview/ 出图目录说明

本目录只放**验收/对照/中间过程的出图与短视频**，不参与前端加载、不参与导出，
可以按需删除。命名规则：`<主题>_<轮次>_<视角>.png`。

## 目录

| 目录 | 内容 | 文件 | 来源 |
|---|---|---|---|
| `连续工艺_验收图/` | **当前项目的正式验收图**（立柱 v2、风管 v1、消火栓箱 v1），2026-11-19 从 `models/` 根目录搬来 | 10 | 2026-11-19 整理 |
| `line001/` | 旧 LINE_001 项目的全部散图（packer / sealer / feeder / checkweigh / table_rack / vision / reject / shot_* ）+ `line001_demo_24fps.mp4`、`packaging_demo.mp4`，2026-11-19 从 `preview/` 根目录收进来 | 160 | 2026-10-27 / 11-01 |
| `props/` | 道具替换：`before/`（旧件）、`after/`（新件）、`bin_yaw/`（垃圾桶朝向试排） | 21 | 2026-11-19 |
| `hydrant/` | 消火栓箱：`before/`（5 张旧件）、`after/`（10 张新件，含门/箱内/上部细节） | 15 | 2026-11-19 |
| `hall_columns/` | 立柱精细化前后的柱脚/柱头/全景对比 | 7 | 2026-11-19 |
| `right_cut/` | 右侧厂房裁切的 cut/before/after 与近景 | 16 | 2026-11-19 |
| `gantry_removed/` | 桁架移除后的巡检图 + `gantry_removed_audit.json` | 5 | 2026-11-19 |
| `robot_pickplace/` | 机械臂取放标定、IK 试算、分镜（子目录 `ik_test/`、`joint_test/`、`mag_probe/`、`pp_probe/`、`pp_probe2/`、`pp_stage1/`、`pp_stage2/`、`wrist_probe/`） | 56 | 2026-11-19 |
| `cabinet/` | 控制柜材质修复对照 | 1 | 2026-11-19 |

## 路径变化提示

- 历史文档（`../HANDOVER*.md`、`../PROGRESS.md`）里写的 `preview/xxx.png`，
  现在对应 **`line001/xxx.png`**。
- 根目录搬进来的验收图：`../连续工艺_立柱精细化_v2_*.png` 等 → `连续工艺_验收图/` 同名文件。

## 出图脚本约定

所有渲染脚本都在 `../scripts/`：临时建相机 → 临时切 EEVEE（`BLENDER_EEVEE`）与分辨率 →
渲完删除临时相机并恢复 engine / 分辨率 / `scene.camera`。不要用活场景的 CYCLES 设置直接渲，
也不要留下临时相机（会让保存后的场景多出相机对象）。
