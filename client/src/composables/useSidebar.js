import { ref, watch } from 'vue'

const STORAGE_KEY = 'ui.sidebarCollapsed'

function readCollapsed() {
  try {
    return localStorage.getItem(STORAGE_KEY) === '1'
  } catch {
    // Storage can be unavailable (privacy mode); fall back to expanded.
    return false
  }
}

// Module-level state: the sidebar, top bar and shell all share one instance.
const collapsed = ref(readCollapsed())
const mobileOpen = ref(false)
let lastTrigger = null

watch(collapsed, (value) => {
  try {
    localStorage.setItem(STORAGE_KEY, value ? '1' : '0')
  } catch {
    // Not persisting is acceptable; the toggle still works for this session.
  }
})

// The drawer only exists below 1024px. If the window widens past that while it is open,
// mobileOpen would stay true: the hidden menu button keeps aria-expanded="true" and the
// drawer pops open again on the way back down. Close it when we enter the desktop layout.
if (typeof window !== 'undefined' && window.matchMedia) {
  window.matchMedia('(min-width: 1024px)').addEventListener('change', (event) => {
    if (event.matches) mobileOpen.value = false
  })
}

export function useSidebar() {
  const toggleCollapsed = () => {
    collapsed.value = !collapsed.value
  }

  const openMobile = (event) => {
    // Remember what opened the drawer so focus can return to it on close.
    lastTrigger = event?.currentTarget ?? document.activeElement
    mobileOpen.value = true
  }

  const closeMobile = ({ restoreFocus = true } = {}) => {
    if (!mobileOpen.value) return
    mobileOpen.value = false
    if (restoreFocus) lastTrigger?.focus?.()
  }

  return { collapsed, mobileOpen, toggleCollapsed, openMobile, closeMobile }
}
