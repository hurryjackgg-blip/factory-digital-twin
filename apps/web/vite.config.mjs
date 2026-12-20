import { access, cp, mkdir } from 'node:fs/promises'
import { dirname, join } from 'node:path'
import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const modelsDir = fileURLToPath(new URL('../../models', import.meta.url))
const runtimeAssets = [
  'continuous-factory-web/v43.html',
  'continuous-factory-web/v43.css',
  'continuous-factory-web/v43.js',
  'continuous-factory-web/v43-inspection.js',
  'continuous-factory-web/v43-render-fx.js',
  'continuous-factory-web/v43-vision-scan.js',
  'continuous-factory-web/cell.css',
  'continuous-factory-web/cnc-motion.mjs',
  'continuous-factory-web/hall-layout.js',
  'continuous-factory-web/hall-production-fit.js',
  'continuous-factory-web/hall-safety-signs.js',
  'continuous-factory-web/hall-visibility.js',
  'continuous-factory-web/twin-state.mjs',
  'continuous-factory-web/viewer-panels.js',
  'continuous-factory-web/warehouse-motion.js',
  'continuous-factory-web/vendor',
  'continuous-factory-web/factory-hall-active.glb',
  'continuous-factory-web/hall-back-fan-opening.glb',
  'continuous-factory-web/hall-slogans.glb',
  'continuous-factory-web/releases/v46/manifest.json',
  'continuous-factory-web/releases/v46/factory.glb',
  'gltf/safety-console/index.html',
  'gltf/safety-console/styles.css',
  'gltf/safety-console/app.js',
]

export default defineConfig(({ command }) => ({
  plugins: [
    vue(),
    {
      name: 'copy-factory-runtime-assets',
      apply: 'build',
      async buildStart() {
        await Promise.all(runtimeAssets.map(asset => access(join(modelsDir, asset))))
      },
      async writeBundle({ dir }) {
        await Promise.all(runtimeAssets.map(async asset => {
          const destination = join(dir, asset)
          await mkdir(dirname(destination), { recursive: true })
          await cp(join(modelsDir, asset), destination, { recursive: true })
        }))
      },
    },
  ],
  publicDir: command === 'serve' ? modelsDir : false,
  server: {
    port: 5173,
    host: '0.0.0.0',
    watch: { ignored: ['**/.*.tmpdir/**', '**/dist*/**'] },
    proxy: {
      '/api': 'http://localhost:8080',
      '/ws': { target: 'ws://localhost:8080', ws: true },
    },
  },
}))
