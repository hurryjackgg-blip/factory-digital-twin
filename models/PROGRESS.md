# LINE_001 数字孪生 —— 当前工作进度

> **最新状态（2026-11-01 第二十七轮）**：`HANDOVER.md` **§0.32**。
> 活场景 `工厂传送带2.blend`：**716 对象 / 680 mesh 对象 / 117 材质 / 64 DEMO / 7 灯 / fps 12 / action 146**；
> 第二十六轮把 FEEDER 底座柜体重建为带门箱体（7 件 `cabinet_*`：
> 门缝/铰链/把手/锁/铭牌/百叶/顶盖折边/踢脚），删除旧 4 柱 + 平板柜体
> 与 `painted_d4d8da`，`FEEDER_001__metal_c2c6cb` 1128v/624f → **492v/246f**；
> 二次修复 bevel offset 单位（毫米→米），零面积面 0、主体 +x 面 0.11232 m²；
> 第二十五轮恢复 FEEDER 吸头取放横移（料仓→带面），删除龙门架内侧立柱；
> 第二十四轮包装袋精细化；第二十三轮剔除件并入工件流、队列 180 帧；
> PACKER_001 134 mesh；VISION_001 101 mesh；跨设备相交仍 8 处。
> `.blend` 已由用户另存为 **`工厂传送带2.blend`**（mtime 2026-11-01 17:26），
> 第二十~二十六轮补丁未保存；未导出 GLB。
> 只读自检（帧 1）：FEEDER floating **35**（全部为 `cabinet_*` 装饰件：
> 铰链座/轴、百叶条/遮檐、把手支架、拼缝条）、VISION 7、CHECKWEIGH 7、
> PACKER 68，**total 117**；跨设备相交 8 处（全部既有）。

整理时间：2026-10-31（第五轮：EEVEE 布光改善）
范围：`models/`（Blender 建模、演示动画、预览）
结论：**A 袋线流程已实现；VISION 1~96 帧分拣、铭牌 12 件直队、黄色导板已删；
fps 12；SEALER 第一卷旋转标记；两袋终点错开；PACKER 送料穿模段隐藏；
包装装箱流程已实现（3 只开口演示箱 + 可翻门 + 箱带袋退出）；
PACKER 膜路导辊已删；CHECKWEIGH 剔除演示已实现；
EEVEE 三点布光已加，曝光 -0.3。
活场景文件是 `工厂传送带1.blend`，本轮补丁仍未保存；视频未重渲；未导出 GLB。**

> **现场状态（2026-10-31 第七轮）**：桥接 `127.0.0.1:9876` 可用。
> 活场景 **456 对象（含 7 盏灯）/ 67 个 DEMO / 114 材质 / fps = 12**。
> CHECKWEIGH→PACKER 交界新增 `CHECKWEIGH_001__belt_transfer` 及滚筒/侧梁，
> 替换原窄滑板 `PACKER_001__fix_feed_slide`。
> 新增 `LIGHT_KEY` / `LIGHT_FILL` / `LIGHT_RIM`（AREA），
> World 0.06 灰 / 1.0，曝光 **-0.3**，原 `Light` 点光降到 300 W。
> `.blend` 实测路径是 **`D:\blender-workspace\工厂传送带1.blend`**
> （mtime 2026-10-29 09:57:39），文档里的 `工厂传送带.blend` 是旧文件。
> PACKER 斜进料带从 x4.13 缩短到 x4.00，旧穿管侧导板已删；
> 立管 -x 侧开 z0.89~1.01 低位进料口，侧方斗底板开同宽槽；
> 新增 55×56 mm 短溜槽、两侧短导板、过渡板、落地支腿、口框。
> **CHECKWEIGH→PACKER 滑道**（x3.50~3.845，黄色短导板），
> PACKER 进料带上 4 件 `DEMO_feed_part_0..3` 两车道循环。
> **VISION/OUTFEED 出口→CHECKWEIGH 滑道**（x2.58~2.735，黄色导板），
> CHECKWEIGH 带上 4 件 `DEMO_checkweigh_part_0..3` 两车道循环。
> 帧 1 自检 **total floating=4**（只剩 FEEDER 4；TABLE/PACKER/SEALER/CHECKWEIGH 均 0）；
> TABLE islands 66、floating 0；跨设备相交仍为既有 **8 处**；
> 袋/箱/翻板全帧 **0 相交**，箱体对 TABLE 全部网格 **0 相交**。
> `DEMO_vision_pass` / `DEMO_vision_reject` 已在 1~96 帧补回。

---

## 1. 工艺链（已裁决 A 袋线）

- **VISION_001**：料片在 x≈0.56 检测；不合格由 `ejector` 推入
  z 0.05→0.76 滑道、落灰箱（翻板打开）；合格件经导料辊转到
  z=+0.20 出料带。
- **PACKER_001**：空心成型筒/膜路；料片从进料通道进入；
  生成开口五面扁袋（0.07×0.18×0.03），做底封 + 切断，袋口留开。
- **SEALER_001**：改为袋口顶封机；两侧驱动带内移夹袋，
  `seal_head_1/2` 热封/冷却，Teflon 带从两卷引到 z=0.20 顶封头。
- **TABLE_001**：收料台；上层纸箱保留为“成品周转箱”，不参与袋的流动。
- 演示时长：**360 帧 / 24 fps / 15 s**；`DEMO_CAMERA` 4 段分镜。

---

## 2. 场景与文件状态

| 项 | 当前值 |
|---|---|
| 活场景对象 | **456**（含 7 盏灯；66 件 `__detail_*` + 15 件 `__fix_feed_*` + 1 件 `__fix_exit_*` + 铭牌压印 2 件 + `DEMO_vision_reject/pass` + `DEMO_line_part_0..3` + `DEMO_carton_0..2` 及 3 件 `_flap` + `DEMO_reject_part` + `DEMO_pusher_rod` + `CHECKWEIGH_001__reject_lid` + `CHECKWEIGH_001__belt_transfer*` 等；原 `TABLE_001__plain_b58e63`、`DEMO_guide_roll_*`、`DEMO_film_*`、`PACKER_001__fix_feed_slide` 已删） |
| 材质 | **114** |
| `DEMO_` 对象 | **73**（`DEMO_ANIM` 集合 **61** + `DEMO_FEEDER` 4 + `DEMO_feed_part` 4 + `DEMO_checkweigh_part` 4；`DEMO_ANIM` 含 `DEMO_line_part_0..3`、`DEMO_vision_reject/pass`、`DEMO_carton_0..2` 及 3 件 `_flap`、`DEMO_reject_part`、`DEMO_pusher_rod`） |
| 帧范围 | 1~360 @ **12 fps**（2026-10-31 由 24 fps 放慢；播放 30 s）；相机 `DEMO_CAMERA` |
| 场景相机 | `DEMO_CAMERA`（另有非 DEMO 的 `Camera`） |
| 灯光 | `Light`（POINT 300W，顶光）、`LIGHT_PRESS_01`（SPOT 12W）、`LIGHT_VISION_01/02`（SPOT 24W）、**`LIGHT_KEY`/`LIGHT_FILL`/`LIGHT_RIM`**（AREA 1200/400/600W）；World 0.06 灰 / 1.0；曝光 -0.3 |
| 分镜 | VISION/OUTFEED 1~90；PACKER 91~220；SEALER 221~290；TABLE 291~360 |
| `.blend` | **实测活场景 = `D:\blender-workspace\工厂传送带1.blend`**，当前 mtime **2026-10-31 22:20**（会话开始前的保存；**第三轮装箱补丁在此之后，未保存**）。`工厂传送带.blend` 仍是旧文件。 |
| GLB | `models/gltf/` 仍是 2026-10-22 的 6 个旧文件；**没有导出新 GLB** |
| 前端场景 GLB | `apps/web/public/models/factory_line_scene.glb`（1.35 MB，远端新增，非 `models/gltf`） |
| 演示视频 | `models/preview/packaging_demo.mp4`，15.00 s / 960×540 / 360 帧，611,582 B；**仍是进料带修复前版本** |
| 桥接 | `127.0.0.1:9876` **可用**（本次复核在线） |
| VISION 交接 | `DEMO_vision_pass` / `DEMO_vision_reject` **当前缺失**；`ejector`/翻板仍有动作 |

`PRESS_001` 按约定本轮未改。

---

## 3. 已完成

### 3.1 模型

- PACKER 进料通道全部改为 **3 mm 壁空心件**（侧方斗、立管、转运管、
  顶斗、颈管、领口、视窗筒），料片不再穿实心筒；
- 封口钳改为沿 js z 对称开合，加导杆/柜顶立柱；
- SEALER 侧驱动带内移、顶封头/回程导带/托架补齐；
- 包装段五台机械细节（轴承座、护罩、线缆槽、气路、门铰链/联锁、
  膜路导辊、张力臂、地脚锁母、标签等）；
- VISION 分拣台、剔除滑道、灰箱、翻板、导料辊；
- 全线 11 台只读自检：floating 0（详见 §4）。

### 3.2 动画 / 演示（不烘焙，不进 GLB）

- PACKER 可见膜带（膜卷→三导辊→领口→扁膜管）、导辊/张力臂/纵封动作；
- 开口五面扁袋：筒内张开 → 底封/切断 → 落到出料带 → SEALER 顶封 → TABLE；
- VISION 检测→剔除/放行交接：设计/脚本里有 `ejector`、落料口翻板和
  `DEMO_vision_reject/pass`；**但当前活场景里 `DEMO_vision_pass/reject`
  已不存在**，只剩 ejector/翻板动作（需确认是用户有意删除还是待补回）；
