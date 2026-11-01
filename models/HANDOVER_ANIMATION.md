# LINE_001 后半产线动画 —— 交接与已知逻辑问题

更新时间：2026-11-01（**当前状态以 `models/HANDOVER.md` §0.30 为准**；
本文档保留动画逻辑与历史诊断记录，§10 里的对象数/fps 是历史快照）  
配套文档：`models/HANDOVER.md`（模型/契约/导出）、本文档（动画逻辑/交接提示）。

---

## 0. 一句话

> 2026-10-26 已按 **A 袋线**修复：PACKER 底封/切断 → SEALER 袋口顶封，
> VISION 检测/剔除/放行、360 帧分镜、15 s 视频已出。以下 §0~§3
> 是最初的问题记录，**当前状态以 §10 为准**。
> **2026-11-01 第二十七轮**：`DEMO_CAMERA` 由 4 段改为 9 段硬切 +
> 末尾拉远总镜头（帧范围不变），见 `HANDOVER.md` §0.32。

当前动画“有动作，但工艺链和产品路径不成立”：

- **VISION_001 分拣台内部完全没有动画**（ejector / 相机 / 环形光 / 收料箱 / status_light 都是静态）；
- **PACKER 出的是袋，SEALER 却是纸箱胶带封箱机**，袋通过封箱机在逻辑上不成立；
- PACKER 的“成膜→封口→落袋”过程不可见，袋在成型筒内仍是隐藏的 scale pop；
- 用户当前视口不一定是 `DEMO_CAMERA` 分镜；按小键盘 0 才是演示机位。

**不要在没裁决工艺链之前继续盲目加关键帧。**

> **2026-10-26 已完成 A 袋线**（§10/§11）：PACKER 空心进料 + 可见膜幅 +
> 开口扁袋 + 底封/切断；SEALER 改袋口顶封；VISION 检测→剔除/放行；
> 360 帧 / 4 段分镜；15 s 视频已编码。下面 §1 保留为当时的截图诊断记录。
> 仍未解决：CHECKWEIGH 剔除推杆 P1、膜带正面可见性、TABLE 上层箱用途、
> 最终验收与导出清理。
>
> **2026-10-31 补丁**：VISION 1~96 帧重新补上 `DEMO_vision_reject/pass`
> 及 ejector/flap 追加动作；基础段 193~226 的剔除保留。活场景 450 对象。
> 当前文件是 `工厂传送带1.blend`（2026-10-29 09:57），本轮补丁未保存。
>
> **2026-10-31 第二轮回**：fps 24→12；铭牌 12 件单车道直队
> （x0.66→3.80）；删 4 根黄色导板；`film_roll.001` 加旋转标记；
> 两袋终点错开（bag_0 x8.2 / bag_1 x8.55）；PACKER 送料穿锥肩段
> 改为隐藏（part_0 f81~105 / part_1 f160~184）。活场景 **451 对象**。
>
> **2026-10-31 第三轮**：包装装箱流程已实现。活场景 **456 对象**；
> 3 只开口演示箱（`DEMO_carton_0/1/2` + 3 件 `_flap`）替代原静态箱；
> 翻板开 → 袋入 → 翻板关 → 箱带袋向 -x 退出并缩小；
> `DEMO_bag_1` 终点 8.55→**8.44**。详见 `HANDOVER.md` §0.7。
>
> **2026-10-31 第四轮**：删除 PACKER 膜路导辊（`DEMO_guide_roll_1/2` + mark）；
> CHECKWEIGH 剔除演示：回收盒改开口盒、盒盖立起、推杆移到 +y 侧向 -y 推、
> `DEMO_reject_part` 走 y-0.168 车道到 x3.63 被推入盒底。活场景 **455 对象**。
> 详见 `HANDOVER.md` §0.8。
>
> **2026-10-31 第五轮**：EEVEE 布光改善。新增 `LIGHT_KEY` / `LIGHT_FILL` /
> `LIGHT_RIM` 三盏 AREA；World 0.06 灰；曝光 -0.5→-0.3；原 `Light` 300 W。
> 活场景 **458 对象（含 7 盏灯）**。详见 `HANDOVER.md` §0.9。
>
> **2026-10-31 第六轮**：删除 PACKER 膜幅 `DEMO_film_web`、黑边
> `DEMO_film_edge`、4 件移动黑片 `DEMO_film_mark_0..3` 及 action。
> 活场景 **452 对象**。详见 `HANDOVER.md` §0.10。
>
> **2026-10-31 第七轮**：CHECKWEIGH→PACKER 交界补短传送带
> `CHECKWEIGH_001__belt_transfer`（+2 滚筒 +2 侧梁），替换旧窄滑板
> `PACKER_001__fix_feed_slide`。活场景 **456 对象**。详见 `HANDOVER.md` §0.11。
>
> **2026-11-01 第二十五轮（FEEDER 取放）**：吸头横移恢复
> （`suction_head` / `DEMO_feeder_body/cap/rod` 的 x -0.990~-0.7158，
> 72 帧一循环；两件缸体补 x 曲线、z 仍恒 1.05）；f17~21 料仓取料、
> f38~47 带面放料，`carry_001` f21 显示 / f46 隐藏；删除龙门架内侧立柱
> （x -0.860~-0.820、z 0.553~1.050），保留外侧柱，横梁右段悬臂。
> 详见 `HANDOVER.md` §0.30；动画逻辑见本文 §10。
>
> 仍未保存 `.blend`、未导出 GLB、未重渲视频。

