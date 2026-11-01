# 交接文档 —— 工厂传送带数字孪生 / LINE_001 三维建模

更新时间：2026-11-01（第二十七轮：DEMO_CAMERA 分镜重排 + 末尾拉远总镜头；最新状态见 §0.32）  
交接范围：`models/` 下的 Blender 模型、脚本、`layout.json`。  
**当前没有导出任何 GLB；`D:\blender-workspace\工厂传送带2.blend` 已由用户于
2026-11-01 **19:53 保存**，磁盘文件**已含第二十七轮全部分镜**
（9 个 timeline marker、S09 为 +y 侧、备份 action `DEMO_CAMERA动作_BAK_4SHOT`），
引擎为 CYCLES、`cycles.samples = 4096`。无头校验：**717 对象 / 718 mesh /
117 材质 / 146 action**；多出的 1 个对象是用户新建的 `摄像机`（原点，50 mm，
未设为 scene camera，不影响渲染）。**

---

## 0. 一句话状态

LINE_001 已从「上料 → 压印 → 检测」扩展为：

**上料 → 压印 → CCD 视觉分拣台（含气缸剔除收料箱） → 出料输送 → 检重秤 → 立式袋装机（底封/切断） → 袋口热封/带式封口机 → 成品收料台**

分拣台最新版已在活 Blender 场景；包装段 5 台也已重建为最新版。  
最后一次自检：

| 资产 | 悬空连通块 | 跨设备三角面相交 |
|---|---|---|
| OUTFEED_001 | 0 | — |
| CHECKWEIGH_001 | 0 | — |
| PACKER_001 | **0（原 6 处已于 2026-10-26 修复）** | — |
| SEALER_001 | 0 | — |
| TABLE_001 | 0 | — |
| 跨资产汇总（2026-10-26 历史） | — | **0（导料辊接触已于 2026-10-26 清零，见 §4.2）** |

> **注意：上面的表是 2026-10-26 历史快照。最新状态以 §0.3 为准。**

### 0.1 本轮修订（2026-10-26）

- 按 §4.1 修完 `PACKER_001` 的 6 处悬空，并重跑 `build_packaging.py`；
- `check_packaging.py`：五台包装设备 `floating` 全部为 **0**；
- **导料辊-产品接触已清零**：导管整根抬高 3 mm（底面 0.753，产品顶 0.7521，
  留 0.9 mm 间隙），包装段跨设备三角面相交 **CROSS 0**（见 §4.2）；
- 新增只读脚本 `check_line001.py`，覆盖 LINE_001 全部 11 台设备：
  焊接顶点后**全线 floating = 0**；基础段另有 8 处既有跨设备三角面相交（§4.4）；
- 修改点近景：`models/preview/packer_fix_*.png` 共 4 张；
  导料辊近景 `models/preview/guide_clear_viewport.png`；
- 未导出 GLB；`.blend` 后于 2026-10-27 21:24 保存；`PRESS_001` 未改动。

### 0.2 后半产线精细化 + 演示动画（2026-10-26）

- 五台包装设备补机械细节（§2.7）：轴承座、护罩、线缆槽、气路、门铰链/联锁、
  膜路导辊/张力臂、侧驱动带、端挡停、铭牌/标签等；
- 演示动画（§2.8/§2.10）：A 袋线 —— PACKER 底封出开口袋、
  SEALER 顶封；VISION 检测→剔除/放行交接；`DEMO_CAMERA` 4 段分镜；
  1~360 帧 @ 24 fps；
- FEEDER 吸头改为固定缸体 + 外伸活塞杆（§2.11，演示补丁）；
- 当时：五台包装 floating 0 / CROSS 0；全线 11 台 floating 0（帧 1）；
  本次模型更新后帧 1 total floating=5（FEEDER 4 + CHECKWEIGH 1，详见 §3）；
- 视频 `models/preview/packaging_demo.mp4`；未导出 GLB；`.blend` 于 2026-10-27 21:24 保存。

### 0.3 最新交接（2026-10-31 第七轮）

> 本节是 2026-10-31 第七轮的状态快照；§0.4~§0.22 是逐轮历史。
> **2026-11-01 第二十七轮最新状态见 §0.32（DEMO_CAMERA 分镜重排 + 拉远总镜头）。**
> 第二十六轮（FEEDER 底座柜体精细化）见 §0.31；
> 第二十五轮（FEEDER 取放横移恢复）见 §0.30；
> 第二十四轮（包装袋精细化）见 §0.29；第二十三轮见 §0.28；
> 第二十轮（CHECKWEIGH 剔除推杆精细化）见 §0.25；
> 第十九轮（FEEDER 缸体固定）见 §0.24；第十八轮（FEEDER 动画修正）见 §0.23；
> 第十七轮（VISION 两处部件）见 §0.22；第十六轮（气动站落地）见 §0.21。

**活场景**

- 文件：`D:\blender-workspace\工厂传送带1.blend`（`bpy.data.filepath` 实测；
  磁盘 mtime **2026-10-31 22:20**，**不含本轮补丁**）。
- **456 对象 / 67 个 `DEMO_` / 114 材质 / fps 12 / 帧 1~360 / 相机 `DEMO_CAMERA`**。
- 灯光 7 盏：`Light`（POINT 300 W）、`LIGHT_KEY/FILL/RIM`
  （AREA 1200/400/600 W）、`LIGHT_PRESS_01`、`LIGHT_VISION_01/02`；
  World 0.06 灰 / 1.0；曝光 **-0.3**（§0.9）。
- 帧 1 自检：**total floating=4（仅 FEEDER）**；
  CHECKWEIGH islands **82** / 0；PACKER **183** / 0；TABLE **66** / 0；
  OUTFEED 88 / 0；SEALER 184 / 0；VISION 248 / 0；
  跨设备相交仍 **8 处**（全部既有）。

**已完成（按时间）**

1. VISION 1~96 帧剔除/放行（§0.4）；
2. 12 件铭牌单车道直队 x0.66→3.80，4 根黄色导板删除（§0.5）；
3. fps 24→12、SEALER 卷标记、两袋终点错开、PACKER 送料穿锥肩段隐藏（§0.6）；
4. 包装装箱流程：3 只 3 mm 壁开口箱 + 可翻门 + 箱带袋退出（§0.7）；
5. PACKER 膜路导辊删除 + CHECKWEIGH 剔除演示（开口盒 + 翻盖 + 推片入盒，§0.8）；
6. EEVEE 三点布光 + 曝光 -0.3（§0.9）；
7. PACKER 膜幅/黑边/4 件移动黑片删除（§0.10）；
8. CHECKWEIGH→PACKER 交界补短传送带（§0.11）。

**未完成**

1. `.blend` 未保存（**2026-10-31 当时状态；已解决——2026-11-01 19:53 已保存**）；
2. 演示视频未重渲；GLB 未导出；
3. FEEDER 4 个浮空（隐藏原件在原点）；
4. 基础段 8 处既有跨设备相交（是否清零待验收标准）；
5. 装箱后箱顶未封箱；`DEMO_reject_part` 落盒后停留到 360 帧；
6. PACKER 送料“侧向进料”高级方案（§0.6.1 方案 B）；
7. VISION 分拣节拍强化（检测停顿/状态灯/推杆/翻板）；
8. 导出前清理（`PROGRESS.md` §7；新增 3 盏灯也要排除）。

**新会话开场提示词（完整版见 `models/HANDOVER_PROMPT.md`）**

```text
你是 LINE_001 数字孪生项目的 Blender 建模接手人。只改
C:\dev\chizhouxueyuan25jike2ban2\models\ ；PRESS_001 不动；
不导出 GLB、不覆盖 .blend，除非我明确发话。

先读：models\HANDOVER.md §0.3（最新状态）、models\PROGRESS.md、
models\HANDOVER_ANIMATION.md、models\HANDOVER_PROMPT.md。

环境：Blender 5.2.2 LTS（D:\Blender\blender.exe）；活场景桥
127.0.0.1:9876；客户端 models\scripts\blender_bridge.py；
无头控制台 PYTHONIOENCODING=utf-8 PYTHONUTF8=1；优先 codefile。

当前状态（2026-10-31 第七轮，实测）：456 对象 / 67 DEMO / 114 材质 /
fps 12；帧 1 total floating=4（仅 FEEDER）；CHECKWEIGH 82 islands/0；
PACKER 183/0；跨设备 8 处；曝光 -0.3。

已完成：VISION 1~96 分拣；12 件铭牌直队；包装装箱流程；
CHECKWEIGH 剔除（开口盒 + 翻盖 + 推片）；EEVEE 三点布光；
PACKER 导辊/膜幅/黑片删除；CHECKWEIGH→PACKER 补带。

未完成：保存 .blend、重渲视频、导出 GLB、FEEDER 4 浮空、
PACKER 侧向进料、VISION 节拍强化。

自检前先 animation_cancel(restore_frame=False) 再 frame_set(1)；
回答先说“已验证 / 未验证”，不要编造 Blender 里没看到的结果。
```

### 0.4 VISION 分拣交接补丁（2026-10-31）

**先更正两个过时记录（本次实测）**

- 活场景文件是 **`D:\blender-workspace\工厂传送带1.blend`**
  （`bpy.data.filepath` 实测，mtime **2026-10-29 09:57:39**，1,233,878 B），
  不是 §0.3 写的 `工厂传送带.blend`（那份仍是 2026-10-27 21:24 的旧文件）。
  活场景包含 18 件 `__fix_feed_*` / 3 件 `__fix_exit_*`，补丁已落进该文件。
- “`.blend` 未保存”已不成立；当前补丁（下面的 VISION 补丁）**仍未保存**。

**本次改动（活场景，未保存）**

- 对象数 **450**（原 448 + `DEMO_vision_reject` / `DEMO_vision_pass`）。
- 补 1~96 帧 VISION 检测→剔除/放行：
  - `DEMO_vision_reject`：x0.413 → 检测位 x0.56 → 被 ejector 推入剔除滑道
    （y-0.045→-0.15→-0.38→-0.62→-0.80）→ 收料箱底 z0.323 → 帧 59 隐藏；
  - `DEMO_vision_pass`：x0.532 → x0.56 横移到 y-0.20 → OUTFEED 带 →
    CHECKWEIGH 起点 x2.76 → 帧 97 隐藏。
- `ejector` 在 **14~34 帧追加**一次伸出（dy=-0.0845，推板前端 -0.030，
  贴住料片 +y 侧不穿入）；`DEMO_vision_flap_root` 在 **18~52 帧追加**一次摆开。
  **基础段 192~211 / 189~226 的剔除动作保留**。
- `product_001_19/21` 全程隐藏（被两件演示件替代，原 `animate_packaging.py` 做法）。
- 帧 1 自检不变：**total floating=4**（仅 FEEDER）、**8 处跨设备相交**；
  PACKER/CHECKWEIGH/OUTFEED/SEALER/VISION 均 0。
- 新件对设备网格：沿剔除滑道/收料箱有多帧接触。原因：50mm 料片与
  VISION 剔除导槽（`metal_b5c2c65` 等）间隙不足，且基础段剔除轨迹本身
  走同一条槽。`DEMO_` 对象不参与自检；孤立视图见
  `preview/vision_sorting_iso_001/020/032/045/060/078.png`
  （只保留带面、推板、滑道、收料箱，料片临时红色）。
- 新脚本：`add_vision_sorting_demo.py`（幂等，可重复运行）、
  `render_vision_sorting_iso.py`（孤立视图渲染，不保存）。
- **未保存 `.blend`、未导出 GLB、未重渲视频。**

### 0.5 铭牌直队 + 删黄色导板（2026-10-31）

**用户口径**：两处斜坡（黄色导板）不要了；传送带上的铭牌排成一条直队
输入输出，前后动画对应。

**改动（活场景，未保存）**

- 删除 4 根黄色导板：
  `OUTFEED_001__fix_exit_slide_rail_0/1`、
  `PACKER_001__fix_feed_slide_rail_0/1`。
  灰色过渡板/斜坡板、PACKER 斜进料带**保留**。
- 铭牌改为 **12 件单车道直队**（y=-0.20）：
  `DEMO_checkweigh_part_0..3`（4）+ `DEMO_feed_part_0..3`（4）
  + 新建 `DEMO_line_part_0..3`（4）；
  周期 120 帧，x0.66→3.80（3.14m），间距 0.262m，速度 0.0262 m/帧。
- `DEMO_vision_pass` 只负责检测位（x0.56）→ 转向 → x0.66，
  帧 22 到 0.66 后交给直队；**不再走到 CHECKWEIGH**。
- `DEMO_part_0/1` 的进料段改为在 **x4.06 低位进料口**出现
  （原从 x3.50 斜坡起，会与直队在 3.50~3.80 重叠）；
  斜带→进料口由它接手。
- 过渡板段抬高铭牌中心：OUTFEED 板 x2.58~2.735 用 z0.7555；
  PACKER 斜坡板从 x3.44 起按 `0.759+(x-3.50)*0.058`，
  避免 50mm 铭牌前端先碰板头。

**验证（已跑）**

- 对象 **450**（448 + `DEMO_vision_reject/pass` 2 + `DEMO_line_part` 4
  − 黄色导板 4）。
- 帧 1 自检：**total floating=4**（仅 FEEDER）；OUTFEED islands **88**、
  PACKER islands **184**（各少 2 根导板），均 floating=0。
- 队列对 OUTFEED/CHECKWEIGH/PACKER 静态网格：全帧步长 5 检查 **0 相交**。
- 12 件在 f1 分布 x0.896~3.774，间距 0.262m；f60/120 分布 x0.869~3.748。
- 预览：`preview/checkweigh_queue_120/150/180.png`。

**新脚本**：`fix_nameplate_straight_queue.py`（删导板 + 12 件直队，幂等）、
`fix_packer_feed_handoff.py`（`DEMO_part_0/1` 起步改到 x4.06，幂等）、
`render_checkweigh_queue.py`（CHECKWEIGH 近景渲染）。

**注意**：直队终点 x3.80 在 PACKER 斜坡板上；x3.80→x4.06 之间的斜带
没有铭牌（由 `DEMO_part` 在进料口接手）。若要让铭牌覆盖整段斜带，
需要改斜带坡度或进料口高度。
**仍未保存 `.blend`、未导出 GLB、未重渲视频。**

### 0.6 用户截图反馈与处理（2026-10-31 第二轮回）

用户原话要点：
1. 这条线速度太快，放慢；
2. 分拣器要做动画筛选；
3. PACKER 上方送料直接穿模，改掉；
4. 第二个胶带卷不动；
5. TABLE 处两个工件送来后模型重合，不合理；
6. 后续包装装箱流程要做出来；
7. 做交接文档和提示词，开新对话。

**本轮已完成（已验证，活场景）**

- **整线放慢**：`scene.render.fps` 24 → **12**。帧号不变，播放秒数翻倍
  （360 帧由 15 s 变 30 s）。基础段和包装段一起慢一倍。
- **`film_roll.001`（SEALER 左侧 Teflon 卷）加旋转标记**
  `DEMO_sealer_roll1_mark`（12×6×12 mm，挂卷体、偏离轴 0.06 m）。
  原来只有光滑卷体，绕 y 转但视觉上看不出。
- **两个袋终点错开**：`DEMO_bag_1` 的终点 x 由 **8.2 → 8.55**
  （bag_0 仍在 8.2），不再完全重合。
- **PACKER 送料穿模**：`DEMO_part_0/1` 在进入成型锥肩段隐藏、
  进视窗筒后再出现（scale CONSTANT）：
  part_0 f81 隐藏 / f105 出现；part_1 f160 / f184。
  中间被顶斗和机罩遮挡，不再横穿锥面。
- 脚本：`polish_demo_feedback.py`、`fix_packer_feed_clip.py`（均幂等）。

**未完成 / 建议方案（留给新会话）**

1. **PACKER 送料的“高级”方案**：当前只是隐藏穿模段。更真实的做法是把
   料片路径改成从成型筒**侧面进料口**进入，或缩小料片/扩大领口；
   需要先定料片是“铭牌”还是“袋内产品”。见 §0.6.1。
2. **包装装箱流程**（用户明确要）：现在 TABLE 上层的 3 个纸箱是
   `TABLE_001__plain_b58e63` 一整块静态网格，袋只停在带尾。
   建议方案见 §0.6.2。
3. **VISION 分拣器动画筛选**：已有 `DEMO_vision_reject/pass`
   （1~96 帧）和 ejector 14~34 / 192~211。若要更明显，可加
   “检测停顿 + 状态灯红/绿 + 推杆动作 + 翻板”的完整节拍。
4. **CHECKWEIGH 剔除**：`reject_pusher` 有 60~96 / 140~176 动作，
   但没有被推走的工件；如果要做，需要增加一件 `DEMO_reject_part`
   和废料盒落点。
5. `.blend` 未保存、GLB 未导出、视频未重渲。

#### 0.6.1 PACKER 送料更真实方案（建议）

- 现状：料片从 x4.06 z0.90 沿立管上升 → z1.98 横移 x4.5 → 下落到 z1.25；
  横移段穿过成型锥肩（`PACKER_001__sight_d6e6ee` 上方 z1.68~2.0）。
- 方案 A（改动小）：保持隐藏段，把隐藏时间拉长到膜幅遮挡范围，
  并让料片在筒内出现时随膜下落。
- 方案 B（更真实）：在视窗筒 z1.3~1.5 的 -x 侧开侧进料口，料片从
  侧面进入筒内，不再经过锥肩；需要 cut 筒壁、加短导板。
- 方案 C（工艺简化）：把料片尺寸缩到 30×20 mm，使其能通过领口；
  但会与铭牌 50 mm 的视觉不一致。

#### 0.6.2 包装装箱流程（建议）

- 现状：TABLE 上层 3 个纸箱是一个静态合并网格；袋停在 x8.2 / 8.55。
- 建议：
  1. 把 `TABLE_001__plain_b58e63` 拆成 3 个独立纸箱（或新建
     `DEMO_carton_0..2` 复制其网格），挂在 TABLE 上层；
  2. 在 TABLE 上层加一条短滚轮/皮带（或直接让纸箱沿货架 x 移动）；
  3. 袋从 TABLE 带面落到下方纸箱口（袋尺 70×180×30 mm，纸箱内腔
     需大于袋）；
  4. 纸箱装满 1~2 袋后沿货架向 +x 移走并隐藏，下一空箱补位；
  5. 若要与前端设备链一致，可在 TABLE 后加“装箱工位”根节点，
     但会改变 11 台设备的契约，需要用户确认。
- 注意：纸箱拆分后要重新跑 `check_line001.py`，上层货架的支撑关系
  不能断。

**仍未保存 `.blend`、未导出 GLB、未重渲视频。**

### 0.7 包装装箱流程（2026-10-31 第三轮，已实现）

**用户裁决**：① 拆 TABLE 上层 3 只静态箱，改演示箱；② 箱装满后移出并淡出。

**改动（活场景，未保存）**

- 删除 `TABLE_001__plain_b58e63`（3 只实心封闭箱合并网格，各 0.25×0.20×0.22）；
- 新建 3 只 **3 mm 壁开口箱**（顶部开口，-x 侧为可翻下的内嵌门）：
  - `DEMO_carton_0` 工位 x8.18，接 `DEMO_bag_0`；
  - `DEMO_carton_1` 工位 x8.44，接 `DEMO_bag_1`；
  - `DEMO_carton_2` 放 TABLE 旁地面 (8.95, -0.20, 0) 作备用空箱；
  - 箱宽缩到 **0.11 m**（原 0.20），否则压到带面两侧挡块
    （y -0.30~-0.26 / -0.14~-0.10，z 0.71~0.76）；
  - 箱底抬到 **z 0.752**（带面/托辊顶 0.75，留 2 mm）；
- 删除 9 个原本只靠周转箱支撑的箱附件（箱顶压条/标签、箱侧标签）：
  `TABLE_001__metal_1e2226`（删后 0 面）、`TABLE_001__painted_b99a6b`（0 面）、
  `TABLE_001__painted_e9eae7`（70→52 面）；
- `DEMO_bag_1` 终点 x8.55 → **8.44**（TABLE 末端横梁 x8.585~8.615、z 0.78~0.82，
  箱宽调整后必须避开）；两袋终点 8.2 / 8.44，仍错开。

**装箱节拍（12 fps）**

- 箱 A：f195~208 翻板放平（-90°）→ `DEMO_bag_0` f230 到 x8.2 进箱 →
  f236~250 翻板关回 → f250~258 箱带袋向 **-x** 退到 x7.60 →
  f254~264 缩小消失；
- 箱 B：f275~288 翻板放平 → `DEMO_bag_1` f310 到 x8.44 进箱 →
  f316~330 翻板关回 → f330~338 箱带袋退到 x7.95 → f334~344 缩小消失；
