# LINE_001 Blender 建模 —— 新会话交接提示词

更新时间：2026-11-01（第二十七轮：DEMO_CAMERA 分镜重排 + 拉远总镜头）  
配套文档：`models/HANDOVER.md`（**§0.32 最新状态**，§0.3 是第七轮快照）、
`models/PROGRESS.md`（§7.22 = 第二十七轮）、`models/HANDOVER_ANIMATION.md`

---

## 一、最短提示词（直接复制到新对话）

```text
你是 LINE_001 数字孪生项目的 Blender 建模接手人。只改
C:\dev\chizhouxueyuan25jike2ban2\models\ ；不要动 PRESS_001；
不要导出 GLB，不要覆盖 .blend，除非我明确发话。

先读：
1. models\HANDOVER.md 的 §0.32（最新状态）+ §0.13~§0.31（前几轮教训）
2. models\PROGRESS.md（§7.22 第二十七轮）
3. models\HANDOVER_ANIMATION.md

环境：
- Blender 5.2.2 LTS，D:\Blender\blender.exe
- 活场景桥 127.0.0.1:9876，客户端 models\scripts\blender_bridge.py
- 无头控制台要 PYTHONIOENCODING=utf-8 PYTHONUTF8=1
- 优先用 blender_bridge.py 的 codefile 执行脚本

当前场景（2026-11-01 第二十七轮，`工厂传送带2.blend` 19:53 已保存）：
- 717 对象 / 680 个 mesh 对象 / 27 empty / 3 相机 / 117 材质 / 64 DEMO / 7 灯 /
  fps 12 / 帧 1~360 / action 146 / 引擎 **CYCLES（4096 spp）** / 960×540
- 相机 `DEMO_CAMERA` 为 **9 段分镜**（第二十七轮，场景内已保存）：
  S01 VISION(1~45) → S02 CHECKWEIGH(46~90) → S03 PACKER 成型筒(91~130) →
  S04 出袋(131~175) → S05 PACKER 全景(176~220) → S06 封口机近景(221~255) →
  S07 封口机广角(256~290) → S08 TABLE(291~312) →
  S09 拉远总镜头(313~360，**+y 侧/设备背面**，终点 eye 9.80,8.20,5.00 lens 34)；
  段间硬切（CONSTANT），时间轴 9 个 marker `S01…S09`；
  备份 action `DEMO_CAMERA动作_BAK_4SHOT`（fake user）；
  脚本 `add_shot_list.py`（幂等）、`render_shot_list.py`
- 视频：`preview/line001_demo_24fps.mp4`（1280×720 / 24 fps / 719 帧 / 29.96 s），
  子帧采样，不改动画数据；脚本 `render_demo_video.py`
- 截图：`preview/stills/`（EEVEE 片源）与 `preview/stills_cycles/`
  （Cycles 256 spp）各 9 张，同名 `01_vision.png` … `09_overview_plus_y.png`；
  脚本 `render_stills_cycles.py`
- 用户另建了一个 `摄像机`（原点，50 mm，未用作 scene camera），不是渲染残留
- FEEDER 底座柜体（第二十六轮）：旧 4 柱 + 平板柜体已删，重建为
  `FEEDER_001__cabinet_*` 7 个对象（panel/frame/dark/plinth/steel/plate/badge，
  共 1368 v / 1196 f）：R2.5 圆角主体、门扇 + 外凸 4 mm 门芯、
  2~3 mm 门缝 + 深色背板、2 套铰链、Ø18 把手、方形锁座 + 锁芯、
  铭牌 + 蓝条 + 4 铆钉、+x 面 6 条百叶、顶盖 6 mm 外伸 + 四边折边、
  四角 12 mm 包边、内缩深灰踢脚；`FEEDER_001__metal_c2c6cb`
  **1128v/624f → 492v/246f**（只留龙门架），`painted_d4d8da` 已删；
  备份 `FEEDER_CABINET_BACKUP_metal/painted`（fake user，不挂对象）；
  脚本 `refine_feeder_cabinet.py` / `render_feeder_cabinet.py`
- FEEDER 取放（第二十五轮）：吸头横移 **已恢复**（x -0.990~-0.7158，
  72 帧一循环；f17~21 料仓取料、f38~47 带面放料），
  `suction_head` / `DEMO_feeder_body/cap/rod` + 两件缸体
  `suction_head__metal_c2c6cb` / `dark_2b3339` 同步 x，缸体 z 仍恒 1.05；
  龙门架**内侧立柱已删**（x -0.860~-0.820、z 0.553~1.050），
  `FEEDER_001__metal_c2c6cb` 1248v/700f → **1128v/624f**，
  保留外侧柱 x -1.120~-1.080（吸头扫掠留 55 mm）；
  脚本 `restore_feeder_pick_place.py` / `remove_feeder_inner_post.py`
- 演示包装袋（第二十四轮）：`DEMO_bag_0/1` 由 8 顶点方盒改为
  342 顶点立式袋（圆角轮廓、袋口凹槽、横向折痕、标签白边、
  封边压纹）；动画关键帧未动；新增封边材质
  `mat_cfd1c7_0.05_0.55_1.00`（116→117）
- 工件流 12 件周期 **180 帧**（第二十三轮，慢 1/3）；
  `DEMO_reject_part` 已删，改由 `DEMO_line_part_3` 在 f≈27 到 x3.63
  被推杆推入回收盒（推板 f30~36、盒盖 f20~76、落盒 f36~66）
- 滑道带面 `PACKER_001__fix_feed_belt`（第二十二轮：3 mm 绿带覆盖
  `fix_feed_slide` 灰滑板，宽 63 mm，两端接 `belt.002` / `feed_belt`）
- 蓝管尾段 3 件 `detail_cw_hose_*`（第二十一轮：接到塔座 + 接头 + 管夹；
  黑斜杆低端已移到侧梁上，不再穿带）
- CHECKWEIGH 剔除推杆 28 件 `detail_cw_push_*`（第二十轮；推板 70×12×44
  圆角板、Ø32 气缸、方管立柱、电磁阀；`DEMO_pusher_rod` 已隐藏）
- 本轮自检（2026-11-01 第二十六轮，帧 1）：FEEDER islands 74 /
  floating **35**（全部为 `cabinet_*` 装饰小件：铰链座/轴、百叶条/遮檐、
  把手支架、拼缝条；端面贴合不计连接）；VISION 7 / CHECKWEIGH 7 /
  PACKER 68；**total 117**；跨设备三角面相交 **8 处**（全部既有）
- 先读 scene.frame_current，不要写死帧号（用户会自己拖播放头）
- FEEDER 吸头（第十八+十九+二十五轮）：横移**已恢复**
  （location.x -0.990~-0.7158）；`suction_head` / `DEMO_feeder_body` /
  `DEMO_feeder_cap` / `DEMO_feeder_rod` 同步横移；
  **缸体两件 `suction_head__metal_c2c6cb` / `suction_head__dark_2b3339`
  已改挂 `FEEDER_001`，补了 location.x 曲线，世界 z 仍恒定
  0.939~1.076 / 1.019~1.029**；只有 `metal_d5d8dc` / `metal_8d9aa0` /
  `painted_2a5fa8` 随 z 曲线上下伸缩（吸嘴世界 z 0.801~0.886）。
  缸体 5 件都应保持**可见**。改前 action 备份：
  `*_BAK_FEEDER_FIX`（4 个，fake user）；缸体回退见 HANDOVER §0.24。
- SEALER islands 590；TABLE islands 320；PACKER 134 mesh
- TABLE_001 有 11 件 TABLE_001__detail_tb_*（第十三轮）
- SEALER_001 有 48 件 SEALER_001__detail_sl_*（第十四轮）
- PACKER_001 有 43 件 *__detail_pk_*（第十五轮）
  + 3 件 *__detail_pneu2_*（第十六轮：落地软管/接头/管夹）
- VISION_001 有 60 件 VISION_001__detail_vs_*（第十七轮：
  灰箱折边/压筋/观察窗/角铁/线槽，白工作台门板/铰链/拉手/踢脚/
  地脚/百叶/斜屏按钮站）
- 活场景文件 **D:\blender-workspace\工厂传送带2.blend**（用户另存，
  mtime 2026-11-01 17:26；第二十~二十六轮补丁只在内存，尚未写回）
- 已完成：VISION 1~96 分拣；12 件铭牌直队；包装装箱；
  CHECKWEIGH 剔除；EEVEE 三点布光；删 PACKER 导辊/膜幅/黑片；
  CHECKWEIGH→PACKER 补带；PACKER 蓝气动站；CHECKWEIGH 检重秤/废料盒；
  TABLE_001 收料台；SEALER_001 封箱机（C 型梁/滚筒/链传动/胶带盘/压头/电机）；
  PACKER_001 包装机（机柜/玻璃罩/漏斗/成型锥/袋钳/膜卷）；
  PACKER 蓝气动站落地 + Ø14 蓝色软管接蓝电控箱底；
  VISION 分拣台灰箱 + 白工作台去乐高感；
  FEEDER 吸头取放横移恢复（取料仓→放带面）+ 删除内侧立柱
  （第二十五轮，取代第十八轮的撤销横移）；
  FEEDER 底座柜体精细化（第二十六轮：带门箱体 + 门缝/铰链/把手/锁/
  百叶/顶盖折边/踢脚，取代原 4 柱 + 平板结构）；
  FEEDER 缸体固定，只留下部金属杆/吸嘴伸缩；
  CHECKWEIGH 剔除推杆精细化（推板/气缸/立柱/电磁阀 28 件）

未完成（按优先级）：
1. 保存 .blend、重渲视频、导出 GLB 均须等我明确发话
2. FEEDER 4 个浮空（check 当前 0，需确认隐藏原件）
3. PACKER 送料“侧向进料”高级方案（HANDOVER.md §0.6.1 方案 B）
4. VISION 分拣节拍强化（检测停顿/状态灯/推杆/翻板）
5. 装箱后箱顶未封箱；DEMO_reject_part 落盒后停留到 360 帧
6. 基础段 8 处既有跨设备相交（是否清零待验收标准）
7. 用户验收 TABLE_001 新细节（11 件 detail_tb；第 116 号材质）
8. 用户验收 SEALER_001 新细节（48 件 detail_sl；
   preview/sealer_refined_*.png）
9. 用户验收 PACKER_001 新细节（43 件 detail_pk；
   preview/packer_refined_*.png）
10. 用户验收 PACKER 气动站落地 + 软管连接（3 件 detail_pneu2；
    preview/packer_air_ground_*.png）；注意重跑第十轮气动站脚本
    会让它重新悬空
11. 用户验收 VISION 分拣台两处部件（60 件 detail_vs；
    preview/vision_box_*.png / vision_bench_*.png）
12. 用户验收 FEEDER 取放（第二十五轮：横移已恢复、内侧立柱已删，
    preview/feeder_pick_place_{front,3q}_f{017,021,030,043}.png）；
    缸体回退见 HANDOVER §0.24；横移曲线来源为 `*_BAK_FEEDER_FIX`
13. 用户验收 CHECKWEIGH 剔除推杆精细化（第二十轮，
    preview/checkweigh_pusher_{front,left,3q}_f{001,031}.png）；
    推板推出时穿 PACKER 滑道台面是既有冲突，待裁决
14. 用户验收蓝管接线 + 黑斜杆修复（第二十一轮，
    preview/checkweigh_hose_fix_{front,3q,close}.png）
15. 用户验收滑板覆盖带面（第二十二轮，
    preview/transfer_cover_{user,top,close}.png）；带面宽 63 mm，
    两端有 6/10 mm 台阶，待裁决是否加宽带面/改滑板
16. 用户验收购并队后的剔除动画（第二十三轮，
    preview/reject_inline_f*.png / reject_user_f*.png）；队列 180 帧，
    360 帧内只剔除一次，是否要每周期剔除待裁决
17. 用户验收演示包装袋精细化（第二十四轮，
    preview/bag_refine_{close,three_quarter,top,bag1_grown,sealed_top,context}.png）；
    新增封边材质 `mat_cfd1c7_0.05_0.55_1.00` 待前端确认
18. 用户验收 FEEDER 底座柜体（第二十六轮，
    preview/feeder_cabinet_{front,3q,side,close,iso_user,iso_side}.png）；
    重点看门缝、把手/锁、铰链、侧面百叶、顶盖折边、踢脚；
    二次修复后侧面已完整（零面积面 0）
19. 橡胶垫外伸待裁决：右前 60×60 垫比踢脚外伸 22 mm，
    四角脚/垫都在（左前被柜体遮挡）；是否缩到 30 mm 或改踢脚形状
20. FEEDER 35 个 floating 装饰件待裁决：`cabinet_*` 的铰链座/轴、
    百叶条/遮檐、把手支架、拼缝条全是端面贴合（<1 mm 搭接），
    按 `check_line001.py` 判浮动；要做 1 mm 嵌入可改
    `refine_feeder_cabinet.py` 后重跑

必须先做：
1) ping 桥：python models\scripts\blender_bridge.py ping
2) 自检前先 bpy.ops.screen.animation_cancel(restore_frame=False)，再 frame_set(1)
3) 核对 717 对象 / 680 mesh 对象 / 64 DEMO / 117 材质 / action 146 /
   9 个分镜 marker / fps 12 / 跨设备 8；不是这个数先查是不是开了旧文件或用户手改了场景
4) 回答时先说“已验证 / 未验证”，不要编造 Blender 里没看到的结果
```

