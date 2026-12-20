# 当前数字孪生外部厂房 CAD 依据

当前网页使用的外部厂房环境来自仓库内已有的机修动力车间建筑 DWG，不是重新估算的通用盒子。

## 源图

- DWG：`models/continuous-factory-handoff/02_CAD源图/06_厂房建筑图/长42米 宽12米 单层507.25米机修动力车间建施【平立剖 电缆沟及设备基础图 门窗 设计说明】.dwg`
- 平面图：`models/continuous-factory-handoff/03_工艺与参考/厂房CAD_plan.png`
- 剖面图：`models/continuous-factory-handoff/03_工艺与参考/厂房CAD_section.png`
- 来源记录：`models/continuous-factory-handoff/04_来源与校验/factory-drawing-source.json`
- 浏览器模型：`models/continuous-factory-web/factory-hall-active.glb`

## 采用的尺寸与内容

- 厂房设计尺寸：42 × 12 m，主要柱网开间 6 m。
- 浏览器模型主体约 42.62 × 12.62 m，包含地坪、散水、装卸区、柱梁、围护、门窗、屋面、排水、照明、消防、送排风管和排风机。
- 网页将方案 B 厂房、后墙开孔和独立安全标语与 v46 产线组合。铁质屋顶、排风和消防设施的装配由当前 [三维网页](../models/continuous-factory-web/README.md) 管理。
- 成品仓储与物流设备已包含在 v46 产线交付资产中，详见 [成品搬运与仓储](warehouse-amr.md)。

## 使用边界

厂房 DWG 是公开下载资料，其来源记录保留在仓库内。当前项目模型按图纸尺寸重建，但设备布局、室内配套和工艺连接属于项目适配设计，不是原设计院竣工图，也不能直接用于施工或消防报审。若用于工程实施，应取得设计单位签章施工图、竣工图和设备厂家参数后复核。公开下载素材的商业授权需要另行确认。
