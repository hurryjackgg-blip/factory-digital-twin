declare module 'element-plus/dist/index.full.mjs' {
  import type { Plugin } from 'vue'
  const ElementPlus: Plugin
  export default ElementPlus
}

declare module '/node_modules/axios/dist/esm/axios.js' {
  export { default } from 'axios'
}

declare module '/node_modules/@stomp/stompjs/esm6/index.js' {
  export * from '@stomp/stompjs'
}
