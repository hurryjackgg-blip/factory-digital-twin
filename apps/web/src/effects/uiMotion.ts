const CLICKABLE =
  'button, .btn, .tbtn, .vbtn, .stage-icon, .header-icon, .menu, .segmented button, .sidebar-foot button, .mobile-close'

/** 给按钮点击加一层水波反馈；不改组件模板，所有按钮自动生效。 */
export function installUiMotion() {
  if (typeof window === 'undefined') return
  if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return

  document.addEventListener(
    'pointerdown',
    event => {
      const target = (event.target as Element | null)?.closest?.(CLICKABLE) as HTMLElement | null
      if (!target) return
      if (target.hasAttribute('disabled') || target.getAttribute('aria-disabled') === 'true') return

      const rect = target.getBoundingClientRect()
      if (!rect.width || !rect.height) return

      target.querySelector(':scope > .ui-ripple')?.remove()
      const size = Math.max(rect.width, rect.height) * 2.2
      const ripple = document.createElement('span')
      ripple.className = 'ui-ripple'
      ripple.style.width = `${size}px`
      ripple.style.height = `${size}px`
      ripple.style.left = `${event.clientX - rect.left - size / 2}px`
      ripple.style.top = `${event.clientY - rect.top - size / 2}px`
      target.appendChild(ripple)
      window.setTimeout(() => ripple.remove(), 700)
    },
    { passive: true },
  )
}
