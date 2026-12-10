---
name: saas-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style layout - a vertical navigation sidebar on the left replacing the top nav bar, a token-based spacing and type scale, and consistent, polished cards, tables, badges and controls. Behaviour, routes and data flow are preserved. Use when the user asks to modernize or restyle a Vue 3 app as a SaaS dashboard, or to move its navigation into a left sidebar.
argument-hint: "[optional notes, e.g. 'dark sidebar', 'brand #4f46e5', 'keep top bar for filters']"
disable-model-invocation: true
---

# SaaS Redesign for Vue 3

Turn an existing Vue 3 app into a SaaS-style interface:

- a left vertical sidebar (brand, grouped nav, user area) that replaces the top nav bar
- a slim top bar per page for the page title, global filters and secondary actions
- one spacing, type, radius, shadow and color scale, written as CSS custom properties
- consistent page headers, cards, stat tiles, tables, badges, buttons and form controls
- responsive behaviour: a collapsible sidebar on desktop and an off-canvas drawer below 1024px

User notes for this run: $ARGUMENTS

This is a **visual** redesign. Do not change script logic, API calls, store and composable behaviour, route paths, or data shapes. If a visual change seems to need a logic change, stop and ask.

Reference files (read them when you reach the step that uses them):

- `references/design-tokens.md` - the token set and component recipes
- `references/layout-shell.md` - sidebar and shell specs, starter code, and the responsive and accessibility rules

## Ground rules

1. **Branch first.** Work on a dedicated branch, and in a worktree if the user's or project's instructions ask for one. Never redesign on the main branch.
2. **The project's rules win.** Read the project `CLAUDE.md` first. If it sets a palette, forbids emojis, or requires `.vue` edits to go through a particular subagent, follow it. When delegating, pass the subagent the discovery inventory from step 1 and the path to the relevant reference file. Don't paraphrase the reference file.
3. **No new dependencies without asking.** That includes icon packs, UI kits, CSS frameworks and web fonts. Use inline SVG icons (see `layout-shell.md`).
4. **Adapt to the styling system already in use.** The reference files assume plain or scoped CSS. If the app uses Tailwind, put the tokens in the Tailwind theme. If it uses a component library such as Vuetify, PrimeVue, Element Plus, Naive UI or Quasar, use that library's layout and navigation components and its theming API rather than hand-rolling a sidebar. Say which path you took.
5. **i18n.** If the app is localized, every new user-facing string (for example "Collapse sidebar" or "Open navigation") gets a key in every locale file, not just English.
6. **Keep diffs reviewable.** Commit in logical steps (tokens, shell, then one commit per view or group of views), following the project's commit conventions. Before removing a global class, grep for every use of it.

## Process

### 1. Discover (read-only)

Build a short inventory before editing anything. Run the greps; don't guess.

- **Root layout:** usually `App.vue`. Note the header markup, what sits in it (brand, nav links, language switcher, profile menu, notifications) and what sits between the header and `<router-view>` (filter bars, banners).
- **Navigation items:** take them from the existing nav markup, not the router, because the router may hold hidden or detail routes. Record each item's path, label (or i18n key) and active-state logic.
- **Styling:** where global styles live, scoped vs global CSS, any CSS framework or UI library, and existing CSS variables.
- **Values that assume a header height:**
  `grep -rnE "top: *[0-9]+(px|rem)|calc\(100vh|height: *[0-9]+px" src --include=*.vue --include=*.css`
  Sticky toolbars with `top: 70px` and the like will break once the header goes away.
- **Z-index map:** `grep -rn "z-index" src`. List the dropdowns, modals and toasts with their values. The new shell layers must sit **below** every overlay.
- **Fonts:** check whether the declared `font-family` is actually loaded (a `<link>` in `index.html`, `@font-face`, or a package). If it isn't, report it. Don't silently add a CDN font.
- **Hard-coded design values:** get a rough count of literal colors, paddings and radii per file, for example
  `grep -cE "#[0-9a-fA-F]{3,6}|[0-9.]+rem|[0-9]+px" src/**/*.vue`.
  This tells you where the sweep in step 5 will take the most work.
- **Charts and wide content:** look for SVG charts with fixed widths and for wide tables. The content area shrinks by the sidebar width, so these are what tends to overflow.

### 2. Baseline and plan

