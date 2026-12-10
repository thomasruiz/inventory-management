# Layout Shell: Sidebar, Top Bar, Content

The target structure:

```
+--------------+---------------------------------------------+
| Brand        | [menu]  (search / context)   lang  user     |  <- topbar, sticky
|              +---------------------------------------------+
| SECTION      | (optional sticky toolbar, e.g. global filters)
|  > Overview  +---------------------------------------------+
|    Inventory |  Page title                      [actions]  |
|    Orders    |  description                                |
|              |                                             |
| SECTION      |  [stat] [stat] [stat] [stat]                |
|    Reports   |                                             |
|              |  +----------- card ----------------------+  |
|              |  |                                       |  |
| (footer)     |  +---------------------------------------+  |
| << Collapse  |                                             |
+--------------+---------------------------------------------+
```

## Where the old header elements go

| Old top-nav element | New home | Notes |
|---|---|---|
| Logo / product name | Sidebar header | Show a monogram tile when collapsed. Also show it in the top bar below 1024px, where the sidebar is hidden. |
| Tagline / subtitle | Sidebar header (expanded only) or drop it | It must not wrap. If it's long, drop it and say so in the report. |
| Primary nav links | Sidebar nav | Keep the order. Group into labelled sections only with more than ~6 items. |
| Search | Top bar, start | |
| Language switcher, notifications, help | Top bar, end | |
| User / profile menu | Top bar, end (default) | Sidebar footer is an option, but its popover must open upwards and must not sit inside the scrolling nav. |
| Global filter bar | Sticky toolbar directly under the top bar | `top: var(--topbar-height)`. Move compact filters (two or fewer) into the top bar. |

## Specs

**Sidebar**

- 248px expanded, 72px collapsed. Full viewport height, sticky, `--color-surface` background with a 1px right border. (For a dark variant, use `--gray-900` background with `--gray-300` text, `--gray-800` hover and `--primary-600` active background with white text.)
- Three regions:
  - header: 60px tall, the same height as the top bar so the bottom borders line up
  - nav: `flex: 1` and **the only scrolling region**
  - footer: user area and collapse toggle
- Nav item: 40px tall, `--space-3` horizontal padding, `--radius-md`, a `--space-3` gap between the 20px icon and the label, `--text-base` medium weight, `--color-text-secondary`.
  - Hover: `--gray-100` background, `--color-text`.
  - Active: `--primary-50` background, `--primary-700` text and icon.
  - Items have a `--space-1` gap between them.
- Section label: `--text-xs`, semibold, uppercase, 0.06em tracking, `--gray-400`, `--space-3` horizontal padding, with `--space-5` above each section after the first. When collapsed, replace it with a 1px divider.
- Collapsed: show icons only and center them. Each link gets `aria-label` and `title`. The choice persists in `localStorage`. The toggle sits in the footer.

**Top bar**

- `--topbar-height` (60px), sticky at the top of the main column, a translucent white background with an 8px backdrop blur, and a bottom border. Horizontal padding is `--content-padding-x`.
- The left side shows the mobile menu button (below 1024px only), then search or context. The right side holds the utilities.
- Don't repeat the page title here; the page header already shows it.

**Content**

- `max-width: var(--content-max-width)`, centered, with padding `--content-padding-y --content-padding-x` and `--space-12` at the bottom.

**Responsive**

- 1024px and wider: the sidebar is in the grid and can be collapsed.
- Below 1024px: the sidebar becomes a fixed off-canvas drawer (always expanded, `--shadow-lg`) with a backdrop. It opens from the top bar menu button and closes on Esc, a backdrop click or a route change. While closed it gets `visibility: hidden`, so its links aren't tab-reachable.

**Accessibility**

- The sidebar uses `<nav aria-label="...">` with a `<ul>` list.
- The active link gets `aria-current="page"`. `RouterLink` sets this automatically on exact match.
- The menu and collapse buttons carry `aria-expanded` and `aria-controls`.
- Opening the drawer focuses the first link. Closing it with Esc or a backdrop click returns focus to the menu button.
- Focus rings stay visible. All motion respects `prefers-reduced-motion` through the duration tokens.

**Stacking**

`.app-shell`, `.app-main` and `.app-content` must **not** create stacking contexts: no `z-index`, `transform`, `filter`, or `opacity < 1`. Otherwise modals rendered inside views get trapped underneath the sidebar.

## Starter code

This is a starting point. Adapt names, labels (wire them to i18n), icons and options-API vs `<script setup>` style to the project.

### `src/composables/useSidebar.js`

