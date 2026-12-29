<script>
  import { ui, toggleTheme } from "$lib/theme.svelte.js";
</script>

<button class="theme-toggle" onclick={toggleTheme} title="Toggle light / dark theme" type="button" aria-label="Toggle light / dark theme">
  <span class="icon" aria-hidden="true">{ui.theme === "dark" ? "🌙" : "☀️"}</span>
</button>

<style>
  .theme-toggle {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin: 0;
    width: 2.25rem;
    height: 2.25rem;
    padding: 0;
    border-radius: var(--radius-pill);
    background: var(--color-surface);
    border: 1px solid var(--color-border);
    box-shadow: var(--shadow-soft);
  }

  .theme-toggle:hover:not(:disabled) {
    filter: none;
    border-color: var(--color-accent);
  }

  .icon {
    font-size: 1.05rem;
    line-height: 1;
  }
</style>