- Start the app using the project's documented command or skill. Take **baseline screenshots** of every nav route at 1440x900 and 390x844 with the Playwright MCP tools. Save them somewhere git-ignored and never commit them.
- Write a short plan for the user. It should cover: the nav items and their grouping (group into labelled sections only if there are more than about 6 items), where each header element moves to (see the table in `layout-shell.md`), the light or dark sidebar choice, the primary color (keep the existing brand color by default), and any risks found in step 1.
- **Wait for the user to confirm the plan**, unless they already said to proceed without checking in.

### 3. Tokens

Add the token block from `references/design-tokens.md` to the global stylesheet, keeping the app's existing palette where the project defines one. Then point the existing global classes (`.card`, `.badge`, table styles and so on) at the tokens. This step should cause almost no visible change. Rebuild and spot-check before moving on.

### 4. Shell

Build the layout shell as described in `references/layout-shell.md`: a sidebar component, a top bar, a shell grid, and a small composable for the collapsed and mobile-open state. Move each header element to its new home. Fix every header-height offset found in step 1. Remove the old top-nav markup and its CSS only once nothing references it.

Verify the shell on its own before touching any view: every route renders, the active state is correct, collapse persists across reloads, the mobile drawer works, and modals and dropdowns still appear above everything.

### 5. Consistency sweep, one view at a time

For each view and shared component:

- Replace literal spacing, radius, shadow, font-size and color values with tokens. Snap off-scale values to the nearest step (for example 1.125rem becomes `--space-4` or `--space-5`, whichever matches the surrounding rhythm).
- Apply the page structure from `design-tokens.md`: a page header (title, optional description, actions on the right), then content sections with a uniform gap.
- Bring cards, stat tiles, tables, badges, buttons and inputs in line with the recipes. Prefer the shared global classes over per-view duplicates. Where a view has its own scoped copy of a global pattern, delete the copy only if the result looks the same.
- Don't change chart logic. Adjust only chart containers, colors and axis typography.
- Take a screenshot after each view and compare it with the baseline. Fix regressions before moving to the next view.

### 6. Verify

All of the following must pass before you report done:

- [ ] The production build succeeds (for example `npm run build`), with no new warnings.
- [ ] The project's existing test suite passes.
- [ ] Every nav route at 1440, 1024, 768 and 390 widths: no horizontal page scroll, no clipped content, and the sidebar or drawer behaves as specified.
- [ ] The browser console shows no new errors or Vue warnings on any route.
- [ ] Interactions: nav links route correctly. The active item has `aria-current="page"`. Collapse persists across reload. The drawer opens from the top bar, closes on Esc, backdrop click and route change, and returns focus to its trigger. Every modal and dropdown still opens above the shell and isn't clipped.
- [ ] Keyboard: every nav item and control can be reached with Tab and has a visible focus ring.
- [ ] Global filters and any other state carried over from the old header still work.

If a check can't be run (for example, no browser tooling), say so explicitly. Don't mark it passed.

### 7. Report

Tell the user:

- what changed, as a commit list
- paired before and after screenshots of the main routes
- deviations from the plan and why
- anything you deliberately left alone, such as charts or third-party widgets
- known issues and follow-ups, such as an unloaded font or remaining off-token values with counts

Be candid about rough edges.

## Pitfalls seen in practice

- **Hidden header offsets.** A sticky filter bar with `top: 70px` floats in mid-air once the top nav is gone. Tie such offsets to `var(--topbar-height)`.
- **Clipped dropdowns.** Putting the profile menu or language switcher inside a scrolling sidebar clips their popovers. Scroll only the nav list, not the whole sidebar. Open footer menus upwards, or teleport them to `body`.
- **Overflowing flex children.** Without `min-width: 0` on the main column, wide tables push the page sideways. The shell grid in `layout-shell.md` already handles this. Keep it.
- **`100vh` on mobile.** Use `100dvh`, with `100vh` as a fallback, for the sidebar height.
- **Inconsistent overlay z-indexes.** Existing modals often disagree with each other (for example, one at 1000 and the rest at 2000). Keep the shell layers below the lowest overlay, and point out the inconsistency rather than renumbering every component.
- **Active state on the root route.** Match `/` exactly, or it will highlight for every page in setups that use prefix matching.
- **Collapsed sidebar labels.** Icon-only items still need an accessible name (`aria-label`) and a hover hint (`title`).
