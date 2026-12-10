<template>
  <aside
    id="app-sidebar"
    class="sidebar"
    :class="{ 'is-collapsed': collapsed, 'is-open': mobileOpen }"
  >
    <div class="sidebar-header">
      <!-- aria-current-value="false": the Overview nav item already carries aria-current="page" -->
      <router-link to="/" class="brand" aria-current-value="false" :aria-label="brand" :title="collapsed ? brand : undefined">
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

<script>
import { ref, watch, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import AppIcon from './AppIcon.vue'
import { useSidebar } from '../composables/useSidebar'

export default {
  name: 'AppSidebar',
  components: { AppIcon },
  props: {
    brand: { type: String, required: true },
    tagline: { type: String, default: '' },
    // [{ label: '' | 'Section', items: [{ to, label, icon }] }]
    sections: { type: Array, required: true },
    // Translated strings, passed in so they follow the active locale.
    labels: {
      type: Object,
      default: () => ({ nav: 'Main navigation', collapse: 'Collapse sidebar', expand: 'Expand sidebar' })
    }
  },
  setup() {
    const route = useRoute()
    const { collapsed, mobileOpen, toggleCollapsed, closeMobile } = useSidebar()
    const navEl = ref(null)

    // Navigating from the drawer closes it. The drawer (which held focus) then hides and focus
    // would fall to <body>, so move it to the new page's main region. Only do this when the
    // drawer was open: normal desktop navigation must not steal focus.
    watch(() => route.fullPath, async () => {
      const wasOpen = mobileOpen.value
      closeMobile({ restoreFocus: false })
      if (!wasOpen) return
      await nextTick()
      document.getElementById('main-content')?.focus({ preventScroll: true })
    })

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

    return { collapsed, mobileOpen, toggleCollapsed, closeMobile, navEl }
  }
}
</script>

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

.nav-item.router-link-exact-active {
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
@media (max-width: 1023.98px) {
  /* The footer holds only the collapse toggle (hidden here), so drop the empty bordered strip */
  .sidebar-footer {
    display: none;
  }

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