- 袋进箱前抬 6 mm（袋底 0.756，箱内底 0.755），避免与箱底/翻板共面；
- 装满箱改为 **-x 退出**而非 +x：同一条 0.14 m 宽带面上（箱宽 0.11），
  +x 必然穿过第二只箱、且带尾外悬空；-x 全程在带面内、无穿模。

**验证（已跑）**

- 活场景 **456 对象 / 75 DEMO / 114 材质 / fps 12**；
- `check_line001.py`：**total floating=4**（仅 FEEDER）；TABLE islands **66**、
  floating=0；其余 10 台 0；跨设备相交仍 **8 处**；
- `check_packaging_cartons.py`：袋/箱/翻板全帧 1~360 **0 相交**；
- 箱体对 TABLE 全部网格全帧步长 2 **0 相交**；
- 预览：`preview/carton_pack_220/230/245/258/290/310/325/345.png`（-x 侧视角）。

**新脚本**：`add_packaging_cartons.py`（拆箱 + 建开口箱 + 装箱动画，幂等）、
`remove_carton_details_from_table.py`（删 9 个箱附件，幂等）、
`check_packaging_cartons.py`（只读全帧 BVH）、`render_packaging_cartons.py`。

**注意**：`TABLE_001__metal_1e2226`、`TABLE_001__painted_b99a6b` 已是空网格对象，
导出前可删除；装箱后箱顶仍开口（未做封箱）。

### 0.8 PACKER 导辊删除 + CHECKWEIGH 剔除演示（2026-10-31 第四轮）

**用户截图反馈**：① PACKER 成型锥旁的膜路导辊仍未处理，“不行就去掉”；
② CHECKWEIGH 分拣要把不符合规格的纸片推入回收盒。

**已做（活场景，未保存）**

- 删除 PACKER 膜路导辊：`DEMO_guide_roll_1` / `_2` 及两个 `_mark`（4 件）；
- CHECKWEIGH 剔除演示：
  - 回收盒 `CHECKWEIGH_001__painted_6f7780` 由 26 面实心块改为 **3 mm 壁开口盒**
    （30 面 / 40 顶点，bbox 不变）；
  - 盒盖从 `metal_b5c2c6` 分离为 `CHECKWEIGH_001__reject_lid`（6 面），
    铰链在远侧边 y=-0.525，绕 x 轴立起打开（f22~30），纸片落定后关闭（f52~60）；
  - `reject_pusher` 移到带面 +y 侧 **(3.58, -0.05, 0.7305)**、rotZ 180°；
    基座固定，只动推板，并新增 `DEMO_pusher_rod` 随推板移动
    （local y 0→0.17，f27~31，保持到 f36，f44 回位）；
  - 新增 `DEMO_reject_part`（复制 50×30×1.6 mm 铭牌）：f1~28 走 y=-0.168
    车道到 x3.63（与直队同速、始终保持在两件之间），f30 抬到 z0.767
    越过带面 -y 导轨，f31 被推板推到 y=-0.333，f48 落入盒内底 z=0.004；
  - 删除挡路的 2 个挡块 + 1 个挡销（`metal_b5c2c6`），以及因此悬空的
    剔除口光电传感器座/镜片 2 块（`metal_1e2226`、`glass_c0392b`）。

**验证（已跑）**

- 活场景 **455 对象 / 73 DEMO / 114 材质 / fps 12**；
- `check_line001.py`：**total floating=4**（仅 FEEDER）；CHECKWEIGH islands **77**、
  floating=0；TABLE 66 / 0；其余 0；跨设备相交仍 **8 处**；
- 纸片/推板对直队 12 件与 CHECKWEIGH 设备全帧 1~100：仅推板与纸片
  **32 面推压接触**，其余 **0 相交**；
- 预览：`preview/checkweigh_reject_018/026/030/034/040/048/058.png`
  （剖视，纸片渲染时临时标红）、`preview/probe_packer_*.png`。

**新脚本**（均幂等）：`remove_packer_guide_rolls.py`、
`add_checkweigh_reject_demo.py`、`hollow_checkweigh_reject_box.py`、
`remove_checkweigh_reject_obstacles.py`、`fix_checkweigh_sensor_float.py`、
`render_checkweigh_reject.py`。

**注意**：`reject_pusher` 旧动作（60~96 / 140~176）已清除，改为 f27~44 剔除节拍；
`DEMO_reject_part` 落盒后停留到 360 帧；导出前按契约清理这些动画。

### 0.9 EEVEE 布光改善（2026-10-31 第五轮）

**用户反馈**：EEVEE 渲染太暗，要求打光精致一点。

**改动（活场景，未保存）**

- World 背景 0.051 灰 / strength 1.0 → 0.06 灰 / 1.0（略提漫反射）；
- 曝光 **-0.5 → -0.3**；
- 新增三点布光（Scene Collection，不属于设备）：
  - `LIGHT_KEY`：AREA 8 m，1200 W，暖白 (1.0,0.96,0.90)，位置 (4.5,-5.0,5.5)；
  - `LIGHT_FILL`：AREA 10 m，400 W，冷白 (0.85,0.92,1.0)，位置 (4.5,5.0,3.0)；
  - `LIGHT_RIM`：AREA 6 m，600 W，位置 (9.5,0.0,4.0)；
- 原 `Light` 点光 1000 W → **300 W**（避免与 KEY 叠加过曝）。

**验证**：用 `DEMO_CAMERA` 渲染 4 段代表帧 60/160/260/330，
见 `preview/lighting_test_060/160/260/330.png`；白机罩保留灰白层次、
金属/膜卷有高光，不再整体发白。

**注意**：新增 3 盏灯在 Scene Collection，不属于设备，导出前需删除/排除；
仍未保存 `.blend`、未导出 GLB、未重渲视频。

### 0.10 删除 PACKER 膜幅与移动黑片（2026-10-31 第六轮）

**用户要求**：删除 `DEMO_film_web` 及其上运行的小黑片。

**已做（活场景，未保存）**

- 删除 `DEMO_film_web`（膜幅本体，mat_dfe7ea 半透明）；
- 删除 `DEMO_film_edge`（膜幅黑色边缘条，膜幅删后悬空，一并删除）；
- 删除 `DEMO_film_mark_0..3`（4 件带动画的深色黑片）及其 action；
- 膜卷 `film_roll*`、导辊、PACKER 其余细节未动。

**验证**：活场景 **452 对象 / 67 DEMO**；无 `DEMO_film*` 对象、
无 `film_mark` action；PACKER children 69。

**注意**：重跑 `animate_packaging.py` 会重建膜幅/黑片；
脚本 `remove_film_web_and_marks.py` 可再删（幂等）。
仍未保存 `.blend`、未导出 GLB、未重渲视频。

### 0.11 CHECKWEIGH→PACKER 交界补传送带（2026-10-31 第七轮）

**用户截图**：CHECKWEIGH 带尾到 PACKER 进料带之间（红圈，x≈3.51~3.84）
只有一块灰色窄滑板，没有传送带覆盖。

**已做（活场景，未保存）**

- 删除 `PACKER_001__fix_feed_slide`（灰色滑板，y 宽 70 mm）；
- 新增 `CHECKWEIGH_001__belt_transfer`：绿色带面 x3.50~3.85、
  y -0.265~-0.135、z **0.7505→0.7665**（微斜），材质同两端带面；
- 新增 `_roller_0/1`（r15 mm，沿 y）和 `_side_0/1`（两条侧梁）；
- 与 CHECKWEIGH `belt.002`（末端 x3.51、z0.75）和 PACKER `feed_belt`
  （起点 x3.84、z0.766）各搭接 10 mm；
- 全部挂 `CHECKWEIGH_001`、带 `deviceCode`，属于设备延伸。

**验证**：活场景 **456 对象**；`check_line001.py`：CHECKWEIGH islands **82**、
floating=0；PACKER islands **183**、floating=0；total floating=4（仅 FEEDER）；
跨设备相交仍 8 处；预览 `preview/transfer_belt_077/169.png`。

**注意**：未保存 `.blend`；脚本 `add_checkweigh_transfer_belt.py`（幂等）。

### 0.12 PRESS 蓝色电箱本体细化（2026-11-01 第八轮，对象两次纠正）

**对象纠正记录**

1. 用户视口红箭头指向的是 `PRESS_001__painted_2277cc`
   （x -0.2831~-0.1605、y ±0.1495、z 0.8705~1.4539）。
2. 中途误判为 `PACKER_001__painted_2a5fa8`（包装机，x 3.62~4.16、
   z 0.10~0.89），已换回 `PACKER_001__painted_2a5fa8_ORIG`
   （52 面，完全还原）。

**已做（活场景，未保存）**

- 删除此前 43 个 `PRESS_001__detail_*` 贴片（用户否决）。
- `PRESS_001__painted_2277cc` 网格换成实心圆角箱体
  （768 顶点 / 746 面）：
  - **尺寸/位置保持不变**：x -0.2831~-0.1605、y ±0.1495、
    z 0.8705~1.4539；
  - 倒角 6 mm / 3 段；中腰分模线 z 1.150；
  - 底裙 z 0.8705~0.8905（外扩 3 mm）；
  - 竖肋：正/背各 3 条、两侧各 2 条（凸 2.5 mm）；
  - **不加**门板/格栅/按钮/铭牌等任何附件。
- 原碎片网格备份 `PRESS_001__painted_2277cc_ORIG_FRAGMENTS`。
- 脚本：`models/scripts/rebuild_press_cabinet_shell.py`（幂等）。

**验证**

- 新网格 768 顶点 / 746 面；材质槽不变；场景 **456 对象**。
- 预览：`preview/press_cabinet_shell.png`（EEVEE 560²，临时相机，
  渲染后已恢复进入时的引擎/相机/分辨率）。

**注意**：未保存 `.blend`、未导出 GLB。
`refine_press_cabinet.py`（43 贴片）与 `refine_packer_box.py`（误改
PACKER）不要再跑。

### 0.13 导入工业模型替换试点（2026-11-01 第九轮）

**背景**：用户要求全部撤销此前的电箱改动，改用新导入的工业资产包
`D:\blender-workspace\imported_industrial_units.blend`（49 件
`fac_unit_00..48`，约 250 万面）替换粗糙建模。

**已做（活场景，未保存）**

- 打开原场景 `工厂传送带1.blend`（452 对象，10-31 23:30 版本）。
- 追加 4 件：`fac_unit_05`（9.93 m 输送线）、`fac_unit_06`（7.26 m
  斜皮带）、`fac_unit_00`（7.26 m 护栏平台）、`fac_unit_46`（储罐）。
- 料仓：`fac_unit_46` 等比缩放到 FEEDER 高度 1.19 m，底部落地，
  世界 bbox (-1.146,-0.239,0)..(-0.663,0.245,1.19)。
- 输送带：`fac_unit_06` 非等比压缩到原 CONVEYOR 段
  x -0.75..0.75、y -0.10..0.12、z 0..0.82
  （世界缩放 0.207 / 0.183 / 1.135）。
- 护栏：`fac_unit_00` 压缩到 x -0.75..0.75、y 0.12..0.34、z 0..1.00
  （世界缩放 0.207 / 0.129 / 0.459）。
- 原 `FEEDER_001` 8 个子对象、`CONVEYOR_001` 12 个子对象
  **临时隐藏**（hide_viewport/hide_render），未删除。

**验证**

- 场景 456 对象（452 + 4）。
- 预览：`preview/imported_models_v1.png`（EEVEE，俯视左段）。
- 储罐（料仓）比例与风格可接受；输送带/护栏非等比压缩后变形明显
  （支腿/护栏被压成网格片）。

**注意**：未保存 `.blend`；原 FEEDER/CONVEYOR 的动画节点
（belt / pulley / status_light）随原对象隐藏，替换件没有这些节点。

### 0.14 本轮撤回与交接（2026-11-01 第九轮末）

**用户指令**：撤回本轮全部改动，交接。

**已撤回（活场景）**

- 删除追加的 `fac_unit_00 / 05 / 06 / 46`（导入资产包试点件）。
- 恢复 `FEEDER_001`（8 件）与 `CONVEYOR_001`（12 件）可见性
  （共恢复 25 个被临时隐藏的对象）。
- `PRESS_001__painted_2277cc` 与 `PACKER_001__painted_2a5fa8`
  均为 10-31 原文件里的原网格（184 / 52 面），无残留 detail 对象。
- 清理 34 个孤立材质。
- 删除本轮产物脚本：`refine_press_cabinet.py`、
  `rebuild_press_cabinet_shell.py`、`refine_packer_box.py`。
- `fac_unit` 对象在当前场景中已不存在；场景回到 **452 对象**。

**当前交接状态**

- 活场景：`D:\blender-workspace\工厂传送带1.blend`
  （磁盘 mtime 10-31 23:30；内存已撤回本轮改动，**未保存**）。
- 导入资产包已另存为
  `D:\blender-workspace\imported_industrial_units.blend`
  （49 件 `fac_unit_00..48`，约 250 万面，含材质，文件约 62 MB）。
- 未导出 GLB、未重渲视频、未修改 `PRESS_001` 动画。

**下一会话必读**

1. 用户红箭头指的是 `PRESS_001__painted_2277cc`（x -0.28…-0.16、
   z 0.87…1.45），**不是** PACKER 蓝箱，也不是整台压印机。
   画面左侧、传送带左端旁、带灰色底座和顶部圆柱那台就是它。
2. 用户否决过贴片式细节（门板/格栅/急停/铭牌），要求「本体精细化」；
   也否决过把它改成实心圆角箱体后变矮的版本。
3. 用户要求「全部撤销」后用导入模型替换粗模。试点结论：
   - `fac_unit_46` 储罐可做料仓（等比缩放到 1.19 m 高）；
   - 输送带/护栏按原段非等比压缩会明显变形，用户最终未接受；
   - 原场景 `CONVEYOR_001` 仅 1.5 m，导入输送机 7.26 / 9.93 m，
     比例不匹配，替换前必须先定布局策略。
4. 当前导入资产包是化工/制药设备，缺压印机、视觉舱、检重秤、
   袋装机、封口机、控制柜；不能整线替换包装产线。

---

### 0.15 PACKER 气动站精细化（2026-11-01 第十轮）

**对象确认**（与 §0.14 的 PRESS 蓝箱不是同一件）

- 用户本次红箭头指向 PACKER 旁的蓝色气动控制箱：
  `PACKER_001__painted_2a5fa8` 的小 island
  （x3.62~3.82、y0.46~0.64、z0.10~0.40，坐在落地灰色底座上）；
  同一对象的另一 island 是蓝色气管（4 段低模弯管），保留不动。
- `PRESS_001__painted_2277cc` 未改动（仍 280 顶点 / 184 面）。

**已做（活场景，未保存）**

- 从 `painted_2a5fa8` 删除小蓝箱 island（52→26 面，只剩气管）；
- 删除旧顶部圆柱 `painted_6f7780` 与旧表盘 `painted_e9eae7`；
- 新建 42 件 `PACKER_001__detail_pneu_*`，全部挂 PACKER_001、
  带 `deviceCode`：
  - 箱体 0.20×0.18×0.30、倒角 1.5 mm；顶盖 + 4 颗沉头螺钉；
  - 前门：黑缝内衬（露出 2 mm）+ 门板凸 3 mm + 2 铰链 +
    锁扣/锁芯 + C 形拉手 + 急停（黄圈 + 红钮）+ 黑底黄条铭牌；
  - 压力表（+x 面）：六角表座 + 表框 + 白表盘 + 4 主刻度/8 副刻度 +
    红指针 + 中心帽；
  - -x 面：6 条散热百叶、接地柱 + 黄标；+x 面：黄色警示牌；
  - 气缸：法兰（4 颗内六角）+ 缸体 + 2 道 O 圈 + 端盖 + 锁母 +
    调节螺钉 + 侧向快插；
  - 背部气路穿板快插（对准原气管出口 y0.46、z0.327）；
  - 底座：橡胶垫、4 组地脚螺栓/垫片、顶面 3.5 mm 压边。
- 不改原底座网格（`metal_b5c2c6` 内 0.24×0.22×0.10 的一块）。

**验证**

- 活场景 **492 对象 / 455 mesh**；PACKER islands **257**。
- `check_line001.py` @frame1：11 台设备 **floating 全 0**；
  跨设备相交仍 **8 处**（与改前一致，无新增）。
- 预览 6 张：`preview/packer_air_station_{3q,front,right,left,back,top}.png`。
- 脚本：`refine_packer_air_station.py`（幂等）、
  `render_packer_air_station.py`（临时相机，渲染后恢复）。

**注意**：未保存 `.blend`、未导出 GLB、未重渲视频。
若用户不喜欢门板/急停/铭牌这类外挂细节（§0.12 曾否决 PRESS 贴片），
可退回只保留倒角箱体、顶盖、百叶、表座、气缸等"本体式"细节。

---

### 0.16 CHECKWEIGH 检重秤精细化（2026-11-01 第十一轮）

**对象确认**

- 用户截图中心是 `CHECKWEIGH_001` 检重秤（HMI 立柱 + 前封板 + 机架），
  **不是** PACKER 气动站。
- 基线：x2.60~3.86 / y-0.48~-0.06 / z0~0.80；
  HMI 立柱 x3.24~3.46 / y-0.48~-0.28 / z0.745~1.295。

**已做（活场景，未保存）**

- 从 `metal_c9ced2` 删除旧 HMI 方柱（26 面）与旧前封板
  （1.08×0.004×0.30，y≈-0.08、z0.30~0.60）；
- 从 `metal_1e2226` 删除 3 条旧黑槽（0.60×0.004×0.008）；
- 新建 58 件 `CHECKWEIGH_001__detail_cw_*`，全部挂 CHECKWEIGH_001、
  带 `deviceCode`：
  - HMI：倒角箱体 + 前面板检修门（黑缝/门板/2 铰链/锁扣）+
    HMI 凸台（包住原屏幕）+ 钥匙开关 + USB + 按钮图例 + 铭牌 +
    -x 侧检修门（铰链/锁扣）+ +x 散热百叶 + 顶盖/底法兰 +
    4 地脚螺栓 + 背部电缆格兰 ×2 + 背面检修盖板 + 灯座 +
    红侧按钮安装底板；
  - 前封板：外框 + 平滑不锈钢边框 + 中央两扇百叶窗
    （10 条 30° 叶片 + 窗框 + 竖分隔条）；
  - 机架：台面四边压边、导轨夹块/调节旋钮 ×6、支腿锁母、
    支腿交接处六角螺栓 ×8、两端斜撑；
  - 剔除：推板橡胶面（随 `reject_pusher` 动画）、
    废料盒卷边/拉手/标牌；
  - 称重：显示表支架、传感器出线/格兰、黄色挡边压条。
- 未改 `reject_pusher` 动作；未新增材质（全部复用现有 `mat_*`）。

**验证**

- 活场景 **550 对象 / 513 mesh**；CHECKWEIGH islands **211**。
- `check_line001.py` @frame1：11 台 **floating 全 0**；
  跨设备相交 **8 处**（全部既有，无新增）。
- 预览 6 张：`preview/checkweigh_station_{3q,front,right,left,back,top}.png`。
- 脚本：`refine_checkweigh_station.py`（幂等，可复跑）、
  `render_checkweigh_station.py`（临时相机，渲染后恢复）。

**注意**：未保存 `.blend`、未导出 GLB、未重渲视频。
若用户不喜欢百叶窗/门板这类附加细节，可退回只保留倒角箱体、
顶盖/底法兰、导轨夹块等本体式细节。

---

### 0.17 CHECKWEIGH 剔除废料盒精细化（2026-11-01 第十二轮）

**对象确认**

- 用户红箭头指向检重秤地面废料盒：
  `CHECKWEIGH_001__painted_6f7780`（3 mm 壁开口盒，
  0.200×0.140×0.180，x3.48~3.68 / y-0.52~-0.38 / z0~0.18）；
  盒盖 `CHECKWEIGH_001__reject_lid`（铰链 y=-0.525、z0.181，
  f22~30 开、f52~60 关）。
- 不是 PACKER 气动箱，也不是 `DEMO_carton_*`。

**已做（活场景，未保存）**

- 删除重复盒盖 `DEMO_bin_lid` + `DEMO_bin_lid_root`：
  与 `reject_lid` 同位置，60~76 帧无产品仍开盖，属
  `animate_packaging.py` 遗留；保留 `reject_lid` 作为唯一可动盖。
- 新建 14 件 `CHECKWEIGH_001__detail_bin_*`：
  - 静态：4 根 12×12 mm 角柱、底橡胶包边、正面 2 根竖向加强筋、
    拉手安装座 ×2、正面压盖扳手 ×2、背面铰链座 ×2 +
    4 颗螺钉 + 铰链轴 ×2、背面旧黄标压框 + 4 颗螺钉；
  - 随盖（父级 `reject_lid`，用 f1 静止矩阵作 parent inverse）：
    盖板加强面板 + 4 颗螺钉、U 形拉手、盖内橡胶密封条。
