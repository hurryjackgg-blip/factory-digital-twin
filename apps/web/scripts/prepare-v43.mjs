import { spawn } from 'node:child_process'
import { createHash } from 'node:crypto'
import { createReadStream } from 'node:fs'
import { mkdir, mkdtemp, open, readFile, readdir, rename, rmdir, stat, unlink, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const repo = fileURLToPath(new URL('../../../', import.meta.url))
const models = join(repo, 'models')
const exporter = join(models, 'scripts', 'export_v43_glb.py')
const release = join(models, 'continuous-factory-web', 'releases', 'v43')
const output = join(release, 'factory.glb')
const manifest = join(release, 'manifest.json')

async function digest(path) {
  const hash = createHash('sha256')
  for await (const chunk of createReadStream(path)) hash.update(chunk)
  return hash.digest('hex')
}

async function inspect(path) {
  const bytes = (await stat(path)).size
  const file = await open(path, 'r')
  try {
    const header = Buffer.alloc(20)
    const { bytesRead } = await file.read(header, 0, header.length, 0)
    if (bytesRead !== header.length || header.toString('ascii', 0, 4) !== 'glTF'
      || header.readUInt32LE(4) !== 2 || header.readUInt32LE(8) !== bytes
      || header.toString('ascii', 16, 20) !== 'JSON') {
      throw new Error('导出的 v43 文件不是完整的 GLB。')
    }
    const jsonLength = header.readUInt32LE(12)
    if (jsonLength > bytes - 20) throw new Error('GLB 的 JSON 数据块不完整。')
    const json = Buffer.alloc(jsonLength)
    const jsonRead = await file.read(json, 0, jsonLength, 20)
    if (jsonRead.bytesRead !== jsonLength) throw new Error('GLB 的 JSON 数据块不完整。')
    const data = JSON.parse(json.toString('utf8'))
    if (!data.animations?.some(clip => clip.name?.startsWith('PART_009-R10C05'))) {
      throw new Error('导出的 v43 模型缺少工件全流程动画。')
    }
    return { bytes, clips: data.animations.length }
  } finally {
    await file.close()
  }
}

function runBlender(source, destination) {
  return new Promise((resolve, reject) => {
    const blender = process.env.BLENDER_EXECUTABLE || 'blender'
    const child = spawn(blender, [
      '--background', '--factory-startup', source, '--python-exit-code', '1',
      '--python', exporter, '--', destination,
    ], {
      env: { ...process.env, PYTHONIOENCODING: 'utf-8', V43_STRIP_HALL: '1', V43_INCLUDE_HIDDEN: '0' },
      stdio: ['ignore', 'ignore', 'inherit'],
    })
    child.once('error', error => {
      reject(error.code === 'ENOENT'
        ? new Error('找不到 Blender。请将 Blender 5.2 加入 PATH 或设置 BLENDER_EXECUTABLE。')
        : error)
    })
    child.once('close', (code, signal) => {
      if (code === 0) resolve()
      else reject(new Error('Blender 导出失败，退出状态 ' + (signal || code)))
    })
  })
}

async function prepare() {
  const candidates = (await readdir(models)).filter(name => name.endsWith('_v43.blend'))
  if (candidates.length !== 1) throw new Error('models 目录应包含一个 v43 Blender 主工程。')
  const source = join(models, candidates[0])
  const [sourceHash, exporterHash] = await Promise.all([digest(source), digest(exporter)])
  const cache = await readFile(manifest, 'utf8').then(JSON.parse).catch(error => {
    if (error.code === 'ENOENT' || error instanceof SyntaxError) return null
    throw error
  })
  if (cache?.sourceHash === sourceHash && cache.exporterHash === exporterHash) {
    const current = await stat(output).catch(error => {
      if (error.code === 'ENOENT') return null
      throw error
    })
    if (current?.size === cache.bytes && await digest(output) === cache.modelHash) {
      console.log('[models] v43 网页模型已就绪，包含 ' + cache.clips + ' 条动画。')
      return
    }
  }

  await mkdir(release, { recursive: true })
  const temporary = await mkdtemp(join(release, '.export-'))
  const staged = join(temporary, 'factory.glb')
  const stagedManifest = join(temporary, 'manifest.json')
  try {
    await runBlender(source, staged)
    const info = await inspect(staged)
    const modelHash = await digest(staged)
    await writeFile(stagedManifest, JSON.stringify({ ...info, sourceHash, exporterHash, modelHash }) + '\n')
    await rename(staged, output)
    await rename(stagedManifest, manifest)
    console.log('[models] v43 网页模型已生成，包含 ' + info.clips + ' 条动画。')
  } finally {
    for (const file of [staged, stagedManifest]) {
      await unlink(file).catch(error => { if (error.code !== 'ENOENT') throw error })
    }
    await rmdir(temporary)
  }
}

try {
  await prepare()
} catch (error) {
  console.error('[models] ' + error.message)
  process.exitCode = 1
}
