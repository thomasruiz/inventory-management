<template>
  <div class="app-shell" :class="{ 'is-collapsed': collapsed }">
    <a href="#main-content" class="skip-link" :inert="mobileOpen || undefined" @click.prevent="skipToContent">{{ t('nav.skipToContent') }}</a>

    <AppSidebar
      :brand="t('nav.companyName')"
      :tagline="t('nav.subtitle')"
      :sections="navSections"
      :labels="sidebarLabels"
    />

    <!-- inert while the drawer is open: keeps Tab and screen readers inside the drawer -->
    <div class="app-main" :inert="mobileOpen || undefined">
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
        <div class="topbar-end">
          <LanguageSwitcher />
          <ProfileMenu
            @show-profile-details="showProfileDetails = true"
            @show-tasks="showTasks = true"
          />
        </div>
      </header>

      <FilterBar />

      <main id="main-content" class="app-content" tabindex="-1">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, computed } from 'vue'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'
import AppSidebar from './components/AppSidebar.vue'
import AppIcon from './components/AppIcon.vue'
import { useSidebar } from './composables/useSidebar'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher,
    AppSidebar,
    AppIcon
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const { collapsed, mobileOpen, openMobile } = useSidebar()

    // computed so labels follow locale switches
    const navSections = computed(() => [
      {
        label: '',
        items: [
          { to: '/', label: t('nav.overview'), icon: 'dashboard' },
          { to: '/inventory', label: t('nav.inventory'), icon: 'box' },
          { to: '/orders', label: t('nav.orders'), icon: 'clipboard' },
          { to: '/spending', label: t('nav.finance'), icon: 'wallet' },
          { to: '/demand', label: t('nav.demandForecast'), icon: 'trendingUp' },
          { to: '/restocking', label: t('nav.restocking'), icon: 'refresh' },
          { to: '/reports', label: t('nav.reports'), icon: 'fileText' }
        ]
      }
    ])

    const sidebarLabels = computed(() => ({
      nav: t('nav.mainNavigation'),
      collapse: t('nav.collapseSidebar'),
      expand: t('nav.expandSidebar')
    }))
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(loadTasks)

    // Plain href="#main-content" would be rewritten by the router's history mode, so focus directly.
    const skipToContent = () => {
      document.getElementById('main-content')?.focus()
    }

    return {
      skipToContent,
      t,
      collapsed,
      mobileOpen,
      openMobile,
      navSections,
      sidebarLabels,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
/* ===== Design tokens ===== */
:root {
  /* Spacing: 4px base. Use only these steps. */
  --space-0: 0;
  --space-1: 0.25rem;  /*  4px */
  --space-2: 0.5rem;   /*  8px */
  --space-3: 0.75rem;  /* 12px */
  --space-4: 1rem;     /* 16px */
  --space-5: 1.25rem;  /* 20px */
  --space-6: 1.5rem;   /* 24px */
  --space-8: 2rem;     /* 32px */
  --space-10: 2.5rem;  /* 40px */
  --space-12: 3rem;    /* 48px */

  /* Typography */
  --font-sans: 'Inter', ui-sans-serif, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --text-xs: 0.75rem;    /* 12: captions, table headers, section labels */
  --text-sm: 0.8125rem;  /* 13: secondary text, badges */
  --text-base: 0.875rem; /* 14: body, nav items, table cells, inputs */
  --text-md: 1rem;       /* 16: card titles */
  --text-lg: 1.125rem;   /* 18: modal titles */
  --text-xl: 1.5rem;     /* 24: page titles */
  --text-2xl: 1.875rem;  /* 30: stat values */
  --leading-tight: 1.25;
  --leading-normal: 1.5;
  --weight-regular: 400;
  --weight-medium: 500;
  --weight-semibold: 600;
  --weight-bold: 700;

  /* Neutrals (slate) */
  --gray-0: #ffffff;
  --gray-25: #fcfcfd;
  --gray-50: #f8fafc;
  --gray-100: #f1f5f9;
  --gray-200: #e2e8f0;
  --gray-300: #cbd5e1;
  --gray-400: #94a3b8;
  --gray-500: #64748b;
  --gray-600: #475569;
  --gray-700: #334155;
  --gray-800: #1e293b;
  --gray-900: #0f172a;

  /* Primary (replace with the existing brand color) */
  --primary-50: #eff6ff;
  --primary-100: #dbeafe;
  --primary-500: #3b82f6;
  --primary-600: #2563eb;
  --primary-700: #1d4ed8;

  /* Status: each has a background and foreground pair that passes WCAG AA */
  --success-bg: #ecfdf5; --success-fg: #047857; --success-solid: #10b981;
  --warning-bg: #fffbeb; --warning-fg: #b45309; --warning-solid: #f59e0b;
  --danger-bg:  #fef2f2; --danger-fg:  #b91c1c; --danger-solid:  #ef4444;
  --info-bg:    #eff6ff; --info-fg:    #1d4ed8; --info-solid:    #3b82f6;

  /* Semantic aliases: components use these, not the raw ramps */
  --color-bg: var(--gray-50);
  --color-surface: var(--gray-0);
  --color-surface-muted: var(--gray-50);
  --color-border: var(--gray-200);
  --color-border-strong: var(--gray-300);
  --color-text: var(--gray-900);
  --color-text-secondary: var(--gray-600);
  --color-text-muted: var(--gray-500);
  --color-focus: var(--primary-500);

  /* Radius */
  --radius-sm: 6px;   /* badges, small buttons, inputs */
  --radius-md: 8px;   /* buttons, nav items */
  --radius-lg: 12px;  /* cards, modals */
  --radius-full: 9999px;

  /* Elevation: keep it subtle; borders do most of the work */
  --shadow-xs: 0 1px 2px rgb(15 23 42 / 0.05);
  --shadow-sm: 0 1px 3px rgb(15 23 42 / 0.08), 0 1px 2px rgb(15 23 42 / 0.04);
  --shadow-md: 0 4px 12px rgb(15 23 42 / 0.08);
  --shadow-lg: 0 12px 32px rgb(15 23 42 / 0.12);

  /* Layout */
  --sidebar-width-expanded: 248px;
  --sidebar-width-collapsed: 72px;
  --sidebar-width: var(--sidebar-width-expanded);
  --topbar-height: 60px;
  --content-max-width: 1440px;
  --content-padding-x: var(--space-8);
  --content-padding-y: var(--space-6);
  --section-gap: var(--space-6);

  /* Layers: keep these below every existing overlay (check the discovery z-index map) */
  --z-sticky: 10;
  --z-topbar: 30;
  --z-sidebar: 40;
  --z-backdrop: 50;
  --z-drawer: 60;

  /* Motion */
  --duration-fast: 120ms;
  --duration-base: 200ms;
  --duration-slow: 600ms; /* progress/bar fills */
  --ease: cubic-bezier(0.2, 0, 0, 1);
}

@media (max-width: 1023.98px) {
  :root { --content-padding-x: var(--space-6); }
}
@media (max-width: 639.98px) {
  :root { --content-padding-x: var(--space-4); --content-padding-y: var(--space-4); --section-gap: var(--space-4); }
}
@media (prefers-reduced-motion: reduce) {
  :root { --duration-fast: 0ms; --duration-base: 0ms; --duration-slow: 0ms; }
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

/* ===== Base ===== */
/* Reserve the scrollbar gutter so routes with/without a vertical scrollbar don't shift layout */
html {
  scrollbar-gutter: stable;
}

body {
  font-family: var(--font-sans);
  font-size: var(--text-base);
  line-height: var(--leading-normal);
  color: var(--color-text);
  background: var(--color-bg);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

:focus-visible {
  outline: 2px solid var(--color-focus);
  outline-offset: 2px;
}

/* Numbers in tables and stats line up */
.stat-value, td.numeric, .tabular { font-variant-numeric: tabular-nums; }

/* ===== App shell =====
   .app-shell, .app-main and .app-content must not create stacking contexts
   (no z-index/transform/filter) or modals inside views get trapped under the sidebar. */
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

@media (max-width: 1023.98px) {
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
  flex-shrink: 0;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 0 var(--content-padding-x);
  background: rgb(255 255 255 / 0.85);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--color-border);
}

.topbar-brand {
  min-width: 0;
  font-weight: var(--weight-semibold);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.topbar-end {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

@media (min-width: 1024px) {
  /* Scoped under .topbar for extra specificity: the menu button also has .btn,
     whose display: inline-flex is declared later in this file and would win otherwise. */
  .topbar .topbar-menu,
  .topbar .topbar-brand {
    display: none;
  }
}

.skip-link {
  position: fixed;
  top: var(--space-2);
  left: var(--space-2);
  /* Above the drawer (60) when focused, below the modals/overlays (1000) */
  z-index: 70;
  padding: var(--space-2) var(--space-4);
  background: var(--color-surface);
  color: var(--primary-700);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-md);
  font-weight: var(--weight-medium);
  text-decoration: none;
  transform: translateY(-200%);
}

.skip-link:focus {
  transform: none;
}

/* Focus target for the skip link and post-navigation focus; not an interactive control */
.app-content:focus {
  outline: none;
}

.app-content {
  width: 100%;
  max-width: var(--content-max-width);
  margin: 0 auto;
  padding: var(--content-padding-y) var(--content-padding-x) var(--space-12);
}

/* ===== Page header ===== */
.page-header {
  margin-bottom: var(--section-gap);
}

.page-header h1,
.page-header h2 {
  font-size: var(--text-xl);
  font-weight: var(--weight-semibold);
  letter-spacing: -0.02em;
  line-height: var(--leading-tight);
  color: var(--color-text);
  margin-bottom: var(--space-1);
}

.page-header p {
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

/* ===== Stat tiles ===== */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--section-gap);
}

.stat-card {
  background: var(--color-surface);
  padding: var(--space-5);
  border-radius: var(--radius-lg);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-xs);
}

.stat-label {
  color: var(--color-text-muted);
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: var(--text-2xl);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  letter-spacing: -0.02em;
  line-height: var(--leading-tight);
}

/* Approved: KPI values stay colored by status, using the token fg colors */
.stat-card.warning .stat-value { color: var(--warning-fg); }
.stat-card.success .stat-value { color: var(--success-fg); }
.stat-card.danger .stat-value { color: var(--danger-fg); }
.stat-card.info .stat-value { color: var(--info-fg); }

/* ===== Cards ===== */
.card {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  padding: var(--space-6);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-xs);
  /* Views still rely on margin-based spacing between blocks */
  margin-bottom: var(--space-5);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-4);
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-4);
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: var(--text-md);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
}