---

## 1. 用户截图对应（2026-10-26）

### 帧 102 截图（第一张）

画面中心是 **VISION_001 CCD 视觉分拣台**（黑框玻璃罩 + 绿色输送带），
右侧是 PLC/控制柜，左侧是 OUTFEED/产品。

- `VISION_001` 的 `ejector`、`status_light.005` 都是空物体且 **无 action**；
- 内部相机、环形光、导向立柱、剔除收料箱、玻璃门、气缸、废料盒全部静态；
- 包装段 `DEMO_carton_*` 从 **x=0.70** 起步，正好落在 VISION 的 bbox
  （x 0.34~2.44、z -0.446~1.382）里，会穿过分拣台体积；
  但没有“检测→合格通过/不合格剔除”的分拣逻辑，也没有交接动作；
- 所以看起来就是“产品从分拣台里穿过去”，分拣台什么都没做。

### 帧 33 截图（第二张）

画面左侧是 SEALER（辊筒、胶带卷、绿色侧驱动带），中间是 PACKER
（玻璃罩、成型筒、侧置膜卷），右侧是控制柜/来料纸箱。注意：
**这是用户自定义视角，不是 DEMO_CAMERA 分镜**。DEMO_CAMERA 在帧 33
应该是第一段“检重/剔除”近景，而不是这个角度。

这一块的问题：

1. **工艺链不成立**：PACKER 是立式制袋机（出袋），SEALER 是纸箱胶带封箱机
   （侧驱动带 + 侧置胶带卷/压头）。袋不能像纸箱一样被侧带夹送、顶部贴胶带。
2. **PACKER 内部仍不完整**：
   - 膜卷在转，但没有连续可见的膜幅从膜卷经导辊到成型领口；
   - `DEMO_film_mark_*` 只是沿路径移动的小标记，不是膜；
   - 袋在成型筒内由 0 张开、纸箱同时 scale 到 0，仍是“隐藏点 pop”；
   - 纵封条、导辊、成型肩部没有动作；
   - `bag_jaw` 虽然 scale.z 开合，但袋/钳口/封口的时序没有严格对齐。
3. **SEALER 的胶带路径不对**：胶带卷/压头在侧面（z≈0.02），
   顶部压带是 DEMO 叠片（z=0.20），两者没有物理连接；袋从中间穿过，
   侧驱动带和胶带压头实际上没有作用在袋上。
4. **VISION 与包装段产品类型/路径没有定义**：VISION 是“小型工件”分拣，
   包装段是“纸箱/袋”；主输送机产品（`product_001_*`）和包装段
   `DEMO_carton_*`/`DEMO_bag_*` 是两套东西，交接关系没画出来。

---

## 2. 当前活场景事实（2026-10-26）

- 工作目录：`C:\dev\chizhouxueyuan25jike2ban2`（只改 `models/`）。
- Blender 5.2.2 LTS，活场景桥 `127.0.0.1:9876`。
- 工程文件：`D:\blender-workspace\工厂传送带.blend`，**已保存**；
  mtime **2026-10-27 21:24**（用户保存；桥接当前可用，保存内容未逐项 diff）。
- 活场景 **448 个对象**（其中 62 个 `DEMO_`：`DEMO_ANIM` 50 +
  `DEMO_FEEDER` 4 + `DEMO_feed_part` 4 + `DEMO_checkweigh_part` 4；
  另有 3 盏 SPOT + `Camera` + 秤台/66 件细节/铭牌补丁 + 18 件
  `PACKER_001__fix_feed_*` + 3 件 `OUTFEED_001__fix_exit_*`），
  帧范围 **1~360** @ 24 fps，场景相机 = `DEMO_CAMERA`，
  当前帧由用户拖动（见过 119/200/322/329）。