```js
import { ref, watch } from 'vue'

const STORAGE_KEY = 'ui.sidebarCollapsed'

function readCollapsed() {
  try {
    return localStorage.getItem(STORAGE_KEY) === '1'
  } catch {
    // Storage can be unavailable (privacy mode, SSR); fall back to expanded.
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

export function useSidebar() {
  const toggleCollapsed = () => {
    collapsed.value = !collapsed.value
  }

  const openMobile = (event) => {
    // Remember what opened the drawer so focus can go back to it on close.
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
```

### `src/components/AppIcon.vue`

These are hand-drawn 24x24 stroke icons. Add more in the same style (stroke-based, 1.75 width, round caps) rather than pulling in an icon library without asking.

```vue
<script setup>
import { computed } from 'vue'

const props = defineProps({
  name: { type: String, required: true },
  size: { type: [Number, String], default: 20 }
})

const PATHS = {
  dashboard: 'M4 4h6v6H4z M14 4h6v6h-6z M4 14h6v6H4z M14 14h6v6h-6z',
  box: 'M21 8l-9-5-9 5v8l9 5 9-5V8z M3 8l9 5 9-5 M12 13v8',
  clipboard: 'M9 3h6v3H9z M9 4.5H6a1 1 0 0 0-1 1V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V5.5a1 1 0 0 0-1-1h-3 M9 12h6 M9 16h4',
  wallet: 'M3 7h16a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H5a2 2 0 0 1-2-2V7z M3 7V6a2 2 0 0 1 2-2h11v3 M16 13.5h1',
  trendingUp: 'M3 17l6-6 4 4 8-8 M15 7h6v6',
  fileText: 'M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z M14 3v5h5 M9 13h6 M9 17h6',
  list: 'M9 6h11 M9 12h11 M9 18h11 M4 6h.01 M4 12h.01 M4 18h.01',
  settings: 'M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M19 12a7 7 0 0 0-.1-1.2l2-1.6-2-3.4-2.4.9a7 7 0 0 0-2-1.2L14 3h-4l-.5 2.5a7 7 0 0 0-2 1.2l-2.4-.9-2 3.4 2 1.6a7 7 0 0 0 0 2.4l-2 1.6 2 3.4 2.4-.9a7 7 0 0 0 2 1.2L10 21h4l.5-2.5a7 7 0 0 0 2-1.2l2.4.9 2-3.4-2-1.6c.07-.4.1-.8.1-1.2z',
  menu: 'M4 6h16 M4 12h16 M4 18h16',
  close: 'M6 6l12 12 M18 6L6 18',
  chevronsLeft: 'M11 17l-5-5 5-5 M18 17l-5-5 5-5'
}

const d = computed(() => {
  const path = PATHS[props.name]
  if (!path && import.meta.env.DEV) console.warn(`[AppIcon] unknown icon "${props.name}"`)
  return path ?? ''
})
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.75"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
  >
    <path :d="d" />
  </svg>
</template>
```

### `src/components/AppSidebar.vue`

