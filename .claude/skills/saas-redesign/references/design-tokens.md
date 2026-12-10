# Design Tokens and Component Recipes

These are defaults. If the project already defines a palette (in its `CLAUDE.md` or in existing CSS variables), map these token names onto the existing values instead of introducing new colors. The names are what the rest of the redesign relies on, not these particular hex values.

## Token block

Put this once in the global stylesheet. For a single-file setup, that is the unscoped `<style>` in `App.vue`.

```css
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
  --ease: cubic-bezier(0.2, 0, 0, 1);
}

@media (max-width: 1023px) {
  :root { --content-padding-x: var(--space-6); }
}
@media (max-width: 639px) {
  :root { --content-padding-x: var(--space-4); --content-padding-y: var(--space-4); --section-gap: var(--space-4); }
}
@media (prefers-reduced-motion: reduce) {
  :root { --duration-fast: 0ms; --duration-base: 0ms; }
}
```

If the font is not actually loaded, `'Inter'` falls through to the system stack. That is fine, but tell the user so the result isn't mistaken for Inter.

## Base

```css
body {
  font-family: var(--font-sans);
  font-size: var(--text-base);
  line-height: var(--leading-normal);
  color: var(--color-text);
  background: var(--color-bg);
  -webkit-font-smoothing: antialiased;
}

:focus-visible {
  outline: 2px solid var(--color-focus);
  outline-offset: 2px;
}

/* Numbers in tables and stats line up */
.stat-value, td.numeric, .tabular { font-variant-numeric: tabular-nums; }
```

## Page structure

Every view follows the same skeleton:

```
.page
  .page-header        title (h1/h2) + optional description, actions aligned right
  .page-section ...   stacked with --section-gap
```

```css
.page { display: flex; flex-direction: column; gap: var(--section-gap); }

.page-header {
  display: flex; align-items: flex-end; justify-content: space-between;
  gap: var(--space-4); flex-wrap: wrap;
}
.page-header h1, .page-header h2 {
  font-size: var(--text-xl); font-weight: var(--weight-semibold);
  letter-spacing: -0.02em; line-height: var(--leading-tight); color: var(--color-text);
}
.page-header p { margin-top: var(--space-1); color: var(--color-text-muted); font-size: var(--text-base); }
.page-header .actions { display: flex; gap: var(--space-2); }
```

If the views already use `margin-bottom` on each block instead of a parent `gap`, keep one method per view. Don't mix both in the same view.

## Cards

```css
.card {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-xs);
  padding: var(--space-6);
}
.card-header {
  display: flex; align-items: center; justify-content: space-between; gap: var(--space-4);
  margin-bottom: var(--space-4);
}
.card-title { font-size: var(--text-md); font-weight: var(--weight-semibold); color: var(--color-text); }
.card-subtitle { font-size: var(--text-sm); color: var(--color-text-muted); }

/* A card that wraps a full-bleed table */
.card.flush { padding: 0; overflow: hidden; }
.card.flush .card-header { padding: var(--space-5) var(--space-6); margin: 0; border-bottom: 1px solid var(--color-border); }
```

Hover lift on static cards looks gimmicky, so drop it. Use a hover state only on cards that are clickable.

## Stat tiles (KPI row)

```css
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: var(--space-4);
}
.stat-card { /* extends .card */ padding: var(--space-5); }
.stat-label {
  font-size: var(--text-sm); font-weight: var(--weight-medium); color: var(--color-text-muted);
}
.stat-value {
  margin-top: var(--space-2);
  font-size: var(--text-2xl); font-weight: var(--weight-semibold);
  letter-spacing: -0.02em; line-height: var(--leading-tight); color: var(--color-text);
}
.stat-meta { margin-top: var(--space-2); font-size: var(--text-sm); color: var(--color-text-muted); }
```

Show status through a small badge or a colored delta in `.stat-meta`. Don't color the whole value red or green; that reads as an error state.

## Tables