- CHECKWEIGH 光电眼闪烁、`reject_pusher` 伸缩、废料盒盖开合；
- FEEDER 吸头改为**固定缸体 + 外伸活塞杆**（§3.3）；
- VISION 状态灯使用**真实三色镜片**（§3.3）；
- 4 段相机分镜；SEALER/TABLE 机位抬高，袋不被黄带/上层货架挡住；
  VISION 段改为广角，顶部状态灯在画面里。

### 3.3 最近修正（2026-10-26 晚 ~ 10-27）

| 问题 | 处理 |
|---|---|
| FEEDER 吸头“整体下移/活塞杆扎到地下” | 旧补丁取错轴（用 `p.y` 当高度）导致杆长恒 1.102 m；改用 Blender `p.z`，缸体按真实 bbox **z 0.939~1.076**，杆长 **0.053~0.145 m**；删多余滑架/连接件，`DEMO_FEEDER` 共 4 件 |
| VISION 指示灯“颜色面”丑 | 不再加灯罩；给 `status_light.005` 三片真实镜片复制材质 `VISION_LED_red/amber/green`，只亮当前状态那一颗，其余压暗；发光强度 0.5/0.7，避免 AgX 洗成粉白 |
| 传送带下方一排黑柱 | 是 VISION 的 4 根 40×40 底座腿 + 底框（`M_DARK`），不是输送机零件；把 `VISION_001__metal_1e2226` 中 **z≤0.62 的 272 个面**改到外罩同色 `mat_b9bbb8`，保留上部黑色角柱 |
| 皮带上的黑色小棒 | 是 `DEMO_cleat_*` 接缝条；**34 个全部删除**，`animate_packaging.py` 不再创建；带面干净 |
| 205 帧空镜/袋被挡 | 分镜切点改为 1-90 / 91-220 / 221-290 / 291-360；SEALER/TABLE 机位抬高 |

### 3.4 用户本次模型更新（复核到的新状态）

| 变化 | 当前情况 |
|---|---|
| 新增灯光 | `LIGHT_PRESS_01`（SPOT，12W）、`LIGHT_VISION_01/02`（SPOT，各 24W）；不在设备根节点下 |
| 新增相机 | `Camera`（非 DEMO，位置约 2.539/1.812/2.908）；场景相机仍是 `DEMO_CAMERA` |
| VISION 交接产品 | `DEMO_vision_pass` / `DEMO_vision_reject` **已不在场景**；`ejector`、`DEMO_vision_flap_root` 仍有动作 |
| FEEDER 隐藏原件 | `suction_head__metal_c2c6cb` / `dark_2b3339` / `metal_d5d8dc` 仍在、仍隐藏、仍挂 `suction_head`，但 **matrix_world 已落到原点附近**（bbox z -0.111~0.026），不再跟着吸头；导出前恢复可见性时必须先重新挂回/校正位置 |
| CHECKWEIGH 秤台 | `belt.002` 被移到 (0.179, 0.0404, 0.0486)，已归零；两段带之间补 7 件可见秤台：秤台板、两条黄色导向边、称重传感器、显示支架/外壳/屏幕 |
| PACKER/SEALER 细节 | 新增 72 件 `__detail_*`：成型颈法兰+螺栓、膜卷/胶带轮毂辐条、SEALER 护罩包边/角螺栓/警示牌/散热槽、侧带张紧座、进/出料带端部导辊 |
| 压印铭牌过渡 | `DEMO_part_0/1` 加 `DEMO_part_stamp_*` 压印标记；到袋口后再落 2cm、轻摆、停稳，`start+126` 才隐藏；不再在 `start+116` 直接 scale 0 |
| `.blend` | mtime **2026-10-27 21:24**，早于本次秤台/细节/铭牌补丁；补丁只在活场景，未保存 `.blend` |
| **PACKER 斜进料带悬空/穿管**（2026-10-29） | `feed_belt` 缩短到 x3.84~4.00（原到 4.13），删掉两片伸到 x4.14 的旧侧导板；立管 -x 侧开 z0.89~1.01 低位进料口，切掉该扇区底法兰与侧方斗底板；新增 55×56 mm 短溜槽、短导板、过渡板、落地支腿/地脚、口框；料片/溜槽/立管相交为 0 |
| **CHECKWEIGH→PACKER 滑道 + 铭牌运输**（2026-10-29） | 新增 `PACKER_001__fix_feed_slide`（x3.50~3.845，z0.7505→0.7705，黄色导板），搭在检重秤带末和进料带下端；新增 4 件 `DEMO_feed_part_0..3` 在进料带两条车道循环；原 `DEMO_part_0/1` 起步段改到滑道；删除会插进检重秤机架的进料带端部导辊/侧端盖 |
| **VISION/OUTFEED 出口→CHECKWEIGH 滑道 + 铭牌运输**（2026-10-29） | 按用户红箭头追加：`OUTFEED_001__fix_exit_slide`（x2.58~2.735，板顶 z0.7535，黄色导板）搭在 OUTFEED belt.001 末端和 CHECKWEIGH belt.002 起点；CHECKWEIGH 带 x2.76~3.40 两条车道循环 4 件 `DEMO_checkweigh_part_0..3`；避开 scale_pan/reject_pusher |
| **VISION 1~96 帧分拣交接**（2026-10-31） | 新增 `DEMO_vision_reject` / `DEMO_vision_pass`：剔除件 x0.413→检测位 0.56→推入滑道→收料箱底，帧 59 隐藏；放行件 x0.532→y-0.20→x0.66，帧 22 后交给直队。ejector 14~34 帧、flap 18~52 帧各追加一次动作，基础段 192~226 的剔除保留。`product_001_19/21` 全程隐藏作为替代。脚本 `add_vision_sorting_demo.py`（幂等） |
| **铭牌 12 件单车道直队 + 删黄色导板**（2026-10-31） | 删除 `OUTFEED_001__fix_exit_slide_rail_0/1`、`PACKER_001__fix_feed_slide_rail_0/1`；12 件队列（`DEMO_checkweigh_part_0..3` + `DEMO_feed_part_0..3` + 新建 `DEMO_line_part_0..3`）单车道 y=-0.20，周期 120 帧，x0.66→3.80，间距 0.262m；`DEMO_part_0/1` 进料段改到 x4.06 进料口接手。全帧步长 5 对设备静态网格 **0 相交**。脚本 `fix_nameplate_straight_queue.py`、`fix_packer_feed_handoff.py`（均幂等） |
| **用户截图反馈第二轮回**（2026-10-31） | ① fps 24→**12**（整线放慢一倍）；② `film_roll.001` 加 `DEMO_sealer_roll1_mark` 旋转标记；③ `DEMO_bag_1` 终点 x8.2→**8.55**，不再与 bag_0 重合；④ `DEMO_part_0/1` 在成型锥肩段 **scale 0**（part_0 f81~105、part_1 f160~184），进视窗筒再出现，消除送料穿模。脚本 `polish_demo_feedback.py`、`fix_packer_feed_clip.py`（均幂等） |
| **包装装箱流程**（2026-10-31 第三轮） | 删除 `TABLE_001__plain_b58e63`（3 只实心箱合并网格），新建 `DEMO_carton_0/1/2` + 3 件 `_flap`：3 mm 壁、顶部开口、-x 侧可翻门的演示箱；箱宽 0.11（避带面挡块）、箱底 z0.752；箱 A 工位 x8.18、箱 B x8.44、箱 C 地面 (8.95,-0.20,0)。箱 A 接 bag_0（f230），箱 B 接 bag_1（f310），翻板开→袋入→翻板关→箱带袋向 -x 退并缩小；`DEMO_bag_1` 终点 8.55→**8.44**（避 TABLE 末端横梁）。删除 9 个原本只靠周转箱支撑的箱附件块。脚本 `add_packaging_cartons.py`、`remove_carton_details_from_table.py`（均幂等） |
| **PACKER 导辊删除 + CHECKWEIGH 剔除**（2026-10-31 第四轮） | 删除 `DEMO_guide_roll_1/2` 及两个 `_mark`；回收盒改 3 mm 壁开口盒，盒盖分离为 `CHECKWEIGH_001__reject_lid` 绕远侧边立起；`reject_pusher` 移到 +y 侧 (3.58,-0.05,0.7305)、rotZ 180°，基座固定只动推板 + `DEMO_pusher_rod`；新增 `DEMO_reject_part` 走 y-0.168 车道到 x3.63，f31 被推入盒（z0.004）；删除挡块/挡销和悬空传感器 5 块。脚本 `remove_packer_guide_rolls.py`、`add_checkweigh_reject_demo.py`、`hollow_checkweigh_reject_box.py`、`remove_checkweigh_reject_obstacles.py`、`fix_checkweigh_sensor_float.py`（均幂等） |
| **EEVEE 布光改善**（2026-10-31 第五轮） | 新增三盏 AREA：`LIGHT_KEY`（8 m / 1200 W / 暖白）、`LIGHT_FILL`（10 m / 400 W / 冷白）、`LIGHT_RIM`（6 m / 600 W）；World 0.06 灰 / 1.0；曝光 -0.5→**-0.3**；原 `Light` 点光 1000→300 W。脚本 `improve_eevee_lighting.py`（幂等）、`render_lighting_test.py` |
| **删除 PACKER 膜幅与黑片**（2026-10-31 第六轮） | 删除 `DEMO_film_web`、`DEMO_film_edge`、`DEMO_film_mark_0..3` 及对应 action；膜卷/导辊/设备未动。脚本 `remove_film_web_and_marks.py`（幂等）。注意重跑 `animate_packaging.py` 会重建 |
| **CHECKWEIGH→PACKER 交界补带**（2026-10-31 第七轮） | 删除 `PACKER_001__fix_feed_slide`（灰色窄滑板）；新增 `CHECKWEIGH_001__belt_transfer`（绿色带面 x3.50~3.85，z0.7505→0.7665）、`_roller_0/1`（r15）、`_side_0/1`；与 belt.002/feed_belt 各搭接 10 mm。脚本 `add_checkweigh_transfer_belt.py`（幂等） |

