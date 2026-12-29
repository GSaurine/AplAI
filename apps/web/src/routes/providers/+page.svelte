<script>
  import { onMount } from "svelte";
  import { api } from "$lib/api.js";

  let providers = $state([]);
  let providerForm = $state({ provider: "ollama", default_model: "", api_key: "", base_url: "", largeModel: false });
  let providerError = $state("");
  let providerHealth = $state({});
  let removingProviderId = $state(null);
  let settingDefaultId = $state(null);
  let availableModels = $state([]);
  let discoveringModels = $state(false);
  let discoverModelsError = $state("");

  const DISCOVER_BUTTON_LABEL = {
    ollama: "Test connection",
    anthropic: "Fetch models",
    openai: "Fetch models",
    google: "Fetch models",
  };

  $effect(() => {
    // Re-run whenever the selected provider changes; the previous
    // provider's model list/selection is meaningless once you switch providers.
    void providerForm.provider;
    availableModels = [];
    discoverModelsError = "";
    providerForm.default_model = "";
    providerForm.largeModel = false;
  });

  onMount(loadProviders);

  async function loadProviders() {
    try {
      providers = await api.listAIProviders();
    } catch {
      // API unreachable -- the add-provider form still works once it's back.
    }
  }

  async function discoverProviderModels() {
    discoverModelsError = "";
    discoveringModels = true;
    try {
      const payload = { provider: providerForm.provider };
      if (providerForm.provider !== "ollama") payload.api_key = providerForm.api_key;
      if (providerForm.base_url) payload.base_url = providerForm.base_url;
      const result = await api.discoverModels(payload);
      availableModels = result.models;
      if (availableModels.length === 0) {
        discoverModelsError =
          providerForm.provider === "ollama"
            ? "Connected, but no models are pulled yet. Run e.g. `ollama pull llama3.1`."
            : "Connected, but no models were returned for this key.";
      } else if (!availableModels.includes(providerForm.default_model)) {
        providerForm.default_model = availableModels[0];
      }
    } catch (err) {
      availableModels = [];
      discoverModelsError = err.message;
    } finally {
      discoveringModels = false;
    }
  }

  async function addProvider() {
    providerError = "";
    try {
      const { largeModel, ...payload } = providerForm;
      if (!payload.api_key) delete payload.api_key;
      if (!payload.base_url) delete payload.base_url;
      payload.capability_tier = providerForm.provider === "ollama" && largeModel ? "frontier" : null;
      await api.createAIProvider(payload);
      await loadProviders();
    } catch (err) {
      providerError = err.message;
    }
  }

  async function setDefault(id) {
    settingDefaultId = id;
    try {
      await api.setDefaultProvider(id);
      await loadProviders();
    } catch (err) {
      providerError = err.message;
    } finally {
      settingDefaultId = null;
    }
  }

  async function testProvider(id) {
    providerHealth = { ...providerHealth, [id]: "checking" };
    try {
      const result = await api.checkAIProviderHealth(id);
      providerHealth = { ...providerHealth, [id]: result.healthy ? "healthy" : "unreachable" };
    } catch {
      providerHealth = { ...providerHealth, [id]: "error" };
    }
  }

  async function removeProvider(id, label) {
    if (!confirm(`Remove the ${label} provider?`)) return;
    removingProviderId = id;
    try {
      await api.deleteAIProvider(id);
      await loadProviders();
    } catch (err) {
      providerError = err.message;
    } finally {
      removingProviderId = null;
    }
  }
</script>

<header class="page-header">
  <span class="eyebrow">AI provider</span>
  <h1>Connect an AI provider</h1>
  <p class="muted">Add at least one. Ollama is free and runs locally &mdash; no API key needed.</p>
</header>