```vue
<script setup>
import { ref, watch, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import AppIcon from './AppIcon.vue'
import { useSidebar } from '../composables/useSidebar'

defineProps({
  brand: { type: String, required: true },
  tagline: { type: String, default: '' },
  // [{ label: 'Operations' | '', items: [{ to: '/', label: 'Overview', icon: 'dashboard' }] }]
  sections: { type: Array, required: true },
  // Pass translated strings in localized apps.
  labels: {
    type: Object,
    default: () => ({ nav: 'Main navigation', collapse: 'Collapse sidebar', expand: 'Expand sidebar' })
  }
})

const route = useRoute()
const { collapsed, mobileOpen, toggleCollapsed, closeMobile } = useSidebar()
const navEl = ref(null)

// Navigating from the drawer should close it. Focus stays on the new page, not the menu button.
watch(() => route.fullPath, () => closeMobile({ restoreFocus: false }))

watch(mobileOpen, async (open) => {
  if (!open) return
  await nextTick()
  navEl.value?.querySelector('a')?.focus()
})

const onKeydown = (event) => {
  if (event.key === 'Escape' && mobileOpen.value) closeMobile()
}
onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <aside
    id="app-sidebar"
    class="sidebar"
    :class="{ 'is-collapsed': collapsed, 'is-open': mobileOpen }"
  >
    <div class="sidebar-header">
      <router-link to="/" class="brand" :title="collapsed ? brand : undefined">
        <span class="brand-mark" aria-hidden="true">{{ brand.charAt(0) }}</span>
        <span class="brand-text">
          <span class="brand-name">{{ brand }}</span>
          <span v-if="tagline" class="brand-tagline">{{ tagline }}</span>
        </span>
      </router-link>
    </div>

    <nav ref="navEl" class="sidebar-nav" :aria-label="labels.nav">
      <div v-for="section in sections" :key="section.label || section.items[0].to" class="nav-section">
        <p v-if="section.label" class="nav-section-label">{{ section.label }}</p>
        <ul class="nav-list">
          <li v-for="item in section.items" :key="item.to">
            <router-link
              :to="item.to"
              class="nav-item"
              :title="collapsed ? item.label : undefined"
              :aria-label="collapsed ? item.label : undefined"
            >
              <AppIcon :name="item.icon" />
              <span class="nav-label">{{ item.label }}</span>
            </router-link>
          </li>
        </ul>
      </div>
    </nav>

    <div class="sidebar-footer">
      <slot name="footer" />
      <button
        type="button"
        class="nav-item collapse-toggle"
        aria-controls="app-sidebar"
        :aria-expanded="String(!collapsed)"
        :aria-label="collapsed ? labels.expand : labels.collapse"
        :title="collapsed ? labels.expand : undefined"
        @click="toggleCollapsed"
      >
        <AppIcon name="chevronsLeft" />
        <span class="nav-label">{{ labels.collapse }}</span>
      </button>
    </div>
  </aside>

  <div v-if="mobileOpen" class="sidebar-backdrop" aria-hidden="true" @click="closeMobile()" />
</template>

<style scoped>
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  height: 100dvh;
  display: flex;
  flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  z-index: var(--z-sidebar);
  /* No overflow here on purpose: footer popovers must not be clipped. Only .sidebar-nav scrolls. */
}

.sidebar-header {
  height: var(--topbar-height);
  flex-shrink: 0;
  display: flex;
  align-items: center;
  padding: 0 var(--space-4);
  border-bottom: 1px solid var(--color-border);
}

.brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-width: 0;
  text-decoration: none;
  color: var(--color-text);
}

.brand-mark {
  flex-shrink: 0;
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border-radius: var(--radius-md);
  background: var(--primary-600);
  color: #fff;
  font-weight: var(--weight-bold);
  font-size: var(--text-base);
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.brand-name,
.brand-tagline {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-name {
  font-size: var(--text-base);
  font-weight: var(--weight-semibold);
  line-height: var(--leading-tight);
}

.brand-tagline {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
}

.sidebar-nav {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-4) var(--space-3);
}

.nav-section + .nav-section {
  margin-top: var(--space-5);
}

.nav-section-label {
  padding: 0 var(--space-3);
  margin-bottom: var(--space-2);
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--gray-400);
  white-space: nowrap;
}

.nav-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  width: 100%;
  height: 40px;
  padding: 0 var(--space-3);
  border: 0;
  border-radius: var(--radius-md);
  background: transparent;
  color: var(--color-text-secondary);
  font: inherit;
  font-size: var(--text-base);
  font-weight: var(--weight-medium);
  text-decoration: none;
  white-space: nowrap;
  cursor: pointer;
  transition: background var(--duration-fast) var(--ease), color var(--duration-fast) var(--ease);
}

.nav-item svg {
  flex-shrink: 0;
}

.nav-item:hover {
  background: var(--gray-100);
  color: var(--color-text);
}

.nav-item.router-link-active {
  background: var(--primary-50);
  color: var(--primary-700);
}

.sidebar-footer {
  flex-shrink: 0;
  padding: var(--space-3);
  border-top: 1px solid var(--color-border);
}

.collapse-toggle svg {
  transition: transform var(--duration-base) var(--ease);
}

.sidebar-backdrop {
  position: fixed;
  inset: 0;
  background: rgb(15 23 42 / 0.45);
  z-index: var(--z-backdrop);
}

/* Desktop: collapsible */
@media (min-width: 1024px) {
  .sidebar.is-collapsed .brand-text,
  .sidebar.is-collapsed .nav-label {
    display: none;
  }

  .sidebar.is-collapsed .sidebar-header {
    justify-content: center;
    padding: 0;
  }

  .sidebar.is-collapsed .nav-section-label {
    /* Keep the section break visible as a thin divider. */
    font-size: 0;
    height: 1px;
    margin: 0 var(--space-2) var(--space-3);
    padding: 0;
    background: var(--color-border);
  }

  .sidebar.is-collapsed .nav-item {
    justify-content: center;
    padding: 0;
  }

  .sidebar.is-collapsed .collapse-toggle svg {
    transform: rotate(180deg);
  }

  .sidebar-backdrop {
    display: none;
  }
}

/* Tablet and mobile: off-canvas drawer, always expanded */
@media (max-width: 1023px) {
  .sidebar {
    position: fixed;
    inset: 0 auto 0 0;
    width: var(--sidebar-width-expanded);
    z-index: var(--z-drawer);
    box-shadow: var(--shadow-lg);
    transform: translateX(-100%);
    /* Hide after the slide-out finishes so closed links are not tab-reachable. */
    visibility: hidden;
    transition: transform var(--duration-base) var(--ease), visibility 0s linear var(--duration-base);
  }

  .sidebar.is-open {
    transform: none;
    visibility: visible;
    transition: transform var(--duration-base) var(--ease), visibility 0s;
  }

  .collapse-toggle {
    display: none;
  }
}
</style>
```