- **PACKER 斜进料带（2026-10-29）**：`feed_belt` 缩短到 x3.84~4.00，
  旧侧导板删除；立管 -x 侧开 z0.89~1.01 低位进料口，侧方斗底板开槽；
  短溜槽/短导板/过渡板/落地支腿/口框补齐。料片在帧 1~40 对立管、溜槽
  相交为 0；帧 1 PACKER floating=0。
- **CHECKWEIGH→PACKER 滑道/铭牌（2026-10-29）**：滑道 x3.50~3.845，
  4 件 `DEMO_feed_part_0..3` 在进料带两条车道循环；原 `DEMO_part_0/1`
  起步段改到滑道；进料带下端导辊/侧端盖删除（会插检重秤机架）。
- **VISION/OUTFEED→CHECKWEIGH 滑道/铭牌（2026-10-29）**：滑道
  x2.58~2.735，4 件 `DEMO_checkweigh_part_0..3` 在 CHECKWEIGH 带
  x2.76~3.40 两车道循环；避开 scale_pan/reject_pusher。
- **VISION 1~96 帧分拣交接 + 铭牌直队（2026-10-31）**：
  - `DEMO_vision_reject`：x0.413→检测位 0.56→推入滑道→收料箱底，帧 59 隐藏；
  - `DEMO_vision_pass`：x0.532→y-0.20→x0.66，帧 22 后交给直队；
  - ejector 14~34、flap 18~52 各追加一次动作，基础段 192~226 的剔除保留；
  - **12 件单车道直队**：`DEMO_checkweigh_part_0..3` + `DEMO_feed_part_0..3`
    + `DEMO_line_part_0..3`，y=-0.20，x0.66→3.80，间距 0.262m；
    `DEMO_part_0/1` 在 x4.06 进料口接手；
    **2026-11-01 第二十三轮**：周期 120 → **180 帧**（慢 1/3），
    额外件 `DEMO_reject_part` 已删；改由队列第 12 件
    `DEMO_line_part_3` 在 f≈27.3 到 x3.63 被推下盒
    （推板 f30~36、盒盖 f20~76、落盒 f36~66）；
  - 删除 4 根黄色导板（`OUTFEED_001__fix_exit_slide_rail_*`、
    `PACKER_001__fix_feed_slide_rail_*`）；
  - `product_001_19/21` 全程隐藏作为替代；
  - 新件沿剔除导槽有多帧几何接触（50mm 料片与 `metal_b5c2c65` 间隙不足），
    `DEMO_` 不参与自检，需人工看 `vision_sorting_iso_*.png`；
  - 直队对设备静态网格全帧步长 5 **0 相交**；x3.80→4.06 斜带无铭牌。
- `DEMO_CAMERA` **9 段分镜**（2026-11-01 第二十七轮重排，帧范围仍 1~360）：
  S01 VISION 正面（1~45）、S02 CHECKWEIGH 俯视（46~90）、
  S03 PACKER 成型筒/膜卷（91~130）、S04 出袋→输送（131~175）、
  S05 PACKER 全景 + 蓝气动站（176~220）、S06 封口机近景（221~255）、
  S07 封口机广角（256~290）、S08 TABLE 货架（291~312）、
  S09 拉远总镜头（313~360，**+y 侧 / 设备背面**）。
  段间为硬切（关键帧 CONSTANT）；S09 从封口机背面中景起镜，
  340 帧后退，360 帧收在 +y 侧整线全景。
  时间轴有 9 个 marker `S01…S09`；详见 `HANDOVER.md` §0.32。
  演示视频 `preview/line001_demo_24fps.mp4`（1280×720 / 24 fps / 30 s）。
- 最近自检（帧 1 与帧 68）：
  - 五台包装 `floating=0`、`CROSS=0`；
  - 全线 11 台 `floating=0`；基础段既有 8 处静态装配相交未改；
  - `check_line001.py` 已按 `deviceCode` 过滤，排除 `carry_001` 等被搬运产品。
- **未导出任何 GLB**；`PRESS_001` 未动。
- 相关脚本：
  - `build_packaging.py`（五台包装 + 细节）
  - `animate_packaging.py`（可动节点 + DEMO_ANIM + DEMO_CAMERA）
  - `render_packaging_demo.py`（PNG 序列 + 外部 ffmpeg）
  - `check_packaging.py` / `check_line001.py`
  - `blender_bridge.py`

