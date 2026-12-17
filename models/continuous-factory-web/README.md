# 连续工艺版前端运行包

网页读取的是 glTF Binary（`.glb`），不是 Blender `.blend`，也不会读取 CAD STEP。

## 当前厂房：方案 B + 灯具与嵌墙风扇（2026-11-23）

`factory-hall-active.glb` 保留方案 B 厂房及 `hall-layout.js` 中的 0.70 缩放与主车间定位，增加 14 盏黑色灯身、蓝色端盖的工业灯和 4 台浅蓝面板、银色四叶通风扇。灯具通过 28 根吊杆连接原有屋面；风扇嵌入左端墙及后侧外墙，安装处开贯穿孔，室内保留五横杆护网、室外增加交叉护网。四台风扇保留转动动画。

端墙两台风扇移至窗列两侧，原孔已封，侧门与墙面开口对齐。主车间坡屋面与办公区平屋面在交界处收口，办公入口增设地坪，空调外机改为侧墙支架安装。后墙两台风扇继续使用原安装位置。

厂房后墙内侧恢复了两套白色消火栓柜和四具 CADNav 4 kg 干粉灭火器，使用原交接包模型。三维页面可从设备下拉菜单选择「厂房消防 · 消火栓与灭火器」。

本目录 `source/方案B_灯具嵌墙风扇.blend` 是当前厂房外壳、灯具、风扇和消防设施的可编辑源文件。原交接包中的 `完整厂房_连续工艺联动.blend` 仍为旧建筑版本，不能直接覆盖当前方案 B 网页厂房。

原始交付的安装预览和检查记录见 `models/preview/方案B灯具风扇_2026-11-23/`。在 `apps/web` 安装依赖后运行 `node scripts/test-factory-environment.mjs`，检查当前模型的窗框与风扇净距、墙洞贯穿、扇叶动画、屋面接缝和办公区安装连接。

## 启动当前 v46 大屏

在 `apps/web` 执行 `npm run models:prepare` 从已跟踪的 `factory-v46.7z` 解压网页模型，再运行 `npm run dev`。从系统总览进入三维工作台。解压使用系统 bsdtar，也可设置 `SEVEN_ZIP_EXECUTABLE` 指向 7-Zip。网页使用方案 B 厂房与 v46 产线、出料和物流设备。

## 回看旧版连续工艺演示

网页从仓库读取方案 B 厂房、灯具和风扇。产线 GLB 由仓库里的 2026-11-20 Blender 主模型分卷本地生成。首次拉取仓库或更新模型后，在 `apps/web` 目录执行：

```powershell
npm install
# 若 Blender 不在 PATH，先指定本机的实际路径
$env:BLENDER_EXECUTABLE = 'D:\软件目录\Blender\blender.exe'
npm run models:prepare:legacy
npm run dev
```

使用 Blender 5.2（已验证 5.2.3）。生成命令会校验并拼接主模型分卷，导出七个 GLB 到 `releases/20261120/`，并校验生成结果。资源齐全时会跳过重复导出。生成文件由本地保管，源码和分卷继续由 Git 跟踪。生成完成后也可以运行本目录的 `启动前端.cmd`，再访问 `http://127.0.0.1:8766/cell.html`。

可以运行 `node scripts/test-latest-model-release.mjs` 检查导出的产线与动画。

`feeding-motion.js` 补充交付模型尚未烘焙的 0–18 秒六轴机械臂上料。机械臂安装在可见的 0.5 m 高安装台上，沿通道调整 0.6 m；法兰通过回转接头、升降导套、伸缩杆连接双指夹具。工件从随行承托座竖直提起，升至 1.96 m，经过设备外侧让行点，再竖直落入入口夹具；入口夹指先张开，末端退出后恢复夹紧。关节沿路径预计算并保持同一肘部解，避免播放或拖动时翻肘。该末端夹具是网页工艺适配，源 Blender 工程保持原样。

运行 `node apps/web/scripts/test-feeding-motion.mjs` 校验真实轴件表面的承托/夹持接触、可达性、放料衔接和随机拖动连续性。本次还针对周边 core/silo/assembly/transfer CAD，按 0.1 s 采样检查 0–18 s 上料段三角网格表面干涉（2 mm 容差），结果保存在 `artifacts/local-run/feed-collision-report.json`；这不代表整条产线或真实设备的工程安全认证。


## 已审阅布局调整（2026-12-06）

`v43.js` 在加载厂房、补齐第五台风扇后调用 `hall-production-fit.js`。
主车间外边界为 X=-11.72～11.72 m、Z=-5.87～4.76 m，后侧机床背部
距墙约 4.9 cm；墙体、地坪、屋面和门窗一起调整。保留现有检测工位适配、
五台风扇及其双面护网和旋转控制。两组消防柜左右对称，每组两具灭火器居中落地。
产线内旧消防模型移除，避免与厂房内消防设施重叠。

这是网页加载时的布局适配，不改写 GLB 或 Blender 源文件。运行
`node apps/web/scripts/test-reviewed-hall-layout.mjs` 检查墙洞、安装连接、消防对称及贴墙距离。
