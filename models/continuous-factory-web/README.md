# 三维网页运行资源

总览和三维工作台使用 `v43.html` 作为浏览器入口，页面从 `releases/v46` 读取当前模型。运行步骤见 [三维资产说明](../README.md)。

| 文件 | 用途 |
| --- | --- |
| `releases/v46/factory.glb` 及 `manifest.json` | 模型准备命令生成的 v46 产线、工件动画和成品物流 |
| `factory-hall-active.glb` | 方案 B 厂房基底，提供地坪、墙体、照明、风扇和消防附件。整厂场景中的新版外立面和屋面从 v46 提取 |
| `hall-back-fan-opening.glb` 及 `hall-slogans.glb` | 后墙风扇开孔和安全标语 |
| `source/方案B_灯具嵌墙风扇.blend` | 方案 B 厂房的可编辑源文件 |
| `warehouse/` | AMR 与货架的 CAD、三视图及独立导出资产 |

在三维工作台点击「整厂」可检查 v46 外立面和金属屋面。`hall-layout.js` 装配五扇卷帘门、入口、窗组和屋顶，西墙两侧窗户与中央窗组共用深蓝玻璃和石墨色窗框。`hall-production-fit.js` 对齐主车间和仓库，在坡屋面与平屋面的前后交接处补上金属封板。封板归入「屋面」，关闭屋面时随屋顶隐藏。

`warehouse-motion.js` 提供前端与三维场景共用的托盘装载、备盘、AMR 搬运和库位占用进度。`v43-inspection.js` 和 `v43-vision-scan.js` 负责视觉检测场景。

在 `apps/web` 运行 `npm run test:models`，验证厂房装配、风扇旋转、可见性及遥测联动。安装和验收图见 [三维验收图片](../preview/README.md)。