- 未改盒体/盒盖网格、未改盒盖动画、未改剔除纸片轨迹；
  未动 `PRESS_001`。

**验证**

- 活场景 **562 对象 / 526 mesh**；CHECKWEIGH islands **249**。
- `check_line001.py` @frame1：11 台 **floating 全 0**；
  跨设备相交 **8 处**（全部既有，无新增）。
- 预览 6 张：
  `preview/reject_bin_{3q,front,back,open_3q,open_front,open_back}.png`。
- 脚本：`refine_checkweigh_reject_bin.py`（幂等；每次会再删一次
  `DEMO_bin_lid`）、`render_checkweigh_reject_bin.py`
  （临时相机，f1 闭盖 / f30 开盖，渲染后恢复）。

**注意**

- 未保存 `.blend`、未导出 GLB。
- 若重跑 `animate_packaging.py`，`DEMO_bin_lid` 会再次生成；
  随后再跑 `refine_checkweigh_reject_bin.py` 即可清掉。
- 盒盖 22~30 / 52~60 的动画仍在 `reject_lid` 物体上，
  新细节是它的子物体，随盖旋转。

---

### 0.18 TABLE_001 成品收料台精细化（2026-11-01 第十三轮）

**对象确认**

- 用户口径「最后这个架子」= **TABLE_001 成品收料台**
  （x7.05~8.62 / y-0.52~0.27 / z0~1.57），不是 SEALER、也不是 PACKER。
- 用户截图同向视图 = `preview/table_rack_front_low.png`；
  3/4 视图 `preview/table_rack_3q.png`。

**已做（活场景，未保存）**

- `TABLE_001__metal_c2c6cb` 原位重建：4 根 40×40 立柱 + 12 根 35×35 横梁，
  改为**四面 T 型槽铝挤压型材**（倒角 + 槽腔深色 `mat_1e2226`），
  端面三角化；顶部加黑色塑料端盖（`detail_tb_trim`）。
- `TABLE_001__metal_b5c2c6` 原位重建：4 组可调地脚（橡胶垫/钢底板/
  螺纹杆/凸台/锁母）、6 组折弯皮带托架（+橡胶耐磨垫）、2 条连续折边
  皮带导边（取代原 8 个方块）、端挡、状态灯立柱 + 圆形底座法兰。
  原中层/下层台板移出到独立对象。
- 新对象 `TABLE_001__detail_tb_decks`（新材质
  `mat_899095_0.25_0.55_1.00`）：下托板 / 中层存放板 =
  3 mm 折边托盘 + 30/40 mm 裙边 + 回边 + 加强筋 + 纵向压筋；
  中/顶层台板加面板螺钉。
- `TABLE_001__painted_e9eae7` 原位重建：
  - 顶层存放板 = 3 mm 折边托盘 + 30 mm 裙边 + 回边 + 2 道加强筋 + 压筋；
  - 控制箱 = 倒角箱体 + 14 mm 深门洞 + 内凹门板（2 mm 门缝 +
    深色背衬）+ 2 铰链 + 锁扣 + 按钮底板 + 屏幕边框 + 黄色铭牌 +
    电缆格兰；玻璃屏网格 **x −3 mm** 贴到新门板面。
- `TABLE_001__painted_e3b341` 删除 2 根旧方护栏；
  新对象 `detail_tb_guard_rail`（倒角 3.2 mm）+ 端部夹块 +
  圆形中部立柱（`detail_tb_rail_clamps`）。
- 紧固件：20 颗框架内六角螺栓（+深色六角窝）、12 颗托架/导边螺栓、
  8 颗护栏夹块螺栓、6 颗线管抱箍螺栓、台板铆钉/螺钉
  （`detail_tb_bolts` + `detail_tb_sockets`）；前下横梁铭牌
  （钢底板 + 深色衬，`detail_tb_nameplate` + `detail_tb_trim`）。
- 线缆：控制箱底格兰 → 沿左前腿 +x 侧下行 Ø16 线管（8 道波纹环）→
  地面法兰，3 个抱箍（`detail_tb_conduit` + `detail_tb_conduit_clamps`）。
- 未改 `belt.004`、状态灯、3 个按钮；玻璃屏仅 x −3 mm；
  未动 `PRESS_001`。

**验证**

- 活场景 **573 对象 / 537 个 mesh 对象 / 116 材质 / 65 DEMO / 7 灯**；
  TABLE 子物体 **25**（原 14 + 11 件 `TABLE_001__detail_tb_*`）。
- `check_line001.py` @frame1：11 台 **floating 全 0**；
  TABLE islands **320**、floating 0；跨设备相交仍 **8 处**（全部既有）。
- `PRESS_001__painted_2277cc` 仍 **280 顶点 / 184 面**。
- 预览 13 张：
  `preview/table_rack_{3q,3q_rear,front,front_low,front_hi,back,right,left,top,joint,door,belt,deck}.png`。
- 脚本：`refine_table_rack.py`（幂等；每次重建 11 件 detail + 4 个原对象网格）、
  `render_table_rack.py`（孤立视图、48 samples，渲染后恢复引擎/采样/相机/隐藏）。

**注意**

- 未保存 `.blend`、未导出 GLB、未重渲视频。
- 原网格备份在 `TB_ORIG_*` **数据块**（不进场景，fake user）：
  `metal_c2c6cb` / `metal_b5c2c6` / `rubber_1c1e20` /
  `painted_e9eae7` / `glass_0d1317`。
- 台板材质 `mat_899095_0.25_0.55_1.00` 是本轮新增的哑光不锈钢；
  纯 PBR 基础色、无贴图。导出前如前端要严格材质白名单，需确认第 116 号材质。
- 重跑 `refine_table_rack.py` 会再次删除旧护栏 island；不会重建
  `painted_e3b341` 里的警告牌/黄色端挡（保留原网格）。
- 自检临时切到帧 1；跑完必须恢复用户**当前**帧，**不要把帧号写死**。
  交接时（2026-11-01）实测用户已把播放头拖到 **78**（此前一度为 102），
  接手后先读 `scene.frame_current` 再操作。

### 0.19 SEALER_001 胶带封箱机精细化（2026-11-01 第十四轮）

**对象确认**

- 用户红圈 = **SEALER_001 胶带封箱机**（不是 PACKER）：
  x5.40~7.10 / y-0.522~0.029 / z0~1.199（`bound_box` z 1.224 是旋转胶带盘的 AABB）。
- 用户截图视角在 **-y 侧**：看到的是黄色方管、两卷胶带、黑色控制箱、
  白色后护板；红圈内没有 PACKER 本体。
- 本轮保留 `film_roll.001` / `DEMO_sealer_roll2` / `seal_head_1/2` /
  `status_light.009` 的名称、父级与动画。

**已做（活场景，未保存）**

- `SEALER_001__metal_c9ced2` 原位重建（2820 面）：
  - 两侧 **折弯 C 型钢侧梁**（腹板/上下翼/内唇/端封，取代 35×35 方管）；
  - 4 条 **40×40 腿** + 下框 25×25（含电机安装中横梁）+ 腿梁三角角撑；
  - 入口/出口过渡板 3 mm 折边（出口侧法兰止于 x7.095，避免与 TABLE 台板相交）；
  - 胶带门架：2 立柱 + 顶梁/下横梁/中横梁 + V 撑 + 两根 Ø12 轴/轴肩；
    每个压头一组 **T 形悬臂 + 两根 Ø8 前导轨**（y-0.285，避开胶带帘）；
  - 控制箱支架 + 斜撑；电机安装板 + 立式传动罩下支座；光电眼支架。
- `SEALER_001__metal_b5c2c6` 原位重建（6320 面）：
  10 根 Ø60 滚筒 + Ø14 贯穿轴 + 两侧轴承座/底脚/轴承盖/轴端。
- `SEALER_001__painted_6f7780`：中带端轮罩/张紧座/链罩端头。
- `SEALER_001__painted_e9eae7`：整幅后护板 = 3 mm 折边板 + 2 道压筋 +
  散热槽 + 检修门缝/拉手 + 线缆护圈。
- `SEALER_001__painted_e3b341`：删除 2 根 30×30 黄色方管，改为 **3 段折弯
  侧导向板**（上下回边 + 端部回边 + 入口喇叭口）；黑色胶条/调节槽由
  `detail_sl_guide_edges` 补齐。
- `SEALER_001__rubber_2e7350`：绿色中置平带改为 **环形带**（上跑/下跑/
  两端竖带/接头），上跑压在滚筒上；`rubber_1c1e20` = 4 个橡胶地脚垫。
- `SEALER_001__dark_2c3136` 控制箱箱体；`dark_16191c` = 电缆槽 +
  护栏警示牌底板 + 床下接线盒；`metal_c2c6cb` = 控制箱铭牌；
  `glass_d68910/1e8449/c0392b` 重定位为琥珀指示灯/绿色启动/红色停止。
- 新件 48 个 `SEALER_001__detail_sl_*`：
  - 地脚（螺纹杆/双锁母/钢底板，共 4 组，`detail_sl_feet`）；
  - 侧置链传动（10 个链轮 + 链环 + 轴端锁母，`detail_sl_chain`）+
    链罩 + 边梁端盖；
  - 床下电机（机身/风扇罩/减速箱/接线盒）、电机钢件（散热环/输出轴/
    皮带轮/铭牌/接地柱）、立式传动罩 + 散热槽；
  - 侧导向板 6 组滑槽支架 + 黑色手轮；前侧 Ø18 管护栏（z0.32~0.64）+
    夹块/端盖 + 警示牌；
  - 两个胶带盘：小法兰/轮毂/6 颗螺栓/快拆螺母（父级
    `film_roll.001` / `DEMO_sealer_roll2`，随盘旋转）；
  - 两个压头：开放框架侧板/导辊/橡胶压轮/刀口梳齿/弹簧臂/胶带尾 +
    侧板螺钉（父级 `seal_head_1/2`，随压头上下）；
  - 压头 **滑块 + 固定前导轨**：让压头在导轨上滑动，并把压头细节
    接地到门架（这是 floating=0 的关键）；
  - 光电眼/红色镜片/反光板/传感器线缆/抱箍；控制箱 → 电机的电缆槽/
    格兰/沿腿线缆；控制箱门板/门缝/铰链/锁扣/HMI 屏/急停/按钮圈；
  - 警示条/铭牌/流向箭头/白板文字；状态灯底座 + 护笼；约 30 颗螺栓。
- 未改 `PRESS_001`、未改 TABLE/PACKER 几何、未保存 `.blend`、未导出 GLB。

**验证（活场景，2026-11-01，OBJECT 模式；本轮自检在帧 238，交接复检在帧 6；
交接时用户正在拖播放头，帧号在变）**

- **580 对象 / 544 个 mesh 对象 / 116 材质 / 65 DEMO / 7 灯 / fps 12 /
  帧 1~360**；SEALER 子物体 48 件 detail。
- `check_line001.py` @frame238：11 台 **floating 全 0**；
  SEALER islands **590**、floating 0；跨设备相交 **8 处**（全部原有
  CONVEYOR/PRESS/VISION；本轮新增的 SEALER↔TABLE 9 个三角面已通过
  出口法兰止于 x7.095 清零）。
- 动画仍在：`film_roll.001` / `DEMO_sealer_roll2`（Y 轴整圈）、
  `seal_head_1`（166~266，下压 27 mm）、`seal_head_2`（176~276）。
  帧 172 压头下压预览 `preview/sealer_refined_head_down.png`。
- 预览 7 张：`preview/sealer_refined_{3q,front,side,head,top,back,head_down}.png`。
- 脚本：`refine_sealer.py`（幂等；先删全部 `SEALER_001__detail_*`，
  再原位重建 13 个原对象网格）、`render_sealer_refined.py`。
- 原网格备份为 `SL_ORIG_*` **数据块**（不进场景、fake user）。

**注意**

- 新 bbox：x 5.40~7.10（原 5.37~7.10，白角块删除后收窄 3 cm）、
  y -0.522~0.029（急停帽 -0.522）、z 0~1.199（T 形悬臂 1.199）。
  若前端按 `layout.json` 的旧 bbox 做相机/拾取，需要同步这 3 个数。
- 保留 `DEMO_sealer_band_*` 的 0.24 m 宽胶带帘与移动标记（演示用），
  没有改它们的动画；胶带盘/压头新增细节不与它们冲突。
- 压头由 **固定前导轨 + 随头滑块** 支撑，不要删 `metal_c9ced2` 里的
  两根 Ø8 导轨或压头 `detail_sl_head*_steel` 里的滑块，否则
  `check_line001` 会重新报 floating。
- 重跑 `refine_sealer.py` 会重建全部 13 个原对象网格并删/建 48 件 detail；
  不会动 `film_roll.001` / `DEMO_sealer_roll2` / `seal_head_1/2` 的动画。
- 自检未强制切帧；本轮在帧 238 检查并恢复，交接复检在帧 **6**。
  **交接时用户正在拖动播放头（读到过 6 / 129 / 238）**；
  接手后先读 `scene.frame_current`，不要写死任何帧号。

### 0.20 PACKER_001 立式包装机精细化（2026-11-01 第十五轮）

**对象确认**

- 用户红圈 = **PACKER_001 包装机本体**：玻璃罩 + 顶部下料漏斗 +
  内部成型锥 + 袋钳 + 右侧膜卷 + 双门机柜；不是 CHECKWEIGH。
  CHECKWEIGH 的白色 HMI 柜在红圈右侧、SEALER 在更左侧。
- 保留 `bag_jaw`（scale-y 1→0.3 咬合，2 条 fcurve）、`film_roll`
  （rotation-y 0→-25.13 rad，1 条）、`belt.003`、`feed_belt`、
  `status_light.008` 的名称/父级/动画。

**已做（活场景，未保存）**

- `metal_c9ced2` 重建（**4692 面**）：
  - 机柜：折边底座 + 4 组可调地脚 + 侧板/背板压筋 + 正面双玻璃门
    （门框/中梃/门缝/铰链×6/黑色拉手×2/门锁/踢脚百叶/铭牌）；
  - 玻璃罩：40×40 型材 4 柱 + 底框/顶框 + 端盖/角件/槽嵌条/底框密封条；
  - 正面玻璃门框 + 中横档；**镂空顶盖**（外框 + 2 横梁 + 折边裙 + 4 吊柱）；
  - 控制箱箱体/支架；膜卷双立柱（前柱柜顶、后柱落地 + 地脚板）+ 顶横梁；
  - 出料托板。
- `metal_b5c2c6` 重建（**4698 面**）：
  - 顶部漏斗：双壁锥壳 + 卷边 + 颈管 + 法兰 + 6 支耳；
  - 成型锥：Ø0.44→Ø0.18 双壁锥 + 锥口过渡环/加强圈 + 12 片导膜鳍片；
  - 观察窗上下法兰 + 4 根竖筋；漏斗支撑 40×40 柱/横臂/角撑/3 吊杆；
  - 3 根 Ø30 导辊 + 轴/轴承座/桥接臂；膜卷轴 + 端环 + 轴座；出料护栏。
- `glass_cfe0ea`：前后/两侧玻璃 + 双门玻璃 + 漏斗视镜片（10 islands）。
- `sight_d6e6ee`：Ø0.18 观察窗薄壁筒（48 边）。
- `bag_jaw__*`：两排各 9 齿 + 背板 + 导向滑块；封口刀（12 齿）；
  加热条压板；白色隔热垫。
- `film_roll__*`：Ø0.41 端盘×2 + 卷芯 + 轴 + Ø0.512 膜卷 + 8 卡扣。
- `belt.003` 带面重建；`plain_e8e6df` 折边导膜板；
  `painted_2a5fa8` 蓝电控箱（门/铰链/拉手/散热槽/格兰）；
  门把手/防尘帘；铭牌/横梁/黄标/控制箱屏幕。
- 新件 **43 个** `PACKER_001__detail_pk_*` 或 `bag_jaw__detail_pk_*`：
  踢脚百叶/侧背通风格栅、门缝、铰链、拉手底座、门锁、地脚、机柜螺栓、
  标签、型材端盖/角件/槽条/密封/螺栓、玻璃罩门铰链/把手/密封条、
  漏斗口内衬/法兰螺栓/视镜压环/U 形提手、导膜指/导膜板/法兰螺栓、
  观察窗卡箍、张力臂/导辊挡圈/快拆螺母、袋钳气缸/导向杆/加热条/螺钉、
  袋钳导杆支撑、出料端挡板/张紧、进料口框/导料板/密封条、
  控制箱屏幕框/按钮圈/灯座护笼/电缆格兰、顶盖拉手、玻璃压块、蓝箱五金。
- 删除遗留 `detail_former_flange` + 6 螺栓（Ø0.464 悬在 Ø0.18 观察窗
  中段，与结构不符）。

**验证（活场景，OBJECT 模式，2026-11-01）**

- **616 对象 / 580 mesh / 116 材质**；PACKER_001 组 131 个 mesh、
  43 件 detail_pk、合计 **32,334 面**（原约 2,500 面）。
- PACKER bbox **x3.50~5.40 / y-0.65~0.662 / z0~2.188**（与旧 bbox 一致，
  仅 z 上限从 2.192 降到 2.188；相邻 CHECKWEIGH/SEALER/TABLE/PRESS
  bbox 未变）。
- 新增 detail 体积搭接检查 **0 个悬空**；`bag_jaw` 2 条 fcurve、
  `film_roll` 1 条 fcurve 保留；`PRESS_001__painted_2277cc` 仍
  280 顶点 / 184 面。
- 预览 9 张：`preview/packer_refined_{3q_front,front,3q_back,side,
  overview,hopper,cabinet,former,jaw}.png`。
- 脚本：`refine_packer_former.py`（幂等；删全部 `*__detail_pk_*`
  与遗留 former 件，重建 18 个原对象网格）、`render_packer_refined.py`。
- 原网格备份为 `PK_ORIG_*` 数据块（不进场景、fake user）。

**注意**

- 顶盖为镂空框架，漏斗口从上方可见；4 根吊柱落在顶框上。
- 成型锥 Ø0.44 上口 + 过渡环，锥底 Ø0.18 接观察窗；12 鳍片绕锥面。
- 袋钳由 **固定导杆 + 底横梁** 连到成型筒下法兰与气缸支架；
  不要删 `detail_pk_jaw_support`，否则袋钳会失去支撑。
- 玻璃罩 +y 侧整块玻璃门（铰链在 x4.09、把手在 x4.95）；
  机柜 +y 侧双玻璃门（铰链在外侧、拉手靠中梃）。
- 重跑脚本会重建全部原对象网格并删/建 43 件 detail；
  不动 `bag_jaw`/`film_roll` 的动画。
- 渲染脚本会先取消播放并恢复帧；本轮自检时播放头在 234 附近。

### 0.21 PACKER 蓝色气动站落地 + 导管连接（2026-11-01 第十六轮）

**用户口径**：「把这个部分放回地上，跟之前一样用导管链接」。
红圈 = `PACKER_001__detail_pneu_*` 蓝色气动控制箱（第十轮细节），
基线 bbox x3.598~3.842 / y0.438~0.662 / z0.097~0.561，底部离地 **97 mm**。

**已做（活场景，未保存）**

- 42 件 `detail_pneu_*` 网格整体下移 **99 mm**，最低点落到 z=-0.002
  （与 `PACK_FLOOR` 顶面 z=0 搭接 2 mm）；对象变换/父级未动，只平移网格。
- 新增 3 件 `PACKER_001__detail_pneu2_*`：
  - `_air_hose`：Ø14 蓝色软管（mat_2a5fa8），从背部快插
    (3.72, 0.444, 0.228) 向下 → 贴地 z0.024 → 沿 +x → 从蓝电控箱底部
    (3.94, 0.35, 0.324) 穿板接入；
  - `_hose_fittings`：快插端 D 型接头 + 蓝箱底穿板锁母/卡套；
  - `_hose_clamps`：气动站背面、蓝箱底、地面各 1 个管夹。
- 未改气动站细节本身、未改任何动画、未动其他设备。

**验证（活场景，OBJECT 模式，2026-11-01）**

- **619 对象 / 583 mesh / 116 材质**；气动站新 bbox
  **x3.598~3.842 / y0.438~0.662 / z-0.002~0.462**。
- 软管与背部快插、蓝箱底均体积重叠；地面管夹与 `detail_pneu_body`
  体积重叠；3 个 pneu2 对象无悬空。
- `bag_jaw` 2 条 / `film_roll` 1 条 fcurve 未动；
  `PRESS_001__painted_2277cc` 仍 280 顶点 / 184 面。
