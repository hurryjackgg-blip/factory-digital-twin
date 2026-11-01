"use strict";

/* --------------------------------------------------------------------------
 * Safety PLC Handling Console
 * --------------------------------------------------------------------------
 * The dashboard is intentionally data-driven. Each safety scenario owns the
 * concrete PLC outputs, feedback signals, reset conditions and audit evidence.
 * renderScenario() is the only function that mutates the visible dashboard.
 * ------------------------------------------------------------------------ */

const ICON = {
  shield: "i-shield",
  cpu: "i-cpu",
  stop: "i-stop",
  bolt: "i-bolt",
  brake: "i-brake",
  valve: "i-valve",
  bell: "i-bell",
  lock: "i-lock",
  ticket: "i-ticket",
  check: "i-check",
  clock: "i-clock",
  power: "i-power",
  alert: "i-alert",
  scan: "i-scan",
  reset: "i-reset",
  arrow: "i-arrow",
  link: "i-link",
  flame: "i-flame",
  person: "i-person",
  gauge: "i-gauge",
  feed: "i-feed",
  signal: "i-signal",
  search: "i-search",
  chevron: "i-chevron",
  dot: "i-dot"
};

const svgIcon = (name, className = "") =>
  `<svg${className ? ` class="${className}"` : ""} aria-hidden="true"><use href="#${ICON[name] || name}"></use></svg>`;

const PLC_COMMON = {
  health: [
    { label: "F-CPU 负载", value: "38%", detail: "双通道一致", tone: "good" },
    { label: "安全程序 CRC", value: "PASS", detail: "签名已验证", tone: "good" },
    { label: "PROFIsafe", value: "12 / 12", detail: "无站丢线", tone: "good" }
  ],
  io: [
    { icon: "stop", label: "DI 16", detail: "急停 8/8" },
    { icon: "signal", label: "DO 8", detail: "输出 6/8" },
    { icon: "gauge", label: "AI 4", detail: "模拟量 4/4" },
    { icon: "link", label: "F-NET", detail: "节点 12/12" }
  ],
  tasks: [
    { label: "F-CYCLE", value: "12 ms", detail: "抖动 < 0.3 ms" },
    { label: "F-WD", value: "50 ms", detail: "看门狗正常" },
    { label: "SAFETY SYNC", value: "1 ms", detail: "双 CPU 同步" }
  ]
};

const POLICIES = [
  {
    id: "P1",
    className: "is-p1",
    trigger: "人身 / 火灾 / 漏电",
    caption: "SIL3 · 最高安全优先级",
    actions: ["0 ms 急停", "切断主电源", "STO + 抱闸", "声光 / 消防", "人工双确认"],
    timing: "≤ 100 ms",
    reset: "仅人工复位"
  },
  {
    id: "P2",
    className: "is-p2",
    trigger: "异物 / 供电异常",
    caption: "安全停机 · 禁止自动重启",
    actions: ["停线 + STO", "抱闸 / 隔离", "剔除或切换 UPS", "工单联动", "人工复位"],
    timing: "≤ 150 ms",
    reset: "条件复位"
  },
  {
    id: "P3",
    className: "is-p3",
    trigger: "设备告警 / 超温",
    caption: "降级运行 · 持续监控",
    actions: ["限速 40%", "负载封顶", "强制冷却", "工艺排队", "通知维护"],
    timing: "≤ 1 s",
    reset: "自动降级"
  },
  {
    id: "P4",
    className: "is-p4",
    trigger: "一般提示 / 偏差",
    caption: "不中断生产 · 留痕",
    actions: ["记录事件", "阈值提醒", "推送班组", "趋势观察", "无需停机"],
    timing: "≤ 2 s",
    reset: "无需复位"
  }
];