---

## 4. 自检 / 验证

**2026-10-31 第五轮（EEVEE 布光）**：

- 新增 `LIGHT_KEY`（AREA 8 m / 1200 W / 暖白）、`LIGHT_FILL`
  （AREA 10 m / 400 W / 冷白）、`LIGHT_RIM`（AREA 6 m / 600 W）；
- World 0.06 灰 / 1.0；曝光 **-0.3**；原 `Light` 点光 300 W；
- 活场景 **458 对象（含 7 盏灯）/ 73 DEMO / 114 材质 / fps 12**；
- `DEMO_CAMERA` 代表帧 60/160/260/330 渲染：`preview/lighting_test_*.png`；
  白机罩保留灰白层次、金属/膜卷有高光，不再整体发白；
- 灯光不在设备子树，不影响 `check_line001`。

**2026-10-31 第四轮（PACKER 导辊删除 / CHECKWEIGH 剔除）**：

- 活场景 **455 对象 / 73 DEMO / 114 材质 / fps 12**；
- `check_line001.py`：**total floating=4**（仅 FEEDER）；CHECKWEIGH islands **77**、
  floating=0；TABLE 66 / 0；跨设备相交仍 **8 处**；
- 纸片/推板对直队 12 件与 CHECKWEIGH 设备全帧 1~100：仅推板与纸片
  **32 面推压接触**，其余 **0 相交**；
- 预览：`preview/checkweigh_reject_018/026/030/034/040/048/058.png`
  （剖视，纸片渲染时临时标红）。

**2026-10-31 第三轮（包装装箱流程）**：

- 活场景 **456 对象 / 75 DEMO / 114 材质 / fps 12**；
- `check_line001.py`：**total floating=4**（仅 FEEDER）；TABLE islands **66**、
  floating=0；其余 10 台 0；跨设备相交仍 **8 处**；
- `check_packaging_cartons.py`：袋/箱/翻板全帧 1~360 **0 相交**；
- 箱体对 TABLE 全部网格全帧步长 2 **0 相交**；
- 预览：`preview/carton_pack_220/230/245/258/290/310/325/345.png`（-x 侧视角）。

**2026-10-31 第二轮回（fps 12 / 卷标记 / 袋错开 / 送料隐藏）**：

- 活场景 **451 对象 / 114 材质 / 69 DEMO**；`scene.render.fps = 12`；
- 帧 1 自检应与上一轮一致：total floating=4（仅 FEEDER）、8 处跨设备相交；
- `DEMO_bag_0` 终点 x8.2、`DEMO_bag_1` 终点 x8.55，不再重合；
- `film_roll.001` 子对象 `DEMO_sealer_roll1_mark` 随卷旋转；
- `DEMO_part_0` f81~105、`DEMO_part_1` f160~184 隐藏（穿锥肩段）；
- 包装装箱流程**未做**，见 §6 第 18 条与 `HANDOVER.md` §0.6.2。

**2026-10-31 直队补丁后（帧 1，已暂停播放）**：

- 活场景 **450 对象 / 114 材质**；`DEMO_` **68**；
- `check_line001.py`：**total floating=4**（仍仅 FEEDER 4），
  PACKER/CHECKWEIGH/OUTFEED/SEALER/VISION 均 **0**；
  OUTFEED islands=**88**、PACKER islands=**184**（各少 2 根黄色导板）；
- 跨设备三角面相交仍 **8 处**（与 10-29 完全一致）；
- 12 件直队对 OUTFEED/CHECKWEIGH/PACKER 静态网格：全帧步长 5 **0 相交**；
  f1 分布 x0.896~3.774，间距 0.262m；f60/120 分布 x0.869~3.748；
- 预览：`checkweigh_queue_120/150/180.png`。

**2026-10-31 VISION 补丁后（帧 1，已暂停播放）**：

- 新件 `DEMO_vision_reject/pass` 不挂设备根节点、无 `deviceCode`，不参与自检；
- 沿剔除滑道/收料箱有多帧几何接触（50mm 料片与 `metal_b5c2c65` 导槽间隙不足，
  基础段剔除轨迹同一条槽）；孤立视图见 `vision_sorting_iso_*`。

**10-29 在线自检（滑道 + 铭牌运输后，帧 1；已暂停播放后复核）**：

- `check_line001.py`：**total floating=4**
  - FEEDER_001：4 个（杯口/颈；隐藏原件已不在吸头上，DEMO 杆又不被检查器计入）；
  - CHECKWEIGH_001：**0**（islands=82）；
  - OUTFEED_001：**0**（islands=90，含新增滑道 3 件）；
  - PACKER_001：**0**（islands=186）；
  - SEALER_001：**0**（islands=184）；
  - 其余 7 台 `floating=0`；
- 基础段 **8 处既有跨设备三角面相交**（CONVEYOR↔PRESS 6、
  pulley↔MOTOR 1、reject_bezel↔VISION 1），与之前一致；
- 进料带内部相交：`feed_belt` / 短溜槽 / 两片短导板 / 支腿 / 过渡板 /
  滑道 / 两片黄色导板 对 `PACKER_001__metal_b5c2c6` 均为 **0**；
  料片 `DEMO_part_0/1` 在帧 1~40 对立管、溜槽、滑道均为 **0**；
  4 件 `DEMO_feed_part_0..3` 在帧 1~360 对进料带、滑道、CHECKWEIGH
  设备网格均为 **0**（只与其表面接触）；
  `OUTFEED_001__fix_exit_slide*` 与 4 件 `DEMO_checkweigh_part_*`
  对 OUTFEED/CHECKWEIGH 设备网格均为 **0**；
- FEEDER 活塞杆逐帧：杆顶 = 缸体底 0.939，杆底 = 杯口顶；
- VISION 状态灯近景 `vision_light_001/035/070`：每次只有一片真实镜片亮；
- 新增预览：`vision_exit_slide_3q.png`、`checkweigh_feed_slide_top.png`、
  `checkweigh_feed_slide_top2.png`、`checkweigh_feed_slide.png`、
  `checkweigh_feed_slide_close.png`、`packer_feed_fix_side.png`、
  `packer_feed_fix_3q.png`、`packer_feed_fix_below.png`、
  `checkweigh_scale_after.png`、`refine_packer_forming.png`、
  `refine_sealer_guard.png`、`refine_sealer_guard_panel.png`、
  `nameplate_bag_transition_110.png`。

**与上一版差异**：上一版帧 1 是 FEEDER 4 + CHECKWEIGH 1；
本次修完 CHECKWEIGH 和 PACKER/SEALER 细节后只剩 FEEDER 4。
FEEDER 4 的直接原因是隐藏原件被移到原点、与杯/颈断开。

**自检注意**：动画中段（如帧 120）FEEDER 也会报 4 个浮块，因为检查器
不计 `DEMO_feeder_rod`；静态自检固定用**帧 1**。

---

## 5. 交付物

### 5.1 视频 / 关键帧

- `models/preview/packaging_demo.mp4` —— 15 s / 960×540 / 360 帧；
- `models/preview/packaging_demo_frame_030/090/150/220/260/330.png`。

### 5.2 近景 / 验证图

- `checkweigh_queue_120/150/180.png`（2026-10-31）：CHECKWEIGH 段
  OUTFEED→CHECKWEIGH 的铭牌 12 件单车道直队；黄色导板已删；
- `vision_sorting_iso_001/020/032/045/060/078.png`（2026-10-31）：VISION
  1~96 帧剔除/放行孤立视图（只留带面、推板、滑道、收料箱；料片临时红色）；
- `vision_exit_slide_3q.png`：VISION/OUTFEED 出口到 CHECKWEIGH 的滑道、
  黄色导板、CHECKWEIGH 上的铭牌工件运输；
- `checkweigh_feed_slide_top/top2/close.png`：CHECKWEIGH 末端到 PACKER
  进料带的滑道、黄色导板、进料带上的铭牌工件运输；
- `packer_feed_fix_side/3q/below.png`：PACKER 斜进料带缩短、低位进料口、
  短导板/支撑/落地支腿近景；
- `packer_feed_*.png`：PACKER 进料通道剖视；
- `packer_film_side_*.png`：膜卷/膜幅 3/4 侧视；
- `sealer_bag_*.png`：SEALER 袋口顶封；
- `vision_check_*.png`：VISION 剔除/放行；
- `vision_light_001/035/070.png`：真实镜片红/黄/绿；
- `feeder_piston_001/090/120/260.png`：FEEDER 缸体+活塞杆；
- `vision_frame_base_after.png`：VISION 底座改色；
- `belt_cleats_removed.png`：删除皮带黑条后；
- `checkweigh_scale_after.png`：检重秤秤台/显示近景；
- `refine_packer_forming.png`：PACKER 成型颈法兰/膜卷细节；
- `refine_sealer_guard.png`、`refine_sealer_guard_panel.png`：SEALER 胶带卷/护罩细节；
- `nameplate_bag_transition_110.png`：铭牌落袋过渡。

