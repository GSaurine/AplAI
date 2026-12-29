import { browser } from "$app/environment";

const THEME_KEY = "aplai-theme";
const SIDEBAR_KEY = "aplai-sidebar-collapsed";

function initialTheme() {
  if (!browser) return "light";
  const stored = localStorage.getItem(THEME_KEY);
  if (stored === "light" || stored === "dark") return stored;
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function initialSidebarCollapsed() {
  if (!browser) return false;
  return localStorage.getItem(SIDEBAR_KEY) === "true";
}

// Shared reactive UI state (Svelte 5 runes work at module scope in .svelte.js
// files). Keep it as fields on one object -- exporting a bare `let $state`
// primitive doesn't propagate reassignment to importers, only mutation does.
export const ui = $state({
  theme: initialTheme(),
  sidebarCollapsed: initialSidebarCollapsed(),
});

export function toggleTheme() {
  ui.theme = ui.theme === "light" ? "dark" : "light";
  if (browser) localStorage.setItem(THEME_KEY, ui.theme);
}

export function toggleSidebar() {
  ui.sidebarCollapsed = !ui.sidebarCollapsed;
  if (browser) localStorage.setItem(SIDEBAR_KEY, String(ui.sidebarCollapsed));
}