---

## 二、接手后先做的检查

1. `bpy.data.filepath` 应为 `D:\blender-workspace\工厂传送带2.blend`。
   磁盘 mtime **2026-11-01 17:26**，**不含第二十~二十六轮补丁**；
   `工厂传送带1.blend` / `工厂传送带.blend` 都是旧文件，不要打开错。
2. 对象数 **716**（680 个 mesh 对象）；`DEMO_` **64**；材质 **117**；
   fps **12**；帧 1~360；7 盏灯；相机 `Camera` / `DEMO_CAMERA`；
   action **146**（第二十五轮新增 2 条缸体横移 action）。
3. 自检：`check_line001.py` → **11 台设备 floating 全 0**；
   SEALER **590 islands / 0**；TABLE 320；PACKER 257；CHECKWEIGH 249；
   跨设备相交 **8 处**（全部既有）。本轮在帧 238 自检，交接复检帧 6；
   用户正在拖播放头（6/129/238）。静态复检仍按 frame 1，
   跑完恢复用户当前帧。
4. 关键对象应存在：
   - `DEMO_vision_reject` / `DEMO_vision_pass`
   - `DEMO_checkweigh_part_0..3` / `DEMO_feed_part_0..3` / `DEMO_line_part_0..3`
   - `DEMO_bag_0/1`（终点 x8.2 / x8.44）
   - `DEMO_carton_0/1/2` + 3 件 `_flap`
   - `DEMO_reject_part`、`DEMO_pusher_rod`
   - `CHECKWEIGH_001__reject_lid`
   - `CHECKWEIGH_001__belt_transfer*`（带面 + 2 滚筒 + 2 侧梁）
   - 42 件 `PACKER_001__detail_pneu_*`（第十轮）
   - 58 件 `CHECKWEIGH_001__detail_cw_*`（第十一轮）
   - 14 件 `CHECKWEIGH_001__detail_bin_*`（第十二轮）
   - **7 件 `FEEDER_001__cabinet_{panel,frame,dark,plinth,steel,plate,badge}`**
     （第二十六轮）；备份网格 `FEEDER_CABINET_BACKUP_metal`（1128 v）/
     `FEEDER_CABINET_BACKUP_painted`（168 v），fake user、**不挂对象**
   - **11 件 `TABLE_001__detail_tb_*`**（第十三轮：
     bolts / sockets / decks / rail_clamps / guard_rail / door_hw /
     label / nameplate / trim / conduit / conduit_clamps）
   - **48 件 `SEALER_001__detail_sl_*`**（第十四轮：
     feet / chain / chain_guard / beam_caps / motor_body / motor_dark /
     motor_steel / drive_guard / drive_louvers / guide_brackets /
     guide_knobs / guard / guard_caps / panel_grommet / panel_trim /
     guide_edges / labels_yellow / labels_dark / labels_white /
     status_base / roll1_steel / roll1_nut / roll2_steel / roll2_nut /
     head1_steel / head1_dark / head1_rubber / head1_tape /
     head1_bolts / head2_* / sensors / sensor_lens / reflectors /
     cables / cable_clamps / door / door_seam / door_hw / hmi_bezel /
     hmi_screen / estop_ring / estop / button_rings / bolts）