### 5.3 主要脚本

- `build_factory.py`、`build_sorting_station.py`、`build_packaging.py`；
- `animate_packaging.py`（360 帧演示 / DEMO_CAMERA）；
- `render_packaging_demo.py`（PNG 序列 + 外部 ffmpeg）；
- `check_packaging.py`、`check_line001.py`（只读自检）；
- `fix_feeder_piston.py`、`fix_vision_frame_color.py`、
  `refine_checkweigh_scale.py`、`refine_nameplate_transition.py`、
  `refine_packer_sealer_details.py`（外观/演示补丁）；
- `fix_packer_feed_belt.py`（缩短斜带 + 删旧穿管导板，可重复运行）、
  `fix_packer_tube_window.py` / `fix_packer_tube_window2.py`（立管低位进料口、
  底法兰/侧方斗底板开槽）、`fix_packer_feed_support.py`（短导板/过渡板/
  落地支腿/短溜槽/口框，可重复运行）；
- `add_checkweigh_feed_slide.py`（CHECKWEIGH→PACKER 滑道 + 4 件进料带铭牌，
  可重复运行）、`fix_nameplate_path_slide.py`（把原 `DEMO_part_0/1`
  起步段改到滑道）、`add_vision_exit_slide.py`（OUTFEED→CHECKWEIGH 滑道
  + 4 件 CHECKWEIGH 铭牌，可重复运行）；
- `add_vision_sorting_demo.py`（VISION 1~96 帧剔除/放行演示，可重复运行）、
  `render_vision_sorting_iso.py`（孤立视图渲染，不保存）；
- `fix_nameplate_straight_queue.py`（删 4 根黄色导板 + 12 件单车道直队，
  可重复运行）、`fix_packer_feed_handoff.py`（`DEMO_part_0/1` 起步改到
  x4.06 进料口）、`render_checkweigh_queue.py`（CHECKWEIGH 近景渲染）；
- `blender_bridge.py`。

---

## 6. 已知问题 / 未完成

1. **CHECKWEIGH 剔除推杆已修（2026-10-31 第四轮）**：推杆移到 +y 侧、
   向 -y 推；新增不合格纸片被推入 3 mm 壁开口回收盒。旧动作已清除，
   改为 f27~44 剔除节拍；导出前按契约清理 `reject_pusher` 动画。
2. **演示是剖视**：渲染时隐藏 VISION/PACKER 玻璃机罩。
3. **PACKER 膜幅已删除（2026-10-31 第六轮）**：`DEMO_film_web`、
   `DEMO_film_edge`、`DEMO_film_mark_0..3` 及 action 已删；膜卷/导辊保留。
   重跑 `animate_packaging.py` 会重建。
4. **TABLE 上层纸箱已拆（2026-10-31 第三轮）**：原 3 只静态箱拆为
   `DEMO_carton_0/1/2` + 3 件 `_flap`，参与装箱演示；箱顶仍开口，未封箱。
5. **基础段 8 处既有跨设备相交**：是否清零待验收标准；全帧扫描未做。
6. **未导出 GLB**；`models/gltf/` 仍是旧版；包装段/新 VISION 没有 GLB。
7. **验收标准未知**：工业设备级还是现场照片级；贴图/UV/Phase 4 未做。
8. **VISION 交接产品已补回（2026-10-31）**：`DEMO_vision_reject/pass`
   在 1~96 帧完成剔除/放行；ejector 14~34、flap 18~52 各追加一次动作。
   基础段 193~226 的剔除仍然保留。**新件沿剔除滑道有多帧几何接触**，
   因 50mm 料片与导槽间隙不足；`DEMO_` 不参与自检，需人工看隔离图。
9. **FEEDER 隐藏原件已脱离吸头**：三件原件仍在但 matrix_world 落在原点，
   导出前恢复可见性前必须重新挂回吸头/校正位置。
10. **CHECKWEIGH 已修**：`belt.002` 的偏移已归零，秤台/显示 7 件已补；
    帧 1 CHECKWEIGH floating=0。剩余浮空只有 FEEDER 4（隐藏原件断开）。
11. **PACKER 斜进料带已修**：短带 x3.84~4.00、旧穿管导板已删、
    立管低位进料口/底板槽、短溜槽、短导板、过渡板/落地支腿/口框已加；
    帧 1 PACKER floating=0，内部相交为 0。**但 `.blend` 未保存**，
    当前只在活场景；重新打开旧 `.blend` 会看到修复前状态。
12. **CHECKWEIGH→PACKER 交界已补传送带（2026-10-31 第七轮）**：
    删除旧窄滑板 `PACKER_001__fix_feed_slide`；新增
    `CHECKWEIGH_001__belt_transfer`（x3.50~3.85，z0.7505→0.7665）
    + 2 滚筒 + 2 侧梁；与 belt.002/feed_belt 各搭接 10 mm。
13. **VISION/OUTFEED 出口→CHECKWEIGH 滑道已加**：x2.58~2.735，
    OUTFEED belt.001 末端到 CHECKWEIGH belt.002 起点；
    CHECKWEIGH 带 4 件 `DEMO_checkweigh_part_0..3` 两车道循环；
    帧 1 OUTFEED floating=0、total floating=4、跨设备相交仍 8 处。
14. **演示视频未重渲**：`packaging_demo.mp4` 仍是进料带/滑道修复前版本；
    新细节/铭牌/检重秤/进料带/滑道均未进入视频。
15. **新增灯光/相机不在设备层级**：`LIGHT_PRESS_01`、`LIGHT_VISION_01/02`、
    `Camera` 在 Scene/Collection；按设备子树导出时不会带入，整场导出需排除。
16. `.blend` 仍是 2026-10-27 21:24 的旧保存，与活场景未逐项 diff；
    桥接当前可用。**按约定未覆盖保存**。
17. **铭牌直队已完成（2026-10-31）**：12 件单车道 x0.66→3.80，
    `DEMO_vision_pass` 到 x0.66 交给直队，`DEMO_part_0/1` 在 x4.06
    进料口接手；黄色导板已删。直队终点 x3.80 到 x4.06 之间的斜带
    **没有铭牌**（过渡区几何无法用 50mm 矩形同时贴板和斜带）。
    全帧步长 5 对设备静态网格 0 相交。
18. **用户多轮反馈（2026-10-31）**：
    - 已做：fps 12、卷标记、两袋错开、送料隐藏；
    - 已做（第三轮）：包装装箱流程；`DEMO_bag_1` 终点 **8.44**；
      箱顶仍开口，未封箱；
    - 已做（第四轮）：CHECKWEIGH 剔除（开口盒 + 翻盖 + 推片落盒）；
      PACKER 膜路导辊删除；
    - 已做（第五~七轮）：EEVEE 三点布光；膜幅/黑片删除；交界补带；
    - 未做：PACKER 侧向进料（§0.6.1 方案 B）；VISION 节拍强化。

---

## 7. 导出前清理清单（等用户发话）

1. 清可动节点动画：`film_roll`、`film_roll.001`、`bag_jaw`、
   `reject_pusher`、`ejector`、`seal_head_1/2`；
2. 清 `status_light.005` 的材质关键帧，并把三片镜片/环形光换回原材质
   （`mat_c0392b` / `mat_d68910` / `mat_1e8449`）；
3. 删除 `DEMO_ANIM`（含 `DEMO_vision_reject/pass`）、`DEMO_CAMERA`、
   `DEMO_FEEDER`；把 `product_001_19/21` 的 `hide_render/hide_viewport`
   恢复为 False（2026-10-31 补丁为演示替代而隐藏）；
   恢复 `suction_head__metal_c2c6cb` / `dark_2b3339` / `metal_d5d8dc` 可见性，
   **并先把三件原件重新挂到吸头的当前世界位置**（它们现在落在原点）；
4. 新增的 `Light`、`LIGHT_KEY/FILL/RIM`、`LIGHT_PRESS_01`、
   `LIGHT_VISION_01/02`、`Camera` 不属于设备，整场导出/渲染前按需
   删除或排除；`DEMO_CAMERA` 仍要删；
5. 把 `belt.*` / `status_light.*` / `film_roll.*` 改回契约名；
6. GLB：`export_yup=True`、`export_extras=True`、`export_apply=True`；
   **不用 Draco、不加贴图、不烘焙动画**；
7. 若重建 VISION_001，`build_sorting_station.py` 仍生成全黑骨架，
   需重跑 `fix_vision_frame_color.py`；
8. `animate_packaging.py` 已删掉 `DEMO_cleat_*` 的创建，重跑不会再生；
   但重跑会**重新创建** `DEMO_vision_pass/reject`，与当前场景不一致，需注意。

---

## 7.5 2026-11-01 第十轮：PACKER 气动站精细化

- 对象：`PACKER_001__painted_2a5fa8` 的小 island
  （x3.62~3.82、y0.46~0.64、z0.10~0.40）；同对象另一 island 是蓝色气管，保留。