---

## 3. 已知动画逻辑问题（按严重度）

### P0：工艺链不成立

PACKER 是制袋机 → 输出袋；SEALER 是纸箱胶带封箱机。必须二选一
（或加中转工位），否则动画再细也不合理。

### P0：VISION_001 无内部动画 —— **2026-10-31 已补**

`ejector`、`status_light.005` 原无 action；相机/环形光/收料箱/盒盖/玻璃门
全静态；没有“检测→剔除/放行”的时间线。包装段产品从它体内穿过，没有交接。

**2026-10-31**：`DEMO_vision_reject/pass` 已补，1~96 帧完成剔除落箱/放行；
`ejector` 14~34 帧、flap 18~52 帧各追加一次动作。基础段 193~226 的剔除
仍由 `product_001_18` 演示。`status_light.005` 的三色镜片逻辑仍来自
`animate_packaging.py`（只亮当前状态一颗），本轮未改。

### P1：产品路径穿过 VISION

`DEMO_carton_*` 起点 x=0.70，位于 VISION_001 的主箱
（x 0.42~1.70，z -0.42~0.72）内；VISION 的 bbox 还延伸到 x=2.44。
没有分拣/交接，可能穿模或视觉上“产品在分拣台里乱穿”。

### P1：PACKER 成膜/封口不可见

- 无连续膜幅；只有定位小标记；
- 袋在成型筒内 scale 0→1，仍是隐藏 pop；
- 纵封条、导辊、成型肩部、膜路张力臂静态；
- `bag_jaw` 开合与袋出现/下落没有严格对齐；
- 膜卷/法兰旋转有，但看不出“膜在走、袋在成”。

### P1：SEALER 与产品类型不匹配

- 侧驱动带/侧置胶带卷是为纸箱设计的；
- 顶部 DEMO 压带不是从胶带卷引出的，物理上不成立；
- 袋通过时，侧带/胶带压头没有真正接触；
- 白色侧板在 -z 侧板会挡住一部分视角。

### P2：DEMO_CAMERA 分镜/视口说明不足

- 用户截图是自定义视口，不是 `DEMO_CAMERA`；
- 需要明确“小键盘 0 进入场景相机”，否则看到的不是分镜；
- 分镜本身可以再靠近各机构（VISION 剔除、PACKER 膜/钳口、SEALER 胶带）。

### P2：状态灯/控制柜/基础段

- `status_light.*` 颜色没有随状态变化（前端按 MQTT 染色，演示里没做）；
- PLC 柜门/内部元件、VISION 相机/环形光没有动作；
- 基础段 `carry_001` 等搬运产品动画由 `animate_lines.py` 控制，
  与包装段动画不同源；检查脚本已排除无 `deviceCode` 的搬运产品。

### P2：DEMO_ 对象不参与几何检查

纸箱/袋/膜标记/皮带标记都是 `DEMO_` 对象，`check_packaging.py` 会跳过；
它们的穿模、悬空不会被自检发现，只能靠渲染检查。路径设计时要人工看。

---

## 4. 必须先裁决的工艺链

请用户先选一条，再动模型/动画：

| 方案 | 内容 | 代价 |
|---|---|---|
| **A. 袋线** | PACKER 出袋 → 把 SEALER 改成**袋封口机**（热封/带封），重做侧带/胶带为封口钳/加热条 | 改 SEALER 几何与动画；与现有纸箱胶带参考图不符 |
| **B. 纸箱线** | PACKER 输出纸箱（或加装盒/装箱工位）→ 保留现有纸箱胶带 SEALER | 改 PACKER 出料/成型，增加纸箱折叠/装箱逻辑 |
| **C. 中转工位** | PACKER 出袋 → 新增“装袋入箱”工位 → SEALER 封箱 | 最完整，但新增设备、布局与动画工作量最大 |
| **D. 概念演示** | 保留“袋过封箱机”的现状，仅注明非真实工艺 | 不推荐；用户已指出不合理 |

在工艺链确定之前，不要再给 SEALER/PACKER 加“看起来能动但物理不对”的动作。

---

## 5. 建议的修复顺序

1. **定工艺链**（A/B/C/D）和每个工位的产品形态（工件/纸箱/袋/装箱）。
2. **定产品路径**：VISION 的产品如何进入包装段；包装段第一台从哪个 x 开始；
   是否从 VISION 内部开始；避免 `DEMO_` 产品穿 VISION 玻璃/机箱。