const SCENARIOS = {
  P1: {
    level: "P1",
    title: "L1 人员进入 · 急停联锁",
    topStatus: "P1 人身急停",
    liveText: "紧急处置",
    eventId: "EVT-20261101-103806",
    summary: {
      source: "安全光栅 LS-03",
      sourceDetail: "BEAM_BLOCKED = TRUE / 通道 A+B",
      decision: "P1 / L1-PERSON",
      decisionDetail: "安全功能 SF-01 / 双通道一致",
      result: "主电已切断",
      resultDetail: "检测至零速 98 ms",
      progress: "3 / 4",
      progressDetail: "等待人工双确认"
    },
    phases: [
      { label: "光栅触发", detail: "10:38:06.114", state: "done" },
      { label: "安全判定", detail: "P1 · 2 ms", state: "done" },
      { label: "急停执行", detail: "主电 0 / 零速", state: "done" },
      { label: "人工复位", detail: "等待双确认", state: "active" }
    ],
    actions: [
      { icon: "stop", title: "急停回路释能", point: "F-DI 01 / E-STOP-01", value: "已断开", detail: "双通道 0 / 0", latency: "0 ms", state: "done" },
      { icon: "power", title: "主接触器切断", point: "F-DO 02 / KM1", value: "OFF", detail: "辅助触点反馈 0", latency: "28 ms", state: "done" },
      { icon: "bolt", title: "伺服安全转矩", point: "F-DO 03 / SERVO STO", value: "已切除", detail: "STO_ACK = 1", latency: "22 ms", state: "done" },
      { icon: "brake", title: "液压抱闸闭合", point: "F-DO 04 / BK-01", value: "已闭合", detail: "压力 6.4 MPa", latency: "36 ms", state: "done" },
      { icon: "cpu", title: "机器人区域保持", point: "F-DO 06 / ROBOT HOLD", value: "HOLD", detail: "区域扫描已确认", latency: "12 ms", state: "done" },
      { icon: "bell", title: "声光报警", point: "DO 09 / TOWER-01", value: "红色频闪", detail: "蜂鸣 105 dB", latency: "0 ms", state: "done" },
      { icon: "lock", title: "人员通道解锁", point: "DO 11 / EXIT-01", value: "UNLOCKED", detail: "逃生通道可用", latency: "8 ms", state: "done" },
      { icon: "ticket", title: "安全事件上报", point: "PROFIsafe / MES", value: "已推送", detail: "EVT-103806 / A 班", latency: "96 ms", state: "done" }
    ],
    conditions: [
      { id: "beam", label: "安全光栅已恢复", detail: "LS-03 通道 A+B 均为无遮挡", status: "done", statusText: "已恢复" },
      { id: "scan", label: "危险区域人员清空", detail: "区域扫描 AI-04：0 人", status: "done", statusText: "已确认" },
      { id: "zero", label: "全部驱动零速", detail: "VFD-01/02 转速 = 0 rpm", status: "done", statusText: "0 rpm" },
      { id: "manual", label: "双人现场复位确认", detail: "需安全工程师 + 班组长", status: "pending", statusText: "待确认" }
    ],
    restart: {
      title: "人身危险已解除",
      description: "急停链保持锁定，现场双人确认后方可恢复主电源。"
    },
    blocked: ["自动启动", "远程启动", "安全门旁路", "抱闸释放"],
    recovery: ["双人复位", "主电自检", "低速点动", "恢复自动"],
    evidence: [
      { time: "10:38:06.114", title: "光栅遮挡", detail: "LS-03 = BLOCKED", state: "warning" },
      { time: "10:38:06.116", title: "P1 判定", detail: "SF-01 / 2 ms" },
      { time: "10:38:06.144", title: "主电切断", detail: "KM1 = OFF" },
      { time: "10:38:06.156", title: "STO 反馈", detail: "STO_ACK = 1" },
      { time: "10:38:06.192", title: "抱闸反馈", detail: "BK-01 = CLOSED" },
      { time: "10:38:06.212", title: "设备零速", detail: "0 rpm / 98 ms" }
    ],
    stats: [
      { label: "安全判定", value: "2 ms", note: "双通道一致" },
      { label: "停机动作", value: "36 ms", note: "全部反馈确认" },
      { label: "残余风险", value: "0", note: "区域已隔离" }
    ],
    totalResponse: "98 ms",
    audit: [
      { time: "10:38:06.114", title: "P1 输入触发", detail: "LS-03 安全光栅双通道同时遮挡。", state: "warning" },
      { time: "10:38:06.116", title: "安全 PLC 判定 P1", detail: "F-CPU 执行 SF-01 人身保护功能，双通道结果一致。", state: "warning" },
      { time: "10:38:06.144", title: "主电源接触器断开", detail: "F-DO 02 输出 0，KM1 辅助触点反馈已确认。", state: "" },
      { time: "10:38:06.192", title: "驱动进入安全状态", detail: "STO 已切除，液压抱闸闭合，全轴零速。", state: "" },
      { time: "10:38:06.210", title: "人工复位门保持关闭", detail: "等待安全工程师和班组长双人现场确认。", state: "warning" }
    ]
  },
  P2: {
    level: "P2",
    title: "L2 金属异物 · 安全停机",
    topStatus: "P2 异物停机",
    liveText: "正在处置",
    eventId: "EVT-20261101-104218",
    summary: {
      source: "金属探测器 MD-001",
      sourceDetail: "METAL_DETECT = TRUE / 置信度 96%",
      decision: "P2 / L2-FEED",
      decisionDetail: "安全功能 SF-07 / 双通道一致",
      result: "设备已零速",
      resultDetail: "检测至抱闸 38 ms",
      progress: "3 / 4",
      progressDetail: "等待人工复位"
    },
    phases: [
      { label: "检测触发", detail: "10:42:18.092", state: "done" },
      { label: "安全判定", detail: "P2 · 12 ms", state: "done" },
      { label: "联锁执行", detail: "全部反馈确认", state: "done" },
      { label: "条件复位", detail: "等待人工确认", state: "active" }
    ],
    actions: [
      { icon: "stop", title: "停止皮带驱动", point: "DO 02 / VFD-02", value: "OFF", detail: "运行字 = 0 / 抱闸允许", latency: "41 ms", state: "done" },
      { icon: "bolt", title: "伺服安全转矩", point: "F-DO 01 / SERVO STO", value: "已切除", detail: "STO_ACK = 1", latency: "23 ms", state: "done" },
      { icon: "brake", title: "液压抱闸闭合", point: "DO 03 / BK-02", value: "已闭合", detail: "压力 6.2 MPa", latency: "38 ms", state: "done" },
      { icon: "valve", title: "异物剔除阀动作", point: "DO 07 / YV-07", value: "已动作", detail: "脉冲 800 ms", latency: "12 ms", state: "done" },
      { icon: "feed", title: "上游给料联锁", point: "F-DO 05 / FEED", value: "已保持", detail: "禁止继续送料", latency: "18 ms", state: "done" },
      { icon: "bell", title: "现场声光报警", point: "DO 09 / TOWER-01", value: "红色频闪", detail: "蜂鸣 105 dB", latency: "0 ms", state: "done" },
      { icon: "lock", title: "安全门保持锁定", point: "F-DO 06 / LOCK-02", value: "LOCKED", detail: "门磁闭合 / 未旁路", latency: "9 ms", state: "done" },
      { icon: "ticket", title: "MES 维护工单", point: "PROFIsafe / MES", value: "已推送", detail: "EM-20261101-0413", latency: "214 ms", state: "done" }
    ],
    conditions: [
      { id: "metal", label: "异物已从皮带清除", detail: "MD-001 连续 3 周期无金属信号", status: "done", statusText: "已清除" },
      { id: "scan", label: "危险区域已清空", detail: "安全光栅 LS-03 / 区域扫描正常", status: "done", statusText: "已确认" },
      { id: "zero", label: "驱动保持零速", detail: "VFD-02 = 0 rpm / 抱闸已闭合", status: "done", statusText: "0 rpm" },
      { id: "manual", label: "安全工程师现场复位", detail: "需现场确认异物与设备状态", status: "pending", statusText: "待复位" }
    ],
    restart: {
      title: "危险已消除",
      description: "设备停留在安全状态，允许进入人工确认流程。"
    },
    blocked: ["自动启动", "远程启动", "工艺联锁旁路", "抱闸释放"],
    recovery: ["人工复位", "联锁再上电", "低速验证", "恢复自动"],
    evidence: [
      { time: "10:42:18.092", title: "金属检出", detail: "MD-001 = TRUE", state: "warning" },
      { time: "10:42:18.104", title: "安全判定", detail: "P2 / L2-FEED" },
      { time: "10:42:18.127", title: "停机命令", detail: "DO 02 = 0" },
      { time: "10:42:18.150", title: "STO 反馈", detail: "STO_ACK = 1" },
      { time: "10:42:18.165", title: "抱闸反馈", detail: "BK-02 = CLOSED" },
      { time: "10:42:18.264", title: "设备零速", detail: "0 rpm / 172 ms" }
    ],
    stats: [
      { label: "平均响应", value: "27 ms", note: "较基线快 32%" },
      { label: "动作成功率", value: "100%", note: "8 / 8 已确认" },
      { label: "自动重试", value: "0", note: "策略禁止重试" }
    ],
    totalResponse: "172 ms",
    audit: [
      { time: "10:42:18.092", title: "金属异物检出", detail: "MD-001 输出 TRUE，置信度 96%，触发安全输入 F-DI 07。", state: "warning" },
      { time: "10:42:18.104", title: "安全 PLC 判定 P2", detail: "SF-07 在 12 ms 内完成双通道一致性校验，决策为 L2-FEED 停机。", state: "warning" },
      { time: "10:42:18.127", title: "皮带驱动停机", detail: "DO 02 输出 0，VFD-02 收到停止命令；上游给料同步保持。", state: "" },
      { time: "10:42:18.165", title: "抱闸闭合确认", detail: "BK-02 压力 6.2 MPa，辅助触点反馈 CLOSED；STO_ACK 已置位。", state: "" },
      { time: "10:42:18.264", title: "设备达到零速", detail: "VFD-02 编码器反馈 0 rpm，安全门保持锁定。", state: "" },
      { time: "10:42:18.306", title: "人工复位门保持关闭", detail: "等待安全工程师确认异物清除、区域清空与设备状态。", state: "warning" }
    ]
  },
  P3: {
    level: "P3",
    title: "L3 主轴超温 · 降级运行",
    topStatus: "P3 设备告警",
    liveText: "降级运行",
    eventId: "EVT-20261101-111236",
    summary: {
      source: "主轴温度传感器 TE-02",
      sourceDetail: "TEMP = 78.4 °C / 阈值 75 °C",
      decision: "P3 / L3-DERATE",
      decisionDetail: "设备保护 / 非安全停机",
      result: "已限速 40%",
      resultDetail: "主轴温度趋势下降",
      progress: "2 / 4",
      progressDetail: "冷却与维护确认中"
    },
    phases: [
      { label: "超温触发", detail: "11:12:36.406", state: "done" },
      { label: "策略判定", detail: "P3 · 8 ms", state: "done" },
      { label: "降级执行", detail: "限速 40%", state: "active" },
      { label: "恢复确认", detail: "等待温度回落", state: "wait" }
    ],
    actions: [
      { icon: "gauge", title: "主轴限速至 40%", point: "AO 02 / SPEED LIMIT", value: "1,200 rpm", detail: "上限 3,000 rpm", latency: "22 ms", state: "done" },
      { icon: "bolt", title: "负载上限封顶", point: "DB_DRIVE / LOAD LIMIT", value: "55%", detail: "防止继续升温", latency: "18 ms", state: "done" },
      { icon: "bell", title: "冷却系统全功率", point: "DO 12 / COOL-02", value: "100%", detail: "泵 / 风机已启动", latency: "6 ms", state: "done" },
      { icon: "feed", title: "上游节拍排队", point: "MES / BUFFER-01", value: "HOLD", detail: "避免下游堵料", latency: "70 ms", state: "done" },
      { icon: "alert", title: "操作台黄色告警", point: "DO 10 / TOWER-02", value: "琥珀色", detail: "提示降级运行", latency: "0 ms", state: "done" },
      { icon: "ticket", title: "维护工程师通知", point: "MES / NOTIFY", value: "已发送", detail: "工单 EM-20261101-1112", latency: "430 ms", state: "done" },
      { icon: "cpu", title: "趋势采样加速", point: "AI 02 / 100 ms", value: "10 Hz", detail: "温度曲线留痕", latency: "0 ms", state: "done" },
      { icon: "lock", title: "限制手动超频", point: "HMI / OVERRIDE", value: "LOCKED", detail: "需维护权限解除", latency: "4 ms", state: "done" }
    ],
    conditions: [
      { id: "temp", label: "主轴温度低于 70 °C", detail: "当前 73.8 °C，趋势下降", status: "pending", statusText: "冷却中" },
      { id: "cooling", label: "冷却回路流量正常", detail: "流量 12.6 L/min / 目标 ≥ 11", status: "done", statusText: "已确认" },
      { id: "maintenance", label: "维护工程师已到场", detail: "工单 EM-20261101-1112", status: "pending", statusText: "待到场" },
      { id: "manual", label: "降级模式确认", detail: "班组长接受限速生产", status: "done", statusText: "已确认" }
    ],
    restart: {
      title: "设备可维持降级运行",
      description: "不执行安全停机；温度与维护确认完成前，禁止恢复满负荷。"
    },
    blocked: ["恢复满负荷", "手动超频", "冷却旁路"],
    recovery: ["温度达标", "维护确认", "限速验证", "恢复节拍"],
    evidence: [
      { time: "11:12:36.406", title: "温度越限", detail: "TE-02 = 78.4 °C", state: "warning" },
      { time: "11:12:36.414", title: "P3 判定", detail: "DERATE / 8 ms" },
      { time: "11:12:36.436", title: "限速命令", detail: "AO 02 = 40%" },
      { time: "11:12:36.442", title: "冷却启动", detail: "COOL-02 = 100%" },
      { time: "11:12:36.506", title: "节拍排队", detail: "BUFFER-01 = HOLD" },
      { time: "11:13:02.180", title: "温度回落", detail: "73.8 °C / -4.6 °C" }
    ],
    stats: [
      { label: "判定时间", value: "8 ms", note: "阈值滞回有效" },
      { label: "产能影响", value: "-18%", note: "降级运行" },
      { label: "安全停机", value: "0", note: "未触发 P1/P2" }
    ],
    totalResponse: "100 ms",
    audit: [
      { time: "11:12:36.406", title: "主轴温度越限", detail: "TE-02 达到 78.4 °C，超过 P3 阈值 75 °C。", state: "warning" },
      { time: "11:12:36.414", title: "设备保护策略触发", detail: "安全 PLC 判定为 P3 降级运行，不执行安全停机。", state: "warning" },
      { time: "11:12:36.436", title: "主轴限速", detail: "速度上限降至 1,200 rpm，负载上限封顶 55%。", state: "" },
      { time: "11:12:36.442", title: "冷却系统全功率", detail: "冷却泵和风机启动，流量达到 12.6 L/min。", state: "" },
      { time: "11:12:36.506", title: "上游节拍保持", detail: "缓存区进入 HOLD，维护工单已推送至值班工程师。", state: "" }
    ]
  },
  P4: {
    level: "P4",
    title: "L4 皮带张力偏差 · 提示",
    topStatus: "P4 一般提示",
    liveText: "已记录",
    eventId: "EVT-20261101-114503",
    summary: {
      source: "皮带张力传感器 PT-01",
      sourceDetail: "TENSION = 46 N / 基准 52 N",
      decision: "P4 / L4-ADVISORY",
      decisionDetail: "趋势偏差 / 无安全风险",
      result: "生产保持运行",
      resultDetail: "仅推送提醒与工单",
      progress: "4 / 4",
      progressDetail: "无需复位"
    },
    phases: [
      { label: "偏差识别", detail: "11:45:03.204", state: "done" },
      { label: "风险评估", detail: "P4 · 11 ms", state: "done" },
      { label: "提醒推送", detail: "班组已接收", state: "done" },
      { label: "趋势留痕", detail: "自动归档", state: "done" }
    ],
    actions: [
      { icon: "ticket", title: "生成观察工单", point: "MES / OBSERVE", value: "已创建", detail: "WO-20261101-1145", latency: "44 ms", state: "done" },
      { icon: "bell", title: "操作台提示", point: "DO 10 / TOWER-02", value: "黄色慢闪", detail: "仅提示 / 不蜂鸣", latency: "0 ms", state: "done" },
      { icon: "person", title: "推送当班班组", point: "MES / GROUP-A", value: "已送达", detail: "A 班全员已读", latency: "180 ms", state: "done" },
      { icon: "gauge", title: "张力趋势采样", point: "AI 03 / 500 ms", value: "2 Hz", detail: "保留 30 天", latency: "0 ms", state: "done" },
      { icon: "feed", title: "生产节拍保持", point: "VFD-02 / RUN", value: "RUN", detail: "无降速 / 无停机", latency: "0 ms", state: "done" },
      { icon: "cpu", title: "阈值滞回更新", point: "DB_SAFETY / P4", value: "46–58 N", detail: "防止频繁告警", latency: "2 ms", state: "done" },
      { icon: "search", title: "相邻测点交叉校验", point: "PT-02 / PT-01", value: "偏差 4 N", detail: "未发现断带风险", latency: "16 ms", state: "done" },
      { icon: "shield", title: "安全联锁保持就绪", point: "SF-07 / ARMED", value: "ARMED", detail: "未触发停机", latency: "0 ms", state: "done" }
    ],
    conditions: [
      { id: "trend", label: "趋势未继续恶化", detail: "最近 5 min 波动 < 2 N", status: "done", statusText: "稳定" },
      { id: "alert", label: "班组已接收提醒", detail: "A 班 4 人已读", status: "done", statusText: "已送达" },
      { id: "risk", label: "安全阈值未触发", detail: "P2 阈值 ≥ 70 N 未命中", status: "done", statusText: "无风险" },
      { id: "record", label: "观察工单已归档", detail: "WO-20261101-1145", status: "done", statusText: "已归档" }
    ],
    restart: {
      title: "无需安全复位",
      description: "设备保持自动运行，观察工单与趋势记录已进入维护队列。"
    },
    blocked: ["强制屏蔽 P2", "修改安全阈值"],
    recovery: ["持续观察", "周检确认", "阈值复核", "自动归档"],
    evidence: [
      { time: "11:45:03.204", title: "张力偏低", detail: "PT-01 = 46 N", state: "warning" },
      { time: "11:45:03.215", title: "P4 评估", detail: "ADVISORY / 11 ms" },
      { time: "11:45:03.259", title: "工单创建", detail: "WO-20261101-1145" },
      { time: "11:45:03.384", title: "班组推送", detail: "GROUP-A / 4 人" },
      { time: "11:45:03.460", title: "交叉校验", detail: "Δ = 4 N" },
      { time: "11:45:05.000", title: "趋势稳定", detail: "生产保持 RUN" }
    ],
    stats: [
      { label: "停机时间", value: "0 s", note: "生产未中断" },
      { label: "提醒送达", value: "100%", note: "A 班已读" },
      { label: "安全联锁", value: "ARMED", note: "持续在线" }
    ],
    totalResponse: "180 ms",
    audit: [
      { time: "11:45:03.204", title: "皮带张力偏差", detail: "PT-01 测量值 46 N，低于基准 52 N，未触及安全阈值。", state: "warning" },
      { time: "11:45:03.215", title: "P4 策略评估", detail: "安全 PLC 判定为一般提示，不执行降速或停机。", state: "" },
      { time: "11:45:03.259", title: "观察工单创建", detail: "WO-20261101-1145 已进入维护队列，保留趋势数据。", state: "" },
      { time: "11:45:03.384", title: "班组提醒送达", detail: "A 班 4 名成员已接收，操作台黄色提示慢闪。", state: "" },
      { time: "11:45:03.460", title: "相邻测点交叉校验", detail: "PT-02 与 PT-01 偏差 4 N，未识别断带风险。", state: "" }
    ]
  }
};