- 新增 42 件 `PACKER_001__detail_pneu_*`：倒角箱体、门板/铰链/锁扣/拉手/
  急停/铭牌、压力表（表座/表框/刻度/指针）、散热百叶、接地柱、警示牌、
  气缸（法兰/缸体/O 圈/端盖/锁母/调节螺钉/侧快插）、背部气管快插、
  橡胶垫、地脚螺栓、底座压边。
- 删除旧圆柱 `painted_6f7780`、旧表盘 `painted_e9eae7`；不改底座网格。
- 场景 **492 对象**；`check_line001.py`：全线 floating **0**，
  跨设备相交仍 **8 处**（无新增）。
- 预览 `preview/packer_air_station_{3q,front,right,left,back,top}.png`；
  脚本 `refine_packer_air_station.py` / `render_packer_air_station.py`。
- 未保存 `.blend`、未导出 GLB、未重渲视频。

## 7.8 2026-11-01 第十三轮：TABLE_001 成品收料台（最后这个架子）精细化

- 对象：`TABLE_001`（x7.05~8.62 / y-0.52~0.27 / z0~1.57）；
  用户截图同向视图 `preview/table_rack_front_low.png`；
  3/4 视图 `preview/table_rack_3q.png`。
- `metal_c2c6cb`：4 根 40×40 立柱 + 12 根 35×35 横梁原位重建为
  **四面 T 型槽铝挤压型材**（倒角 + 深色槽腔），端面三角化；
  顶部黑色塑料端盖。
- `metal_b5c2c6`：可调地脚 4 组、折弯皮带托架 6 组（+橡胶垫）、
  连续折边皮带导边 2 条（删除原 8 个方块）、端挡、状态灯立柱/底座法兰。
- 新对象 `detail_tb_decks`（新材质 `mat_899095_0.25_0.55_1.00`）：
  下托板/中层板 = 3 mm 折边托盘 + 裙边回边 + 加强筋 + 压筋。
- `painted_e9eae7`：顶层存放板改折边托盘（30 mm 裙边 + 回边 + 压筋）；
  控制箱加倒角、内凹门板（门缝/深色背衬）、铰链/锁扣/按钮底板/
  屏幕边框/铭牌/格兰；玻璃屏 x −3 mm 贴门板。
- 黄色护栏重建（倒角）+ 端部夹块 + 圆形中部立柱。
- 紧固件 46 颗螺栓/螺钉 + 台板铆钉；前下横梁铭牌；控制箱线管
  （沿左前腿 +x 侧、3 个抱箍、地面法兰）。
- 场景 **573 对象**；`check_line001.py` 帧 1：全线 **floating 0**，
  TABLE islands **320**；跨设备相交仍 **8 处**（无新增）。
- 预览 13 张：`preview/table_rack_{3q,3q_rear,front,front_low,front_hi,back,right,left,top,joint,door,belt,deck}.png`；
  脚本 `refine_table_rack.py`（幂等）/ `render_table_rack.py`。
- 未保存 `.blend`、未导出 GLB、未重渲视频；`PRESS_001` 未动。

---

## 7.9 2026-11-01 第十四轮：SEALER_001 胶带封箱机精细化

- 对象：用户红圈 = `SEALER_001`（x5.40~7.10 / y-0.522~0.029 /
  z0~1.199），不是 PACKER；截图视角在 -y 侧。
- `metal_c9ced2`：35×35 方管侧梁 → 折弯 C 型钢；40×40 腿/下框/
  角撑/过渡板折边；胶带门架 + 两根 Ø12 轴；每个压头 T 形悬臂 +
  两根 Ø8 前导轨（y-0.285）；控制箱支架斜撑、电机安装板。
- `metal_b5c2c6`：10 根滚筒加贯穿轴、两侧轴承座/轴承盖/底脚。
- `painted_e3b341`：2 根黄色方管 → 3 段折弯侧导向板（回边 + 入口
  喇叭口）；黑色胶条/调节槽由 `detail_sl_guide_edges` 补。
- `rubber_2e7350`：绿色板条 → 环形中置平带；`rubber_1c1e20` 4 个地脚垫。
- `painted_e9eae7`：后白板改 3 mm 折边板 + 压筋 + 散热槽 + 检修门缝/
  拉手；`dark_2c3136` 控制箱；`dark_16191c` 电缆槽/警示牌底板/接线盒。
- 新件 48 个 `SEALER_001__detail_sl_*`：地脚、链传动+链罩、床下电机/
  减速箱/传动罩、导向支架/手轮、管护栏、胶带盘法兰/快拆螺母、压头
  开放框架/导辊/橡胶压轮/刀口/弹簧臂/胶带尾、压头滑块+前导轨、
  光电眼/反光板/线缆、控制箱门板/铰链/锁扣/HMI/急停、标签/铭牌/
  箭头、状态灯护笼、约 30 颗螺栓。
- 验证：**580 对象 / 544 mesh / 116 材质 / 7 灯**；`check_line001.py`
  @frame238 全线 **floating 0**；交接复检 @frame6 仍 0
  （用户正在拖播放头，读到过 6/129/238）；SEALER islands **590**；跨设备相交
  **8 处**（全部原有；新增 SEALER↔TABLE 已由出口法兰 x7.095 清零）。
  动画 `film_roll.001`/`DEMO_sealer_roll2`/`seal_head_1/2` 保留。
- 预览 7 张：`preview/sealer_refined_{3q,front,side,head,top,back,head_down}.png`；
  脚本 `refine_sealer.py`（幂等）/ `render_sealer_refined.py`。
- 未保存 `.blend`、未导出 GLB、未重渲视频；`PRESS_001` 未动。

---

## 7.10 2026-11-01 第十五轮：PACKER_001 立式包装机精细化

- 对象：用户红圈 = `PACKER_001`（玻璃罩 + 顶部漏斗 + 成型锥 + 袋钳 +
  膜卷 + 双门机柜），不是 CHECKWEIGH。
- `metal_c9ced2`：机柜折边底座/可调地脚/侧背压筋/双玻璃门（门框/门缝/
  铰链/拉手/锁/踢脚百叶/铭牌）；40×40 型材玻璃罩 + 端盖/角件/槽条/
  密封条；镂空顶盖；控制箱；膜卷双立柱；出料托板。
- `metal_b5c2c6`：双壁漏斗 + 卷边/颈管/法兰/支耳；成型锥 Ø0.44→Ø0.18 +
  过渡环 + 12 鳍片；观察窗法兰/竖筋；漏斗支撑柱/横臂/吊杆；3 导辊 +
  轴承座/桥接臂；膜卷轴；出料护栏。
- `glass_cfe0ea`：前后/两侧/门玻璃 + 视镜；`sight_d6e6ee` 薄壁筒。
- `bag_jaw__*`：两排梳齿 + 封口刀 + 加热条 + 隔热垫；
  `film_roll__*`：端盘/卷芯/轴/膜卷/卡扣。
- 新件 43 个 `*__detail_pk_*`：机柜五金、型材端盖/角件/槽条、门五金、
  漏斗内衬/提手/视镜、导膜指/板、观察窗卡箍、张力臂/快拆螺母、
  袋钳气缸/导杆/加热条、袋钳导杆支撑、进料框/出料挡板、控制箱五金、
  顶盖拉手、玻璃压块、蓝箱五金。
- 删除遗留 `detail_former_flange`/6 螺栓。
- 验证：**616 对象 / 580 mesh / 116 材质**；PACKER bbox
  3.5~5.4 / -0.65~0.662 / 0~2.188；43 件 detail 体积搭接 **0 悬空**；
  `bag_jaw` 2 条、`film_roll` 1 条 fcurve 保留；相邻设备 bbox 未变；
  `PRESS_001__painted_2277cc` 仍 280 顶点 / 184 面。
- 预览 9 张：`preview/packer_refined_{3q_front,front,3q_back,side,
  overview,hopper,cabinet,former,jaw}.png`；脚本
  `refine_packer_former.py`（幂等）/ `render_packer_refined.py`。
- 未保存 `.blend`、未导出 GLB、未重渲视频。

---

## 7.11 2026-11-01 第十六轮：PACKER 蓝色气动站落地 + 导管连接

- 用户口径：「把这个部分放回地上，跟之前一样用导管链接」；
  红圈 = `PACKER_001__detail_pneu_*`（第十轮蓝气动站）。
- 42 件 `detail_pneu_*` 网格整体下移 **99 mm**，最低点 z=-0.002
  （与 `PACK_FLOOR` 接面搭接）；对象变换/父级不变。
- 新件 3 件 `PACKER_001__detail_pneu2_*`：
  - `_air_hose`：Ø14 蓝色软管，快插 (3.72,0.444,0.228) → 贴地
    z0.024 → 蓝箱底 (3.94,0.35,0.324) 穿板接入；
  - `_hose_fittings`：D 型快插 + 蓝箱底锁母/卡套；
  - `_hose_clamps`：气动站背面、蓝箱底、地面各 1 个管夹。
- 验证：**619 对象 / 583 mesh / 116 材质**；气动站 bbox
  x3.598~3.842 / y0.438~0.662 / z-0.002~0.462；软管两端体积搭接、
  地面管夹与气动站重叠；`bag_jaw`/`film_roll` 动画未动；
  `PRESS_001__painted_2277cc` 仍 280 顶点 / 184 面。
- 预览 3 张：`preview/packer_air_ground_{3q,front,hose}.png`；
  脚本 `ground_packer_air_station.py`（幂等）/
  `render_packer_air_station_ground.py`。
- **注意**：重跑第十轮 `refine_packer_air_station.py` 会把气动站
  重新抬到 z0.097，之后必须重跑 `ground_packer_air_station.py`。