3. **VISION 内部动画**：
   - `ejector` 按剔除节拍沿自身轴伸缩；
   - 废料盒盖开合；
   - `status_light.005` 做颜色/亮度变化：给三片真实镜片复制独立材质
     （`VISION_LED_*`），只亮当前状态那颗，其余压暗；
     **不要加颜色面/灯罩**（用户明确否决）；
   - 相机/环形光做轻微扫描/脉冲；
   - **不要**做玻璃门自动开合（正常运行时门是关的）。
4. **PACKER 内部**：
   - 建一条可见的薄膜幅（薄面片，从膜卷经导辊到成型肩部/领口）；
   - 让导辊/张力臂/纵封条有动作；
   - 用膜幅包住产品，再让钳口闭合、袋下落；不要用“袋在筒内 scale 0→1”当最终方案；
   - 严格对齐：膜到位 → 钳口闭 → 封口 → 袋落下 → 下一循环。
5. **SEALER 按工艺链重做**：
   - 纸箱方案：纸箱进入 → 侧带夹送 → 顶部胶带卷/压头贴胶 → 出箱；
   - 袋方案：封口钳/加热条夹合 → 冷却 → 出袋；
   - 胶带卷与压头之间要有可见带路，不要顶部 DEMO 叠片。
6. **DEMO_CAMERA 和说明**：
   - 场景相机固定为 `DEMO_CAMERA`；在 HANDOVER 里写明“小键盘 0”；
   - 分镜靠近各机构，能看到 VISION 剔除、PACKER 膜/钳口、SEALER 封口；
   - 视频重渲。
7. **复核**：
   - `check_packaging.py` 帧 1/68；
   - `check_line001.py`；
   - 渲染关键帧人工检查产品路径/穿模；
   - 不导出 GLB、不保存 .blend。

---

## 6. 硬约束（不能违反）

- 仓库 `https://gitee.com/lichu-like/chizhouxueyuan25jike2ban2`，
  本地 `C:\dev\chizhouxueyuan25jike2ban2`，**只改 `models/`**。
- Blender 5.2.2 LTS，桥 `127.0.0.1:9876`，命令前设
  `PYTHONIOENCODING=utf-8 PYTHONUTF8=1`。
- **不导出 GLB**；**不保存/覆盖 `.blend`**；`PRESS_001` 已定稿，不动。
- 非必要不跑 `build_sorting_station.py`（会删除/重建 `VISION_001`）。
- 薄板 3 mm、中心落在面上、搭接 >1 mm；端面贴合不算连接。
- 不用 Draco；不加贴图（Phase 4 需前端明确同意）。
- 动画只在活场景；GLB 不烘焙动画。导出前清
  `film_roll`/`film_roll.001`/`bag_jaw`/`reject_pusher` 动画，
  删除 `DEMO_ANIM`/`DEMO_CAMERA`。
- `DEMO_` 对象不挂在设备根节点下，检查脚本跳过；但导出/交接时要说明。
- 该 Blender 构建无 FFmpeg；视频先出 PNG 序列，再用外部 ffmpeg：
  `uv run --with imageio-ffmpeg python -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())"`。

---

## 7. 验收标准（建议）

- 工艺链自洽：每个工位输入/输出产品形态一致；
- VISION 至少有一个完整的“检测→剔除/放行”循环，剔除件进入收料箱；
- PACKER 的膜、纵封、钳口、袋下落有因果顺序，不能靠 scale pop；
- SEALER 的侧带/胶带/压头真正作用在产品上；
- 产品不在开阔处凭空消失/出现；在机器内部切换要有遮挡/实体过程；
- 产品与设备无穿模（人工渲染检查；DEMO_ 不参与几何自检）；
- `check_packaging.py` 帧 1/68 全 0；`check_line001.py` 全 0（基础段既有 8 处除外）；
- 更新 `HANDOVER.md` / `HANDOVER_ANIMATION.md`；
- 不导出、不保存 `.blend`。

---

## 8. 交接提示词（复制给下一个模型/同事）