- 预览 3 张：`preview/packer_air_ground_{3q,front,hose}.png`。
- 脚本：`ground_packer_air_station.py`（幂等）、
  `render_packer_air_station_ground.py`。

**注意**

- 落地通过平移网格数据实现；**重跑
  `refine_packer_air_station.py`（第十轮）会把气动站重新抬到 z0.097**，
  之后必须重跑 `ground_packer_air_station.py` 恢复落地与软管。
- 软管路径为现场布线近似：快插 → 贴地 → 蓝箱底穿板；
  若要求走机柜侧面，改脚本里的 `pts` 折线即可。
- 未保存 `.blend`、未导出 GLB、未重渲视频。

---

### 0.22 VISION 分拣台两处部件精细化（2026-11-01 第十七轮）

**用户口径**：「对这两个部件进行精细化建模，减少乐高感」。
截图两个红圈都在 `VISION_001` 分拣台（输送带 -y 侧），不是 PACKER。

**对象确认（活场景实测 world bbox）**

- 左圈（灰箱组）：
  - `VISION_001__painted_7d838a` x0.36~1.14 / y-1.36~-0.74 / z0~1.80
    （0.78×0.62 的板厚 20 mm 空心收料箱 + 两级台阶 + 立柱
    x0.84~1.10 / y-1.24~-0.86 / z0.99~1.66 + Γ 形悬臂
    x0.58~1.10 / y-1.26~-0.84 / z1.62~1.80）；
  - `VISION_001__painted_8c9298`（顶盖 + 台阶盖）、
    `VISION_001__metal_b5c2c62`（箱侧小件）。
- 右圈（白色双门工作台）：
  - `VISION_001__painted_8f9396`（两扇外贴门板 + 三面围板）、
    `VISION_001__metal_1e22262`（4 根立柱 + 上下框，40×30 深色）、
    `VISION_001__painted_e9eae72`（台面，**主台面顶面 z=0.91**）、
    `VISION_001__painted_c9cccb2` / `painted_7f8588`（30.4° 斜置屏，
    中心 1.97 / -1.06 / 1.22）、`painted_2f7d4f`（台面绿色元件）。

**已做（活场景，未保存；60 件，6290 面）**

新前缀 `VISION_001__detail_vs_*`，全部挂 `VISION_001`、带 `deviceCode`；
不改原网格、不改动画、不动 `PRESS_001`。

- 左箱（`detail_vs_box_*`）：
  - 正面 2 条竖压筋 + 1 条横压筋（凸 6 mm、嵌壁 8 mm）；
  - 凸框观察窗（4 条窗框 + 深色玻璃 + 4 颗六角螺钉）；
  - 三面踢脚 + 底部橡胶条；
  - 顶盖四边下垂折边（17 mm）+ 顶面分缝 + 4 个 L 形吊装耳；
  - 后壁落料口不锈钢折边（收到视觉舱前缘外，y≤-0.742）；
  - 台阶前缘包边 + 踏面 3 条防滑纹 + 侧面黄色标识；
  - 立柱四角向外 L 形角铁（20×20，向柱内嵌 2 mm）+ 四面根部垫板；
  - 立柱正面铭牌 + 黄色条、侧面 2 个线缆夹；
  - 悬臂端盖、两侧节点连接板、4 颗螺栓；
  - 悬臂下 U 形线槽 + Ø22 波纹管（悬臂 → 立柱侧）、末端传感器；
  - 两侧 U 形提手（Ø16 圆管，伸出 38 mm）；
  - 正面铭牌 + 黄色警示标。
- 右台（`detail_vs_bench_*`）：
  - 门缝深色底衬 + 凸面门板（内缩 5 mm，四周露 6 mm 深缝）；
  - 每扇门 1 道水平压槽、3 副铰链（共 6 副，含轴/柜侧叶片）；
  - 中央锁柱 + 2 个锁芯；
  - 2 个 U 形立式拉手（Ø18 圆管，伸出 26 mm，带底座）；
  - 三面踢脚 + 4 个可调地脚（底盘/螺杆/六角/锁母）；
  - 右侧散热百叶（深色凹槽 + 6 条叶片）；
  - 背部 2 个电缆格兰 + 2 根波纹管；
  - 台面前挡边 / 后挡水 / 下折边；
  - 斜屏深色屏面（内缩 10 mm）、品牌条 + 黄条、屏幕后盖、
    按钮站（急停红色蘑菇头 + 2 个绿钮 + 钥匙开关）、
    屏底 → 台面 → 背板格兰的线缆；
  - 右门铭牌 + 黄色条。

**验证（活场景，OBJECT 模式）**

- **679 对象 / 643 mesh / 116 材质**（原 619 / 583，+60 件）。
- 60 件全部 `parent=VISION_001`、`deviceCode=VISION_001`。
- 与视觉舱（`metal_b5c2c6` / `metal_1e2226` / `glass_cfe0ea` /
  `painted_b9bbb8`）、OUTFEED、CHECKWEIGH、PACKER 的三角面相交：
  **本轮新增 0 处**（BVHTree.overlap 逐一检查）。
- 场景相机恢复 `DEMO_CAMERA`，引擎恢复 CYCLES / 4096 采样 / 960×540；
  当前帧 190 未动。
- 预览 6 张：`preview/vision_box_{3q,front,left}.png`、
  `preview/vision_bench_{3q,front,right}.png`。
- 脚本：`refine_vision_station.py`（幂等；每次先删同前缀再重建）、
  `render_vision_station.py`（临时 EEVEE 出图，渲染后恢复）。

**注意**

- `painted_e9eae72` 的主台面只有 z0.88~0.91（另有一块
  z0.905~0.925 的屏座小台面），前挡边/后挡水已按 z0.905~0.938 调整；
  不要再按 bbox 顶部 z0.93 放件。
- 视觉舱前缘在 **y=-0.74**（`metal_b5c2c6` / `painted_b9bbb8`），
  箱体顶盖本身与它已有 20 mm 重叠（既有）；本轮折边/落料唇
  已收到 y≤-0.742，新增相交为 0。
- 斜屏玻璃必须用**不透明深色**（当前 `mat_16191c`）；
  换回 `mat_0d1317` 透明玻璃会透出后面浅灰屏板，正面看是一块白板。
- 未保存 `.blend`、未导出 GLB、未重渲视频。

---

### 0.23 FEEDER 吸头动画修正（2026-11-01 第十八轮）

**用户口径**

- 红圈 = `FEEDER_001` 吸头下端的**蓝色吸嘴**
  `suction_head__painted_2a5fa8`（世界 z0.834~0.866，Ø42 mm）；
- 「原来是只有活塞杆伸缩」「只有这部分需要伸缩」——
  吸头整组不应横向往返，只保留红圈这一段的上下伸缩。

**定位（视口投影实测，不是 VISION）**

- `suction_head` 空物体（父 `FEEDER_001`）loc **(-0.716, 0, 1.030)**；
- 子件：`painted_2a5fa8`（蓝吸嘴 z0.834~0.866）、`metal_c2c6cb`
  （z0.919~1.056，吸头本体）、`dark_2b3339`（顶板 z0.999~1.009）、
  `metal_d5d8dc`（z0.867~0.933）、`metal_8d9aa0`（z0.864~0.880）；
- 独立件：`DEMO_feeder_body`（固定缸体 z0.939~1.076）、
  `DEMO_feeder_cap`（z1.018~1.030）、`DEMO_feeder_rod`（活塞杆
  z0.866~0.939，靠 scale.z 伸缩）。

**改动（活场景，未保存）**

- 冻结 4 条 `location[0]`（x）曲线到 **-0.716**：
  - `suction_head`（原 x -0.990~-0.716 往返，1~288 帧）
  - `DEMO_feeder_body` / `DEMO_feeder_cap` / `DEMO_feeder_rod`（原同步横移）；
- 保留 `location[2]`（z）与 `scale[2]`（杆伸缩）：
  - `suction_head` z 0.947~1.050；`DEMO_feeder_rod` scale.z 0.053~0.156；
  - 蓝吸嘴世界 z **0.801~0.886（行程约 85 mm）**；
  - 采样：帧 20/40 下探、60 抬起、96 下探、140 后抬起、254 微下探。