.card-subtitle {
  font-size: var(--text-sm);
  color: var(--color-text-muted);
}

/* ===== Tables ===== */
.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: var(--text-base);
}

thead {
  background: var(--color-surface-muted);
  border-top: 1px solid var(--color-border);
  border-bottom: 1px solid var(--color-border);
}

th {
  text-align: left;
  padding: var(--space-3) var(--space-4);
  font-weight: var(--weight-semibold);
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.04em;
  white-space: nowrap;
}

td {
  padding: var(--space-3) var(--space-4);
  border-top: 1px solid var(--gray-100);
  color: var(--color-text-secondary);
  font-size: var(--text-base);
}

tbody tr {
  transition: background-color var(--duration-fast) var(--ease);
}

tbody tr:hover {
  background: var(--gray-50);
}

th.numeric,
td.numeric {
  text-align: right;
}

/* ===== Badges ===== */
.badge {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  padding: 2px var(--space-2);
  border-radius: var(--radius-full);
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
  line-height: var(--leading-normal);
  white-space: nowrap;
  background: var(--gray-100);
  color: var(--gray-700);
}

.badge.success,
.badge.increasing {
  background: var(--success-bg);
  color: var(--success-fg);
}

.badge.warning,
.badge.medium {
  background: var(--warning-bg);
  color: var(--warning-fg);
}