const appState = {
  scenarioKey: "P2",
  scenario: null,
  eventClosed: false,
  toastTimer: null,
  lastFocus: null
};
/* --------------------------------------------------------------------------
 * Rendering
 * ------------------------------------------------------------------------ */

const byId = (id) => document.getElementById(id);

function cloneScenario(key) {
  const source = SCENARIOS[key] || SCENARIOS.P2;
  return JSON.parse(JSON.stringify(source));
}

function getDoneConditions() {
  return appState.scenario.conditions.filter((item) => item.status === "done").length;
}

function renderPlcState() {
  byId("plcHealthRow").innerHTML = PLC_COMMON.health.map((item) => `
    <div class="health-metric">
      <span>${item.label}</span>
      <b>${item.value}</b>
      <small>${item.detail}</small>
    </div>
  `).join("");

  byId("ioRack").innerHTML = PLC_COMMON.io.map((item) => `
    <div class="io-module">
      ${svgIcon(item.icon)}
      <b>${item.label}</b>
      <span>${item.detail}</span>
    </div>
  `).join("");

  const loopMap = {
    P1: [
      { icon: "person", label: "LS-03", status: "遮挡触发", state: "danger" },
      { icon: "cpu", label: "F-CPU", status: "P1 / 2 ms", state: "active" },
      { icon: "power", label: "KM1", status: "主电 OFF", state: "active" },
      { icon: "brake", label: "BK-01", status: "抱闸闭合", state: "active" }
    ],
    P2: [
      { icon: "search", label: "MD-001", status: "金属检出", state: "danger" },
      { icon: "cpu", label: "F-CPU", status: "P2 / 12 ms", state: "active" },
      { icon: "bolt", label: "STO", status: "转矩切除", state: "active" },
      { icon: "brake", label: "BK-02", status: "抱闸闭合", state: "active" }
    ],
    P3: [
      { icon: "gauge", label: "TE-02", status: "78.4 °C", state: "danger" },
      { icon: "cpu", label: "F-CPU", status: "P3 / 8 ms", state: "active" },
      { icon: "gauge", label: "SPEED", status: "限速 40%", state: "active" },
      { icon: "bell", label: "COOL-02", status: "冷却 100%", state: "active" }
    ],
    P4: [
      { icon: "gauge", label: "PT-01", status: "张力偏差", state: "active" },
      { icon: "cpu", label: "F-CPU", status: "P4 / 11 ms", state: "" },
      { icon: "shield", label: "SF-07", status: "ARMED", state: "" },
      { icon: "feed", label: "VFD-02", status: "保持 RUN", state: "" }
    ]
  };

  const loop = loopMap[appState.scenarioKey] || loopMap.P2;
  byId("safetyLoop").innerHTML = loop.map((node) => `
    <div class="loop-node ${node.state ? `is-${node.state}` : ""}">
      <div class="loop-node__icon">${svgIcon(node.icon)}</div>
      <b>${node.label}</b>
      <span>${node.status}</span>
    </div>
  `).join("");

  byId("taskGrid").innerHTML = PLC_COMMON.tasks.map((task) => `
    <div class="task-cell">
      <span>${task.label}</span>
      <b>${task.value}</b>
      <small>${task.detail}</small>
    </div>
  `).join("");
}