### Shell in `App.vue`

```vue
<template>
  <div class="app-shell" :class="{ 'is-collapsed': collapsed }">
    <AppSidebar :brand="t('nav.companyName')" :tagline="t('nav.subtitle')" :sections="navSections" />

    <div class="app-main">
      <header class="topbar">
        <button
          type="button"
          class="btn btn-ghost btn-icon topbar-menu"
          aria-controls="app-sidebar"
          :aria-expanded="String(mobileOpen)"
          :aria-label="t('nav.openNavigation')"
          @click="openMobile"
        >
          <AppIcon name="menu" />
        </button>
        <span class="topbar-brand">{{ t('nav.companyName') }}</span>
        <div class="topbar-start"><!-- search or context, if any --></div>
        <div class="topbar-end">
          <!-- language switcher, notifications, profile menu -->
        </div>
      </header>

      <!-- Optional global toolbar such as filters; make it sticky at top: var(--topbar-height) -->

      <main id="main-content" class="app-content">
        <router-view />
      </main>
    </div>

    <!-- Modals stay here, outside the grid columns -->
  </div>
</template>

<script setup>
import { computed } from 'vue'
import AppSidebar from './components/AppSidebar.vue'
import AppIcon from './components/AppIcon.vue'
import { useSidebar } from './composables/useSidebar'
// import { useI18n } from ...  (use the project's i18n; t() below is a placeholder)

const { collapsed, mobileOpen, openMobile } = useSidebar()
const t = (key) => key // replace with the project's translate function

// Derive these from the old nav markup. computed() keeps labels reactive to locale changes.
const navSections = computed(() => [
  {
    label: '',
    items: [
      { to: '/', label: t('nav.overview'), icon: 'dashboard' }
      // ...
    ]
  }
])
</script>

<style>
/* Global (unscoped): tokens from design-tokens.md go above this. */
.app-shell {
  display: grid;
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr);
  min-height: 100vh;
  min-height: 100dvh;
  transition: grid-template-columns var(--duration-base) var(--ease);
}

@media (min-width: 1024px) {
  .app-shell.is-collapsed {
    --sidebar-width: var(--sidebar-width-collapsed);
  }
}

@media (max-width: 1023px) {
  /* The sidebar is position: fixed here, so the main column takes the whole row. */
  .app-shell {
    grid-template-columns: minmax(0, 1fr);
  }
}

.app-main {
  /* min-width: 0 stops wide tables from forcing horizontal page scroll. */
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.topbar {
  position: sticky;
  top: 0;
  z-index: var(--z-topbar);
  height: var(--topbar-height);
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 0 var(--content-padding-x);
  background: rgb(255 255 255 / 0.85);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--color-border);
}

.topbar-brand {
  font-weight: var(--weight-semibold);
  white-space: nowrap;
}

.topbar-end {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

@media (min-width: 1024px) {
  .topbar-menu,
  .topbar-brand {
    display: none;
  }
}

.app-content {
  width: 100%;
  max-width: var(--content-max-width);
  margin: 0 auto;
  padding: var(--content-padding-y) var(--content-padding-x) var(--space-12);
}
</style>
```

Notes:

- If the app uses the options API with a `setup()` function (as many older `App.vue` files do), keep that style and return `collapsed`, `mobileOpen`, `openMobile` and `navSections` from `setup()`. Don't rewrite the existing script logic just to switch to `<script setup>`.
- `router-link-active` also highlights a parent item for nested child routes, which is usually what you want. In flat route tables, `/` only matches itself. If the project uses a custom active check like `$route.path === '/'`, keep its semantics.
- `nav.openNavigation` is a new i18n key. Add it, and any sidebar labels you pass, to every locale file.
