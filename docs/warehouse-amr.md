# v43 成品搬运与仓储

厂房右侧原有的小房间用作成品仓库。车间和仓库的共用墙中间设净宽 2.14 m、净高 2.25 m 的无门槛卷帘门。仓内沿两侧各排 4 跨货架，每跨 4 层，中央留出机器人行驶和转向通道。A01–A04 和 B01–B04 从底层向上依次入库，合计可存放 32 盘、288 件成品。

原机械臂继续在固定出料点放料。3 × 3 托盘装在横移导轨上，每轮换一个槽位对准出料点。装满 9 件后，搬运机器人夹住托盘对接耳，抬起整盘，经卷帘门进入仓内。到达货位后，升降架对准层高，夹具伸出、下放、松夹并回缩。机器人退出后关门。满盘离开出料台后，右侧升降架的顶盘沿导轨横移到出料位，余下备盘升高一格。备盘架可存 5 盘，底层进盘舱在持续运行的模拟中逐盘补料。

## 图纸与 CAD

- 厂房来自用户提供的 R388 图包中的 42 × 12 m 机修动力车间 DWG。出料点取自 v43 原动画的末帧，约为 X 5.150 m、Y 1.028 m、Z 0.300 m，其中 Y 是高度。
- 机器人采用项目自制装配，以 MiR250 公开的 800 × 580 × 300 mm 底盘外廓为基准。开轮拱外壳、电池检修盖、充电触点、传感器窗、门架、伸缩夹具和对位相机按场景与托盘尺寸建模。 [MiR250 官方规格](https://mobile-industrial-robots.com/products/robots/mir250/specifications) · [MiR 产品图册，第 2 页](https://www.kantum.co.jp/content/download/4592/55414/file/MiR%20vol2.1.2_webPDF.pdf#page=2)
- 货架按仓库和托盘尺寸重建，折弯冲孔立柱、地脚、梁端挂板与锁销、背网及防撞护角参考装配手册。 [Mecalux 货架手册，第 8–9 页](https://mecaluxcom.cdnwm.com/conventional-pallet-racking/security-manual.4.6.pdf#page=8)
- 对接滚筒采用用户设备包中 `MWP001-roller conveyors.stp` 的实测外径 47 mm。滚筒的管体、轴颈和轴承端部按公开尺寸剖面及本项目跨度绘制。 [Interroll 1700 尺寸剖面，第 6 页](https://www.interroll.com/fileadmin/products/product_data/Roller-series-1700/Series_1700_EN.pdf#page=6)
- `warehouse-amr.step` 和 `warehouse-rack.step` 分别是搬运机器人和一跨四层货架的实体装配，`warehouse-amr-layout.dxf` 是底盘和升降机构的三视尺寸图。使用 CadQuery 2.8 运行 `models/scripts/build_warehouse_amr.py` 可重新导出 STEP、GLB 和 DXF。

## 本地查看

- [查看右侧仓库](http://127.0.0.1:5173/twin?device=WAREHOUSE_001)
- [从最后一件放料开始演示](http://127.0.0.1:5173/twin?demo=1&device=AMR_001)
- [近景查看备盘升降](http://127.0.0.1:5173/twin?demo=1&device=TRAY_LIFT_001)

一件工件的模型工序约 79.125 秒。第九件结束后，整盘搬运和返程共 46 秒。在线时由现有模拟器的生产运行时钟推进，页面显示模拟库存。满仓后在下一批开始时模拟整批出库。