```css
.table-container { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: var(--text-base); }
thead { background: var(--color-surface-muted); }
th {
  text-align: left; padding: var(--space-3) var(--space-4);
  font-size: var(--text-xs); font-weight: var(--weight-semibold);
  text-transform: uppercase; letter-spacing: 0.04em; color: var(--color-text-muted);
  border-bottom: 1px solid var(--color-border); white-space: nowrap;
}
td { padding: var(--space-3) var(--space-4); border-bottom: 1px solid var(--gray-100); color: var(--color-text-secondary); }
tbody tr:last-child td { border-bottom: 0; }
tbody tr:hover { background: var(--gray-50); }
th.numeric, td.numeric { text-align: right; }
```

## Badges

```css
.badge {
  display: inline-flex; align-items: center; gap: var(--space-1);
  padding: 2px var(--space-2); border-radius: var(--radius-full);
  font-size: var(--text-xs); font-weight: var(--weight-medium); line-height: 1.5; white-space: nowrap;
  background: var(--gray-100); color: var(--gray-700);
}
.badge.success { background: var(--success-bg); color: var(--success-fg); }
.badge.warning { background: var(--warning-bg); color: var(--warning-fg); }
.badge.danger  { background: var(--danger-bg);  color: var(--danger-fg); }
.badge.info    { background: var(--info-bg);    color: var(--info-fg); }
```

Map any extra domain variants (such as `high`/`medium`/`low` or `increasing`/`decreasing`) onto these four tones plus neutral. Don't invent new colors.

## Buttons

```css
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: var(--space-2);
  height: 36px; padding: 0 var(--space-4); border-radius: var(--radius-md);
  font-size: var(--text-base); font-weight: var(--weight-medium); line-height: 1;
  border: 1px solid transparent; cursor: pointer;
  transition: background var(--duration-fast) var(--ease), border-color var(--duration-fast) var(--ease);
}
.btn-primary   { background: var(--primary-600); color: #fff; }
.btn-primary:hover { background: var(--primary-700); }
.btn-secondary { background: var(--color-surface); color: var(--color-text); border-color: var(--color-border-strong); box-shadow: var(--shadow-xs); }
.btn-secondary:hover { background: var(--gray-50); }
.btn-ghost     { background: transparent; color: var(--color-text-secondary); }
.btn-ghost:hover { background: var(--gray-100); color: var(--color-text); }
.btn-sm { height: 32px; padding: 0 var(--space-3); font-size: var(--text-sm); }
.btn-icon { width: 36px; padding: 0; }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }
```

Only add these classes where buttons already exist. Don't add buttons that aren't there.

## Form controls

```css
.input, select, input[type="text"], input[type="search"], input[type="number"], input[type="date"], textarea {
  height: 36px; padding: 0 var(--space-3);
  border: 1px solid var(--color-border-strong); border-radius: var(--radius-sm);
  background: var(--color-surface); color: var(--color-text); font: inherit; font-size: var(--text-base);
}
textarea { height: auto; padding: var(--space-2) var(--space-3); }
.input:focus, select:focus, input:focus, textarea:focus {
  outline: none; border-color: var(--primary-500); box-shadow: 0 0 0 3px var(--primary-100);
}
label, .field-label { font-size: var(--text-sm); font-weight: var(--weight-medium); color: var(--color-text-secondary); }
```

Check that the element selectors don't fight with scoped styles in existing components. If they do, scope them to a `.form-control` class instead.

## Modals

Use the same visual language: `--radius-lg`, `--shadow-lg`, header padding `--space-5 --space-6`, body padding `--space-6`, a footer with right-aligned actions and a `--color-border` top border, and a backdrop of `rgb(15 23 42 / 0.45)`. Leave their z-index values alone, apart from flagging any inconsistencies.

## Charts

Restyle only: use the neutral ramp for axes and gridlines (`--gray-200` lines, `--text-xs` and `--color-text-muted` labels), primary and status colors for series, and give the container the `.card` treatment. Make SVGs fluid (`width: 100%` plus a `viewBox`) if they are fixed-width and overflow the narrower content area. Don't touch the data or scale math.