- 上一个尝试（VISION 灰箱组 45 件 `detail_vx_*`）已按用户要求全部撤销：
  场景 `detail_vx` = **0**；脚本与预览备份在
  `%TEMP%\vision_vx_backup_20261101\`（不在仓库内）。

**回退**

- 改前已把 4 个 action 复制备份（fake user，users=1）：
  `suction_head动作_BAK_FEEDER_FIX`、
  `DEMO_feeder_body动作.002_BAK_FEEDER_FIX`、
  `DEMO_feeder_cap动作.002_BAK_FEEDER_FIX`、
  `DEMO_feeder_rod动作.002_BAK_FEEDER_FIX`。
  恢复横移：把对应对象的 `animation_data.action` 换回备份即可。

**验证**

- 采样帧 1/20/40/60/80/96/181/254/288：`suction_head.location.x` 恒 **-0.716**；
  吸嘴 z 仍随曲线变化（0.801~0.886）。
- 预览：`preview/feeder_fix_f040.png`（伸出）、
  `preview/feeder_fix_f181.png`（缩回）、
  `preview/feeder_head_restored.png`（吸头 5 件恢复可见）。
- 场景：**679 对象 / 643 mesh / 116 材质 / 65 DEMO**；帧恢复用户当前帧；
  引擎 CYCLES / 960×540 / `DEMO_CAMERA`；临时相机已删。
- 吸头 5 件 `hide_viewport=False / hide_render=False`（曾误隐藏，已恢复）。
- `carry_001`（`suction_head` 子级产品件）当前**可见**；历史设计为隐藏，
  导出前需确认（它可能与 `product_001_21` 重复）。

**注意**

- `.blend` 未保存（mtime 2026-10-31 23:30:43），本轮动画改动只在活场景。
- 未导出 GLB、未重渲视频、`PRESS_001` 未动。
- 备份 action 带 fake user，导出 GLB 前如不喜欢可删（不影响对象动画）。

### 0.24 FEEDER 吸头：缸体固定、只留杆伸缩（2026-11-01 第十九轮）

**用户口径**

- 截图红圈 X = 吸头上部**灰色缸体**，勾选在下方**金属杆/蓝色吸嘴**；
  原文：「此段动画伸缩只要下面那个金属杆伸缩，上面的部分不要运动」。

**根因**

- 第十八轮只冻结了 x 横移，`suction_head` 的 `location[2]` 仍在
  0.9475~1.050（行程 **102.5 mm**，逐帧 288 键）。`suction_head` 是
  `metal_c2c6cb`（缸体外壳 Ø70）、`dark_2b3339`（顶部垫圈）的父级，
  所以整个灰色缸体跟着上下跑；`DEMO_feeder_rod` 顶面恒 0.939，
  视觉上像"缸体变长又缩短"。

**改动（活场景，未保存）**

- 把 2 件缸体从 `suction_head` 改挂到 `FEEDER_001`，在**静止帧 1**
  保持世界变换（`matrix_world` 平移，`matrix_parent_inverse` 设单位阵）：
  - `suction_head__metal_c2c6cb` → loc (-0.716, 0, 1.05)，世界 z **0.939~1.076 恒定**
  - `suction_head__dark_2b3339` → loc (-0.716, 0, 1.05)，世界 z **1.019~1.029 恒定**
- 其余不动：`metal_d5d8dc`（细杆）/`metal_8d9aa0`（杆端接头）/
  `painted_2a5fa8`（蓝吸嘴）仍是 `suction_head` 子级，随 z 曲线伸缩；
  `DEMO_feeder_rod` 的 scale.z、`carry_001`（产品件）保持原样。
- 动作曲线**未改**，4 个 `*_BAK_FEEDER_FIX` 备份仍有效。

**验证（live 采样，世界 z）**

| 对象 | f1 | f40 | f96 | f181 |
|---|---|---|---|---|
| `metal_c2c6cb` | 0.939~1.076 | 0.939~1.076 | 0.939~1.076 | 0.939~1.076 |
| `dark_2b3339` | 1.019~1.029 | 1.019~1.029 | 1.019~1.029 | 1.019~1.029 |
| `DEMO_feeder_rod` | 0.886~0.939 | 0.833~0.939 | 0.846~0.939 | 0.886~0.939 |
| `painted_2a5fa8` | 0.854~0.886 | 0.801~0.833 | 0.815~0.846 | 0.854~0.886 |

- 吸嘴顶面 − 杆底面间隙 = **0.0000 m**（帧 1/20/40/60/80/96/140/181/254/288/360 全为 0），
  杆端始终贴着吸嘴，无穿模、无脱开。
- 预览 8 张：`preview/feeder_upper_static_front_f{001,040,096,181}.png`、
  `preview/feeder_upper_static_3q_f{001,040,096,181}.png`
  （front f001 与 f040 的缸体顶/底像素位置一致，只有杆与吸嘴下探）。
- 场景仍 **679 对象**；帧恢复用户当前帧 257；引擎/分辨率/相机未动；
  临时相机已删。

**脚本**

- `models/scripts/fix_feeder_upper_static.py`（幂等：已在 `FEEDER_001`
  下则 skip；末尾打印 f1/f40/f96/f181 的 z 校验）
- `models/scripts/render_feeder_upper_static.py`（临时 EEVEE 48 采样，
  渲染后恢复引擎/采样/相机/分辨率/帧）

**回退**

```python
for nm in ("suction_head__metal_c2c6cb", "suction_head__dark_2b3339"):
    o = bpy.data.objects[nm]
    o.parent = bpy.data.objects["suction_head"]
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.location = (0.0, 0.0, 0.0)
```

**注意**

- 缸体 `metal_c2c6cb`（Ø70）与第十轮补丁件 `DEMO_feeder_body`
  （Ø70，z 0.939~1.076）几何几乎重合，圆柱面有轻微穿插条纹；
  这是既有状态（第十八轮之前静止帧就重合），本轮未新增。
  若导出/验收要去掉重影，可隐藏其中一件（需用户裁决）。
- `suction_head` 现在只剩 3 件 mesh + `carry_001` 子级；
  后续脚本若按"5 件子级"找吸头会少 2 件。
- 未保存 `.blend`、未导出 GLB、未重渲视频、`PRESS_001` 未动。

### 0.25 CHECKWEIGH 剔除推杆精细化（2026-11-01 第二十轮）

**现场变化**

- 用户已把活场景另存为 **`D:\blender-workspace\工厂传送带2.blend`**
  （上一轮文档里的 `工厂传送带1.blend` 作废；§0.24 的 FEEDER 父子改动
  在新文件里仍在，已复核）。
- 对象 **679 → 707**（+28），mesh 643 → 671，DEMO/材质/灯/fps 不变。

**用户口径**

- 红圈 = 检重秤出口、PACKER 滑道旁的蓝色小推板机构：
  「把这个部件进行精细化建模，减少乐高感」。
- 视口投影 + 近景渲染确认目标为 `reject_pusher` 组
  （空物体 (3.58, -0.05, 0.7305)，绕 z 转 180°）。

**原状（4 件，共 126 面）**

| 对象 | 尺寸 | 面 |
|---|---|---|
| `reject_pusher__painted_2a5fa8` 蓝推板 | 70×93×40 mm 实心块 | 20 |
| `reject_pusher__painted_6f7780` 灰方块 | 90×80×100 mm | 26 |
| `DEMO_pusher_rod` 蓝方杆 | 20×135×30 mm | 6 |
| `detail_cw_pusher_rubber` 黑胶垫 | 78×10×84 mm（挂父级，不随推板） | 54 |

**改动（活场景，未保存）**

- 推板重建为 **70×12×44 圆角板**（bevel 3 mm）+ 背面 2 条加强筋 +
  Ø30 杆座；正面 4 颗沉头螺丝（独立件 `push_plate_bolts`，随推板）；
  对象名与 `location[1]` 动画（0→0.17，帧 31~36 推出）**未变**。
- 橡胶垫改为 **66×3×36**，父级从 `reject_pusher` 改挂到推板
  （原来推出时胶垫不跟随，是脱开的）。
- 灰方块 → **Ø32×80 推杆导向座** + 压盖法兰 + 2 颗锁紧螺栓。
- `DEMO_pusher_rod` **隐藏**（被 Ø14 不锈钢杆 `push_rod` 替代；
  DEMO_ 件本就不导出）。
- 新增 **28 件** `CHECKWEIGH_001__detail_cw_push_*`，共 800 面：
  Ø32×120 气缸筒（y 0~0.12，z 0.765）、前后端盖、端盖螺栓、
  导向套/防尘圈、2 快插接头、2 根蓝色气管（贴缸顶走线接到阀顶）、
  2 磁性开关 + 灯、40×40 方管立柱（z 0.006~0.696，y 0.16）、
  100×100 地脚 + 4 地脚螺栓、70 法兰、立板 + 筋、4 后盖螺栓、
  电磁阀体/线圈/2 消声器/电缆（贴立柱 -x 面）、黄色铭牌。

**验证**

| 项 | 值 |
|---|---|
| 新增件 | 28 件 / 800 面，全部带 `deviceCode=CHECKWEIGH_001` |
| 推板 | 世界 y -0.148~-0.136（前表面保持 -0.148）；推出 y -0.318~-0.294（帧 31） |
| 杆 | Ø14，静止 y -0.136~0.020；推出后 y -0.221~-0.065 |
| 与设备件 bbox 相交 | 仅 4 处 ≤14 mm（杆/推板螺丝与机架 bbox 的保守重叠，实体不穿） |
| 与 PACKER 玻璃 | 无（阀组已移到立柱 -x 面，全部 x < 3.61） |
| 场景 | 707 对象 / 671 mesh / 65 DEMO / 116 材质 / 7 灯；引擎 CYCLES 4096、960×540、`DEMO_CAMERA`、帧恢复；临时相机已删 |
| PRESS | 280 顶点 / 184 面，未动 |

- 预览 6 张：`preview/checkweigh_pusher_{front,left,3q}_f{001,031}.png`
  （f001 缩回、f031 推出）。
- 脚本：`refine_checkweigh_pusher.py`（幂等，先删 `push_*` 再重建）、
  `render_checkweigh_pusher.py`。

**已知遗留（既有，本轮未改）**

- 推板在帧 31~36 推出时，y 扫过 -0.318~-0.294，与
  `PACKER_001__fix_feed_slide`（y -0.22~-0.15、z 0.751~0.773）
  在 z 上重叠 —— 演示动画里推板/杆会穿过滑道台面。
  这是第十八轮之前就有的布局冲突；要修需改行程方向/滑道高度，待裁决。
- 该机构离 PACKER 玻璃只有约 2 mm（x 3.61 vs 3.612），不要再往 +x
  加件。

### 0.26 CHECKWEIGH 蓝管接线 + 黑斜杆穿模修复（2026-11-01 第二十一轮）

**用户口径**

- 两张红圈：「这两根线一个没接上一个穿模，优化结束后交接」。
- 指认方式：红圈 1 的弯管没有接到任何东西；红圈 2 的黑斜杆插进绿带。

**定位（视口投影 + 逐个隐藏渲染比对，不是靠猜）**

- 蓝管 = `CHECKWEIGH_001__painted_2a5fa8`（两个岛：管身 32 顶点 +
  塔顶 30 mm 小方块）。管身从 (3.43, -0.33, 0.995) 下弯到
  **(3.58, -0.36, 0.775) 后断开**，末端悬空。
- 黑斜杆 = `CHECKWEIGH_001__dark_16191c` 的 **island0**（32 顶点）：
  低端 (3.11, -0.20, 0.713) → 高端 (3.35, -0.36, 1.0)。
  低端 y=-0.20 正在带子中心，z=0.713 低于带面 0.749 → 穿模。
- 隐藏 `dark_16191c` 重渲后黑线消失，确认归属（`dark_16191c` 另有
  1 个塔顶小件、1 根塔后竖柱，均未动）。

**改动（活场景，未保存）**

- 新增 3 件 `CHECKWEIGH_001__detail_cw_hose_*`（对象 707 → 710）：
  - `hose_tail`：Ø14 蓝管，管口 (3.578,-0.360,0.777) → 下折
    (3.556,-0.360,0.756) → 平接到塔座顶面 (3.462,-0.360,0.750)；
  - `hose_fitting`：Ø21 六角 + Ø15 管嘴，贴塔座侧面 (3.452~3.470)；
  - `hose_clamp`：Ø18 管夹卡在水平段 (3.520)。
- 黑斜杆只平移低端 **8 个顶点**：y −0.115、z +0.038 →
  低端落到侧梁 (y≈-0.32, z≈0.756)，其余顶点不动。

**验证**

| 项 | 结果 |
|---|---|
| 黑杆顶点落在「带内 + 低于带面」 | **0 个**（修前 8 个） |
| 蓝管低端中心 ↔ 尾段起点 | (3.58,-0.36,0.78) ↔ 尾段 x 3.4615~3.583：对接 |
| 场景 | 710 对象 / 674 mesh / 65 DEMO / 116 材质 / 7 灯；CYCLES 4096、960×540、`DEMO_CAMERA`、用户帧恢复；临时相机已删 |
| PRESS | 280 顶点 / 184 面，未动 |

- 预览 3 张：`preview/checkweigh_hose_fix_{front,3q,close}.png`。
- 脚本：`fix_checkweigh_hose_mount.py`（幂等）、`render_checkweigh_hose_fix.py`。

**注意**

- 黑杆低端现在压在侧梁顶面，属于「搭接」而非穿模；若要它完全离开
  侧梁，需要改原模型角度（未做，用户只要求不穿带）。
- `dark_16191c` 还有一根塔后竖柱（island2，z 0.252~0.903）底部悬空
  0.245 m；本轮未动，若用户指下一处再处理。

### 0.27 CHECKWEIGH→PACKER 滑板覆盖带面（2026-11-01 第二十二轮）

**用户口径**

- 红圈：「将这段也覆盖上传送带」。
- 红圈内是 CHECKWEIGH 带末与 PACKER 进料带之间的
  `PACKER_001__fix_feed_slide`（灰白 3 mm 滑板，
  x3.5002~3.8448、y -0.22~-0.15、板顶 z0.7535→0.7735，
  两侧黄色短导板 y=-0.220/-0.150），表面没有带面。
- 定位方式：视口相机位姿反推 + 候选对象 bbox 投影，
  红圈像素矩形与滑板/两端带吻合（HMI 底座法兰在红圈右后方，
  不是本段带面）。

**改动（活场景，未保存）**

- 新增 `PACKER_001__fix_feed_belt`（对象 710 → 711）：
  - 绿色带面，材质 `mat_2e7350_0.00_0.78_1.00`（同两端带面）；
  - x3.50~3.845，y -0.2165~-0.1535（黄导板内侧之间，63 mm 宽），
    带顶 z0.7565→0.7765（跟随滑板坡度）；
  - 带底嵌入滑板顶 0.2 mm（避免共面 z-fighting），厚度 3 mm；
  - 父级 `PACKER_001`，`deviceCode=PACKER_001`，8 顶点。
- 保留滑板与黄导板（滑板仍是结构件/铭牌路径的支撑面）。
- `DEMO_part_1` 的 z 首键 0.753 → 0.757（+4 mm），
  避免演示铭牌从带面里穿出；其余关键帧与曲线不动。

**验证**

| 项 | 结果 |
|---|---|
| 新带面 bbox | (3.5000,-0.2165,0.7533) ~ (3.8450,-0.1535,0.7765) |
| 与滑板 | 带底贴板顶（嵌入 0.2 mm），板 3.5002~3.8448 / 0.7505~0.7735 |
| 与 `belt.002` | 尾 x3.51、顶 0.7505；带面左端 x3.50，搭接 10 mm |
| 与 `feed_belt` | 起 x3.8397、顶 0.7665；带面右端 x3.845，搭接 5 mm |
| `DEMO_part_1` 可见帧间隙 | 滑道段 scale≤0.05 的帧无穿模；首键抬高后最小间隙 -2.4 mm 仅在 scale=0 帧 |
| 场景 | **711 对象 / 675 mesh / 65 DEMO / 116 材质 / 7 灯**；帧恢复 |
| PRESS | 未动 |

- 预览 3 张：`preview/transfer_cover_{user,top,close}.png`
  （`user` = 复刻用户视口相机）。
- 脚本：`cover_checkweigh_transfer_belt.py`（幂等）、
  `render_transfer_cover.py`、`verify_transfer_cover.py`、
  `fix_part1_slide_clearance.py`（幂等）。

**注意**

- 带面宽度受两条黄导板限制只有 63 mm，比两端带窄
  （`belt.002` 140 mm、`feed_belt` 100 mm）；若要做成同宽带面，
  需先改滑板/导板几何（本轮未动）。
- 两端仍有台阶：左端带面顶 0.7565 vs `belt.002` 0.7505（+6 mm），
  右端 0.7765 vs `feed_belt` 0.7665（+10 mm），源自原滑板抬高。
- 未保存 `.blend`、未导出 GLB、未重渲视频。

### 0.28 被剔除纸片并入工件流 + 整队放慢（2026-11-01 第二十三轮）

**用户口径**

- 「动画中被剔除的纸片要是工件流里的其中之一，你可以把纸片移动的
  整体速度调慢一点，让我看到他被剔除推到盒子的动画」。

**原状**

- 12 件队列（`DEMO_checkweigh_part/feed_part/line_part`，y=-0.20，
  周期 120 帧，x0.66→3.80，间距 0.262 m）；
- 被剔除件是额外一张 `DEMO_reject_part`，走 y=-0.168（偏离队列 32 mm），
  从 x2.86 凭空出现，f28 到 x3.63 被推下；
- 推板 f31 伸出、盒盖 f30 全开、件 f48 落底（共 20 帧，12 fps 下 ~1.7 s）。

**改动（活场景，未保存）**

- 删除 `DEMO_reject_part`（对象 711→710、mesh 675→674、DEMO 65→64）；
- 队列周期 **120 → 180 帧**（速度 0.0262 → 0.01744 m/帧，慢 1/3），
  保持 12 件、间距 0.262 m、车道 y=-0.20；
- 由队列第 12 件 `DEMO_line_part_3` 在 **f≈27.3 到 x3.63** 被推下，
  此后不再回队列，落在盒底 (3.63,-0.45,0.004) 停留到 360 帧；
- 推板：f30 起伸出、f36 到位（世界 y -0.22）、f42 保持、f52 回位；
- 回收盒盖：f20 开、f32 全开、f66 保持、f76 关；
- 件被推 f30~36（y -0.20→-0.333，z 保持滑道面 0.7665→0.767），
  落盒 f36~66（y→-0.45，z→0.004），比原 20 帧放慢到 30 帧。

**验证**

| 项 | 结果 |
|---|---|
| 队列速度 | 0.01744 m/帧（180 帧走 3.14 m），件间距 0.262 m |
| f22 交接 | `DEMO_checkweigh_part_0` x0.66、scale 0，f23 起可见 |
| f27.3 | `DEMO_line_part_3` x3.626、y-0.20、z0.766（在带面上） |
| f36 | 件 y-0.333 / z0.767；推板世界 y-0.22（到位）；盒盖 90° |
| f66 | 件 (3.63,-0.45,0.004) 盒底；推板已回；盒盖仍开 |
| 场景 | **710 对象 / 674 mesh / 64 DEMO / 116 材质 / 7 灯**；帧恢复 |
| PRESS | 未动 |

- 预览 6 张：`preview/reject_inline_f{027,033,040,055,066,090}.png`（近景）、
  `preview/reject_user_f{027,033,040,055,066,090}.png`（用户视口位姿）。
- 脚本：`retime_queue_inline_reject.py`（幂等）、`verify_inline_reject.py`、
  `render_inline_reject.py`。

**注意**

- 360 帧内只剔除一次（f27）；f207 前后另一件会经过 x3.63，但本轮不再触发
  推杆/盒盖（一次演示）。若要每周期都剔除，需要多件轮流或循环，待裁决。
- 剔除件落盒后不再回队列，队列在该相位少一件（12→11 循环）。
- 推板推出仍会穿 `PACKER_001__fix_feed_slide` 台面（既有冲突，未改）。
- 未保存 `.blend`、未导出 GLB、未重渲视频。

### 0.29 演示包装袋精细化（2026-11-01 第二十四轮）

**用户口径**

- 「对此工件进行精细化建模，减少乐高感」；截图两处红圈分别指向
  `DEMO_bag_0`（x5.315，CHECKWEIGH 出口）与 `DEMO_bag_1`
  （x4.55，PACKER 玻璃舱内被 `bag_jaw` 夹持）。

**原状**

- 两个袋子主体都是 **8 顶点 / 5 面** 的纯长方体（0.070 × 0.030 × 0.180 m），
  单槽 `mat_e9eae7`；子件 `DEMO_bag_label(_back)_0/1`、
  `DEMO_bag_seam_0/1`、`DEMO_bag_top_seam_0/1` 也都是 8 顶点薄片；
- 无圆角、无袋口、无折痕；f159 时 `DEMO_bag_1` 的 scale.y=0.2
  （压扁装填阶段），看起来像一张白片。

**改动（活场景，未保存）**

- **主袋身**（`DEMO_bag_0/1`）：17 层圆角轮廓沿 z 拉伸，每层 18 点
  （圆角矩形 + 左右侧中点），圆角 R 1.6~5.9 mm；
  底部收窄 0.0635 × 0.017、中部最鼓 0.070 × 0.0310、
  顶部收口 0.070 × 0.0085；z=-0.033 / +0.033 处厚度 +0.6 mm，
  形成两道横向折痕；底部封闭，顶部做 **2.4 mm 深袋口凹槽**；
  **342 顶点 / 326 面**，面平滑（袋口内壁/中央缝 flat）。
- **袋口**：顶面外圈 → A 圈（z 0.0884）→ B 圈（z 0.0860，
  0.0696 × 0.0018）；A→B 内壁与中央缝用 `mat_16191c`（材质槽 1），
  未封口时俯视可见深色袋口。顶封条底面 z 0.0854 **盖住**凹槽底 0.0860。
- **标签**：白底圆角卡片 0.052 × 0.042 × 0.0026 + 蓝色圆角面片
  0.0476 × 0.0376 × 0.0011（白边 1.2 mm）；材质槽
  `[mat_2a5fa8, mat_e9eae7]`，**72 顶点 / 40 面**；前后两片分别朝 ±y。
- **底封 / 顶封**：端部圆角 R2.6 mm + 上下压纹（节距 6 mm、深 0.28 mm）
  锯齿边；**108 顶点 / 106 面**；材质由 `mat_16191c` 换成
  **新增** `mat_cfd1c7_0.05_0.55_1.00`（浅灰白压合带）。
- 新增 1 个材质（116 → **117**）；对象数不变（710）。

**不动**

- 对象名、父子关系、对象变换（location/rotation/scale）、全部动画关键帧
  （location 3 + scale 3 通道，bag 各 56 键；top_seam 的 scale.x 0.001→1
  封口动画保留）、DEMO 数量 64、`PRESS_001`。

**验证**

| 项 | 结果 |
|---|---|
| 场景 | **710 对象 / 674 mesh / 64 DEMO / 117 材质 / 7 灯** |
| 动画 | bag 关键帧 56 不变；f159 bag_1 scale.y=0.2；f200 bag_0 top_seam scale.x=1 |
| 网格 | 主体 342 v / 326 f；非流形 0；退化面 0；有向体积 +3.264e-4 m³ |
| 外廓 | bag_0 x5.2804~5.3504 / y-0.2155~-0.1845 / z0.75~0.93（y 每侧 +0.5 mm） |
| 材质槽 | 主体 `[mat_e9eae7, mat_16191c]`；标签 `[mat_2a5fa8, mat_e9eae7]`；封边 `[mat_cfd1c7]` |
| 封口覆盖 | 顶封条 z 0.0854~0.0926，袋口凹槽底 0.0860 → 完全覆盖 |
| PRESS | 未动 |
| 帧 | 渲染后恢复 159 |

- 预览 6 张：`preview/bag_refine_{close,three_quarter,top,bag1_grown,sealed_top,context}.png`
  （`context` = 复刻用户视口相机）。
- 脚本：`refine_demo_bags.py`（幂等）、`render_demo_bags.py`。

**注意**

- **材质索引坑**：`me.materials.clear()` 会把已有面的 `material_index` 归零；
  必须先建好材质槽、再 `bm.to_mesh(me)`，否则袋口/标签的第二材质全部丢失。
- 袋身正面没有贴图（前端契约），细节全靠几何 + 第二材质槽。
- 新增材质 `mat_cfd1c7_0.05_0.55_1.00` 需前端确认（导出前清理清单 §7）。
- `DEMO_bag_1` 在 f159 是压扁状态（scale.y=0.2），属动画过程，不是模型问题。
- 未保存 `.blend`、未导出 GLB、未重渲视频。

### 0.30 FEEDER 吸头取放横移恢复（2026-11-01 第二十五轮）

**用户口径**

- 截图红字「取」指向料仓柱（世界 x≈-0.99，柱口顶面 z0.8445），
  「放」指向带面（x=-0.7158，带面 z0.750）；
- 要求：「动画改一下」——吸头要真的从料仓取件、移到带上放下。

**根因**

- 第十八轮（§0.23）把 4 条 `location[0]` 冻结在 **-0.716**，吸头只剩竖直下探，
  看起来只在带端反复点头；
- 原始横移曲线仍在 4 个备份 action（`*_BAK_FEEDER_FIX`）里：
  x **-0.990 ~ -0.7158**，72 帧一循环，相位与 `location[2]` 的两个下探对齐
  （f17~21 在料仓取料，f38~47 在带面放料）。

**改动（活场景，未保存）**

- 从 `suction_head动作_BAK_FEEDER_FIX` 把 `location[0]` 键值写回：
  `suction_head`（288 键）、`DEMO_feeder_body` / `DEMO_feeder_cap` /
  `DEMO_feeder_rod`（各 288/360 键，289~360 保持 -0.7158）；
- 第十九轮改挂到 `FEEDER_001` 的两件缸体
  `suction_head__metal_c2c6cb`、`suction_head__dark_2b3339`
  **补 `location[0]` 曲线**（1~288 帧 + 360 保持键），横移同步；
  **z 仍恒 1.05**，保留「缸体不随下探上下跑」的第十九轮结论；
- 未改任何 z / scale / 可见性关键帧；`carry_001` 原有
  f21 显示 → f46 隐藏的曲线正好对应「取 → 放」。

**验证（live 采样）**

| 帧 | 吸头 x | 吸头 z | 说明 |
|---|---|---|---|
| f1 | -0.7158 | 1.0500 | 带端静止 |
| f17 | -0.9900 | 1.0191 | 到料仓，开始下探 |
| f21 | -0.9900 | 0.9916 | 取料下探到底 |
| f30 | -0.8824 | 1.0500 | 带件横移 |
| f43 / f47 | -0.7158 | 0.9475 | 放料下探到底 |
| f85 / f160 / f233 | -0.9900 | — | 第 2/3/4 周期同相位 |

- `suction_head__metal_c2c6cb` 世界 z 恒 **0.939~1.076**；
  `DEMO_feeder_rod` 顶面 0.939 = 缸体底，缝 **0.0000 m**（全程）。
- `carry_001`：f21 在料仓内 x-1.015~-0.965 / z0.795~0.796（升降台顶面 0.798）；
  f43 在带面 x-0.741~-0.691 / z0.750~0.752。
- 场景 **710 对象 / 674 mesh / 64 DEMO / 117 材质 / 7 灯**；
  action 数 146（新增 2 条缸体横移 action）；帧恢复 **140**；
  `PRESS_001` 未动。
- 预览 8 张：`preview/feeder_pick_place_{front,3q}_f{017,021,030,043}.png`。
- 脚本：`restore_feeder_pick_place.py`（幂等）、`render_feeder_pick_place.py`。

**补充（同日，用户追加口径）**

- 「横移过程中不要撞到那根柱子上，可以把它删掉，单根承重」——
  红圈 = 龙门架内侧立柱（`FEEDER_001__metal_c2c6cb` 内，
  外廓 x **-0.860~-0.820**、y ±0.020、z **0.553~1.050**，40×40 方管）；
  吸头缸体 Ø70 在横移时正好扫过它。
- 已从该合并网格里删除此柱（按连通岛 + 端盖三角面两遍删）：
  **1248 v / 700 f → 1128 v / 624 f**（-120 v / -76 f），无孤立顶点；
  z0.553 台面在柱脚处仍有 6 个水平面，台面完整。
- 保留外侧立柱 x **-1.120~-1.080**（40 面完整），
  吸头扫掠最小 x=-1.025，到该柱留 **55 mm** 间隙；
  台面下方 x≈-0.80 的下支腿未动（z 0.045~0.545，在吸头行程以下）。
- 脚本：`remove_feeder_inner_post.py`（幂等：区域内 0 面时跳过）。
- 结构上横梁右段现在是悬臂（用户明确「单根承重」）；对象数仍 710。

**注意**

- 取料点沿用原始设计：吸头要下探进料仓（仓口 z0.8445），
  产品件在仓内 z≈0.795；与升降台顶面 0.798 有 2~3 mm 沉入（既有，被仓壁遮挡）。
- 放料点 x=-0.7158 与 `pulley_idle` 罩在 x 上重叠（既有）；落料后 4 帧隐藏。
- 两件缸体横移末段顶面会扫过机架横梁/固定支架（既有结构关系，未改几何）。
- `suction_head__metal_c2c6cb` 与 `DEMO_feeder_body` 仍几何重合（既有重影，未动）。
- 未保存 `.blend`、未导出 GLB、未重渲视频。

---

### 0.31 FEEDER 底座柜体精细化（2026-11-01 第二十六轮）

**用户口径**

- 红圈 = 取料机（`FEEDER_001`）下方柜体；「精细化建模，减少乐高感」。

**原状**

- 柜体由 `FEEDER_001__metal_c2c6cb` 内的 4 根 40×40 方柱 +
  顶/底框（x -1.200~-0.780、y ±0.130、z 0.045~0.553）构成，
  另挂一块 `FEEDER_001__painted_d4d8da` 8 mm 平板（168 v / 80 f）；
- 全部直角、无门缝/铰链/把手/锁，视觉像积木。

**改动（活场景，未保存）**

- 备份原网格（不挂对象、不参与渲染/导出，fake user）：
  `FEEDER_CABINET_BACKUP_metal`（1128 v）、
  `FEEDER_CABINET_BACKUP_painted`（168 v）。
- 从 `FEEDER_001__metal_c2c6cb` 删除柜体卷内全部连通岛：
  **1128 v / 624 f → 492 v / 246 f**（-636 v），只留龙门架（z 0.553~1.07）；
  龙门立柱 40×40 底面（z=0.553、dx/dy≤0.05）按例外保留。
- 删除 `FEEDER_001__painted_d4d8da` 对象（数据块已备份）。
- 新增 7 个对象（父级 `FEEDER_001`，全部带 `deviceCode`）：
  `cabinet_panel`（512 v/514 f）、`cabinet_frame`（264/234）、
  `cabinet_dark`（168/116）、`cabinet_plinth`（56/54）、
  `cabinet_steel`（304/218）、`cabinet_plate`（56/54）、
  `cabinet_badge`（8/6），合计 **1368 v / 1196 f**。
- 复用 6 种已有材质（d4d8da / c2c6cb / 1c1e20 / 2b3339 / 8d9aa0 / 9aa2a8 / 2277cc），
  **材质数仍 117，无新增材质**；对象 710 → **716**（-1 painted +7 新）。

**几何（世界坐标）**

| 部件 | 范围 / 细节 |
|---|---|
| 主体 | x -1.198~-0.782、y ±0.128、z 0.092~0.5445，全边 R2.5 圆角 |
| 门扇 | x -1.185~-0.797、y 0.128~0.134、z 0.105~0.533 |
| 门芯 | 外凸 4 mm（y 0.134~0.138），x -1.171~-0.811、z 0.123~0.515 |
| 门缝 | 四周 2~3 mm，深色背板 y 0.1265~0.1285 露出 |
| 铰链 | 2 套（z 0.110~0.180 / 0.460~0.530），座 + Ø10 轴 |
| 把手 | 门右（x -0.822），Ø18 竖杆，两端支架，离门面 22 mm |
| 锁 | 方形锁座 44×46 mm + Ø20 锁芯 + 钥匙槽，z 0.341 |
| 铭牌 | x -1.168~-1.080、z 0.124~0.156，蓝条 + 4 铆钉 |
| 侧百叶 | +x 面 6 条（z 0.180~0.385），开口 + 遮檐 |
| 顶盖 | 外伸 6 mm（x -1.206~-0.774、y ±0.136、z 0.545~0.5532），四边折边 |
| 包边 | 四角 12 mm 竖包边，外凸 2~4 mm |
| 踢脚 | 内缩深灰（x -1.188~-0.792、y ±0.118、z 0.045~0.0915） |

**验证**

- 射线从 -x 侧（y 0/0.10，z 0.30/0.40）打柜体，首命中均为 `cabinet_panel`，
  无其他对象穿入；柜体区域相交对象仅自身 + 调平脚 + 橡胶垫。
- 按连通岛重算法线后：panel/frame/dark/plinth **inward = 0**；
  steel 有 10 个圆柱端盖计入（端盖法线统计偏差，外观无异常）。
- 踢脚底 z0.045 = 调平脚顶面 0.045；顶盖顶 0.5532 覆盖龙门立柱底 0.553。
- 场景 **716 对象 / 1683 mesh / 117 材质 / 146 action / 帧 228**；
  `PRESS_001__painted_2277cc` 仍 280 v / 184 f，未动。
- 幂等：脚本连续运行两次，输出完全一致（strip 0 v）。
- 只读自检 `check_line001.py`（帧 1，2026-11-01）：
  **FEEDER islands 74 / floating 35**，全部是 `cabinet_*` 装饰小件
  （铰链座/轴、百叶开口条/遮檐、把手支架、拼缝条），
  按「端面贴合不算连接」被判浮动；其余既有：
  VISION 7 / CHECKWEIGH 7 / PACKER 68；**total 117**；
  跨设备三角面相交仍 **8 处**（全部既有）。
  本行数据在用户原帧 145 下跑，跑完已恢复。
- 预览 4 张：`preview/feeder_cabinet_{front,3q,side,close}.png`。
- 脚本：`refine_feeder_cabinet.py`（幂等）、`render_feeder_cabinet.py`。

**二次修复（同日，用户截图反馈）**

- 用户圈出柜体 +x 侧面一块「缺失」，以及左下/右下角脚。
- 实测：`cabinet_panel` 主体 **+x 侧面面积为 0**（被压成退化面），
  `cabinet_panel` 共 52 个零面积面，顶盖 16 个；
  根因是 `add_box` 的倒角参数按毫米写（2.5 / 1.5 / 0.8），
  却直接当**米**传给 `bmesh.ops.bevel`——2.5 m 倒角把盒子压扁。
- 修复：`offset = bev / 1000`；每个盒子在独立 bmesh 里倒角后合并。
  修复后各 cabinet 对象零面积面 **0**；主体 +x 面面积 **0.11232 m²**；
  射线 y=0/±0.04、z=0.15/0.45 均命中 x=-0.782（柜体侧面），
  z=0.30 命中百叶深色条（正常）。
- 脚：4 个调平脚中心 (-1.18, ±0.11)、(-0.80, ±0.11)，z 0.014~0.045；
  4 个 60×60 橡胶垫 z 0~0.014，均在。左前脚位于柜体下方被遮挡；
  右前橡胶垫比踢脚外伸 22 mm，形成黑色小块（既有件，未改）。
- 新增隔离预览：`preview/feeder_cabinet_iso_{user,side}.png`。

**注意**

- `side` 预览中柜体表面的深色渐变来自场景灯光/阴影与环境反射，
  不是穿模（射线检测 + 法线检查均通过）。
- 自检把 35 个 `cabinet_*` 装饰件判为 floating（端面贴合 <1 mm 搭接）；
  视觉上都贴在柜体表面，未做 1 mm 嵌入，待用户裁决。
- 门向 +y（用户视角 +x+y 可见）；侧面百叶在 +x 面。
- 未保存 `.blend`、未导出 GLB、未改动画/灯光/材质。

---

### 0.32 DEMO_CAMERA 分镜重排 + 末尾拉远总镜头（2026-11-01 第二十七轮）

**用户口径**

- 「加几个分镜，最后拉远给个总镜头」。

**原状（4 段硬切，渲染基线实测）**

- 1~90 VISION/OUTFEED、91~220 PACKER、221~290 SEALER、291~360 TABLE。
- 基线帧暴露问题：f45 基本只看到 VISION 顶盖；f155 产品被 PACKER 挡；
  f255 俯视封口机看不到袋；f325 被 TABLE 下层横梁糊住画面。
- `DEMO_CAMERA` 挂 action `DEMO_CAMERA动作`，含两个 slot：
  `OBDEMO_CAMERA`（location 3 + rotation_quaternion 4）与
  `CADEMO_CAMERA.001`（lens 1）；action users=2（object + camera data）。

**改动（活场景，未保存）**

- 首次运行把原 4 段备份为 `DEMO_CAMERA动作_BAK_4SHOT`（fake user，
  不挂对象）；随后清空原 action 的 8 条 fcurve 重插。
- 帧范围仍 **1~360 / 12 fps**，不改时长；9 段硬切 + 末尾连续拉远：

| 段 | 帧 | eye | look | lens | 内容 |
|---|---|---|---|---|---|
| S01 | 1~45 | (2.45,-4.50,2.55) | (1.45,-0.35,1.05) | 45 | VISION 正面，含剔除起始 |
| S02 | 46~90 | (3.00,-3.00,2.60) | (3.20,-0.10,0.85) | 40 | CHECKWEIGH 俯视秤台 |
| S03 | 91~130 | (5.90,-2.70,1.95) | (4.55,0.05,1.50) | 50 | PACKER 成型筒 / 膜卷 |
| S04 | 131~175 | (6.90,-1.90,1.50) | (5.10,-0.20,0.90) | 40 | 出袋 → 输送带 |
| S05 | 176~220 | (5.35,-3.60,2.25) | (4.45,0.00,1.10) | 38 | PACKER 全景 + 蓝气动站 |
| S06 | 221~255 | (5.60,-2.60,1.70) | (5.35,-0.15,1.00) | 40 | 封口机入口近景 |
| S07 | 256~290 | (5.30,-3.00,2.70) | (6.10,-0.10,0.80) | 40 | 封口机广角 + TABLE |
| S08 | 291~312 | (7.35,-2.70,1.75) | (7.85,-0.25,1.05) | 45 | TABLE 货架 / 纸箱 |
| S09 | 313~360 | (8.60,4.20,3.30) → (9.80,8.20,5.00) | (6.60,0,1.20) → (4.20,0,1.10) | 42→34 | **+y 侧**拉远总镜头 |
| — | 340 | (9.40,7.00,4.40) | (4.80,0,1.10) | 36 | 拉远中间帧 |
| — | 360 | (9.80,8.20,5.00) | (4.20,0,1.10) | 34 | 整线全貌（背面） |

- 硬切：每段末帧关键帧 `interpolation = CONSTANT`，下一段首帧直接跳；
  拉远段 313/340/360 用 BEZIER（四元数按点积消翻号）。
- 新增时间轴 marker 9 个：`S01_VISION_WIDE` … `S09_PULLBACK`。
- 不加对象、不改材质、不改灯光、不切用户模式。
- **第二版调整（同日）**：用户要求总镜头换到另一侧。S09 整段改到 **+y 侧
  （设备背面）**：313 从封口机背面中景起镜，340 后退，360 收在 +y 侧全景。
  该侧光照更均匀，FEEDER 不再落进暗部；试过"升起越过产线"路径，
  正上方会出现空镜，已弃用。

**视频输出（同日）**

- `models/preview/line001_demo_24fps.mp4`：**1280×720 / 24 fps / 719 帧 /
  29.96 s / 4.6 MB**（H.264 High, yuv420p, crf 18）。
- 提高帧率不改动画数据：按**子帧采样**输出，输出第 i 帧 → 原帧
  `f = 1 + (i-1)*0.5`；半帧落在 Bezier 曲线上使运动更顺，硬切仍精确。
- 脚本 `render_demo_video.py`（渲染 719 帧 PNG）+ 外部 ffmpeg 编码；
  中间帧序列在 `models/preview/frames_24fps/`（约 859 MB，可删）。
- 抽帧核对：输出第 90 帧仍是 S01（f45.5），第 91 帧已是 S02（f46），
  切点无插值残影；末帧为 +y 侧全景。

**Cycles 静帧（同日，用户要求）**

- `models/preview/stills_cycles/01_vision.png` … `09_overview_plus_y.png`：
  与 `stills/` 同机位同帧，改用 **Cycles / 256 samples / denoise / 1280×720**。
- 机器：RTX 5070 Ti Laptop（CUDA），256 spp 约 24~32 s/张，9 张共 239 s。
- 场景当前引擎已是 **CYCLES**、`cycles.samples = 4096`（用户设置，未改）；
  渲染脚本临时改 256，结束后恢复 4096 / 引擎 / 分辨率 / 帧。
- 脚本：`render_stills_cycles.py`。
- 注意：Cycles 4096 spp 下**视频不可行**（约 7 min/帧 × 719 帧）；
  视频仍是 EEVEE 渲染。若要 Cycles 视频需把采样降到 64 左右并重估时长。

**验证**

- 关键帧：`1,45,46,90,91,130,131,175,176,220,221,255,256,290,291,312,313,338,360`，
  1~360 全覆盖无空洞。
- 硬切实测：f45 cam(2.45,-4.50,2.55)/lens45 → f46 cam(3.00,-3.00,2.60)/lens40；
  f90 → f91 cam(5.90,-2.70,1.95)/lens50。
- 拉远过渡 f325 / f338 / f350 已渲染检查，无穿模、构图连续。
- 场景 **716 对象 / 1683 mesh / 117 材质 / 147 action**；
  无临时相机/空对象残留；`scene.camera = DEMO_CAMERA`。
- 预览：`preview/shot_f{023,068,111,153,198,238,273,301}.png`、
  `preview/shot_pullback_y_f{313,326,340,350,360}.png`（+y 侧拉远）。
- **成片截图**：`preview/stills/01_vision.png` … `09_overview_plus_y.png`
  （1280×720，9 张：8 个分镜段 + 整线总览，取自 24 fps 原始帧序列）。
- 脚本：`add_shot_list.py`（幂等，重跑清空重插）、`render_shot_list.py`、
  `render_demo_video.py`。

**注意**

- VISION 正前方被 `PRESS_001` 与操作柜左右夹住，S01 必然带前景柜体
  （与用户截图 1 同构）；VISION 内部剔除件在 z 低于 1.0 处，被底座前面板遮挡，
  从正面只能看到剔除起始段，落箱过程不可见。
- S08 的袋在 x≈8.30 呈薄片状贴带面，是 `DEMO_bag` 几何本身的问题，非机位。
- 总镜头改到 +y 侧后，FEEDER 不再落进暗部；但该侧是设备背面，
  管线/柜门细节比正面少。
- `.blend` 已由用户于 **19:53 保存**；未导出 GLB；视频已按 24 fps 重渲（见上）。
- 桥 `127.0.0.1:9876` 在本轮结束时**连接被拒绝**（Blender 进程仍在，
  `blender.exe` PID 5844）；下次接手先跑一次 `blender_bridge.py ping`，
  连不上就在 Blender 里重新启用 MCP 插件。

---

## 1. 仓库、路径、环境

| 项 | 值 |
|---|---|
| 仓库 | `https://gitee.com/lichu-like/chizhouxueyuan25jike2ban2` |
| 本地 | `C:\dev\chizhouxueyuan25jike2ban2` |
| 允许修改 | 仅 `models/` |
| Blender | `D:\Blender\blender.exe`，**5.2.2 LTS** |
| 工程文件 | `D:\blender-workspace\工厂传送带2.blend`（mtime 2026-11-01 **19:53**，含第二十六轮柜体补丁 + 第二十七轮 9 段分镜 + Cycles 引擎设置）。`工厂传送带1.blend`、`工厂传送带.blend` 均为旧文件 |
| 活 Blender 桥 | `127.0.0.1:9876`，裸 JSON over TCP |
| 桥接客户端 | `models/scripts/blender_bridge.py`（本次已落库） |
| 无头编码 | 必须 `PYTHONIOENCODING=utf-8 PYTHONUTF8=1` |