5. 以下应**不存在**：
   - 4 根黄色导板 `*fix_exit_slide_rail_*` / `*fix_feed_slide_rail_*`
   - `DEMO_guide_roll_1/2`
   - `DEMO_film_web` / `DEMO_film_edge` / `DEMO_film_mark_*`
   - `PACKER_001__fix_feed_slide`
   - `PACKER_001__painted_6f7780` / `PACKER_001__painted_e9eae7`
     （旧圆柱 / 旧表盘，第十轮已删除）
   - `DEMO_bin_lid` / `DEMO_bin_lid_root`（第十二轮已删）
   - `FEEDER_001__painted_d4d8da`（第二十六轮已删，数据块在备份里）
   - 2 根旧方形黄色护栏 island（第十三轮已从 `painted_e3b341` 删除，
     改由 `detail_tb_guard_rail` 承担）
6. 关键网格面数：
   - `FEEDER_001__metal_c2c6cb` = **492 顶点 / 246 面**
     （第二十六轮删旧柜体后，只剩龙门架 z 0.553~1.07；
     不能再出现 x -1.215~-0.765、z<0.553 的柜体面）；
   - `FEEDER_001__cabinet_panel` = **512 顶点 / 514 面**
     （主体 +x 面面积应为 **0.11232 m²**，各 cabinet 对象零面积面必须 **0**）；
   - `PACKER_001__painted_2a5fa8` = **32 顶点 / 26 面**（只剩蓝色气管）；
   - `PRESS_001__painted_2277cc` = **280 顶点 / 184 面**（原网格，未动）；
   - `TABLE_001__metal_c2c6cb` = 16 根 T 型槽型材（三角化后 2496 面）；
   - `TABLE_001__metal_b5c2c6` = 2090 面；
   - `TABLE_001__painted_e9eae7` = 1202 面（顶板 + 控制箱）；
   - `TABLE_001__detail_tb_decks` = 1570 面；
   - `SEALER_001__metal_c9ced2` = **2820 面**（C 型梁/腿/门架/导轨）；
   - `SEALER_001__metal_b5c2c6` = **6320 面**（滚筒/轴承座）；
   - `SEALER_001__painted_e3b341` = **1632 面**（3 段折弯导向板）。