```text
你在接手「工厂传送带数字孪生」项目 LINE_001 的 Blender 建模/动画模块。
工作目录：C:\dev\chizhouxueyuan25jike2ban2
仓库：https://gitee.com/lichu-like/chizhouxueyuan25jike2ban2
只允许修改 models/ 下的文件。

【先读】
1) models/HANDOVER.md
2) models/HANDOVER_ANIMATION.md
3) models/scripts/build_packaging.py
4) models/scripts/animate_packaging.py
5) models/scripts/check_packaging.py、check_line001.py

【环境】
- Blender 5.2.2 LTS，活场景桥 127.0.0.1:9876。
- 桥接：python models\scripts\blender_bridge.py ping / codefile ...
- 无头控制台要 PYTHONIOENCODING=utf-8 PYTHONUTF8=1。
- 不导出 GLB；不保存/覆盖 .blend；PRESS_001 已定稿不动。
- 非必要不跑 build_sorting_station.py（会删/重建 VISION_001）。

【当前状态（2026-10-29，PACKER 进料带修复后）】
- 活场景 448 对象（DEMO_ANIM 50 + DEMO_FEEDER 4 + DEMO_feed_part 4
  + DEMO_checkweigh_part 4 = 62 个 DEMO_；另有 3 盏 SPOT + Camera +
  秤台/66 件细节/铭牌补丁 + 18 件 fix_feed + 3 件 fix_exit），
  帧 1~360 @24fps，场景相机 DEMO_CAMERA，4 段分镜：
  1-90 VISION/OUTFEED、91-220 PACKER、221-290 SEALER、291-360 TABLE。
  VISION 广角含顶部状态灯；SEALER/TABLE 机位抬高，袋可见。
- CHECKWEIGH→PACKER 滑道已加，4 件 `DEMO_feed_part_0..3` 在进料带
  两车道循环；原 `DEMO_part_0/1` 起步段改到滑道。
- VISION/OUTFEED→CHECKWEIGH 滑道已加，4 件
  `DEMO_checkweigh_part_0..3` 在 CHECKWEIGH 带两车道循环。
- 帧 1 全线 total floating=4（只剩 FEEDER 4）；PACKER/SEALER/
  CHECKWEIGH 均 0；基础段既有 8 处静态装配相交未改。
- PACKER 斜进料带已缩短到 x3.84~4.00，旧穿管导板已删，立管低位
  进料口/底板槽/短溜槽/短导板/过渡板/落地支腿已加；
  料片在帧 1~40 对立管/溜槽相交为 0。
- 已实现：PACKER 空心进料+可见膜幅+开口扁袋+底封/切断；
  SEALER 改袋口顶封（seal_head_1/2 + Teflon 带）；VISION 检测→剔除/放行；
  光电眼闪烁、reject_pusher 伸缩；皮带表面黑色接缝条已按用户要求删除；
  FEEDER 吸头改为固定缸体+外伸活塞杆（DEMO_FEEDER）。
- VISION 状态灯用 status_light.005 的三片真实镜片：
  复制材质 VISION_LED_red/amber/green，只亮当前状态那一颗，
  其余压暗；**没有颜色面/灯罩**。
- 视频 packaging_demo.mp4：15 s / 960×540 / 360 帧（剖视）。

【下一步（等用户裁决，不要自行改工艺链）】
1. CHECKWEIGH 剔除推杆 P1 方向/行程未修（推杆在 z≈0.32 朝 +z，
   产品在 z=0.20），当前演示只做通过；是否修要用户确认。
2. 用户验收 A 袋线：膜带正面可见性偏弱、TABLE 上层箱用途未定。
3. 导出前清理：清 ejector / seal_head_1/2 / bag_jaw / film_roll* /
   reject_pusher / status_light.005 的动画；删 DEMO_ANIM、DEMO_CAMERA、
   DEMO_FEEDER；恢复 FEEDER 原 body/cap/rod 可见性；
   恢复 status_light.005 与环形光原材质；清 belt.* 等后缀。

【约束】
- 只改 models/；不导出 GLB；不保存 .blend；PRESS_001 不动。
- 薄板 3mm、中心落面上、搭接 >1mm；不用 Draco；不加贴图。
- 动画只在活场景；GLB 不烘焙动画；导出前清 film_roll/film_roll.001/bag_jaw/
  reject_pusher 动画，删除 DEMO_ANIM/DEMO_CAMERA。
- Blender 5.2.2 无 FFmpeg；视频 PNG 序列 + 外部 ffmpeg
  （uv --with imageio-ffmpeg）。
- 自检：python models\scripts\blender_bridge.py codefile models\scripts\check_packaging.py
  和 check_line001.py，帧 1/68 都要 0；DEMO_ 对象不参与几何自检，需人工渲染看穿模。

【交付】
- 更新 models/HANDOVER.md 和 models/HANDOVER_ANIMATION.md；
- 关键帧/视频放 models/preview/；
- 说明改了哪些机构、动画时序、如何验证；不要只给“能动了”的截图。

【先回答】
请先给出工艺链选择（A/B/C/D）和一份分步修改计划，不要直接大改模型。
```