function renderIncident() {
  const scenario = appState.scenario;
  const levelClass = scenario.level === "P1" ? " is-p1" : scenario.level === "P3" ? " is-p3" : scenario.level === "P4" ? " is-p4" : "";

  byId("eventLevel").className = `event-level${levelClass}`;
  byId("eventLevel").textContent = scenario.level;
  byId("incidentTitle").textContent = scenario.title;
  byId("eventId").textContent = scenario.eventId;

  const liveText = appState.eventClosed ? "复位完成" : scenario.liveText;
  const liveBadge = document.querySelector(".live-badge");
  liveBadge.innerHTML = `<i></i>${liveText}`;
  liveBadge.style.color = appState.eventClosed ? "var(--green)" : "";
  liveBadge.style.borderColor = appState.eventClosed ? "rgba(66,227,164,.28)" : "";
  liveBadge.style.background = appState.eventClosed ? "rgba(66,227,164,.08)" : "";

  byId("triggerSource").textContent = scenario.summary.source;
  byId("triggerDetail").textContent = scenario.summary.sourceDetail;
  byId("safetyDecision").textContent = scenario.summary.decision;
  byId("decisionDetail").textContent = scenario.summary.decisionDetail;
  byId("responseResult").textContent = scenario.summary.result;
  byId("responseDetail").textContent = scenario.summary.resultDetail;

  const done = getDoneConditions();
  byId("progressText").textContent = appState.eventClosed ? "4 / 4" : `${done} / 4`;
  byId("progressDetail").textContent = appState.eventClosed ? "复位完成，联锁已释放" : scenario.summary.progressDetail;

  const phases = scenario.phases.map((item) => ({ ...item }));
  if (appState.eventClosed) {
    phases.forEach((phase) => { phase.state = "done"; phase.detail = "已完成"; });
  }

  const activeIndex = phases.findIndex((phase) => phase.state === "active");
  const progressIndex = activeIndex >= 0 ? activeIndex : phases.filter((phase) => phase.state === "done").length - 1;
  const lineWidth = Math.max(0, Math.min(75, (progressIndex / 3) * 75));

  byId("phaseTrack").innerHTML = `
    <div class="phase-progress-line" style="width:${lineWidth}%"></div>
    ${phases.map((phase) => {
      const icon = phase.state === "done" ? "check" : phase.state === "active" ? "alert" : "clock";
      return `
        <div class="phase-step is-${phase.state}">
          <div class="phase-node">${svgIcon(icon)}</div>
          <b>${phase.label}</b>
          <span>${phase.detail}</span>
        </div>
      `;
    }).join("")}
  `;

  byId("actionGrid").innerHTML = scenario.actions.map((action) => {
    const stateIcon = action.state === "done" ? "check" : action.state === "active" ? "clock" : "dot";
    return `
      <div class="action-item ${action.state === "active" ? "is-active" : action.state === "wait" ? "is-wait" : ""}">
        <div class="action-item__top">
          <div class="action-item__icon">${svgIcon(action.icon)}</div>
          <div class="action-item__title">
            <b>${action.title}</b>
            <span>${action.point}</span>
          </div>
          <div class="action-state">${svgIcon(stateIcon)}</div>
        </div>
        <div class="action-item__bottom">
          <div class="action-value">
            <b>${action.value}</b>
            <span>${action.detail}</span>
          </div>
          <div class="action-latency"><b>${action.latency}</b>响应</div>
        </div>
      </div>
    `;
  }).join("");

  const outcomeMap = {
    P1: { note: "主电与驱动已隔离 · 现场双人确认前禁止恢复", signals: ["KM1 OFF", "STO ACTIVE", "EXIT UNLOCKED"] },
    P2: { note: "自动重启已锁定 · 复位前需完成 4 项条件确认", signals: ["DRIVE OFF", "BRAKE CLOSED", "FEED HOLD"] },
    P3: { note: "安全联锁保持就绪 · 温度达标前禁止恢复满负荷", signals: ["SPEED 40%", "COOL 100%", "BUFFER HOLD"] },
    P4: { note: "生产保持运行 · 偏差已进入趋势观察队列", signals: ["PROCESS RUN", "SF-07 ARMED", "RECORD SAVED"] }
  };
  const outcome = outcomeMap[scenario.level] || outcomeMap.P2;
  byId("incidentOutcome").innerHTML = `
    <div class="incident-outcome__lock">${svgIcon(appState.eventClosed ? "reset" : "lock")}<span>${appState.eventClosed ? "联锁已释放" : "安全联锁已生效"}</span></div>
    <div class="incident-outcome__note">${appState.eventClosed ? "复位完成 · 受控恢复序列已启动" : outcome.note}</div>
    <div class="incident-outcome__signals">
      ${outcome.signals.map((signal, index) => `<span class="outcome-signal ${index === 2 && !appState.eventClosed ? "is-warning" : ""}">${signal}</span>`).join("")}
    </div>
  `;
}