.badge.danger,
.badge.decreasing,
.badge.high {
  background: var(--danger-bg);
  color: var(--danger-fg);
}

.badge.info,
.badge.low {
  background: var(--info-bg);
  color: var(--info-fg);
}

/* stable: neutral (the base .badge look) */
.badge.stable {
  background: var(--gray-100);
  color: var(--gray-700);
}

/* ===== Buttons (opt-in) ===== */
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  height: 36px;
  padding: 0 var(--space-4);
  border-radius: var(--radius-md);
  font-family: inherit;
  font-size: var(--text-base);
  font-weight: var(--weight-medium);
  line-height: 1;
  border: 1px solid transparent;
  cursor: pointer;
  transition: background var(--duration-fast) var(--ease), border-color var(--duration-fast) var(--ease);
}

.btn-primary { background: var(--primary-600); color: #fff; }
.btn-primary:hover:not(:disabled) { background: var(--primary-700); }
.btn-secondary {
  background: var(--color-surface);
  color: var(--color-text);
  border-color: var(--color-border-strong);
  box-shadow: var(--shadow-xs);
}
.btn-secondary:hover:not(:disabled) { background: var(--gray-50); }
.btn-ghost { background: transparent; color: var(--color-text-secondary); }
.btn-ghost:hover:not(:disabled) { background: var(--gray-100); color: var(--color-text); }
.btn-sm { height: 32px; padding: 0 var(--space-3); font-size: var(--text-sm); }
.btn-icon { width: 36px; padding: 0; }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }

/* ===== Form controls (opt-in; no global element selectors) ===== */
.form-control {
  height: 36px;
  padding: 0 var(--space-3);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-text);
  font: inherit;
  font-size: var(--text-base);
}

.form-control:focus {
  outline: none;
  border-color: var(--primary-500);
  box-shadow: 0 0 0 3px var(--primary-100);
}

/* ===== States ===== */
.loading {
  text-align: center;
  padding: var(--space-12);
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.error {
  background: var(--danger-bg);
  border: 1px solid var(--danger-solid);
  color: var(--danger-fg);
  padding: var(--space-4);
  border-radius: var(--radius-md);
  margin: var(--space-4) 0;
  font-size: var(--text-base);
}
</style>