- 未保存 `.blend`、未导出 GLB、未重渲视频。

---

## 7.12 2026-11-01 第十七轮：VISION 分拣台两处部件精细化

- 用户口径：「对这两个部件进行精细化建模，减少乐高感」；
  两个红圈都在 `VISION_001` 分拣台（输送带 -y 侧）：
  - 左圈 = 灰色收料箱组：`painted_7d838a`（箱体+台阶+立柱+Γ 悬臂）
    + `painted_8c9298`（顶盖/台阶盖）+ `metal_b5c2c62`；
  - 右圈 = 白色双门工作台 + 斜屏：`painted_8f9396`（双门/围板）
    + `metal_1e22262`（40×30 框架）+ `painted_e9eae72`（台面）
    + `painted_c9cccb2` / `painted_7f8588`（30.4° 斜屏）
    + `painted_2f7d4f`（绿元件）。
- 新增 60 件 `VISION_001__detail_vs_*`，共 6290 面，全部挂
  `VISION_001` 且带 `deviceCode`；不改原网格/动画/PRESS_001。
- 左箱：正面竖/横压筋、凸框观察窗（深色玻璃+4 螺钉）、三面踢脚+
  橡胶条、顶盖四边折边+分缝+4 吊装耳、落料口折边、台阶包边+
  防滑纹+黄标、立柱四角角铁+根部垫板+铭牌+线缆夹、悬臂端盖+
  连接板+螺栓+线槽+波纹管+末端传感器、两侧 U 形提手、铭牌+警示标。
- 右台：深色门缝底衬+凸面门板+水平压槽、6 副铰链、中央锁柱+
  2 锁芯、2 个 U 形立式拉手、三面踢脚+4 可调地脚、右侧百叶、
  背部 2 格兰+波纹管、台面前挡边/后挡水/下折边、斜屏深色屏面+
  品牌条+后盖+急停/2 绿钮/钥匙开关+屏线缆、铭牌。
- 验证：**679 对象 / 643 mesh / 116 材质**；60 件 parent/deviceCode
  全对；与视觉舱、OUTFEED、CHECKWEIGH、PACKER 新增三角面相交 0；
  相机/引擎/采样/分辨率/帧均恢复；`PRESS_001__painted_2277cc`
  未动。
- 预览 6 张：`preview/vision_box_{3q,front,left}.png`、
  `preview/vision_bench_{3q,front,right}.png`；脚本
  `refine_vision_station.py`（幂等）/ `render_vision_station.py`。
- **注意**：台面主顶面是 z0.91（不是 bbox 顶 0.93）；视觉舱前缘
  y=-0.74，箱顶折边/落料唇已收到 y≤-0.742；屏幕玻璃必须用
  不透明深色，透明玻璃会透成白板。
- 未保存 `.blend`、未导出 GLB、未重渲视频。

---

## 7.13 2026-11-01 第十八轮：FEEDER 吸头动画修正

- 用户口径：「原来是只有活塞杆伸缩」「只有这部分需要伸缩」；
  红圈 = `FEEDER_001` 吸头下端蓝色吸嘴
  `suction_head__painted_2a5fa8`（世界 z0.834~0.866）。
- 之前误判：把第一/二张红圈当成 VISION 收料箱，做了 45 件
  `detail_vx_*` 并已按要求全部撤销（场景 `detail_vx`=0；
  脚本/预览备份在 `%TEMP%\vision_vx_backup_20261101`，不在仓库）。
  实际红圈是 FEEDER 的门式框架 + 吸头（视口投影实测定位）。
- 改动（活场景，未保存）：
  - 冻结 4 条 `location[0]`（x）到 **-0.716**：
    `suction_head`（原 -0.990~-0.716 往返）、
    `DEMO_feeder_body`、`DEMO_feeder_cap`、`DEMO_feeder_rod`；
  - 保留 z / scale 曲线：`suction_head` z 0.947~1.050、
    `DEMO_feeder_rod` scale.z 0.053~0.156；
    蓝吸嘴世界 z **0.801~0.886（行程约 85 mm）**；
  - 吸头 5 件（`painted_2a5fa8` / `metal_c2c6cb` / `dark_2b3339` /
    `metal_d5d8dc` / `metal_8d9aa0`）曾误隐藏，已全部恢复可见。
- 回退：4 个 action 备份 `*_BAK_FEEDER_FIX`（fake user），
  换回 `animation_data.action` 即可恢复横移。
- 验证：采样 1/20/40/60/80/96/181/254/288 帧，x 恒 -0.716、z 正常；
  预览 `preview/feeder_fix_f040.png`（伸出）、`feeder_fix_f181.png`（缩回）、
  `feeder_head_restored.png`；679 对象，引擎/相机/帧已恢复。
- 注意：`carry_001`（`suction_head` 子级产品件）当前可见，历史为隐藏，
  导出前确认；`.blend` 未保存、未导出 GLB、`PRESS_001` 未动。

---

## 7.14 2026-11-01 第十九轮：FEEDER 吸头缸体固定

- 用户口径：「此段动画伸缩只要下面那个金属杆伸缩，上面的部分不要运动」；
  红圈 X = 上部灰色缸体，勾选 = 下部金属杆/蓝吸嘴。
- 根因：第十八轮冻结 x 后，`suction_head` 的 `location[2]` 仍逐帧
  0.9475~1.050（程 102.5 mm），把 `metal_c2c6cb`（Ø70 缸体外壳）、
  `dark_2b3339`（顶部垫圈）一起带着上下跑。
- 改动（活场景，未保存）：在静止帧 1 把这两件改挂到 `FEEDER_001`，
  保持世界变换；世界 z 分别恒定 **0.939~1.076** / **1.019~1.029**。
  `metal_d5d8dc` / `metal_8d9aa0` / `painted_2a5fa8` 仍是
  `suction_head` 子级，继续随 `DEMO_feeder_rod` 伸缩；曲线未改。
- 验证：吸嘴顶 − 杆底 = **0.0000 m**（11 个采样帧全为 0）；
  预览 `preview/feeder_upper_static_{front,3q}_f{001,040,096,181}.png`；
  f001 与 f040 缸体像素位置一致。679 对象，帧恢复 257。
- 脚本：`fix_feeder_upper_static.py`（幂等）、`render_feeder_upper_static.py`。
- 回退：两件 parent 改回 `suction_head`，`matrix_parent_inverse` 归单位阵，
  location 归零。
- 注意：`metal_c2c6cb` 与 `DEMO_feeder_body` 几何几乎重合（既有状态），
  圆柱面有轻微穿插条纹；要去重影需用户裁决隐藏哪一件。
- `.blend` 未保存、未导出 GLB、未重渲视频、`PRESS_001` 未动。

---

## 7.15 2026-11-01 第二十轮：CHECKWEIGH 剔除推杆精细化

- 用户红圈 = `reject_pusher` 组（(3.58, -0.05, 0.7305)，绕 z 转 180°）：
  「把这个部件进行精细化建模，减少乐高感」。
- 原状 4 件 126 面：70×93×40 蓝推板方块、90×80×100 灰方块、
  20×135×30 蓝方杆、黑胶垫（挂父级不随推板动）。
- 改动（活场景，未保存）：
  - 推板重建 **70×12×44 圆角板** + 背面 2 筋 + Ø30 杆座 + 4 颗沉头螺丝；
    对象名与 `location[1]` 动画（0→0.17，帧 31~36）未变；
  - 橡胶垫 66×3×36，改挂推板下（原来推出时脱开）；
  - 灰方块 → Ø32×80 推杆导向座 + 压盖法兰 + 锁紧螺栓；
  - `DEMO_pusher_rod` 隐藏，换 Ø14 不锈钢杆 `push_rod`；
  - 新增 **28 件** `CHECKWEIGH_001__detail_cw_push_*`，800 面：
    Ø32×120 气缸、前后端盖、端盖螺栓、导向套/防尘圈、2 快插、
    2 根蓝气管、2 磁性开关、40×40 方管立柱 + 地脚 + 法兰 + 立板、
    电磁阀体/线圈/消声器/电缆、铭牌。
- 验证：707 对象 / 671 mesh / 65 DEMO / 116 材质；推板世界 y
  -0.148~-0.136（前表面不变），帧 31 推出到 -0.318~-0.294；
  与 PACKER 玻璃 0 相交；与设备件仅 4 处 ≤14 mm 保守 bbox 重叠。
- 预览：`preview/checkweigh_pusher_{front,left,3q}_f{001,031}.png`。
- 脚本：`refine_checkweigh_pusher.py`（幂等）、`render_checkweigh_pusher.py`。
- 遗留：推板推出时穿过 `PACKER_001__fix_feed_slide` 台面（既有布局冲突，
  待裁决改行程或滑道高度）。

---

## 7.16 2026-11-01 第二十一轮：CHECKWEIGH 蓝管接线 + 黑斜杆修复

- 用户两张红圈：「这两根线一个没接上一个穿模，优化结束后交接」。
- 定位（投影 + 隐藏渲染比对）：
  - 蓝管 = `CHECKWEIGH_001__painted_2a5fa8` 的管身岛，从
    (3.43,-0.33,0.995) 下弯到 (3.58,-0.36,0.775) 后断开，末端悬空；
  - 黑斜杆 = `CHECKWEIGH_001__dark_16191c` 的 island0，低端
    (3.11,-0.20,0.713) 在带子中心且低于带面 → 穿模。
