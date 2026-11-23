import { spawn } from 'node:child_process'
import { createHash } from 'node:crypto'
import { createReadStream } from 'node:fs'
import { mkdir, mkdtemp, open, readFile, rename, rm, stat, unlink } from 'node:fs/promises'
import { dirname, isAbsolute, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const repo = fileURLToPath(new URL('../../../', import.meta.url))
const handoff = join(repo, 'models/continuous-factory-handoff')
const release = join(repo, 'models/continuous-factory-web/releases/20261120')
const groups = ['core', 'silo', 'assembly', 'accessories', 'belt', 'transfer', 'workbench']
const sourceName = '01_主模型/完整厂房_连续工艺联动.blend'

async function readJson(path) {
  return JSON.parse((await readFile(path, 'utf8')).replace(/^\uFEFF/, ''))
}

async function matches(path, entry) {
  if (!entry || typeof entry.sha256 !== 'string') return false
  try {
    if ((await stat(path)).size !== entry.bytes) return false
  } catch (error) {
    if (error.code === 'ENOENT') return false
    throw error
  }
  const hash = createHash('sha256')
  for await (const chunk of createReadStream(path)) hash.update(chunk)
  return hash.digest('hex') === entry.sha256
}

async function releaseIsReady(directory, sourceSha256) {
  let manifest
  try {
    manifest = await readJson(join(directory, 'manifest.json'))
  } catch (error) {
    if (error.code === 'ENOENT' || error instanceof SyntaxError) return false
    throw error
  }
  if (manifest.version !== '20261120' || manifest.sourceSha256 !== sourceSha256) return false
  for (const group of groups) {
    if (!await matches(join(directory, group + '.glb'), manifest.files?.[group])) return false
  }
  return true
}

async function restoreSource(source, item) {
  if (await matches(source, item)) return
  const existing = await stat(source).catch(error => {
    if (error.code === 'ENOENT') return null
    throw error
  })
  if (existing) throw new Error('现有 Blender 文件与交接清单不一致，请先将文件移到其他位置备份后重试：' + source)

  const temporary = source + '.restoring-' + process.pid
  const target = await open(temporary, 'wx')
  try {
    try {
      for (const part of item.parts) {
        const partPath = resolve(repo, part.file)
        const local = relative(handoff, partPath)
        if (local.startsWith('..') || isAbsolute(local) || !await matches(partPath, part)) {
          throw new Error('缺少或损坏的 Blender 分卷：' + part.file)
        }
        for await (const chunk of createReadStream(partPath)) await target.writeFile(chunk)
      }
    } finally {
      await target.close()
    }
    if (!await matches(temporary, item)) throw new Error('还原后的 Blender 主模型校验失败')
    await rename(temporary, source)
  } finally {
    await unlink(temporary).catch(error => { if (error.code !== 'ENOENT') throw error })
  }
}

function exportModels(source, output) {
  const blender = process.env.BLENDER_EXECUTABLE || 'blender'
  const script = join(repo, 'models/scripts/export_latest_web.py')
  return new Promise((resolve, reject) => {
    const child = spawn(blender, [
      '--background', '--factory-startup', source, '--python-exit-code', '1', '--python', script,
    ], {
      cwd: repo,
      env: { ...process.env, TWIN_MODEL_OUTPUT: output, TWIN_EXPORT_GROUPS: groups.join(',') },
      stdio: 'inherit',
    })
    child.once('error', error => {
      if (error.code === 'ENOENT') reject(new Error('找不到 Blender，请把它加入 PATH 或将 BLENDER_EXECUTABLE 设为可执行文件的完整路径。'))
      else reject(error)
    })
    child.once('exit', (code, signal) => {
      if (code === 0) resolve()
      else reject(new Error('Blender 导出失败，退出状态 ' + (signal || code)))
    })
  })
}

async function prepareModels() {
  const files = await readJson(join(handoff, '分卷校验_SHA256.json'))
  const item = files.find(entry => entry.original === sourceName)
  if (!item) throw new Error('模型交接清单缺少 ' + sourceName)
  if (await releaseIsReady(release, item.sha256)) {
    console.info('[models] 网页模型已齐全，校验通过。')
    return
  }

  await mkdir(release, { recursive: true })
  const lockPath = join(release, '.prepare.lock')
  const lock = await open(lockPath, 'wx').catch(error => {
    if (error.code === 'EEXIST') throw new Error('已有模型生成任务，请等它完成后重试。锁文件：' + lockPath)
    throw error
  })
  let temporary
  try {
    temporary = await mkdtemp(join(dirname(release), '.export-'))
    const source = join(handoff, sourceName)
    await restoreSource(source, item)
    await exportModels(source, temporary)
    if (!await releaseIsReady(temporary, item.sha256)) throw new Error('导出的网页模型校验失败')
    for (const file of [...groups.map(group => group + '.glb'), 'manifest.json']) {
      await rename(join(temporary, file), join(release, file))
    }
    console.info('[models] 网页模型已生成，校验通过。')
  } finally {
    await lock.close()
    await unlink(lockPath)
    if (temporary) {
      const local = relative(dirname(release), resolve(temporary))
      if (/^\.export-[a-z0-9]+$/i.test(local)) await rm(temporary, { recursive: true, force: true })
    }
  }
}

try {
  await prepareModels()
} catch (error) {
  console.error('[models] ' + error.message)
  process.exitCode = 1
}
