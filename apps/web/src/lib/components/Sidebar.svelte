<script>
  import { page } from "$app/state";
  import { ui, toggleSidebar } from "$lib/theme.svelte.js";

  const NAV_LINKS = [
    { href: "/", label: "Menu landing", initial: "M" },
    { href: "/profile", label: "AI create my CV", initial: "C" },
    { href: "/providers", label: "AI provider", initial: "P" },
    { href: "/data", label: "My data", initial: "D" },
  ];
</script>

<aside class="sidebar" class:collapsed={ui.sidebarCollapsed}>
  <button
    class="logo-row"
    onclick={toggleSidebar}
    title={ui.sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
    aria-expanded={!ui.sidebarCollapsed}
  >
    <span class="logo">AplAI</span>
    <svg class="chevron" width="14" height="14" viewBox="0 0 14 14" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path
        d="M4 2.5L8.5 7L4 11.5"
        stroke="currentColor"
        stroke-width="1.6"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
    </svg>
  </button>

  <nav>
    {#each NAV_LINKS as link (link.href)}
      <a href={link.href} class:active={page.url.pathname === link.href} title={link.label}>
        <span class="nav-initial" aria-hidden="true">{link.initial}</span>
        <span class="nav-label">{link.label}</span>
      </a>
    {/each}
  </nav>

  <p class="hint">Retractable sidebar &mdash; press the logo at the top to open/close.</p>
</aside>

<style>
  .sidebar {
    width: var(--sidebar-width);
    flex-shrink: 0;
    background: var(--color-sidebar-bg);
    display: flex;
    flex-direction: column;
    padding: 1.5rem 0 1.25rem;
    min-height: 100vh;
    transition: width 0.18s ease;
    overflow: hidden;
  }

  .sidebar.collapsed {
    width: var(--sidebar-width-collapsed);
  }

  .logo-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    margin: 0 1.25rem 1.5rem;
    background: transparent;
    border: none;
    padding: 0;
    cursor: pointer;
    color: var(--color-sidebar-text);
  }

  .sidebar.collapsed .logo-row {
    margin: 0 auto 1.5rem;
  }

  .logo {
    font-family: Georgia, "Times New Roman", serif;
    font-style: italic;
    font-weight: 700;
    font-size: 1.5rem;
    color: white;
    white-space: nowrap;
  }

  .sidebar.collapsed .logo {
    font-size: 1.1rem;
  }

  .chevron {
    color: var(--color-sidebar-text-muted);
    transition: transform 0.18s ease;
    flex-shrink: 0;
  }

  .sidebar.collapsed .chevron {
    transform: rotate(180deg);
  }

  nav {
    display: flex;
    flex-direction: column;
    gap: 0.4rem;
    padding: 0 0.75rem;
  }

  nav a {
    display: flex;
    align-items: center;
    gap: 0.7rem;
    padding: 0.85rem 1rem;
    border-radius: var(--radius-sm);
    color: var(--color-sidebar-text);
    text-decoration: none;
    font-size: 0.95rem;
    font-weight: 500;
    white-space: nowrap;
  }

  nav a:hover {
    background: var(--color-sidebar-item-hover);
  }

  nav a.active {
    background: var(--color-sidebar-item-active);
    font-weight: 700;
  }

  .nav-initial {
    display: none;
    width: 1.75rem;
    height: 1.75rem;
    align-items: center;
    justify-content: center;
    border-radius: var(--radius-sm);
    background: rgba(255, 255, 255, 0.16);
    font-weight: 700;
    font-size: 0.8rem;
    flex-shrink: 0;
  }

  .sidebar.collapsed .nav-initial {
    display: inline-flex;
  }

  .sidebar.collapsed .nav-label {
    display: none;
  }

  .hint {
    margin: auto 1.25rem 0;
    color: var(--color-sidebar-text-muted);
    font-size: 0.75rem;
    font-style: italic;
    line-height: 1.4;
  }

  .sidebar.collapsed .hint {
    display: none;
  }
</style>