function renderResetGate() {
  const scenario = appState.scenario;
  const done = getDoneConditions();
  const pending = 4 - done;
  const noResetNeeded = scenario.level === "P4";
  const canReset = pending === 0 && !noResetNeeded && !appState.eventClosed;

  byId("progressRing").style.setProperty("--progress", String(appState.eventClosed ? 100 : (done / 4) * 100));
  byId("progressRingValue").textContent = appState.eventClosed ? "4/4" : `${done}/4`;
  byId("restartTitle").textContent = appState.eventClosed ? "复位完成" : scenario.restart.title;
  byId("restartDescription").textContent = appState.eventClosed
    ? "联锁已释放，设备可进入受控恢复序列。"
    : scenario.restart.description;

  byId("conditionList").innerHTML = scenario.conditions.map((condition) => `
    <div class="condition-item ${condition.status === "pending" ? "is-pending" : ""}">
      <div class="condition-check">${svgIcon(condition.status === "pending" ? "clock" : "check")}</div>
      <div class="condition-copy">
        <b>${condition.label}</b>
        <span>${condition.detail}</span>
      </div>
      <div class="condition-status">${appState.eventClosed ? "已完成" : condition.statusText}</div>
    </div>
  `).join("");

  const lockState = byId("lockState");
  lockState.classList.toggle("is-open", appState.eventClosed || noResetNeeded);
  lockState.innerHTML = appState.eventClosed
    ? `${svgIcon("reset")}<span>已释放</span>`
    : noResetNeeded
      ? `${svgIcon("shield")}<span>仅记录</span>`
      : `${svgIcon("lock")}<span>联锁中</span>`;

  const authorizeButton = byId("authorizeButton");
  const pendingManual = scenario.conditions.find((condition) => condition.id === "manual" && condition.status === "pending");
  const pendingMaintenance = scenario.conditions.find((condition) => condition.id === "maintenance" && condition.status === "pending");
  const canAuthorize = Boolean(pendingManual || pendingMaintenance) && !appState.eventClosed;

  authorizeButton.disabled = !canAuthorize;
  authorizeButton.querySelector("span").textContent = pendingMaintenance
    ? "模拟维护工程师到场确认"
    : noResetNeeded
      ? "当前无需人工确认"
      : appState.eventClosed
        ? "人工确认已完成"
        : "模拟安全工程师现场确认";

  const resetButton = byId("resetButton");
  resetButton.disabled = !canReset;
  byId("resetButtonText").textContent = appState.eventClosed
    ? "复位已完成"
    : noResetNeeded
      ? "无需安全复位"
      : pending === 0
        ? "执行安全复位"
        : "等待人工复位";

  byId("blockedActions").innerHTML = scenario.blocked
    .map((item) => `<span class="blocked-chip">${item}</span>`)
    .join("");

  const sequenceDone = appState.eventClosed ? scenario.recovery.length : 0;
  byId("recoveryCount").textContent = `${sequenceDone} / ${scenario.recovery.length}`;
  byId("sequenceTrack").innerHTML = scenario.recovery.map((step, index) => `
    <div class="sequence-step ${index < sequenceDone ? "is-done" : ""}">${step}</div>
  `).join("");
}