---

## 三、当前状态速查

| 项 | 值 |
|---|---|
| 活场景对象 | **716**（680 mesh 对象；含 7 盏灯） |
| `DEMO_` | **64** |
| 材质 | **117**（新增 `mat_899095_0.25_0.55_1.00`、`mat_cfd1c7_0.05_0.55_1.00`） |
| 帧范围 | 1~360 @ **12 fps**（30 s）；相机 `DEMO_CAMERA` |
| 全线 floating | **0**（11 台设备） |
| SEALER | islands **590**，floating 0；48 件 `detail_sl_*` |
| TABLE | islands **320**，floating 0；11 件 `detail_tb_*` |
| PACKER | islands **257**，floating 0 |
| CHECKWEIGH | islands **249**，floating 0 |
| 跨设备相交 | 既有 **8 处** |
| 第十四轮新件 | 48 件 `SEALER_001__detail_sl_*` |
| 第二十五轮 | FEEDER 取放横移恢复；删内侧立柱；`FEEDER_001__metal_c2c6cb` **1128v/624f** |
| 第二十六轮 | FEEDER 底座柜体精细化；7 件 `cabinet_*`（1368v/1196f）；`metal_c2c6cb` **492v/246f**；零面积面 0 |
| 曝光 / World | **-0.3** / 0.06 灰、strength 1.0 |
| `.blend` | `工厂传送带2.blend`，mtime **2026-11-01 17:26**，**不含第二十~二十六轮补丁** |
| 视频 | `packaging_demo.mp4` 仍未重渲 |
| GLB | 未导出 |