- 改动（活场景，未保存，对象 707 → 710）：
  - 新增 `CHECKWEIGH_001__detail_cw_hose_tail`（Ø14 蓝管，管口 → 下折
    → 平接塔座顶面）、`hose_fitting`（Ø21 六角 + Ø15 管嘴）、
    `hose_clamp`（Ø18 管夹）；
  - 黑斜杆只平移低端 8 个顶点（y −0.115 / z +0.038），落到侧梁上。
- 验证：黑杆「带内且低于带面」顶点 8 → **0**；蓝管口 (3.58,-0.36,0.78)
  与尾段 x 3.4615~3.583 对接；710 对象 / 674 mesh / 65 DEMO / 116 材质；
  CYCLES 4096、960×540、`DEMO_CAMERA`、用户帧恢复。
- 预览：`preview/checkweigh_hose_fix_{front,3q,close}.png`。
- 脚本：`fix_checkweigh_hose_mount.py`（幂等）、`render_checkweigh_hose_fix.py`。
- 注意：`dark_16191c` 还有一根塔后竖柱（island2，z 0.252~0.903）
  底部悬空 0.245 m，本轮未动。

---

## 7.17 2026-11-01 第二十二轮：CHECKWEIGH→PACKER 滑板覆盖带面

- 用户红圈：「将这段也覆盖上传送带」。
- 定位：视口相机反推 + bbox 投影，红圈 = `PACKER_001__fix_feed_slide`
  （灰白 3 mm 滑板，x3.50~3.845、y -0.22~-0.15、板顶 0.7535→0.7735）；
  不是 HMI 底座法兰（在红圈右后方）。
- 改动（活场景，未保存，对象 710 → 711）：
  - 新增 `PACKER_001__fix_feed_belt`：绿色带面（`mat_2e7350`），
    x3.50~3.845、y -0.2165~-0.1535（黄导板内侧）、
    带顶 0.7565→0.7765、厚 3 mm，带底嵌入滑板 0.2 mm；
    父级/deviceCode = `PACKER_001`；
  - 滑板与黄导板保留；
  - `DEMO_part_1` z 首键 0.753 → 0.757，避免演示铭牌穿带面。
- 验证：带面 bbox (3.5,-0.2165,0.7533)~(3.845,-0.1535,0.7765)；
  左接 `belt.002`（x3.51/0.7505）搭接 10 mm，右接 `feed_belt`
  （x3.8397/0.7665）搭接 5 mm；可见帧无穿模；711 对象 / 675 mesh /
  65 DEMO / 116 材质 / 7 灯；PRESS 未动；帧恢复。
- 预览：`preview/transfer_cover_{user,top,close}.png`。
- 脚本：`cover_checkweigh_transfer_belt.py`（幂等）、
  `render_transfer_cover.py`、`verify_transfer_cover.py`、
  `fix_part1_slide_clearance.py`。
- 注意：带面只有 63 mm 宽（受黄导板限制），两端有 6/10 mm 台阶；
  要做同宽带面需先改滑板/导板。

---

## 7.18 2026-11-01 第二十三轮：剔除纸片并入工件流 + 整队放慢

- 用户要求：被剔除的纸片要是工件流里的其中之一；纸片整体速度慢一点，
  要能看到被推到盒子的过程。
- 原状：`DEMO_reject_part` 是额外一张，走 y=-0.168（偏 32 mm），
  从 x2.86 凭空出现；队列 12 件 y=-0.20、周期 120 帧。
- 改动（活场景，未保存，对象 711 → 710）：
  - 删除 `DEMO_reject_part`（DEMO 65 → 64）；
  - 队列周期 120 → 180 帧（速度慢 1/3，间距仍 0.262 m）；
  - 由队列第 12 件 `DEMO_line_part_3` 在 f≈27.3 到 x3.63 被推下，
    落盒后停在盒底到 360 帧；
  - 推板 f30~36 伸出、f52 回；盒盖 f20 开、f32 全开、f66 后关；
  - 落盒过程由 20 帧放慢到 30 帧（f36~66）。
- 验证：f22 队列 0 号件 x0.66 交接成立；f27.3 件 x3.626、
  y-0.20、z0.766；f36 件 y-0.333、推板世界 y-0.22、盒盖 90°；
  f66 件 (3.63,-0.45,0.004)；710 对象 / 674 mesh / 64 DEMO；
  116 材质 / 7 灯；帧恢复；PRESS 未动。
- 预览：`preview/reject_inline_f*.png`（近景 6 张）、
  `preview/reject_user_f*.png`（用户视口 6 张）。
- 脚本：`retime_queue_inline_reject.py`（幂等）、`verify_inline_reject.py`、
  `render_inline_reject.py`。
- 注意：360 帧内只剔除一次（f27）；落盒件不回队列；
  推板推出仍穿滑道台面（既有）。

## 7.19 2026-11-01 第二十四轮：演示包装袋精细化

- 用户要求：对截图红圈的两个工件精细化建模，减少乐高感。
  红圈 = `DEMO_bag_0`（x5.315）与 `DEMO_bag_1`（x4.55，PACKER 舱内夹持）。
- 原状：主体 8 顶点 / 5 面纯长方体 0.070×0.030×0.180，单白材质 +
  蓝色方贴片；标签/底封/顶封也都是 8 顶点薄片。
- 改动（活场景，未保存）：
  - 主体 342 v / 326 f：17 层圆角轮廓（R1.6~5.9 mm），底部收窄、
    中部最鼓、顶部收口；z ±0.033 处 +0.6 mm 做两道横向折痕；
    顶部 2.4 mm 深袋口凹槽（内衬 `mat_16191c`）。
  - 标签 72 v / 40 f：白底圆角卡片 + 蓝色圆角面片，白边 1.2 mm；
    材质槽 `[mat_2a5fa8, mat_e9eae7]`。
  - 底封/顶封 108 v / 106 f：端部圆角 + 6 mm 节距压纹锯齿边；
    材质改为新增 `mat_cfd1c7_0.05_0.55_1.00`。
- 验证：710 对象 / 674 mesh / 64 DEMO / **117 材质** / 7 灯；
  bag 关键帧 56 不变；非流形 0、退化面 0；外廓 y 每侧仅 +0.5 mm；
  顶封条覆盖袋口凹槽（0.0854 < 0.0860）；帧恢复 159；PRESS 未动。
- 预览：`preview/bag_refine_{close,three_quarter,top,bag1_grown,sealed_top,context}.png`。
- 脚本：`refine_demo_bags.py`（幂等）、`render_demo_bags.py`。
- 注意：`materials.clear()` 会清零面的 material_index，必须先建槽再
  `bm.to_mesh`；新增封边材质需前端确认。

## 7.20 2026-11-01 第二十五轮：FEEDER 吸头取放横移恢复

- 用户要求：截图红字「取」= 料仓柱（x≈-0.99），「放」= 带面（x=-0.7158）；
  吸头要真的取件→移过去放下，不能只在带端点头。
- 根因：第十八轮把 4 条 `location[0]` 冻结 -0.716；原始横移曲线仍在
  `*_BAK_FEEDER_FIX` 备份 action 里（x -0.990~-0.7158，72 帧循环）。
- 改动（活场景，未保存）：
  - 恢复 `suction_head` / `DEMO_feeder_body` / `cap` / `rod` 的 location[0]；
  - 第十九轮改挂的两件缸体 `metal_c2c6cb`、`dark_2b3339` 补 location[0]，
    横移同步；z 恒 1.05（保留缸体不下探）。
  - z / scale / 可见性曲线均未改；`carry_001` f21 显示、f46 隐藏
    正好对应取→放。
- 验证：f17/21 x=-0.99；f38~47 x=-0.7158；4 周期相位一致；
  缸体 z 恒 0.939~1.076；杆顶=缸体底，缝 0；
  f21 产品件在仓内 z0.795~0.796；f43 在带面 z0.750~0.752；
  710 对象 / 674 mesh / 64 DEMO / 117 材质 / 7 灯；帧恢复 140。
- 预览：`preview/feeder_pick_place_{front,3q}_f{017,021,030,043}.png`。
- 脚本：`restore_feeder_pick_place.py`（幂等）、`render_feeder_pick_place.py`。
- 补充（用户追加）：删除龙门架内侧立柱（x -0.860~-0.820、z 0.553~1.050，
  40×40 方管），吸头横移不再穿柱；`FEEDER_001__metal_c2c6cb`
  **1248 v/700 f → 1128 v/624 f**，无孤立点，台面完整；
  保留外侧柱 x -1.120~-1.080，到吸头扫掠边界留 55 mm。
  脚本 `remove_feeder_inner_post.py`（幂等）。
- 注意：取料下探仍在料仓内（仓口 0.8445）；放料点与 idle 轮罩 x 重叠、
  落料 4 帧后隐藏；缸体重影与横梁穿插为既有，未动几何；
  横梁右段现在是悬臂（用户要求「单根承重」）。

---

## 7.21 2026-11-01 第二十六轮：FEEDER 底座柜体精细化

- 用户要求：红圈柜体精细化，减少「乐高感」。
- 原状：4 根 40×40 方柱 + 顶/底框 + 8 mm 平板（`painted_d4d8da`），全直角，
  无门缝/铰链/把手/锁。