function renderPolicies() {
  byId("policyList").innerHTML = POLICIES.map((policy) => `
    <button class="policy-row ${policy.className} ${policy.id === appState.scenarioKey ? "is-selected" : ""}"
      type="button" data-level="${policy.id}" aria-pressed="${policy.id === appState.scenarioKey}">
      <div class="policy-trigger">
        <span class="policy-level">${policy.id}</span>
        <span class="policy-name"><b>${policy.trigger}</b><span>${policy.caption}</span></span>
      </div>
      <div class="policy-actions">
        ${policy.actions.map((action) => `<span class="policy-action-chip">${action}</span>`).join("")}
      </div>
      <div class="policy-timing"><b>${policy.timing}</b><span>${policy.reset}</span></div>
    </button>
  `).join("");
}

function renderEvidence() {
  const scenario = appState.scenario;
  byId("totalResponse").textContent = scenario.totalResponse;
  byId("evidenceTrack").innerHTML = scenario.evidence.map((item) => `
    <div class="evidence-node ${item.state === "warning" ? "is-warning" : ""}">
      <span class="evidence-time">${item.time}</span>
      <b>${item.title}</b>
      <small>${item.detail}</small>
    </div>
  `).join("");

  byId("evidenceStats").innerHTML = scenario.stats.map((stat) => `
    <div class="evidence-stat">
      <span>${stat.label}</span>
      <b>${stat.value}</b>
      <small>${stat.note}</small>
    </div>
  `).join("");
}