---

## 四、硬约束

- 只改 `C:\dev\chizhouxueyuan25jike2ban2\models\`；`PRESS_001` 不动。
- 非用户明确发话：**不导出 GLB、不覆盖 `.blend`**。
- 不用 Draco、不加贴图、不烘焙动画。
- 前端坐标：three.js `(x=输送方向, y=高度, z=横向)`；
  Blender `(x, -z, y)`；导出 `export_yup=True`。
- 材质名：`mat_<hex>_<metal:2f>_<rough:2f>_1.00`。
- 薄板 3mm、中心落面、搭接 >1mm；端面贴合不算连接
  （`check_line001.py` 的 `touches()` 要求 x/y 投影重叠均 >1 mm）。
- **`bmesh.ops.bevel` 的 `offset` 单位是米**：按毫米写的 2.5 / 1.5 / 0.8
  必须 `/1000`，否则 2.5 m 倒角会把盒子压成一堆零面积面、大面消失
  （第二十六轮踩坑）。每个盒子放独立 bmesh 倒角后再合并更稳。
- 静态自检前暂停播放并 `frame_set(1)`；跑完恢复用户帧。
- 不要用 `check_floating.py`（会 `wipe_scene()` 且指向旧仓库）。
- Blender 5.2 的 action 有 slot；DEMO 件每个对象建独立 action。
- 新增灯光（`LIGHT_KEY/FILL/RIM`）不属于设备，整场导出/渲染前需排除。
- **对象定位教训**：红箭头指向的蓝色电箱可能有两个——
  ① `PRESS_001__painted_2277cc`（x -0.283~-0.161、z 0.871~1.454，
     挂在压印机侧面）；
  ② `PACKER_001__painted_2a5fa8` 的小箱体（x 3.62~3.82、y 0.46~0.64、
     z 0.10~0.40，落在落地底座上）。
  先算屏幕投影/看周边设备再动手；§0.12~§0.14 记录过一次误判。
- **TABLE 定位**：产线最后这个双层架子 = `TABLE_001`
  （x7.05~8.62 / y-0.52~0.27 / z0~1.57），控制箱在 -x 端、
  门板朝 **+x**；不要误认成 SEALER 或 PACKER 气动站。
- **SEALER 定位**：红圈里的「黄色方管 + 两卷胶带 + 黑色控制箱 +
  白色后板」= `SEALER_001`（x5.40~7.10），不是 PACKER；
  截图视角在 **-y 侧**。第十四轮已把它重做为 C 型梁/滚筒/链传动/
  胶带盘/压头/电机结构。
- **TABLE 新材质**：`mat_899095_0.25_0.55_1.00`（拉丝不锈钢台板）；
  不要改回共享的 `mat_b5c2c6_0.80_0.25_1.00`（158 个用户）。

---

## 五、已完成（按时间）

1. VISION 1~96 帧剔除/放行（`add_vision_sorting_demo.py`）；
2. 12 件铭牌单车道直队 x0.66→3.80，4 根黄色导板删除
   （`fix_nameplate_straight_queue.py`）；
3. fps 24→12；SEALER 卷标记；两袋终点错开；PACKER 送料穿锥肩段隐藏；
4. 包装装箱：`DEMO_carton_0/1/2` + 3 件 `_flap`（3 mm 壁开口箱，
   箱底 z0.752、箱宽 0.11）；箱 A 接 bag_0（f230）、箱 B 接 bag_1（f310）；
5. PACKER 膜路导辊删除；CHECKWEIGH 剔除（开口回收盒 + 翻盖 + 推杆 +
   `DEMO_reject_part`）；
6. EEVEE 三点布光 + 曝光 -0.3（`improve_eevee_lighting.py`）；
7. PACKER 膜幅/黑边/4 件移动黑片删除；
8. CHECKWEIGH→PACKER 交界补短传送带（`add_checkweigh_transfer_belt.py`）；
9. **PACKER 蓝气动站精细化**（2026-11-01 第十轮）：
   倒角箱体 + 顶盖、门缝/门板/铰链/锁扣/拉手/急停/铭牌、
   压力表组件、6 条百叶、接地柱、警示牌、气缸组件、背部气路快插、
   橡胶垫、地脚螺栓、底座压边（`refine_packer_air_station.py`）。
10. **CHECKWEIGH 检重秤精细化**（2026-11-01 第十一轮）：
   58 件 `detail_cw_*`（HMI/门板/百叶/台面压边/支腿锁母/斜撑/
   推板橡胶面/废料盒卷边等，`refine_checkweigh_station.py`）。
11. **CHECKWEIGH 剔除废料盒精细化**（2026-11-01 第十二轮）：
   14 件 `detail_bin_*` + 删重复盒盖 `DEMO_bin_lid*`
   （`refine_checkweigh_reject_bin.py`）。
12. **TABLE_001 成品收料台精细化**（2026-11-01 第十三轮）：
   16 根型材改 T 型槽、三层折边台板 + 压筋、可调地脚、连续导边、
   黄色护栏、控制箱内凹门/五金/铭牌、下行线管、紧固件
   （`refine_table_rack.py`）。
13. **SEALER_001 胶带封箱机精细化**（2026-11-01 第十四轮）：
   C 型钢侧梁/40×40 腿、10 根带轴承座/贯穿轴滚筒、侧置链传动 +
   链罩、中置绿色环形平带、3 段折弯黄色侧导向板、胶带盘法兰/
   快拆螺母、两个开放框架压头 + 固定前导轨/滑块、床下电机/减速箱/
   传动罩、管护栏、光电眼/线缆、控制箱门板/屏幕/急停、后端折边
   护板、标签/铭牌/螺栓，共 48 件 `detail_sl_*`
   （`refine_sealer.py` / `render_sealer_refined.py`）。
14. **第十五~二十四轮**（详见 HANDOVER §0.20~§0.29）：
   PACKER 43 件 `detail_pk_*`、气动站落地 3 件 `detail_pneu2_*`、
   VISION 60 件 `detail_vs_*`、CHECKWEIGH 推杆 28 件
   `detail_cw_push_*` + 蓝管 3 件 `detail_cw_hose_*`、
   滑板覆盖带面 `fix_feed_belt`、剔除并队（队列 180 帧）、
   演示包装袋 342 v 精细化 + 封边材质。
15. **第二十五轮**：FEEDER 取放横移恢复 + 删除龙门架内侧立柱；
   详见 §0.30，脚本 `restore_feeder_pick_place.py` /
   `remove_feeder_inner_post.py`。
16. **第二十六轮**：FEEDER 底座柜体精细化（见 §0.31）。
   旧柜体 636 v 删除，`FEEDER_001__metal_c2c6cb` 1128v/624f →
   **492v/246f**；新增 7 件 `cabinet_*`（门缝/铰链/把手/锁/百叶/
   顶盖折边/踢脚）；二次修复 bevel 单位错误，零面积面清零；
   脚本 `refine_feeder_cabinet.py` / `render_feeder_cabinet.py`。

---

## 六、未完成 / 下一步（按优先级）

1. **`.blend` 未保存**（最高优先级；用户认可后由用户自己保存）。
   第二十~二十六轮的补丁（含 FEEDER 柜体/动画/删柱、包装袋、剔除并队等）
   只在内存里，重开就丢。
2. **视频/GLB**：`packaging_demo.mp4` 未重渲；GLB 未导出。
3. **FEEDER 4 个浮空**：隐藏原件在原点；本轮 check 显示 0，
   需确认是判定变化还是原件已修。
4. **PACKER 送料更真实**：§0.6.1 方案 B（侧向进料）。
5. **VISION 分拣节拍强化**：检测停顿、状态灯红/绿、推杆、翻板。
6. **装箱后箱顶未封箱**；`DEMO_reject_part` 落盒后停留到 360 帧。
7. **基础段 8 处既有跨设备相交**：是否清零待验收标准。
8. **导出前清理**：`PROGRESS.md` §7；3 盏新灯要排除；
   TABLE 新增材质 `mat_899095_0.25_0.55_1.00` 与袋封边
   `mat_cfd1c7_0.05_0.55_1.00` 需确认前端接受。
9. **FEEDER 取放验收（第二十五轮）**：看
   `preview/feeder_pick_place_{front,3q}_f{017,021,030,043}.png`；
   确认料仓取件、放料贴带、4 周期一致；横梁右段已按用户要求改为悬臂。
10. 若用户不接受控制箱门板/铭牌/线管等附加细节（§0.12 有先例），
    可退回：保留 T 型槽型材、折边台板、地脚、导边；去掉门缝五金/线管。
11. **TABLE 验收**：看 `preview/table_rack_*.png`（13 张），
    重点 3q / front_low / joint / door / belt。
12. **SEALER 验收**：看 `preview/sealer_refined_*.png`（7 张），
    重点 3q / head / side / head_down；若嫌压头导轨/T 形悬臂多余，
    可只删导轨和滑块，但要先补别的支撑，否则 floating 会回升。
13. **FEEDER 柜体验收（第二十六轮）**：看
    `preview/feeder_cabinet_{front,3q,side,close,iso_user,iso_side}.png`；
    重点门缝、把手/锁、铰链、侧面百叶、顶盖折边、踢脚；
    二次修复后侧面完整（零面积面 0，主体 +x 面 0.11232 m²）。
14. **橡胶垫外伸待裁决**：右前 60×60 垫比踢脚外伸 22 mm，
    四角脚/垫都在（左前被柜体遮挡）；是否缩到 30 mm 或改踢脚形状。

---

## 七、关键文件 / 脚本

```text
models/HANDOVER.md                    主交接（§0.31 最新，§0.4~§0.30 历史）
models/HANDOVER_ANIMATION.md          动画逻辑/工艺链
models/PROGRESS.md                    当前进度（§7.21 第二十六轮）
models/HANDOVER_PROMPT.md             本文件（交接提示词）
models/AGENT_SYSTEM_PROMPT.md         可粘贴的系统提示词
models/scripts/blender_bridge.py      活场景桥客户端
models/scripts/check_line001.py       11 台只读自检
models/scripts/refine_feeder_cabinet.py  第二十六轮：柜体重建（幂等）
models/scripts/render_feeder_cabinet.py  第二十六轮：6 张验收预览
models/scripts/restore_feeder_pick_place.py  第二十五轮：恢复取放横移（幂等）
models/scripts/remove_feeder_inner_post.py   第二十五轮：删内侧立柱（幂等）
models/scripts/render_feeder_pick_place.py   第二十五轮：8 张验收预览
models/scripts/refine_sealer.py       第十四轮：SEALER 精细化（幂等）
models/scripts/render_sealer_refined.py 第十四轮：7 张验收预览
models/scripts/refine_table_rack.py   第十三轮：TABLE 精细化（幂等）
models/scripts/render_table_rack.py   第十三轮：13 视角预览
models/scripts/refine_checkweigh_reject_bin.py 第十二轮：废料盒
models/scripts/refine_checkweigh_station.py    第十一轮：检重秤
models/scripts/refine_packer_air_station.py    第十轮：气动站
models/scripts/add_packaging_cartons.py        包装装箱
models/scripts/add_checkweigh_reject_demo.py   CHECKWEIGH 剔除
models/scripts/add_checkweigh_transfer_belt.py 交界补带
models/scripts/improve_eevee_lighting.py       三点布光
models/scripts/check_packaging_cartons.py      装箱 BVH 自检
models/preview/table_rack_*.png                第十三轮 13 张预览
models/preview/sealer_refined_*.png            第十四轮 7 张预览
```

---

## 八、已验证 / 未验证（自查纪律）

- 每次回答先写“已验证”和“未验证”两类；
- Blender 里没看到的，不要写成“已修好”；
- 文件 mtime、对象数、关键帧位置用 `blender_bridge.py code` 实测；
- `bpy.data.is_dirty` 不可靠，看文件 mtime；
- 修改前先 `animation_cancel(restore_frame=False)` + `frame_set(1)`；
- 用户如果处于编辑模式（`bpy.context.mode == 'EDIT_MESH'`），
  灯光/其他对象会选不中，先提醒按 Tab 回物体模式，不要擅自切模式。