### 1.1 启动/连接

```bat
cd /d C:\dev\chizhouxueyuan25jike2ban2
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
python models\scripts\blender_bridge.py ping
```

PowerShell：

```powershell
cd C:\dev\chizhouxueyuan25jike2ban2
$env:PYTHONIOENCODING="utf-8"; $env:PYTHONUTF8="1"
python models\scripts\blender_bridge.py ping
```

> 桥接脚本默认端口 9876。若 Blender 里插件端口不同，改脚本顶部 `HOST, PORT`。  
> 协议：`{"type":"execute_code","params":{"code":...}}`，无长度前缀，响应是 JSON。

### 1.2 运行脚本

```bat
python models\scripts\blender_bridge.py codefile models\scripts\build_sorting_station.py
python models\scripts\blender_bridge.py codefile models\scripts\build_packaging.py
python models\scripts\blender_bridge.py codefile models\scripts\check_packaging.py
```

- `build_sorting_station.py`：删除并重建 `VISION_001`，同时检查/切输送机窗口与边框。
- `build_packaging.py`：分别删除/重建 `OUTFEED_001`、`CHECKWEIGH_001`、`PACKER_001`、`SEALER_001`、`TABLE_001`，并重建 `PACK_FLOOR`。
- `check_packaging.py`：逐台统计悬空连通块 + 包装段跨设备三角面相交。
- `check_line001.py`：11 台设备全线只读自检（2026-10-26 新增）。
- 两个 build 脚本都是**幂等**的，可反复跑。

> ⚠️ `check_floating.py` 属于旧 `build_factory` 流程，开头会 `BF.wipe_scene()` 清空场景，
> **绝对不能在活 Blender 里跑**；`preview_lines.py` / `render_demo.py` 也只针对旧 GLB 流程。

---

## 2. 本轮已完成的内容

### 2.1 VISION_001 —— CCD 视觉分拣台

参考：`D:\QQdowload\设备1.docx` → `word/media/image4.png`
（标题「CCD视觉分拣台 气缸剔除 小型工件」）。

- 深色 40×40 型材框；四面共 8 扇玻璃门；浅灰顶板（两片+中缝+锁扣）；
- 顶部左前三色灯（独立节点 `status_light`）；
- 左前灰箱 + 箱顶阶梯块（两级台阶 + 立柱 + 向左悬臂）；
- 右前白色工作台 + 斜置面板（后仰 30.4°）+ 支撑/拉杆/绿色 PCB；
- 内部相机、环形光源、导向立柱、控制盒、气缸剔除；
- 箱体 x 0.42~1.70，z -0.42~0.72；整体 bbox
  `min [0.34, 0, -0.446]`、`size [2.1, 2.238, 1.828]`；
- 操作侧 = **+z**；灰箱低 x、工作台高 x；
- 契约节点：`ejector`、`status_light`。

### 2.2 灰箱 → 剔除收料箱（用户追加要求）

- 灰箱改空心：底板 + 四壁 + 顶盖；
- 靠带侧落料口 **x 0.46~0.66、y 0.64~0.78**；
- 3 mm 滑道（平段 z 0.05~0.21，斜段到箱口 z=0.76/y≈0.66，箱口法兰）；
- 箱内不锈钢导料板 + 底部缓冲垫；
- 箱顶阶梯块保留为箱顶护罩；
- 推板下缘 0.7505，避开皮带面 0.750 和侧护边顶 0.748；
- 剔除工位 x=0.56（避开末端滚筒 x 0.662~0.748）。

### 2.3 输送机唯一改动

`CONVEYOR_001` 的 **+z 侧梁**开推料窗口：

- x 0.48~0.70、y 0.655~0.80、z 0.045~0.13（V4）；
- 切法：`bmesh.ops.bisect_plane` 在 x 两端剖切 + 删除窗口内面；
- 加不锈钢边框 `CONVEYOR_001__reject_bezel`；
- 同一窗口兼作带尾出料导料辊的让位。

> 为什么不用 BOOLEAN：Blender 5.2 的 BOOLEAN 对多岛型材网格只加顶点、不真正切穿，
> FLOAT/EXACT/MANIFOLD 都试过；最终用 bmesh 切面。

### 2.4 包装段 5 台（完整链路）

参考图：

| 设备 | 参考 |
|---|---|
| OUTFEED_001 | image2 / image4 的输送带形式 |
| CHECKWEIGH_001 | image9 小型流水线检重秤 |
| PACKER_001 | image6 立式自动包装机 |
| SEALER_001 | image8 小型自动胶带封箱机 |
| TABLE_001 | image10 流水线成品收料台 |

布局（three.js 坐标）：

| 设备 | x 范围 | 说明 |
|---|---|---|
| OUTFEED_001 | 0.63~2.60 | 出料带，z=+0.20，带面 0.75；带尾弯曲导料辊 x 0.62~0.70 |
| CHECKWEIGH_001 | 2.60~3.86 | 双绿带、称重平台、触摸屏立柱、推杆/废料盒 |
| PACKER_001 | 3.60~5.40 | 下柜+玻璃、成型筒/领口/封口钳、顶斗、膜卷、侧向爬坡进料、袋装出料、真空泵 |
| SEALER_001 | 5.37~7.10 | 10 根辊筒、白色侧板、两台电机、两卷胶带、控制盒 |
| TABLE_001 | 7.05~8.65 | 铝型材双层、下绿带、上层存放板+三只纸箱、顶灯、控制箱 |

**关键：包装线整体在 z=+0.20。**  
主输送机末端电机在 z=0、顶 0.795，直接挡在 z=0 的出料路径上；因此：

- 主带仍保持 0.75 m 带面；
- 带尾用弯曲导料辊把料片从 z=0 侧移到 z=+0.20；
- 出料带从分拣台右面 z 0.08~0.32 的出料口穿出；
- 不改电机、不抬高整线。

### 2.5 地面

`PACK_FLOOR`：x 3.10~9.00，z -3.4~3.4，y 0；使用原地面材质。  
它是环境对象，不属于任何设备，不在 `layout.json` 的设备清单里。

### 2.6 layout.json

已更新：

- `VISION_001`：5 段、bbox、components、movableNodes、knownIssues；
- `CONVEYOR_001`：bbox、`modifications: rejectWindow`、`modifiedInBlender: true`；
- 5 台包装设备：`file`、`deviceType`、`rootTransform`、`bbox`、`movableNodes`、`components`、`state: "blender-only"`、`pendingExport: true`。

当前 bbox（js，min/size）：

```
VISION_001     min [0.34, 0, -0.446]      size [2.1, 2.238, 1.828]
OUTFEED_001    min [0.6111, 0, -0.0045]   size [2.0104, 0.7745, 0.5015]
CHECKWEIGH_001 min [2.6, 0, 0.05]         size [1.26, 1.306, 0.475]
PACKER_001     min [3.6, 0, -0.66]        size [1.8, 2.195, 1.31]
SEALER_001     min [5.37, 0, -0.027]      size [1.73, 1.19, 0.537]
TABLE_001      min [7.05, 0, -0.27]       size [1.58, 1.57, 0.8]
CONVEYOR_001   min [-0.75, 0, -0.116]     size [1.5, 0.82, 0.221]
```

> OUTFEED / CHECKWEIGH 的 z 尺寸因新增控制盒、标签等略有增加；
> PACKER / SEALER / TABLE 的 bbox 不变。

### 2.7 后半产线精细化（2026-10-26）

为五台包装设备补机械细节（全部满足薄板/搭接规则，悬空仍为 0）：

| 设备 | 新增细节 |
|---|---|
| OUTFEED | 滚筒轴承座、侧挡边托架加密、驱动护罩、控制盒+三按钮+电缆、短电缆槽、黄黑警示标签、地脚锁母、皮带接头、型材端盖 |
| CHECKWEIGH | 称重传感器+信号线、端部张紧滚筒、入口/出口光电眼+反射板、剔除气缸缸体/安装座/气管/调压阀、废料盒盖+标签、HMI 按钮/铭牌、前侧百叶封板、地脚锁母 |
| PACKER | 膜卷端法兰/螺栓、张力臂+两只导辊、封口钳齿纹+特氟龙、纵封条+特氟龙+供气管线、下柜门铰链/锁扣/联锁、控制面板按钮/急停/铭牌、真空表/阀门、安全标签/门缝、地脚锁母 |
| SEALER | 10 根辊筒轴承盖、左右侧驱动带（立柱/托架/上下带轮/绿带/黄护栏）、胶带压头滚筒/刀口护板/胶带条、控制盒急停/铭牌/电缆、白色侧板警示标签、地脚锁母 |
| TABLE | 上层金属存放板（替换绿色带面）+压条+黄护栏、纸箱标签/封口缝、下层侧挡边/托架/端部滚筒、末端横梁+黄色挡停、状态灯立柱、控制箱铭牌/电缆、机架警示标签、地脚锁母 |

重建后连通块数（焊接顶点口径）：
OUTFEED 87、CHECKWEIGH 75、PACKER 124、SEALER 115、TABLE 78；
**五台 floating 全 0，CROSS 0**。

### 2.8 包装段演示动画（2026-10-26）

`models/scripts/animate_packaging.py` 在活场景里加演示关键帧（**不导出、不烘焙**）：

- `film_roll`（PACKER）/ `film_roll.001`（SEALER）绕自身轴旋转；
- `bag_jaw` 上下运动 **+ scale.z 开合**（两根钳条沿 js z 对称分开/合拢）；
- `reject_pusher` 剔除伸缩；CHECKWEIGH 废料盒盖同步打开；
- **皮带表面不再放黑色接缝条**（用户 2026-10-26 要求删除
  `DEMO_cleat_*`）；皮带运转改由滚筒、SEALER 侧驱动带和膜路标记体现；