function renderHeader() {
  const scenario = appState.scenario;
  const topEvent = byId("topEventStatus");
  topEvent.classList.toggle("is-warning", !appState.eventClosed);
  topEvent.classList.toggle("is-good", appState.eventClosed);
  topEvent.innerHTML = `<span class="status-dot"></span>${appState.eventClosed ? `${scenario.level} 处置完成` : scenario.topStatus}`;
  byId("headerCycle").textContent = PLC_COMMON.tasks[0].value;
}

function renderDrawer() {
  const scenario = appState.scenario;
  const logs = scenario.audit.slice();
  if (appState.eventClosed) {
    logs.push({
      time: "当前",
      title: "安全复位完成",
      detail: "所有复位条件已满足，联锁状态由 LOCKED 切换为 RELEASED。",
      state: ""
    });
  }

  byId("drawerSummary").innerHTML = `
    <h3>${scenario.level} · ${scenario.title}</h3>
    <p>${scenario.eventId}　|　${scenario.summary.decision}　|　总响应 ${scenario.totalResponse}。处置过程由安全 PLC 自动执行并逐点确认反馈，人工复位门在条件满足前保持锁定。</p>
  `;

  byId("auditLog").innerHTML = logs.map((log) => `
    <div class="audit-row ${log.state === "warning" ? "is-warning" : ""}">
      <time>${log.time}</time>
      <b>${log.title}</b>
      <p>${log.detail}</p>
    </div>
  `).join("");
}