<section class="card">
  <h2>Your providers</h2>
  {#if providers.length > 0}
    <p class="muted">The default provider handles every task (scoring, CV parsing, drafting) unless overridden.</p>
    <ul class="provider-list">
      {#each providers as p (p.id)}
        <li>
          <div class="provider-row">
            <strong>{p.provider}</strong> &mdash; {p.default_model}
            {#if p.api_key_preview}<span class="muted">({p.api_key_preview})</span>{/if}
            {#if p.is_default}
              <span class="badge">default</span>
            {/if}
          </div>
          <div class="provider-actions">
            {#if !p.is_default}
              <button class="secondary" onclick={() => setDefault(p.id)} disabled={settingDefaultId === p.id}>
                {settingDefaultId === p.id ? "Setting..." : "Set as default"}
              </button>
            {/if}
            <button class="secondary" onclick={() => testProvider(p.id)}>Test</button>
            <button class="danger" onclick={() => removeProvider(p.id, p.provider)} disabled={removingProviderId === p.id}>
              {removingProviderId === p.id ? "Removing..." : "Remove"}
            </button>
            {#if providerHealth[p.id]}<span class="muted">{providerHealth[p.id]}</span>{/if}
          </div>
        </li>
      {/each}
    </ul>
  {:else}
    <p class="muted">No providers connected yet.</p>
  {/if}
</section>

<section class="card">
  <h2>Add a provider</h2>
  <label for="provider_type">Provider</label>
  <select id="provider_type" bind:value={providerForm.provider}>
    <option value="ollama">Ollama (free, local)</option>
    <option value="anthropic">Anthropic (Claude)</option>
    <option value="openai">OpenAI (GPT)</option>
    <option value="google">Google (Gemini)</option>
  </select>

  {#if providerForm.provider !== "ollama"}
    <label for="provider_key">API key</label>
    <input id="provider_key" type="password" bind:value={providerForm.api_key} />
  {:else}
    <label for="provider_base_url">Ollama base URL (optional)</label>
    <input id="provider_base_url" bind:value={providerForm.base_url} placeholder="http://localhost:11434" />
    <label class="checkbox-label" for="provider_large_model">
      <input id="provider_large_model" type="checkbox" bind:checked={providerForm.largeModel} style="width: auto; display: inline-block;" />
      This is a large/capable model (30B+ params) &mdash; skip the simplified prompt
    </label>
    <p class="muted">
      Smaller local models can't reliably follow structured extraction instructions, so by default Ollama uses a
      shorter prompt and only fills in a few fields (name, email, phone, headline, skills). Check this if you're
      running something like a 30B+ or cloud-hosted Ollama model to get the richer extraction (work history,
      education, LinkedIn, location, summary) instead.
    </p>
  {/if}

  <label for="provider_model">Model</label>
  {#if availableModels.length > 0}
    <select id="provider_model" bind:value={providerForm.default_model}>
      {#each availableModels as modelName (modelName)}
        <option value={modelName}>{modelName}</option>
      {/each}
    </select>
  {:else}
    <input
      id="provider_model"
      bind:value={providerForm.default_model}
      placeholder="e.g. llama3.1, claude-sonnet-5, gpt-4o-mini, gemini-2.0-flash"
    />
  {/if}
  <button
    class="secondary"
    onclick={discoverProviderModels}
    disabled={discoveringModels || (providerForm.provider !== "ollama" && !providerForm.api_key)}
  >
    {discoveringModels ? "Checking..." : DISCOVER_BUTTON_LABEL[providerForm.provider]}
  </button>
  {#if discoverModelsError}<p class="error">{discoverModelsError}</p>{/if}
  {#if availableModels.length > 0}
    <p class="muted">{availableModels.length} model{availableModels.length === 1 ? "" : "s"} available.</p>
  {/if}

  <button onclick={addProvider} disabled={!providerForm.default_model}>Add provider</button>
  {#if providerError}<p class="error">{providerError}</p>{/if}
</section>

<style>
  .page-header {
    margin-bottom: 1.5rem;
  }
  .eyebrow {
    display: inline-block;
    color: var(--color-accent-dark);
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 0.4rem;
  }
  .page-header h1 {
    margin: 0 0 0.35rem;
    font-size: 1.6rem;
  }
  .provider-list {
    list-style: none;
    padding: 0;
    margin: 0;
  }
  .provider-list li {
    padding: 0.7rem 0;
    border-bottom: 1px solid var(--color-border);
    display: flex;
    flex-direction: column;
    gap: 0.4rem;
  }
  .provider-list li:last-child {
    border-bottom: none;
  }
  .provider-row {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    flex-wrap: wrap;
  }
  .provider-actions {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    flex-wrap: wrap;
  }
  .provider-actions button {
    margin-top: 0;
  }
</style>
