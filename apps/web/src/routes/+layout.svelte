<script>
  import "../app.css";
  import { ui } from "$lib/theme.svelte.js";
  import Sidebar from "$lib/components/Sidebar.svelte";
  import ThemeToggle from "$lib/components/ThemeToggle.svelte";

  let { children } = $props();

  $effect(() => {
    document.documentElement.dataset.theme = ui.theme;
  });
</script>

<div class="shell">
  <Sidebar />
  <div class="content-area">
    <div class="topbar">
      <ThemeToggle />
    </div>
    <main>
      {@render children()}
    </main>
  </div>
</div>

<style>
  .shell {
    display: flex;
    min-height: 100vh;
    background: var(--color-bg);
  }

  .content-area {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
  }

  .topbar {
    display: flex;
    justify-content: flex-end;
    padding: 1.25rem 2rem 0;
  }

  main {
    flex: 1;
    max-width: 1040px;
    width: 100%;
    margin: 0 auto;
    padding: 1.5rem 2rem 4rem;
  }
</style>