- 改动（活场景，未保存）：
  - 备份 `FEEDER_CABINET_BACKUP_metal`（1128 v）、
    `FEEDER_CABINET_BACKUP_painted`（168 v），不挂对象；
  - 从 `FEEDER_001__metal_c2c6cb` 删柜体岛 636 v：
    **1128 v/624 f → 492 v/246 f**，只留龙门架；立柱底面按例外保留；
  - 删除 `FEEDER_001__painted_d4d8da` 对象；
  - 新增 7 个 cabinet 对象（1368 v / 1196 f），复用 7 种已有材质，
    **无新增材质**；对象 710 → 716。
- 细节：R2.5 圆角主体、门扇 + 外凸 4 mm 门芯、2~3 mm 门缝 + 深色背板、
  2 套铰链、Ø18 不锈钢把手、方形锁座 + 圆锁芯 + 钥匙槽、铭牌 +
  蓝条 + 4 铆钉、+x 面 6 条百叶、顶盖 6 mm 外伸 + 四边折边、
  四角 12 mm 包边、内缩深灰踢脚。
- 验证：射线首命中 `cabinet_panel`，无穿入；panel/frame/dark/plinth
  inward=0；踢脚底 0.045 = 调平脚顶；顶盖 0.5532 覆盖龙门立柱底 0.553；
  716 对象 / 1683 mesh / 117 材质 / 146 action；`PRESS_001` 未动。
- 预览：`preview/feeder_cabinet_{front,3q,side,close}.png`。
- 脚本：`refine_feeder_cabinet.py`（幂等，跑两次输出一致）、
  `render_feeder_cabinet.py`。
- 注意：side 图深色渐变是灯光/阴影反射，非穿模。
- 二次修复（用户截图圈出侧面「缺失」）：
  - 根因 `add_box` 倒角参数按毫米写（2.5/1.5/0.8）却当米传给
    `bmesh.ops.bevel`，2.5 m 倒角把主体 +x 侧面压成零面积（52 个退化面）；
  - 改为 `offset = bev/1000`，每个盒子独立 bmesh 倒角后合并；
  - 修复后零面积面 **0**，主体 +x 面 **0.11232 m²**，
    射线 y0/±0.04、z0.15/0.45 均命中 x=-0.782；
  - 4 脚 + 4 个 60×60 橡胶垫均在（左前脚被柜体遮挡；
    右前垫比踢脚外伸 22 mm，未改）；
  - 新增 `preview/feeder_cabinet_iso_{user,side}.png`；
  - 只读自检：FEEDER floating 35（全部 `cabinet_*` 装饰件，端面贴合
    <1 mm 搭接）；未做 1 mm 嵌入，待裁决。

---

## 7.22 2026-11-01 第二十七轮：DEMO_CAMERA 分镜重排 + 拉远总镜头

- 用户要求：「加几个分镜，最后拉远给个总镜头」。
- 原状 4 段硬切（1~90 VISION / 91~220 PACKER / 221~290 SEALER /
  291~360 TABLE）。基线渲染实测：f45 只见 VISION 顶盖、f155 袋被设备挡、
  f255 俯视封口机看不到袋、f325 被 TABLE 下层横梁糊住。
- 改动（活场景，未保存）：
  - 原 action 备份为 `DEMO_CAMERA动作_BAK_4SHOT`（fake user）；
  - 清空 `DEMO_CAMERA动作` 的 8 条 fcurve 后重插 **9 段**，
    场景帧范围仍 1~360 / 12 fps（视频另行按 24 fps 输出）：
    S01 VISION(1~45) → S02 CHECKWEIGH 俯视(46~90) →
    S03 PACKER 成型筒(91~130) → S04 出袋(131~175) →
    S05 PACKER 全景(176~220) → S06 封口机近景(221~255) →
    S07 封口机广角(256~290) → S08 TABLE(291~312) →
    S09 拉远总镜头(313~360)；
  - 段末关键帧 `CONSTANT` 硬切；拉远用 BEZIER，340 帧加中间帧，
    360 帧到整线全景；
  - 新增 9 个 timeline marker `S01…S09`；
  - 不加对象/材质/灯光，不切用户模式。
- 验证：关键帧 1,45,46,90,91,130,131,175,176,220,221,255,256,290,
  291,312,313,340,360，无空洞；f45→f46 相机跳 1.8 m、
  f90→f91 跳 2.9 m，确认硬切；716 对象 / 1683 mesh / 117 材质 /
  147 action；无临时相机残留。
- 第二版（同日，用户要求总镜头换一侧）：
  - S09 整段改到 **+y 侧（背面）**：313 从封口机背面中景起镜，
    340 后退，360 收在 +y 侧全景（eye 9.80,8.20,5.00 / look 4.20,0,1.10 / lens 34）；
  - 试过"升起越过产线"的越线路径，正上方出现空镜，弃用；
  - +y 侧光照更均匀，FEEDER 不再落进暗部。
- 视频：`preview/line001_demo_24fps.mp4`，**1280×720 / 24 fps / 719 帧 /
  29.96 s / 4.6 MB**；用子帧采样（输出第 i 帧 → 原帧 1+(i-1)*0.5）
  提高帧率，不改动画数据；抽帧确认硬切点无残影。
- 截图：`preview/stills/01_vision.png` … `09_overview_plus_y.png`
  （EEVEE 片源，1280×720，8 段 + 总览）。
- **Cycles 静帧**：同机位同帧改渲染器，`preview/stills_cycles/` 同名 9 张；
  256 samples + denoise，RTX 5070 Ti CUDA，9 张共 239 s；
  场景 `cycles.samples = 4096` 为原值，脚本渲染后已恢复。
- 预览：`preview/shot_f{023,068,111,153,198,238,273,301}.png`、
  `preview/shot_pullback_y_f{313,326,340,350,360}.png`。
- 脚本：`add_shot_list.py`（幂等）、`render_shot_list.py`、
  `render_demo_video.py`、`render_stills_cycles.py`。
- 注意：VISION 正面被 `PRESS_001` + 操作柜夹住，S01 必带前景；
  VISION 剔除落箱在 z 低于 1.0 处被底座前面板遮挡，正面看不到；
  总镜头换到 +y 侧后 FEEDER 不再偏暗，但该侧是设备背面、细节较少。
- 磁盘 `.blend`（mtime **19:53**）已含本轮全部分镜：9 个 marker、
  S09 为 +y 侧、备份 action 仍在；引擎 CYCLES / 4096 spp。
  无头校验 717 对象 / 718 mesh / 117 材质 / 146 action
  （多出的对象是用户新建的 `摄像机`，原点 50 mm，不影响渲染）。

---

## 8. 下一步

> 最新状态以 `HANDOVER.md` §0.3 为准；下列保留部分历史验收项。

1. **验收本轮改动并保存 `.blend`**：包装装箱、CHECKWEIGH 剔除、
   布光、膜幅删除、交界补带；确认后请自行保存 `.blend`。
2. **用户验收 PACKER 斜进料带**：短带不再穿立管，低位进料口/短溜槽/
   短导板/落地支腿已加；看 `packer_feed_fix_side/3q/below.png`；
3. **用户验收 CHECKWEIGH→PACKER 滑道 + 铭牌运输**：看
   `checkweigh_feed_slide_top/top2.png`；确认滑道位置、4 件铭牌的速度/车道；
4. **用户验收 VISION/OUTFEED→CHECKWEIGH 滑道 + 铭牌运输**：看
   `vision_exit_slide_3q.png`；确认滑道在 OUTFEED 末端/CHECKWEIGH 起点、
   4 件 CHECKWEIGH 铭牌的车道/速度；如果红箭头实际指 OUTFEED 本身，
   需把滑道/铭牌再往 VISION 右侧 x1.7 调整；
5. **如果认可，请先在 Blender 里保存 `.blend`**（本轮未覆盖保存）；
6. 是否重渲 15 s 演示视频（把新细节/铭牌/检重秤/进料带/滑道带进去）；
7. 用户验收检重秤新秤台（`belt.002` 归零 + 秤台/显示 7 件）；
8. 是否修 FEEDER 4 个浮空（隐藏原件重新挂回吸头）；
9. 裁决 CHECKWEIGH 推杆 P1 是否要做剔除；
10. 用户明确“可以导出”后，按 §7 清理并导出 GLB；
11. 若需要现场照片级，另开 UV/贴图阶段（Phase 4），当前不做；
12. **VISION 1~96 帧分拣交接已补（2026-10-31）**：看
    `preview/vision_sorting_iso_*.png` 验收；确认后请自行保存 `.blend`
    （当前活场景是 `工厂传送带1.blend`，本轮补丁未落盘）。
    若认为料片与剔除导槽的接触不可接受，需要改导槽几何或降温演示，
    请先裁决。
13. **用户反馈（2026-10-31）**：fps=12、卷标记、两袋错开、送料隐藏、
    包装装箱（第三轮）、**PACKER 导辊删除 + CHECKWEIGH 剔除（第四轮）**
    已做。下一步：① PACKER 侧向进料（`HANDOVER.md` §0.6.1 方案 B）；
    ② VISION 分拣节拍强化；③ 用户验收后自行保存 `.blend`。
    所有补丁仍未保存。

---

## 9. 约束（未变）

- 只改 `models/`；`PRESS_001` 不动；
- 非用户发话不导出 GLB、不覆盖 `.blend`（本轮 `.blend` 为用户自行保存）；
- 不用 Draco、不加贴图、不烘焙动画；
- 前端契约节点/材质命名/坐标映射不变；
- 演示对象全部 `DEMO_` 前缀，不进导出。