- CHECKWEIGH 光电眼闪烁；PACKER 膜路定位标沿导辊/领口移动；
- **来料纸箱不再在机前凭空消失**：线上 → 倾斜进料带 → 侧料斗 → 成型筒，
  在筒内被收掉（筒体遮挡）；
- **成品袋在机器内生成**：成型筒内 0→1 张开 → 底封/切断 → 落到 PACKER
  出料带 → 进入 SEALER → 顶封 → 收料台；
- **VISION 检测→剔除/放行交接**：`DEMO_vision_reject/pass`；
  `ejector` 推料、落料口翻板、合格件转出；
- SEALER 的 `seal_head_1/2` 周期性下压到袋顶；
- `DEMO_CAMERA`：**4 段分镜**——VISION/OUTFEED（1~90）、PACKER（91~220）、
  SEALER（221~290）、TABLE（291~360），已设为场景相机；
  SEALER/TABLE 机位已抬高，袋不再被前侧黄带/上层货架挡住；
- 帧范围 1~360、24 fps（15 s）；`DEMO_ANIM` 当前 50 个对象
  （`DEMO_vision_pass/reject` 已被删除）；另有 `DEMO_FEEDER` 4 个对象（§2.11）。

**`DEMO_` 对象不挂在任何设备根节点下，`check_packaging.py` 会在跨设备检查里跳过。**
导出任何设备子树前，必须清掉可动节点上的动画并移除 `DEMO_ANIM` / `DEMO_CAMERA`
（见 §6.3）。

演示视频：`models/preview/packaging_demo.mp4`（960×540 / 24 fps / 15 s /
360 帧），关键帧：`models/preview/packaging_demo_frame_{030,090,150,220,260,330}.png`。

> **注意：仍是剖视演示**：渲染时隐藏 VISION/PACKER 玻璃罩；
> CHECKWEIGH 剔除推杆 P1 方向/行程未修（演示只做通过、不做剔除）；
> 用户自定义视口不等于 `DEMO_CAMERA` 分镜（小键盘 0 进入）。
> 详见 **§12** 和 `models/HANDOVER_ANIMATION.md`。

### 2.9 PACKER 进料通道修复（2026-10-26，进行中）

用户指出帧 128 的方块“直接传进中心圆柱、进料口是立方体也穿模”。实测根因：

- `BF.geom_cyl` 默认 `cap_ends=True`，原来的成型筒/顶斗/立管都是**实心**；
- 侧方斗是实心 box，纸箱 0.14×0.20×0.12 也过不了 r=0.035 立管；
- `animate_packaging.py` 原路径 (3.80,0.98)→(4.06,1.00)→(4.20,1.08)
  →(4.55,1.10)，再从侧面 scale 0，完全绕过侧方斗/立管/顶斗。

本轮已改（`build_packaging.py` / `animate_packaging.py`）：

- 新增 `hollow_shell()`，把侧方斗、立管、转运管、顶斗、颈管、领口、
  成型视窗筒全部改成 **3 mm 壁空心件**；
- 成型视窗筒用 `M_SIGHT`（对象 `PACKER_001__sight_d6e6ee`），
  验证渲染隐藏 `__glass_` 机罩时仍保留；
- 顶斗口改为开口环，不再用实心圆盘封顶；
- 封口钳从上下（±y）改为**左右（±z）合拢**，加导杆和柜顶立柱，
  袋身不再从下钳板中穿过；
- 纸箱全部删除；改用 `DEMO_part_*` 0.05×0.03×0.004 料片，
  路径：斜进料带→侧方斗→立管→转运管→顶斗→视窗筒→袋；
- 料片在斜带上按 0.64 rad 倾斜，进立管后回正；
- 袋改为 0.07×0.18×0.03 扁袋（周长 0.20，与 0.20 m 膜宽自洽），
  由薄膜充填鼓起，钳口封合后再下落；
- PACKER bbox 变为 min [3.6, 0, -0.66] / size [1.8, 2.192, 1.31]。

验证（2026-10-26）：

- `check_packaging.py` 帧 1/68/128/180：五台 `floating=0`、`CROSS=0`；
- `check_line001.py` 同帧：`total floating=0`；基础段既有 8 处跨设备相交未改；
- DEMO 料片/袋对 PACKER 的 BVH：进料段无相交；只在钳口封合瞬间
  与钳口、袋底与出料带存在预期接触；
- 剖视近景：`models/preview/packer_feed_100/110/118/128/140/180.png`。

**当时仍未做**（后续 §2.10 已完成）：膜卷→导辊→领口的可见膜幅、
导辊/张力臂/纵封动作、SEALER 袋封口机、VISION 交接、360 帧 4 段分镜。
本轮没有导出 GLB、没有保存 `.blend`。

### 2.10 膜幅/袋 + SEALER 袋封口 + VISION 交接 + 360 帧（2026-10-26，已完成）

在 §2.9 的进料通道之上，本轮把 A 袋线补完：

- **PACKER**：新增可见膜带（膜卷→三只导辊→领口→扁膜管）、导辊/张力臂/
  纵封条动作；袋改为开口五面扁袋（0.07×0.18×0.03），膜厚 0.006→0.03
  充填鼓起；PACKER 只做底封+切断，袋口留开；上部 −z 玻璃开
  0.20×0.30 走膜槽。
- **SEALER**：侧驱动带内移到 z0.183/0.217 夹住扁袋；新增 `seal_head_1`
  （x5.95 热封）与 `seal_head_2`（x6.35 冷却压合），行程 27mm；
  Teflon 带从两卷引到 z=0.20 顶封头；袋顶焊缝在顶封头下压时出现。
  旧侧置胶带压头/顶部 DEMO 叠片已删除。
- **VISION**：克隆主线产品 19/21（隐藏原件），在 x0.56 检测；剔除件被
  `ejector` 推入 z0.05→0.76 滑道、落入灰箱（落料口翻板打开）；
  合格件经导料辊转到 z=+0.20 出料带。
- **VISION 状态灯**：直接用 `status_light.005` 现有的三片红/黄/绿镜片
  （`status_light.005__glass_c0392b/d68910/1e8449`）。给每片镜片复制
  独立材质 `VISION_LED_red/amber/green`，关键帧只改**当前状态镜片的
  Base Color + Emission Color/Strength**，其余两片压暗（0.008）；
  环形光同理用在真实镜片 `VISION_001__glass_d68910` 上。
  **没有再放任何“颜色面/灯罩”遮挡件**。
- 场景帧范围 **1~360 @24fps**；`DEMO_CAMERA` 4 段分镜：
  VISION/OUTFEED（1~90，广角含顶部状态灯）、PACKER（91~220）、
  SEALER（221~290，机位抬高越过前侧黄带，袋可见）、
  TABLE（291~360，从 +z 侧上方看，避免上层货架挡袋）；
  镜头焦距也做了关键帧。
- 验证：`check_packaging` 帧 1/68/128/180/300 五台 floating=0、CROSS=0；
  `check_line001` total floating=0；基础段 8 处既有相交未改。
- 剖视/近景：`packer_feed_*.png`、`packer_film_side_*.png`、
  `sealer_bag_*.png`、`vision_check_*.png`、`vision_light_*.png`。
  状态灯近景 `vision_light_001/035/070` 分别只亮黄/红/绿一片真实镜片，
  其余镜片为暗色，无整面颜色片。
- 演示视频：`models/preview/packaging_demo.mp4`（960×540 / 24 fps / 15 s /
  360 帧，已用外部 ffmpeg 编码；`_demo_frames/` 已删除）。
  关键帧：`packaging_demo_frame_030/090/150/220/260/330.png`。

**仍需注意**：演示是剖视（隐藏 VISION/PACKER 玻璃机罩）；PACKER 的膜带
从正面看仍接近边线（从 3/4 侧看更清楚）；TABLE 上层三只纸箱保留为
“成品周转箱”，不参与袋的流动；**CHECKWEIGH 剔除推杆（P1）仍是旧方向/
行程，未与 z=0.20 的产品对齐**，当前演示检重段只做通过、不做剔除；
本轮未导出 GLB；`.blend` 后于 2026-10-27 21:24 保存。

### 2.11 FEEDER_001 吸头：固定缸体 + 活塞杆（2026-10-26，演示补丁）

用户指出截图里的吸头“整体下移脱离结构”。处理：

- 原吸头的 body / 顶盖 / 内置短杆（`suction_head__metal_c2c6cb`、
  `suction_head__dark_2b3339`、`suction_head__metal_d5d8dc`）隐藏；
- 新增 `DEMO_FEEDER` 集合 4 件：固定缸体 body、加强环 cap、
  可伸缩活塞杆 rod、抬料立板支撑柱 lift_post（不再做滑架/连接 stem）；
- 缸体按原 body 的真实高度 **z 0.939~1.076**，顶面接机架横梁；
  x 随吸头平移、高度固定；活塞杆从缸体底 z0.939 伸到杯口顶，
  杯口 = 吸头原点 z − 0.164，杆长随动作在 **0.053~0.145 m** 变化；
- **轴修正**：旧补丁用 `p.y`（js −z）当高度，导致杆长恒为 1.102 m、
  一直伸到地面以下；现改用 Blender `p.z`（js y），并抬高缸体 10 cm；
- 原 `FEEDER_001` 网格**未删改**；新增件全部 `DEMO_feeder_*`，
  不参与设备自检；
- 验证：`check_line001` 在**帧 1** FEEDER islands=34 floating=0，
  total 0；逐帧检查杆顶=缸体底、杆底=杯口顶；
- **自检注意**：动画中段（如帧 120）杯/颈只靠 `DEMO_feeder_rod` 支撑，
  而 `check_line001` 不计 DEMO_ 对象，会报 4 个浮块——这是演示层
  预期结果，不是原模型悬空；设备静态自检请固定在帧 1；
- 近景：`models/preview/feeder_piston_001/090/120/260.png`。

说明：这是**演示层补丁**；导出 GLB 前需删除 `DEMO_FEEDER` 并恢复
`suction_head` 原 body/cap/rod 的可见性。按约定 `PRESS_001` 本轮未动。

### 2.12 VISION 底座骨架改浅色（2026-10-26，外观补丁）

用户用红箭头指出 OUTFEED/VISION 传送带下方露出的黑柱。定位：

- **不是传送带零件**，是 VISION_001 的 4 根 40×40 底座腿 + 底框，
  世界坐标 x 0.44/1.66、y -0.68/0.38、z 0.02~0.60；
  原设计整副骨架用 `M_DARK #1e2226`，上部角柱在玻璃罩内也是黑的；
- 处理：把 `VISION_001__metal_1e2226` 中 **z <= 0.62 的 272 个面**
  改到外罩同色 `mat_b9bbb8_0.30_0.45_1.00`，保留上部黑色角柱；
  不改几何、节点名、动画，可重复运行；
- 脚本：`models/scripts/fix_vision_frame_color.py`；
- 效果：传送带下方不再露黑柱；柱脚仍是原来的黑色可调地脚；
- 注意：`build_sorting_station.py` 仍会生成全黑骨架，
  将来若重建 VISION_001，需要重跑此补丁。

---

## 3. 活场景 / 文件当前状态（重要）

- 活 Blender 场景里是**用户更新后的版本**：分拣台 + 包装段 5 台 +
  `PACK_FLOOR` + **54 个 `DEMO_` 对象**（`DEMO_ANIM` 50 + `DEMO_FEEDER` 4）
  + **448 个对象 / 114 种材质**（2026-10-29 在线核对：秤台/细节/铭牌
  + PACKER 斜进料带修复 + CHECKWEIGH→PACKER 滑道/铭牌运输
  + VISION/OUTFEED→CHECKWEIGH 滑道/铭牌运输）。
- 本次新增：`LIGHT_PRESS_01`（SPOT 12W）、`LIGHT_VISION_01/02`（SPOT 24W）、
  非 DEMO 的 `Camera`；CHECKWEIGH 秤台/显示 7 件；PACKER/SEALER 细节 66 件
  （原 72 件，删掉进料带穿管的上端导辊/侧端盖 3 件，再删下端导辊/侧端盖 3 件）；
  铭牌压印标记 2 件；`PACKER_001__fix_feed_*` 18 件；场景相机仍是 `DEMO_CAMERA`。
- **PACKER 斜进料带已修（2026-10-29）**：`feed_belt` 从 x3.84~4.13 缩到
  x3.84~4.00；旧侧导板（伸到 x4.14、穿立管）已删；立管 -x 侧开
  z0.89~1.01 低位进料口并切同扇区底法兰/侧方斗底板；新增 55×56mm
  短溜槽、短导板、过渡板、落地支腿/地脚、口框。帧 1 PACKER floating=0，
  `feed_belt`/溜槽/导板/支腿/过渡板与立管的三角面相交均为 0。
- **CHECKWEIGH→PACKER 滑道 + 铭牌运输（2026-10-29）**：
  `PACKER_001__fix_feed_slide` x3.50~3.845、z0.7505→0.7705，黄色短导板，
  搭在检重秤带末和进料带下端；新增 4 件 `DEMO_feed_part_0..3`
  在进料带 y=-0.168/-0.232 两条车道循环；原 `DEMO_part_0/1` 起步段
  由 `fix_nameplate_path_slide.py` 改到滑道。进料带下端导辊/侧端盖已删，
  否则会插进 CHECKWEIGH 机架和铭牌路径。
- 铭牌过渡：`DEMO_part_0/1` 在袋口后再落 2cm、轻摆、停稳，
  `start+126` 才隐藏（原 `start+116` 直接 scale 0 已改）。
- **`DEMO_vision_pass` / `DEMO_vision_reject` 当前不在场景**，VISION 交接
  只剩 `ejector` / 翻板动作；需确认是否用户有意删除。
- **`.blend` 已保存但偏旧**：mtime **2026-10-27 21:24**（用户保存，早于秤台/
  细节/铭牌/进料带补丁）；本轮补丁只在活场景，**未保存 `.blend`**；
  桥接 `127.0.0.1:9876` 可用。
- 用户会拖动当前帧（复核时见过 119/200/322/329），不要假设固定帧；
  帧范围仍是 **1~360**。
- 本次帧 1 自检 **total floating=4**：只剩 FEEDER 4（杯/颈；隐藏原件
  已落到原点、与其断开）；CHECKWEIGH 已 0（`belt.002` 归零 + 秤台连接）。
  其余 9 台 0；基础段 8 处既有相交未改。
- 如果重新打开 Blender：先确认对象数 448 / 62 个 DEMO（含 18 件
  `__fix_feed_*`、3 件 `__fix_exit_*`、4 件 `DEMO_feed_part_*`、
  4 件 `DEMO_checkweigh_part_*`）、无 `DEMO_cleat_*`、
  `DEMO_vision_pass/reject` 是否存在；再决定是否补回 VISION 交接、修 FEEDER 4。
- 预览图在**旧会话工作区**的 `preview/` 下（`06_ref_plusz.png`、`15_cutaway_side.png` 等）；
  新对话若看不到，重新渲染即可（相机换算见 §8）。
- 2026-10-26 的 PACKER 修改点近景已入库：
  `models/preview/packer_fix_screen.png`（屏幕）、`packer_fix_jaw.png`（封口钳气缸）、
  `packer_fix_handle.png`（柜门把手）、`packer_fix_uplass.png`（+z 上部玻璃）；
  包装段总览 `packaging_line_overview.png`（细节版）；
  导料辊清零后近景 `guide_clear_viewport.png`；
  精细化前后对比 `refine_before_*` / `refine_after_*`（五台各一张）；
  演示视频 `packaging_demo.mp4` + 关键帧 `packaging_demo_frame_*.png`。

---

## 4. 待修清单（按优先级）

### 4.1 PACKER_001 的 6 个悬空连通块 —— 已修复（2026-10-26）

全部是装饰/小支架，不影响主体结构；`check_packaging.py` 的判据是
“包围盒相交 >1mm”，所以下面这些是**贴合不足**，不是模型倒塌。

1. **控制面板屏幕** `PACKER_001__glass_0d1317` ✅
   - 已改为屏幕中心 x = **5.150**（原 5.155），屏幕厚 4 mm，
     压进面板 2 mm、外露 2 mm。
   - 注：文档原建议 5.148，但面板面在 x=5.15，5.148 会让 4 mm 屏幕
     **整块埋进面板**（不可见）；5.150 仍满足 >1 mm 搭接。
2. **两根封口钳气缸** `PACKER_001__metal_b5c2c6` ✅
   - 已从 x≈4.33 / 4.77 改到 **4.44 / 4.66**，压在钳口 x 4.43~4.67 两端，
     各搭接 26 mm；与成型筒外壁仍留约 4 mm 间隙。
3. **+z 上部玻璃** `PACKER_001__glass_cfe0ea`（z=0.607）✅
   - 尺寸已从 `[0.940, 1.020, 0.003]` 改为 **`[1.000, 1.060, 0.003]`**，
     x 4.05~5.05，两侧各压进立柱 25 mm。
   - 同一循环里的 -z 上部玻璃同步加宽/加高，未产生新悬空。
4. **两只下柜门把手** `PACKER_001__dark_16191c`（x≈4.46 / 4.96）✅
   - 把手 z 已从 -0.250 改到 **-0.235**，与门玻璃 z -0.230~-0.226
     搭接 4 mm。
   - 视觉上把手位于每扇门靠近开启边的一侧，符合预期。

复核结果（2026-10-26，重跑 `build_packaging.py` + `check_packaging.py`）：

```
OUTFEED_001: islands=38 floating=0
CHECKWEIGH_001: islands=39 floating=0
PACKER_001: islands=62 floating=0
SEALER_001: islands=58 floating=0
TABLE_001: islands=46 floating=0
CROSS 1  （§4.2 导料辊/产品）
```

五台包装设备 bbox 与修改前完全一致（均为内部贴合修正）。

### 4.2 导料辊-产品接触 —— 已清零（2026-10-26）

原唯一跨设备相交：

```
OUTFEED_001__metal_c9ced2  <->  product_001_22   tris=20
```

`OUTFEED_001__metal_c9ced2` 是带尾弯曲导料辊；实测（Blender 坐标）：

```
导料辊岛  x 0.6111~0.7045   y -0.1389~0.0045   z 0.7500~0.7700
产品 22   x 0.5866~0.6366   y -0.0150~0.0150   z 0.7505~0.7521
```

换算成 js：辊子在 z = -0.0045~+0.1389，产品在 z = -0.015~+0.015，
高度只重叠约 **1.6 mm**。

**实现方法：导管整根抬高 3 mm**（`build_outfeed` 的 `pts` 里 js y
0.760 → **0.763**），而不是整根 +z 横移：

- 导管底面 0.753 > 产品顶面 0.7521，留 **0.9 mm** 间隙；
- 导管高端仍由支架 / 销轴咬合，`OUTFEED_001 floating = 0`；
- 导料跨距（z 0~0.13）不变，仍保留“料片被导向出料带”的视觉说明；
- 重跑 `check_packaging.py`：**CROSS 0**，五台包装 floating 全 0。

未采用“+z 横移 21 mm”：虽然能完全让开，但会缩短导料跨距、削弱导料含义。
如需恢复原来的接触，把 `pts` 的 0.763 改回 0.760 并重跑 `build_packaging.py`。

### 4.3 其他

- 包装段所有 `status_light` / `belt` / `film_roll` 在活场景里带数字后缀
  （见 §5.2）；导出前必须处理。
- 收料箱没有清空门/可视窗；参考图也没有，可按验收要求决定是否补。
- 包装段各机的控制面板按钮/铭牌目前是纯色小块，没有文字贴图。

### 4.4 全线只读自检 `check_line001.py`（2026-10-26 新增）

```bat
python models\scripts\blender_bridge.py codefile models\scripts\check_line001.py
```

- 覆盖 11 个设备根节点：CONVEYOR / MOTOR / FEEDER / PRESS / VISION / PLC
  + OUTFEED / CHECKWEIGH / PACKER / SEALER / TABLE；
- 悬空判定允许**跨设备支撑**（压印机下模坐在输送机上是合法的）；
- 与旧 `check_floating.py` 同口径：**跳过没有 `deviceCode` 的
  `carry_`/`product_` 等被搬运产品**（否则 FEEDER 的 `carry_001`
  在动画帧会被误报悬空）；
- **只读**：不删除、不新建、不保存任何对象；
- 关键判空修正：先 `bmesh.ops.remove_doubles(dist=1e-5)` 再拆连通块。
  基础资产的部分盒子是逐面拆顶点的（`belt` 24 顶点 = 6 个面各自独立），
  不焊接会把每个面当成零厚度连通块，产生大量假悬空
  （实测 CONVEYOR 346 块 → 焊接后 55 块）。

