import { spawn } from 'node:child_process'
import { createHash } from 'node:crypto'
import { createReadStream } from 'node:fs'
import { mkdir, mkdtemp, open, readFile, readdir, rename, rm, stat, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const models = fileURLToPath(new URL('../../../models/', import.meta.url))
const release = join(models, 'continuous-factory-web', 'releases', 'v46')
const archive = join(models, 'gltf', 'factory-v46.7z')
const output = join(release, 'factory.glb')
const manifest = join(release, 'manifest.json')

async function digest(path) {
  const hash = createHash('sha256')
  for await (const bytes of createReadStream(path)) hash.update(bytes)
  return hash.digest('hex')
}

function extract(command, args) {
  return new Promise(resolve => {
    const child = spawn(command, args, { stdio: 'ignore', windowsHide: true })
    child.once('error', () => resolve(false))
    child.once('close', code => resolve(code === 0))
  })
}

async function inspect(path) {
  const size = (await stat(path)).size
  const file = await open(path)
  try {
    const header = Buffer.alloc(20)
    const { bytesRead } = await file.read(header)
    const jsonSize = header.readUInt32LE(12)
    if (bytesRead !== header.length || header.toString('ascii', 0, 4) !== 'glTF' ||
      header.readUInt32LE(4) !== 2 || header.readUInt32LE(8) !== size ||
      header.toString('ascii', 16, 20) !== 'JSON' || jsonSize > size - header.length) {
      throw new Error('v46 GLB 文件不完整')
    }
    const json = Buffer.alloc(jsonSize)
    if ((await file.read(json, 0, jsonSize, header.length)).bytesRead !== jsonSize) throw new Error('v46 GLB 场景数据不完整')
    const data = JSON.parse(json.toString('utf8'))
    const names = new Set(data.nodes.map(node => node.name))
    if (!['AMR_001', 'TRAY_OUT_001', 'TRAY_LIFT_001', 'WAREHOUSE_001'].every(name => names.has(name)) ||
      !data.animations?.some(clip => clip.name === 'PART_009-R10C05_全流程')) {
      throw new Error('v46 模型缺少工件动画或物流设备节点')
    }
    return { bytes: size, clips: data.animations.length }
  } finally {
    await file.close()
  }
}

async function prepare() {
  const archiveHash = await digest(archive)
  const cache = await readFile(manifest, 'utf8').then(JSON.parse).catch(() => null)
  if (cache?.archiveHash === archiveHash && /^[a-f0-9]{64}$/.test(cache.modelHash) &&
    await digest(output).catch(() => null) === cache.modelHash) {
    console.log('[models] v46 网页模型已就绪')
    return
  }

  await mkdir(release, { recursive: true })
  const temporary = await mkdtemp(join(release, '.extract-'))
  try {
    const unpacked = await extract('tar', ['-xf', archive, '-C', temporary]) ||
      await extract(process.env.SEVEN_ZIP_EXECUTABLE || '7z', ['x', archive, '-y', '-o' + temporary]) ||
      await extract('7zz', ['x', archive, '-y', '-o' + temporary])
    if (!unpacked) throw new Error('无法解压 factory-v46.7z。请使用支持 7z 的 bsdtar，或设置 SEVEN_ZIP_EXECUTABLE 指向 7-Zip。')
    const files = (await readdir(temporary)).filter(name => name.endsWith('_v46.glb'))
    if (files.length !== 1) throw new Error('交付包含且仅应包含一个 v46 GLB')
    const extracted = join(temporary, files[0])
    const info = await inspect(extracted)
    const modelHash = await digest(extracted)
    const stagedManifest = join(temporary, 'manifest.json')
    await writeFile(stagedManifest, JSON.stringify({ ...info, archiveHash, modelHash }) + '\n')
    await rename(extracted, output)
    await rename(stagedManifest, manifest)
    console.log('[models] v46 网页模型已解压，包含 ' + info.clips + ' 条动画')
  } finally {
    await rm(temporary, { recursive: true, force: true })
  }
}

try {
  await prepare()
} catch (error) {
  console.error('[models] ' + error.message)
  process.exitCode = 1
}
