# 前端白天 / 夜晚主题切换（2026-12-10）

前端原来只有一套深色工业界面。本次加入白天 / 夜晚两套主题，默认沿用深色（夜间），
切换按钮在顶栏右上角（太阳 / 月亮图标），登录页也有一个独立按钮，选择记在
`localStorage.dt_theme`，刷新和重新登录都保持。

## 实现

| 文件 | 改动 |
| --- | --- |
| `apps/web/src/composables/useTheme.ts` | 新增：全局主题状态、`data-theme` 写入、持久化、`toggleTheme` |
| `apps/web/src/styles/theme-light.css` | 新增：`html[data-theme="light"]` 下的变量与组件级覆盖 |
| `apps/web/src/main.ts` | 引入主题模块与浅色样式（在既有样式之后） |
| `apps/web/src/layouts/AppShell.vue` | 顶栏新增主题切换按钮 |
| `apps/web/src/views/LoginView.vue` | 登录页新增主题切换按钮 |
| `apps/web/src/components/EChart.vue` | 图表随主题重绘：浅色刻度 / 网格 / 提示框与色板 |
| `apps/web/src/views/TwinView.vue`、`OverviewView.vue` | 通过 postMessage 把主题同步给内嵌的三维查看器 |
| `models/continuous-factory-web/v43.js` | 接收 `twin-theme` 消息：切换场景背景、雾、半球光与主光强度 |
| `models/continuous-factory-web/v43.css` | 查看器界面（顶栏、面板、工具条、状态牌、视觉检测读数）的浅色变体 |

主题通过 `html[data-theme]` 生效：深色是默认值，浅色样式全部挂在
`html[data-theme="light"]` 下，所以不切主题时深色外观与改动前完全一致。

三维查看器是独立页面（iframe），切换时只发消息不重载，避免 110 MB 模型重新加载：
`TwinView` / `OverviewView` 在 iframe `load` 和主题变化时各发一次
`{ type: 'twin-theme', theme }`。

## 覆盖范围

- 顶栏、侧栏、面包屑、状态条、告警角标、用户区
- 面板、指标卡、表格、标签、状态徽标、按钮、分段控件、下拉、滚动条
- 设备页筛选 / 指标页签 / 历史对比卡，生产线控制台、告警中心、统计分析、个人中心
- ECharts 折线 / 柱状 / 饼图与历史缩放条
- 登录页（左侧品牌海报保持深色，右侧表单跟随主题）
- 三维查看器：场景背景与灯光、查看器界面、设备状态牌、视觉检测读数面板

安全联锁页是整屏的独立安全处置大屏（`/gltf/safety-console/index.html`），
属于单独页面，保持自身深色设计，不随主题切换。

## 验证

无头 Edge（CDP）逐页截图并断言计算样式：

| 检查 | 结果 |
| --- | --- |
| 默认深色 `data-theme=dark`，页面背景 `rgb(9,17,29)` | 通过 |
| 点击顶栏按钮切到浅色，`data-theme=light`、背景 `rgb(237,242,247)`、面板 `rgb(255,255,255)` | 通过 |
| `localStorage.dt_theme` 持久化，重新进入仍为浅色 | 通过 |
| 总览 / 生产线 / 设备 / 告警 / 统计分析 / 个人中心逐页浅色渲染 | 通过 |
| 登录页浅色渲染且品牌海报文字清晰可读 | 通过 |
| 三维查看器收到主题消息，`iframe` 内 `data-theme=light`、场景背景变亮 | 通过 |
| 切回深色后外观与改动前一致 | 通过 |
| 控制台错误 / `vue-tsc` / `vite build` | 0 错误 / 通过 / 通过 |
