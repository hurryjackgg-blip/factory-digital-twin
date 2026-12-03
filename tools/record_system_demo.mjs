import { createRequire } from 'node:module'
import { mkdir, writeFile } from 'node:fs/promises'
import { spawn } from 'node:child_process'
import { performance } from 'node:perf_hooks'

const require = createRequire('C:/Users/m1983/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright/package.json')
const { chromium } = require('playwright')
const OUT = 'artifacts/system-demo'
const FF = 'E:/System_Folder/Desktop/工具/快捷工具/AsrTools-v1.1.0/ffmpeg.exe'
await mkdir(`${OUT}/raw`, { recursive: true })
const browser = await chromium.launch({ executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless: true, args: ['--autoplay-policy=no-user-gesture-required', '--enable-webgl', '--ignore-gpu-blocklist'] })
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 })
const errors = []
page.on('pageerror', error => errors.push(String(error)))
const wait = ms => page.waitForTimeout(ms)
await page.goto('http://127.0.0.1:5173/login')
await page.getByRole('button', { name: '登录工作台' }).click()
await page.waitForURL('**/overview')
await wait(7000)
const cdp = await page.context().newCDPSession(page)
let latest, frameCount = 0, writer, timer
cdp.on('Page.screencastFrame', async event => {
  latest = Buffer.from(event.data, 'base64')
  await cdp.send('Page.screencastFrameAck', { sessionId: event.sessionId }).catch(() => {})
})
const scenes = []
async function scene(id, title, duration, action = async () => {}) {
  console.log(`RECORD ${id} ${title}`)
  latest = null; frameCount = 0
  const file = `${OUT}/raw/${id}.mp4`
  writer = spawn(FF, ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', '15', '-vcodec', 'mjpeg', '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '18', '-pix_fmt', 'yuv420p', file], { windowsHide: true })
  let log = ''
  writer.stderr.on('data', chunk => log += chunk)
  writer.stdin.on('error', () => {})
  const completion = new Promise((resolve, reject) => writer.on('exit', code => code === 0 ? resolve() : reject(new Error(log))))
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 90, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 })
  while (!latest) await wait(50)
  timer = setInterval(() => { if (latest && !writer.stdin.writableNeedDrain) { writer.stdin.write(latest); frameCount++ } }, 1000 / 15)
  const begin = performance.now()
  try {
    await action()
    const remaining = duration * 1000 - (performance.now() - begin)
    if (remaining > 0) await wait(remaining)
  } finally {
    clearInterval(timer)
    await cdp.send('Page.stopScreencast')
    writer.stdin.end()
    await completion
  }
  await page.screenshot({ path: `${OUT}/${id}.jpg`, quality: 88 })
  const entry = { id, title, file, duration: frameCount / 15 }
  scenes.push(entry)
  await writeFile(`${OUT}/capture-manifest.json`, JSON.stringify({ scenes, errors }, null, 2))
  console.log(`DONE ${id} ${entry.duration.toFixed(2)}s`)
}
async function navigate(path, delay = 4000) {
  await page.goto(`http://127.0.0.1:5173${path}`)
  await wait(delay)
}
async function scrollTo(selector) {
  await page.locator(selector).scrollIntoViewIfNeeded()
  await wait(700)
}
async function choose(code) {
  await page.locator('.equipment-list button').filter({ hasText: code }).click()
  await wait(1800)
  await page.locator('.workstation-rail').evaluate(el => el.scrollTop = 0)
  await page.mouse.move(1450, 220)
}
async function command(name) {
  return page.evaluate(async name => {
    const token = localStorage.getItem('dt_session')
    const results = []
    for (const [line, device] of [['LINE_001', 'CONVEYOR_001'], ['LINE_002', 'CONVEYOR_002']]) {
      const response = await fetch(`/api/devices/${line}/${device}/command`, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` }, body: JSON.stringify({ command: name }) })
      results.push({ status: response.status, body: await response.text() })
    }
    return results
  }, name)
}
// Only the local project simulator is operated. The original state is retained.
const initial = await page.evaluate(async () => {
  const r = await fetch('/api/devices', { headers: { Authorization: `Bearer ${localStorage.getItem('dt_session')}` } })
  return r.json()
})
await writeFile(`${OUT}/initial-device-state.json`, JSON.stringify(initial, null, 2))
try {
  await scene('01-overview', '生产运行总览', 11)
  await navigate('/twin', 8000)
  await scene('02-twin', '三维数字孪生产线', 12, async () => {
    await wait(2500)
    const b = await page.locator('.digital-stage canvas').boundingBox()
    await page.mouse.move(b.x + b.width * .5, b.y + b.height * .55)
    await page.mouse.down()
    await page.mouse.move(b.x + b.width * .5 + 150, b.y + b.height * .55 - 25, { steps: 65 })
    await page.mouse.up()
    await wait(2500)
    await page.getByRole('button', { name: '正视', exact: true }).click()
    await page.mouse.move(1450, 220)
  })
  await choose('FEEDER_001')
  await scene('03-feeder', '自动上料与物料输送', 10)
  await choose('ROBOT_001')
  await scene('04-press', '压印成型与设备定位', 11)
  await choose('WEIGH_002')
  await scene('05-weigh', '成品称重与分拣', 9)
  await choose('PACKER_002')
  await scene('06-pack', '分拣包装工序', 9)
  await page.getByTitle('取消设备选择').click()
  await page.getByRole('button', { name: '全线', exact: true }).click()
  await wait(2000)
  await scene('07-control', '控制指令与执行回执', 16, async () => {
    await wait(2000)
    await page.getByRole('button', { name: '停止', exact: true }).click()
    await wait(5000)
    await page.getByRole('button', { name: '启动产线', exact: true }).click()
    await page.mouse.move(1450, 220)
    await wait(5000)
  })
  await navigate('/devices?device=MOTOR_001', 5000)
  await scene('08-history', '实时数据与历史回溯', 16, async () => {
    await wait(3000)
    const chart = page.locator('.trend-chart .chart')
    const b = await chart.boundingBox()
    await page.mouse.move(b.x + b.width * .8, b.y + b.height - 19)
    await page.mouse.down()
    await page.mouse.move(b.x + b.width * .47, b.y + b.height - 19, { steps: 50 })
    await page.mouse.up()
    await wait(4000)
    const live = page.getByRole('button', { name: '返回实时', exact: true })
    console.log('HISTORY_FROZEN', await live.isEnabled())
    if (await live.isEnabled()) await live.click()
    await page.mouse.move(1000, 200)
  })
  await navigate('/safety', 4500)
  await scene('09-sensors', '现场安全监测', 9)
  await scrollTo('.safety-bottom')
  await scene('10-trigger', '安全联锁模拟触发', 11, async () => {
    await wait(2000)
    await page.getByRole('button', { name: '模拟火灾', exact: true }).click()
    await wait(5000)
    await scrollTo('.plc-panel')
  })
  await scene('11-interlock', '安全 PLC 执行状态', 10)
  await scrollTo('.safety-bottom')
  await scene('12-reset', '人工确认与联锁复位', 9, async () => {
    await wait(2000)
    await page.getByRole('button', { name: '人工复位', exact: true }).click()
    await wait(3000)
  })
  console.log('RESTORE_START', JSON.stringify(await command('START')))
  await navigate('/analytics', 5000)
  await scene('13-analytics', '生产统计与运行分析', 10)
  await navigate('/twin', 7000)
  await scene('14-finale', '数据驱动的数字化产线', 9)
} finally {
  // The only injected event in this recording is FIRE; clear it if interrupted.
  console.log('RESTORE_RESET', JSON.stringify(await command('SAFETY_RESET').catch(String)))
  console.log('RESTORE_RUN', JSON.stringify(await command('START').catch(String)))
  await writeFile(`${OUT}/capture-manifest.json`, JSON.stringify({ scenes, errors }, null, 2))
  await browser.close()
}