function renderScenario() {
  renderHeader();
  renderPlcState();
  renderIncident();
  renderResetGate();
  renderPolicies();
  renderEvidence();
  renderDrawer();
}

/* --------------------------------------------------------------------------
 * Interactions
 * ------------------------------------------------------------------------ */

function showToast(message, isError = false) {
  const toast = byId("toast");
  toast.textContent = message;
  toast.classList.toggle("is-error", isError);
  toast.classList.add("is-visible");
  window.clearTimeout(appState.toastTimer);
  appState.toastTimer = window.setTimeout(() => toast.classList.remove("is-visible"), 2600);
}

function selectScenario(level) {
  if (!SCENARIOS[level]) return;
  appState.scenarioKey = level;
  appState.scenario = cloneScenario(level);
  appState.eventClosed = false;
  renderScenario();
  showToast(`已切换至 ${level} 处置演练：${appState.scenario.title}`);
}

function authorizeManualCondition() {
  const scenario = appState.scenario;
  if (appState.eventClosed) return;

  const pendingManual = scenario.conditions.find((condition) => condition.id === "manual" && condition.status === "pending");
  const pendingMaintenance = scenario.conditions.find((condition) => condition.id === "maintenance" && condition.status === "pending");
  const target = pendingMaintenance || pendingManual;

  if (!target) {
    showToast("当前没有可执行的人工确认项", true);
    return;
  }

  target.status = "done";
  target.statusText = pendingMaintenance ? "已到场" : "已确认";
  scenario.audit.push({
    time: "当前",
    title: pendingMaintenance ? "维护工程师到场确认" : "安全工程师现场复位确认",
    detail: `${target.label}：${target.detail}，权限校验通过。`,
    state: ""
  });

  const pending = 4 - getDoneConditions();
  renderScenario();
  showToast(pending === 0 ? "全部复位条件已满足，安全复位按钮已解锁" : `人工确认完成，仍有 ${pending} 项条件待满足`);
}

function executeSafetyReset() {
  const scenario = appState.scenario;
  const pending = 4 - getDoneConditions();
  if (pending > 0 || scenario.level === "P4" || appState.eventClosed) return;

  appState.eventClosed = true;
  scenario.phases.forEach((phase) => {
    phase.state = "done";
    phase.detail = "已完成";
  });
  scenario.summary.result = "复位完成";
  scenario.summary.resultDetail = "联锁已释放 / 进入受控恢复";
  scenario.summary.progressDetail = "复位完成，联锁已释放";

  renderScenario();
  showToast("安全复位完成：联锁已释放，受控恢复序列已启动");
}

function openAuditDrawer() {
  appState.lastFocus = document.activeElement;
  byId("auditDrawer").classList.add("is-open");
  byId("drawerBackdrop").classList.add("is-open");
  byId("auditDrawer").setAttribute("aria-hidden", "false");
  byId("closeDrawerButton").focus();
}

function closeAuditDrawer() {
  byId("auditDrawer").classList.remove("is-open");
  byId("drawerBackdrop").classList.remove("is-open");
  byId("auditDrawer").setAttribute("aria-hidden", "true");
  if (appState.lastFocus && typeof appState.lastFocus.focus === "function") {
    appState.lastFocus.focus();
  }
}

function updateClock() {
  const now = new Date();
  const time = new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Asia/Shanghai",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false
  }).format(now);
  const date = new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Asia/Shanghai",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    weekday: "short"
  }).format(now);
  byId("liveClock").textContent = time;
  byId("liveDate").textContent = date;
}

function fitShell() {
  const shell = byId("appShell");
  const scale = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
  const offsetX = (window.innerWidth - 1920 * scale) / 2;
  const offsetY = (window.innerHeight - 1080 * scale) / 2;
  shell.style.transform = `translate(${offsetX}px, ${offsetY}px) scale(${scale})`;
}

function bindEvents() {
  byId("policyList").addEventListener("click", (event) => {
    const row = event.target.closest(".policy-row");
    if (row) selectScenario(row.dataset.level);
  });

  byId("authorizeButton").addEventListener("click", authorizeManualCondition);
  byId("resetButton").addEventListener("click", executeSafetyReset);
  byId("auditButton").addEventListener("click", openAuditDrawer);
  byId("closeDrawerButton").addEventListener("click", closeAuditDrawer);
  byId("drawerBackdrop").addEventListener("click", closeAuditDrawer);

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && byId("auditDrawer").classList.contains("is-open")) {
      closeAuditDrawer();
    }
  });

  window.addEventListener("resize", fitShell);
}

function initialize() {
  const queryLevel = new URLSearchParams(window.location.search).get("level");
  appState.scenarioKey = queryLevel && SCENARIOS[queryLevel.toUpperCase()] ? queryLevel.toUpperCase() : "P2";
  appState.scenario = cloneScenario(appState.scenarioKey);

  bindEvents();
  fitShell();
  updateClock();
  renderScenario();
  window.setInterval(updateClock, 1000);
}

document.addEventListener("DOMContentLoaded", initialize);
