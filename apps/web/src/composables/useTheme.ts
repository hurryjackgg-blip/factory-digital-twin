import { computed, ref } from 'vue'

export type ThemeName = 'dark' | 'light'

const STORAGE_KEY = 'dt_theme'

function initialTheme(): ThemeName {
  if (typeof localStorage === 'undefined') return 'dark'
  return localStorage.getItem(STORAGE_KEY) === 'light' ? 'light' : 'dark'
}

/** 全局唯一的主题状态：深色（默认，夜间）与浅色（白天）。 */
export const theme = ref<ThemeName>(initialTheme())

export function applyTheme(value: ThemeName = theme.value) {
  const root = document.documentElement
  root.dataset.theme = value
  root.style.colorScheme = value
}

export function setTheme(value: ThemeName) {
  theme.value = value
  try {
    localStorage.setItem(STORAGE_KEY, value)
  } catch {
    // 隐私模式下写入失败不影响本次会话
  }
  applyTheme(value)
}

export function toggleTheme() {
  setTheme(theme.value === 'dark' ? 'light' : 'dark')
}

applyTheme()

export function useTheme() {
  return {
    theme,
    isLight: computed(() => theme.value === 'light'),
    setTheme,
    toggleTheme,
  }
}