---

## 9. 相关文件

```
models/HANDOVER.md                      主交接文档
models/HANDOVER_ANIMATION.md            本文档（动画逻辑/提示词）
models/scripts/build_packaging.py       包装段生成
models/scripts/animate_packaging.py     演示动画（含 DEMO_ANIM/DEMO_CAMERA）
models/scripts/render_packaging_demo.py 360 帧视频渲染（PNG + ffmpeg）
models/scripts/check_packaging.py       包装段自检
models/scripts/check_line001.py         全线自检
models/scripts/render_packer_feed.py    PACKER 进料通道剖视渲染（2026-10-26）
models/scripts/render_sealer.py         SEALER 袋口封口近景渲染
models/scripts/render_vision.py         VISION 剔除/放行近景渲染
models/scripts/fix_feeder_piston.py     FEEDER 吸头固定缸体+活塞杆补丁
models/scripts/render_feeder_piston.py  FEEDER 活塞杆近景渲染
models/scripts/fix_vision_frame_color.py VISION 底座黑骨架改浅色
models/scripts/refine_checkweigh_scale.py CHECKWEIGH 皮带归零 + 可见秤台
models/preview/packaging_demo.mp4       当前演示视频 15 s / 960×540 / 360 帧
models/preview/packaging_demo_frame_*.png 关键帧（030/090/150/220/260/330）
models/preview/packer_feed_*.png        PACKER 进料通道剖视关键帧
models/preview/packer_film_side_*.png   PACKER 膜卷/膜幅 3/4 侧视
models/preview/sealer_bag_*.png         SEALER 袋口封口近景
models/preview/vision_check_*.png       VISION 剔除/放行剖视
models/preview/vision_light_*.png       VISION 状态灯红/黄/绿近景
models/preview/feeder_piston_*.png      FEEDER 吸头活塞杆近景
models/preview/checkweigh_scale_after.png CHECKWEIGH 秤台/显示近景
models/layout.json                      前端清单（含 reject_pusher/seal_head）
```

---

## 10. PACKER 进料通道修复（2026-10-26，进行中）

用户帧 128 指出的问题已定位并修到“料片不再从侧面穿进中心圆柱”：

- 中心圆柱 = 成型筒，但原 `BF.geom_cyl` 是 `cap_ends=True` 的**实心**圆柱；
  侧方斗、立管、顶斗也都是实心块，根本没有产品通道；
- 原 `animate_packaging.py` 把 0.14×0.20×0.12 纸箱从
  (3.80,0.98)→(4.06,1.00)→(4.20,1.08)→(4.55,1.10)，
  再从侧面 scale 0；既绕过侧方斗/立管/顶斗，也直接穿筒壁；
- 0.14×0.20×0.12 也根本过不了 r=0.035 立管（内径 0.07）。

本轮已改：

| 文件 | 改动 |
|---|---|
| `build_packaging.py` | 新增 `hollow_shell()`；侧方斗/立管/转运管/顶斗/颈管/领口/视窗筒全部改为 3 mm 壁空心件；顶斗口改开口环；封口钳由 ±y 改 ±z 合拢，加导杆/柜顶立柱；新增 `M_SIGHT` 视窗材质（对象 `PACKER_001__sight_d6e6ee`） |
| `animate_packaging.py` | 删除 `DEMO_carton_*`；新增 `DEMO_part_*` 0.05×0.03×0.004 料片，路径：斜带→侧方斗→立管→转运管→顶斗→视窗筒→袋；料片在斜带上倾斜 0.64 rad；袋改 0.07×0.18×0.03 扁袋，厚度 0.006→0.03 充填鼓起；封口钳 `scale.y` 合拢；袋下落路径避开柜顶 |
| `render_packer_feed.py` | 剖视近景渲染，隐藏 `PACKER_001__glass_*` 机罩，保留视窗筒，输出 `packer_feed_100/110/118/128/140/180.png` |

验证结果：

- `check_packaging.py` 帧 1/68/128/180：OUTFEED/CHECKWEIGH/PACKER/SEALER/TABLE
  五台 `floating=0`，`CROSS=0`；
- `check_line001.py` 同帧：`total floating=0`；基础段既有 8 处跨设备相交未改；
- DEMO 料片/袋对 PACKER 的 BVH：进料段无相交；只有钳口封合瞬间与钳口、
  袋底与出料带存在预期接触；
