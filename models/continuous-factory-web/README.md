# 三维网页运行资源

总览和三维工作台使用 `v43.html` 作为浏览器入口，页面从 `releases/v46` 读取当前模型。运行步骤见 [三维资产说明](../README.md)。

| 文件 | 用途 |
| --- | --- |
| `releases/v46/factory.glb` 及 `manifest.json` | 模型准备命令生成的 v46 产线、工件动画和成品物流 |
| `factory-hall-active.glb` | 方案 B 厂房外壳、地坪、门窗、照明、风扇和消防附件 |
| `hall-back-fan-opening.glb` 及 `hall-slogans.glb` | 后墙风扇开孔和安全标语 |
| `source/方案B_灯具嵌墙风扇.blend` | 方案 B 厂房的可编辑源文件 |
| `warehouse/` | AMR 与货架的 CAD、三视图及独立导出资产 |

网页结合 v46 模型的铁质屋顶和物流设备，通过 `hall-layout.js` 与 `hall-production-fit.js` 处理屋面、墙洞、通风与消防布局。`v43-inspection.js` 和 `v43-vision-scan.js` 负责视觉检测场景。

在 `apps/web` 运行 `npm run test:models`，验证厂房装配、风扇旋转、可见性及遥测联动。安装和验收图见 [三维验收图片](../preview/README.md)。