最新结果：**11 台设备 floating = 0**；包装段跨设备 **CROSS = 0**
（导料辊已于 §4.2 抬高 3 mm）。包装段连通块数（焊接顶点口径）：
OUTFEED 87、CHECKWEIGH 75、PACKER 124、SEALER 115、TABLE 78。

包装段现在有演示动画（§2.8），所以结果与帧有关；已在**帧 1（静止位）**
和**帧 68（剔除伸出 / 封口钳闭合位）**各查一次，均为 0。
下表中 8 处涉及的网格对象均无独立 action（静态装配），但基础段存在
`press_head` 等动画，**全帧扫描尚未做**。

基础段 8 处跨设备三角面相交（既有装配接触，本轮**未改动**）：

| 配对 | 三角面 | 位置判断 |
|---|---|---|
| CONVEYOR ↔ PRESS（6 对对象） | 8~68 | 压印机下模 / 滑块与输送机托板、带面的坐压接触 |
| CONVEYOR `pulley_drive` ↔ MOTOR `rubber` | 34 | 传动轮与电机输出轴端 |
| CONVEYOR `reject_bezel` ↔ VISION `metal_1e2226` | 5 | 剔除窗口边框与分拣台内部导向件 |

这些不属于包装段，且 `PRESS_001` 已定稿；若验收要求“0 相交”，需单独立项处理。

---

## 5. 前端契约与命名

### 5.1 坐标 / 根节点

- three.js 语义：`(x=输送方向, y=高度, z=横向)`；
- Blender = `(x, -z, y)`；导出 `export_yup=True`；
- 根节点 = 空物体，名字 = 设备编号，**TRS 恒为单位**；
- 模型自带整线坐标偏移；前端加载时**根节点必须放原点**，不能再叠加 position；
- 根 extras：`deviceCode / deviceType / assetVersion / generator`；
  子节点 `deviceCode`。

### 5.2 活场景里的实际节点名（有全局重名）

Blender 对象名全局唯一，同名的 `status_light`/`belt`/`film_roll` 会被加后缀：

| 契约名 | 活场景实际名 |
|---|---|
| VISION `status_light` | `status_light.005` |
| OUTFEED `belt` | `belt.001` |
| OUTFEED `status_light` | `status_light.006` |
| CHECKWEIGH `belt` | `belt.002` |
| CHECKWEIGH `status_light` | `status_light.007` |
| PACKER `belt` | `belt.003` |
| PACKER `status_light` | `status_light.008` |
| SEALER `film_roll` | `film_roll.001` |
| SEALER `status_light` | `status_light.009` |
| TABLE `belt` | `belt.004` |
| TABLE `status_light` | `status_light.010` |

`animate_lines._is_node()` 接受数字后缀；**导出到独立 GLB 时必须恢复契约名**。
`layout.json` 的 `movableNodes[].blenderNode` 已记录实际名。

### 5.3 可动节点

- OUTFEED：`belt`（UV 滚动）、`status_light`（七色）
- CHECKWEIGH：`belt`、`reject_pusher`（2026-10-26 新增，剔除伸缩）、`status_light`
- PACKER：`film_roll`（绕 z 自转）、`bag_jaw`（2026-10-26 改为底封/切断钳，
  沿 z 合拢）、`feed_belt`（UV 滚动）、`belt`、`status_light`
- SEALER：`film_roll`（绕 z 自转）、**`seal_head_1`（x5.95 热封头上下）**、
  **`seal_head_2`（x6.35 冷却压合头上下）**、`status_light`
- TABLE：`belt`、`status_light`
- VISION：`ejector`（+z 伸出 95mm）、`status_light`
- CONVEYOR：`belt`、`pulley_drive`、`pulley_idle`、`status_light`

> `DEMO_CAMERA` 和所有 `DEMO_` 开头的对象只用于演示，**不属于设备契约**；
> 它们不在任何设备根节点下，`check_packaging.py` 会在跨设备检查里跳过。
> PACKER 的膜带/扁膜管/导辊/张力臂/纵封条、VISION 的落料口翻板，
> 都是 `DEMO_ANIM` 里的演示件，导出前删除。VISION 状态灯没有 DEMO 灯罩：
> 它是真实镜片换了克隆材质，导出前换回原材质即可（见 §6.3）。

---

## 6. 导出注意（必须先读）

### 6.1 不要直接跑 `build_factory.py --all`

它会把：

- VISION 重生成**旧版**（不带分拣台）；
- CONVEYOR 重生成**不带窗口/边框**的版本；
- 完全没有包装段。

正确做法（二选一）：

1. **从活场景按资产选子树导出**：
   - `VISION_001` 子树；
   - `CONVEYOR_001` 子树（含 `CONVEYOR_001__reject_bezel`）；
   - `OUTFEED_001` / `CHECKWEIGH_001` / `PACKER_001` / `SEALER_001` / `TABLE_001` 子树；
   - 导出前把 §5.2 的节点名临时改回契约名，导出后再改回。
2. **把逻辑并入生成器**：
   - `build_sorting_station.py` 的 5 段并入 `build_factory`；
   - 侧梁窗口/边框加到 `build_conveyor`；
   - 包装段 5 台并入 `build_factory`；
   - 每台在独立场景里生成，避免 `status_light` 后缀。

### 6.2 现有 GLB 状态

- `models/gltf/` 里 6 个 GLB 是**旧版**（VISION/CONVEYOR 都是本轮改动前）；
- 包装段 5 台**没有 GLB**；
- `layout.json` 中这些设备的 `state = "blender-only"`、`pendingExport = true`；
- 用户在暂停前明确说“导出等我发话”，本轮没有导出。

### 6.3 演示动画与 DEMO_ 对象（导出前必须处理）

活场景里有演示动画和演示对象，**都不能进入 GLB**：

- 可动节点关键帧：`film_roll`、`film_roll.001`、`bag_jaw`、`reject_pusher`、
  `ejector`、`seal_head_1`、`seal_head_2`；
- `status_light.005` 的**材质**关键帧（`VISION_LED_red/amber/green`、
  `VISION_RING_AMBER`）；导出前把三片镜片与环形光换回原材质：
  `status_light.005__glass_c0392b` ← `mat_c0392b_0.10_0.26_1.00`，
  `status_light.005__glass_d68910` ← `mat_d68910_0.10_0.26_1.00`，
  `status_light.005__glass_1e8449` ← `mat_1e8449_0.10_0.26_1.00`，
  `VISION_001__glass_d68910` ← `mat_d68910_0.10_0.26_1.00`；
- `DEMO_ANIM` 集合：50 个 `DEMO_` 对象（成品袋/标签/胶带/
  光电眼/膜路标记/盒盖/相机；`DEMO_vision_pass/reject` 当前缺失）；
  黑色皮带接缝条已全部删除；
- `DEMO_FEEDER` 集合：4 个对象（吸头演示补丁），删除后恢复
  `suction_head__metal_c2c6cb`、`suction_head__dark_2b3339`、
  `suction_head__metal_d5d8dc` 的可见性；
- `DEMO_CAMERA`（场景相机）。

硬约束仍是“GLB 不烘焙任何动画”。从活场景导出设备子树前先清动画：

```python
for n in ("film_roll", "film_roll.001", "bag_jaw", "reject_pusher",
          "ejector", "seal_head_1", "seal_head_2"):
    o = bpy.data.objects.get(n)
    if o:
        o.animation_data_clear()
```

并删除 `DEMO_ANIM`、`DEMO_FEEDER` 集合与 `DEMO_CAMERA`，
或导出时只选设备子树。
演示视频是独立产出，不参与 GLB：`models/preview/packaging_demo.mp4`。

**渲染说明**：该 Blender 5.2.2 构建没有 FFmpeg 输出
（`image_settings.file_format` 枚举里没有 `FFMPEG`）。
`render_packaging_demo.py` 先渲染 PNG 序列到 `models/preview/_demo_frames/`，
再用外部 ffmpeg 编码（可用 `uv run --with imageio-ffmpeg` 临时取 ffmpeg）：

```bat
ffmpeg -y -framerate 24 -i models\preview\_demo_frames\frame_%04d.png ^
  -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p ^
  -movflags +faststart models\preview\packaging_demo.mp4
```

编码后删除 `_demo_frames/`（约 137 MB，不入库）。

---

## 7. 参考图对应

`D:\QQdowload\设备1.docx`（解包图在旧会话工作区的 `sb_src/docx/word/media/`）：

| 图 | 内容 | 用途 |
|---|---|---|
| image1 | 完整流水线（离心盘分拣机等） | 旧 `build_sorter.py` 参考，**不是本轮分拣台** |
| image2 | 绿色皮带输送机 | OUTFEED 参考 |
| image3 | CCD 视觉筛选机（柜式） | 未采用 |
| image4 | **CCD 视觉分拣台 气缸剔除 小型工件** | **VISION_001 依据** |
| image5 | 小型分拣流水线 | 未采用 |
| image6 | **立式自动包装机 小零件** | **PACKER_001 依据** |
| image7 | 更大的立式包装机 | 备选，未采用 |
| image8 | **小型自动胶带封箱机** | **SEALER_001 依据** |
| image9 | **小型流水线检重秤** | **CHECKWEIGH_001 依据** |
| image10 | **流水线成品收料台 铝型材** | **TABLE_001 依据** |
| image11 | S7-1200 PLC | 未用 |
| image12 | UPS | 未用 |

---

## 8. 关键坑 / 规则（本轮实测）

- **薄板贴面：厚度 0.003、中心落在面上、搭接 >1mm**。门玻璃、压条、滑道、推板均按此。
- 端面贴合不算连接：门框/层板/立柱/把手要铰链、压条、托架或垫板桥接。
- 圆片叠圆片（三色灯）每节互压 1~3 mm。
- 推板/气缸端盖/滑道法兰要压进相邻实体。
- **跨设备干涉按三角面 BVH 查**；本轮同时查暂停/伸出位姿。
- **输送机侧梁/底框要分段让开剔除/出料路径**：
  - 进料侧 x=0.44 的横撑在 z ±0.16 断开；
  - +z 底框横梁/下压条在 x 0.46~0.66 断开；
  - +z 侧梁窗口 x 0.48~0.70。
- 预览相机必须按 `Blender=(x,-z,y)` 换算，否则会跑到地面以下。
- 光滑圆柱绕自身轴自转看不出来，要加键/法兰/螺栓等非轴对称特征；
  `film_roll` 已加端法兰+螺栓，绕 Blender Y（= js z）旋转时能看出转动。
- 电机轴在 Blender 沿 X；滚筒的 `axis="z"`(three.js) 映射后沿 Blender Y。
- 动画关键帧只放在活场景里，**不能进 GLB**；导出前按 §6.3 清动画/删 DEMO_。
- `DEMO_` 对象和 `DEMO_CAMERA` 不在设备根节点下，检查脚本会忽略；导出也不会
  自动带走，但仍建议导出前删除。
- 该 Blender 5.2.2 构建**没有 FFmpeg 输出**：视频要先出 PNG 序列再外部编码。
- 读 `matrix_world` 前必须 `view_layer.update()`；隐藏物体不参与求值。
- `geom_box / geom_cyl` 内部已做 three.js→Blender 转换，**不要再转一次**。
- 无头控制台 GBK，中文打印要 `PYTHONIOENCODING=utf-8`。

---

## 9. 用户已裁决 / 未决

已裁决：

1. 完整包装段合并进 LINE_001（2026-10-22）。
2. 灰箱+阶梯块接成剔除收料箱。
3. 分拣台按 image4；压印段（PRESS_001）已定稿，不动。
4. 只建进 Blender，不导出；导出等发话。
5. 贴图 Phase 4 再做；动画不烘焙；控制柜按《电柜规格》重做。
6. PACKER 6 处悬空清零（2026-10-26 已按 §4.1 修完并复核）。
7. 导料辊-产品接触清零（2026-10-26，导管整根抬高 3 mm，见 §4.2）。
8. 后半产线精细化 + 演示动画（2026-10-26，§2.7 / §2.8；视频已出）。

未决：

- 验收标准：像工业设备还是像现场照片；
- 更贴近照片的材质/贴图（Phase 4；加贴图会改前端契约，需明确同意）；
- 压机比例、旋转中心；
- Phase 2 数据层、Phase 3 ThreeScene 接入 GLB；
- `layout.json` 里包装设备的 `deviceType`（CHECKWEIGH/SEALER/TABLE）
  前端是否已有对应拾取/动画规则。

---

## 10. 文件清单

本轮新增/修改（仅 `models/`）：

```
models/layout.json                        已更新（VISION/CONVEYOR/包装段；PACKER/SEALER bbox 与 seal_head 节点）
models/HANDOVER.md                        本文档
models/HANDOVER_ANIMATION.md              动画逻辑/已知问题/交接提示词（2026-10-26 新增）
models/scripts/build_sorting_station.py   分拣台 + 收料箱 + 输送机窗口
models/scripts/build_packaging.py         包装段 5 台 + 地面（§2.7 精细细节 + §2.9/§2.10 修正）
models/scripts/check_packaging.py         包装段悬空/跨设备检查（跳过 DEMO_ 对象）
models/scripts/check_line001.py           全线 11 台只读自检（2026-10-26 新增）
models/scripts/animate_packaging.py       360 帧演示动画 + DEMO_ANIM + DEMO_CAMERA（§2.9/§2.10）
models/scripts/render_packaging_demo.py   360 帧演示视频渲染（PNG 序列 + 外部 ffmpeg）
models/scripts/render_packer_feed.py      PACKER 进料/膜幅剖视渲染（2026-10-26）
models/scripts/render_sealer.py           SEALER 袋口封口近景渲染（2026-10-26）
models/scripts/render_vision.py           VISION 剔除/放行近景渲染（2026-10-26）
models/scripts/fix_feeder_piston.py       FEEDER 吸头固定缸体+活塞杆演示补丁（2026-10-26）
models/scripts/render_feeder_piston.py    FEEDER 活塞杆近景渲染（2026-10-26）
models/scripts/fix_vision_frame_color.py   VISION 底座黑骨架改浅色（2026-10-26）
models/scripts/refine_checkweigh_scale.py  CHECKWEIGH 皮带归零 + 可见秤台（2026-10-27）
models/scripts/blender_bridge.py          活 Blender 裸 TCP 桥（超时放宽到 900s）
models/preview/packer_fix_*.png           PACKER 4 处修改点近景（2026-10-26）
models/preview/refine_before_*.png        五台精细化前基准图（2026-10-26）
models/preview/refine_after_*.png         五台精细化后对比图（2026-10-26）
models/preview/packaging_line_overview.png 包装段总览（2026-10-26，已更新为细节版）
models/preview/packaging_demo.mp4         包装段演示视频 15 s / 960×540 / 24 fps / 360 帧
models/preview/packaging_demo_frame_*.png 演示视频关键帧（030/090/150/220/260/330）
models/preview/packer_feed_*.png          PACKER 进料通道剖视关键帧（100~180）
models/preview/packer_film_side_*.png     PACKER 膜卷/膜幅 3/4 侧视关键帧
models/preview/sealer_bag_*.png           SEALER 袋口封口近景关键帧（150~200）
models/preview/vision_check_*.png         VISION 剔除/放行剖视关键帧（020~090）
models/preview/vision_light_*.png         VISION 状态灯红/黄/绿近景（001/035/070）
models/preview/feeder_piston_*.png        FEEDER 吸头活塞杆近景（001/090/120/260）
models/preview/vision_frame_base_after.png  VISION 底座黑骨架改浅色后视口（2026-10-26）
models/preview/belt_cleats_removed.png     删除皮带黑色接缝条后的视口（2026-10-26）
models/preview/checkweigh_scale_after.png  CHECKWEIGH 秤台/显示近景（2026-10-27）
models/preview/guide_clear_viewport.png   导料辊清零近景（2026-10-26）
```

注意：

- `models/scripts/build_sorter.py` 是**旧的分拣线（离心盘）**，与本轮分拣台无关，不要用。
- `build_factory.py` / `animate_lines.py` 未改；它们不认识新的 VISION/包装段。
- `models/gltf/VISION_001.glb` / `CONVEYOR_001.glb` 仍是旧版；没有包装段 GLB。

---

## 11. 最短恢复流程

```bat
cd /d C:\dev\chizhouxueyuan25jike2ban2
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

python models\scripts\blender_bridge.py ping

rem 需要重建分拣台/窗口时才跑：
python models\scripts\blender_bridge.py codefile models\scripts\build_sorting_station.py

rem 包装段（含最新修正）：
python models\scripts\blender_bridge.py codefile models\scripts\build_packaging.py

rem 演示动画（必须在 build 之后，否则节点被重建会丢动画）：
python models\scripts\blender_bridge.py codefile models\scripts\animate_packaging.py

rem 自检：
python models\scripts\blender_bridge.py codefile models\scripts\check_packaging.py
python models\scripts\blender_bridge.py codefile models\scripts\check_line001.py
```

活场景设好 `DEMO_CAMERA` 后，帧 1 起、视口按小键盘 0 即可播放演示动画。

需要重新出视频时（Blender 5.2 构建无 FFmpeg）：

```bat
python models\scripts\blender_bridge.py codefile models\scripts\render_packaging_demo.py

rem 用 uv 临时取 ffmpeg 编码（或系统已有 ffmpeg 直接替换命令）
uv run --with imageio-ffmpeg python -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())"
ffmpeg -y -framerate 24 -i models\preview\_demo_frames\frame_%04d.png ^
  -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p ^
  -movflags +faststart models\preview\packaging_demo.mp4
```

编码后删除 `models\preview\_demo_frames\`（约 137 MB，不入库）。

---

## 12. 动画逻辑问题与交接（2026-10-26）

**详细分析、用户截图对应、工艺链选项和可复制提示词见
`models/HANDOVER_ANIMATION.md`。** 本节只列结论。

### 12.1 用户截图指出的问题

- **帧 102 截图 = VISION_001 分拣台**：
  `ejector`、`status_light.005` 都是空物体且 **无 action**；
  内部相机/环形光/收料箱/玻璃门/气缸/废料盒全部静态；
  包装段 `DEMO_carton_*` 从 x=0.70 起步，穿过 VISION 的
  x 0.34~2.44 / z -0.446~1.382 体积，没有“检测→剔除/放行”的交接。
- **帧 33 截图 = PACKER/SEALER**（用户自定义视角，不是 DEMO_CAMERA）：
  - PACKER 是立式制袋机（出袋），SEALER 是纸箱胶带封箱机
    （侧驱动带 + 侧置胶带卷/压头）——**工艺链不成立**；
  - PACKER 没有可见的连续膜幅/成型肩部/纵封动作；
    袋在成型筒内 scale 0→1，仍是隐藏 pop；
  - SEALER 顶部 DEMO 压带与侧置胶带卷没有物理连接，
    袋通过时侧带/压头没有真正作用在产品上；
  - 用户视口不是 `DEMO_CAMERA`，所以看到的不是分镜。

> 以上为截图时的历史状态；A 袋线/交接/分镜已在 §2.9/§2.10 实现。

### 12.2 已裁决与进度（2026-10-26）

1. **工艺链已选 A 袋线**：PACKER 出扁平袋 → SEALER 改成袋口热封/带式
   封口机 → 收料台；不新增设备。
2. **VISION 交接已选“补检测→剔除/放行”**：料片在 x=0.56 检测，
   不合格进灰箱，合格经导料辊转到 z=+0.20 出料带。
3. **演示时长已选 360 帧 / 15 s / 4 段分镜**（VISION/OUTFEED、PACKER、
   SEALER、TABLE 各 90 帧）。
4. **已完成 A 袋线全链路**（§2.9/§2.10）：PACKER 空心进料 + 膜幅 +
   开口扁袋 + 底封/切断；SEALER 袋口顶封；VISION 检测/剔除/放行；
   360 帧 4 段分镜；`packaging_demo.mp4` 已编码（15 s）。
5. **剩余**：最终验收/导出前清理（`ejector`、`seal_head_1/2`、
   `bag_jaw`、`film_roll*`、`reject_pusher` 动画 + 删除 `DEMO_ANIM`/
   `DEMO_CAMERA`）；膜带正面可见性/剖视说明；TABLE 上层箱的用途确认。
   本轮未导出 GLB；`.blend` 后于 2026-10-27 21:24 保存。

### 12.3 当前不要做的事

- 不要把当前剖视演示当成最终验收版本：CHECKWEIGH 剔除推杆 P1 未修、
  膜带正面可见性一般、TABLE 上层箱用途未定；
- 不要导出 GLB、不要保存 `.blend`、不要动 `PRESS_001`；
- 不要把用户的自定义视口当成 DEMO_CAMERA 分镜；
  让用户按小键盘 0 查看演示机位；
- 不要用颜色面/灯罩模拟状态灯；VISION 用的是真实三色镜片材质。