- PACKER bbox：min [3.6, 0, -0.66] / size [1.8, 2.192, 1.31]。

**已补完（2026-10-26）**：

1. PACKER 可见膜带（膜卷→三导辊→领口→扁膜管）、导辊/张力臂/纵封；
2. PACKER 开口五面扁袋 0.07×0.18×0.03，底封+切断，袋口留开；
3. SEALER 改成袋口顶封机：侧带内移夹袋、`seal_head_1/2` 热封/冷却、
   Teflon 带路；袋顶焊缝在顶封头下压时出现；
4. VISION 检测→剔除/放行交接：`ejector`、落料口翻板；
   **注意：当前场景中 `DEMO_vision_reject/pass` 已被删除**，
   只剩空动作；若需要交接产品需补回。状态灯用 `status_light.005` 的真实红/黄/绿镜片
   （`VISION_LED_*` 材质，只亮当前状态那颗），环形光用真实镜片
   `VISION_001__glass_d68910`；没有颜色面/灯罩；
5. 场景 1~360 帧、`DEMO_CAMERA` 分镜（2026-11-01 已重排为
   9 段：VISION / CHECKWEIGH / PACKER 两段 / PACKER 全景 /
   封口机两段 / TABLE / 拉远总镜头，见 §0）。
   注：本节其余 1~4 条为 2026-10-26 当时的记录，`DEMO_vision_reject/pass`
   后续已补回（见 §10 第二十三轮）。

**已完成**：360 帧演示视频 `models/preview/packaging_demo.mp4`
（15 s / 960×540，PNG 序列 + 外部 ffmpeg）。

**剩余**：

- 最终复核/文档；导出前清理 `seal_head_1/2`、`ejector`、`bag_jaw`、
  `film_roll*`、`reject_pusher` 的动画并删除 `DEMO_ANIM`/`DEMO_CAMERA`；
  另需删除 `DEMO_FEEDER` 并恢复 FEEDER 原网格；
- 膜带正面可见性偏弱（从 3/4 侧更清楚）；VISION/PACKER 演示为剖视；
- **CHECKWEIGH 剔除推杆（P1）未修**：推杆仍在 z≈0.32、行程朝 +z，
  与 z=0.20 的产品不对齐；当前演示只做通过，不做检重剔除。

另有 **FEEDER_001 吸头演示补丁**（`fix_feeder_piston.py`）：固定缸体
（z 0.939~1.076，顶面接机架）+ 外伸活塞杆（0.053~0.145 m）+ 加强环 +
抬料立板支撑柱，共 4 件；原 body/cap/rod 隐藏。
高度必须取 Blender `p.z`（旧版误用 `p.y`，杆长恒 1.102 m 扎到地下）。
`FEEDER_001` 原网格未改，导出前删 `DEMO_FEEDER` 并恢复原网格可见性。
自检只在帧 1 跑：动画中段杯/颈由 DEMO 杆支撑，而检查器不计 DEMO_ 对象，
会报 4 个浮块，属演示层预期，不是原模型问题。

本轮没有导出 GLB、没有保存 `.blend`。

---

### 2026-11-01 第十八轮：FEEDER 吸头动画修正（覆盖上面旧说明）

- 用户红圈 = `FEEDER_001` 吸头下端蓝色吸嘴
  `suction_head__painted_2a5fa8`；口径「只有这部分需要伸缩」。
- 已把 `suction_head` / `DEMO_feeder_body` / `DEMO_feeder_cap` /
  `DEMO_feeder_rod` 的 **location.x 冻结在 -0.716**，
  去掉原 -0.990~-0.716 的横向往返（1~288 帧）。
- 保留 `location.z` 与 `scale.z`：吸嘴世界 z **0.801~0.886（85 mm）**；
  采样节奏：帧 20/40 下探、60 抬起、96 下探、140 后抬起、254 微下探。
- 改前 action 备份：`*_BAK_FEEDER_FIX`（4 个，fake user）；
  换回 `animation_data.action` 即可恢复横移。
- 当前可见性：`suction_head` 的 5 件原网格**全部可见**，
  `DEMO_feeder_body/cap/rod/lift_post` 也可见；
  `carry_001`（吸头子级产品件）当前可见，历史为隐藏。
- 与前面旧说明的差异：旧文档写“原 body/cap/rod 隐藏”，
  现状态是全部可见；导出前请按最终稿再核一次。
