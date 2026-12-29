<script>
  import { onMount } from "svelte";
  import { api } from "$lib/api.js";

  let profile = $state(null);
  let aiProviders = $state([]);

  let sourceConfigs = $state([]);
  let adzunaForm = $state({ app_id: "", app_key: "", default_country: "us" });
  let savingAdzuna = $state(false);
  let adzunaError = "";
  let showAdzunaForm = $state(false);

  let searchForm = $state({ keywords: "", location: "", remote_only: false, country: "us" });
  let searching = $state(false);
  let searchError = $state("");
  let searchWarnings = $state([]);
  let results = $state([]);

  let pasteText = $state("");
  let pasteError = $state("");
  let pasting = $state(false);

  // Per-job-id UI state: { applicationId, score, scoring, scoreError,
  // draft, drafting, draftError, applied, marking }
  let jobState = $state({});

  onMount(async () => {
    try {
      profile = await api.getProfile();
      if (profile) {
        searchForm.keywords = profile.desired_roles?.[0] ?? profile.headline ?? "";
        searchForm.location = profile.desired_locations?.[0] ?? profile.location ?? "";
        searchForm.remote_only = profile.remote_preference === "remote";
      }
      await loadSourceConfigs();
      aiProviders = (await api.listAIProviders()).filter((p) => p.is_active);
    } catch {
      // API unreachable -- search form still renders, just without source config prefilled.
    }
  });

  async function loadSourceConfigs() {
    sourceConfigs = await api.listJobSourceConfigs();
    const adzuna = sourceConfigs.find((c) => c.source === "adzuna");
    if (adzuna) {
      adzunaForm = { app_id: adzuna.app_id ?? "", app_key: "", default_country: adzuna.default_country };
      searchForm.country = adzuna.default_country;
    }
  }

  async function saveAdzuna() {
    adzunaError = "";
    savingAdzuna = true;
    try {
      await api.upsertJobSourceConfig({ source: "adzuna", ...adzunaForm });
      adzunaForm.app_key = "";
      await loadSourceConfigs();
      showAdzunaForm = false;
    } catch (err) {
      adzunaError = err.message;
    } finally {
      savingAdzuna = false;
    }
  }

  async function removeAdzuna() {
    const adzuna = sourceConfigs.find((c) => c.source === "adzuna");
    if (!adzuna || !confirm("Remove Adzuna search? RemoteOK will keep working.")) return;
    await api.deleteJobSourceConfig(adzuna.id);
    await loadSourceConfigs();
  }

  // Read-only lookup safe to call from the template -- never mutates
  // jobState (mutating $state during a render/@const evaluation breaks
  // Svelte's reactivity). Action handlers below own writing to jobState.
  function stateFor(jobId) {
    return jobState[jobId] ?? {};
  }

  async function search() {
    searchError = "";
    searchWarnings = [];
    searching = true;
    try {
      const response = await api.searchJobs({
        keywords: searchForm.keywords || null,
        location: searchForm.location || null,
        remote_only: searchForm.remote_only,
        country: searchForm.country || null,
      });
      results = response.jobs;
      searchWarnings = response.errors;
      if (results.length === 0 && response.errors.length === 0) {
        searchError = "No results. Try broader keywords, or add an Adzuna key above for wider coverage.";
      }
    } catch (err) {
      searchError = err.message;
    } finally {
      searching = false;
    }
  }

  async function pasteJob() {
    pasteError = "";
    pasting = true;
    try {
      const job = await api.pasteJob(pasteText);
      if (!results.some((r) => r.id === job.id)) {
        results = [job, ...results];
      }
      pasteText = "";
    } catch (err) {
      pasteError = err.message;
    } finally {
      pasting = false;
    }
  }

  async function scoreJob(job) {
    if (!profile) return;
    let s = { ...stateFor(job.id), scoreError: "", scoring: true };
    jobState = { ...jobState, [job.id]: s };
    try {
      if (!s.applicationId) {
        const application = await api.createApplication(job.id, profile.id);
        s = { ...s, applicationId: application.id };
      }
      s = { ...s, score: await api.scoreApplication(s.applicationId) };
    } catch (err) {
      s = { ...s, scoreError: err.message };
    } finally {
      s = { ...s, scoring: false };
      jobState = { ...jobState, [job.id]: s };
    }
  }

  // Lets the user write this one cover letter with a specific configured AI
  // instead of whichever provider is routed/default for drafting -- doesn't
  // change any saved routing, just this generation.
  function setCoverLetterProvider(jobId, providerId) {
    const s = { ...stateFor(jobId), coverLetterProviderId: providerId || null };
    jobState = { ...jobState, [jobId]: s };
  }

  async function generateCoverLetter(job) {
    let s = stateFor(job.id);
    if (!s.applicationId) return;
    s = { ...s, draftError: "", drafting: true };
    jobState = { ...jobState, [job.id]: s };
    try {
      s = { ...s, draft: await api.draftCoverLetter(s.applicationId, s.coverLetterProviderId ?? null) };
    } catch (err) {
      s = { ...s, draftError: err.message };
    } finally {
      s = { ...s, drafting: false };
      jobState = { ...jobState, [job.id]: s };
    }
  }

  async function getApplicationHelp(job) {
    let s = stateFor(job.id);
    if (!s.applicationId) return;
    s = { ...s, helpError: "", gettingHelp: true };
    jobState = { ...jobState, [job.id]: s };
    try {
      s = { ...s, help: await api.applicationQuestions(s.applicationId) };
    } catch (err) {
      s = { ...s, helpError: err.message };
    } finally {
      s = { ...s, gettingHelp: false };
      jobState = { ...jobState, [job.id]: s };
    }
  }

  async function markApplied(job) {
    let s = stateFor(job.id);
    if (!s.applicationId) return;
    s = { ...s, marking: true };
    jobState = { ...jobState, [job.id]: s };
    try {
      await api.markApplied(s.applicationId);
      s = { ...s, applied: true };
    } catch (err) {
      s = { ...s, scoreError: err.message };
    } finally {
      s = { ...s, marking: false };
      jobState = { ...jobState, [job.id]: s };
    }
  }

  async function copyCoverLetter(draft) {
    try {
      await navigator.clipboard.writeText(`${draft.subject}\n\n${draft.body_text}`);
    } catch {
      // clipboard API may be unavailable; the text is still visible to select/copy manually
    }
  }
</script>

<header class="page-header">
  <span class="eyebrow">Step 4 &middot; Start applying</span>
  <h1>Find &amp; apply to jobs</h1>
  <p class="muted">Search RemoteOK/Adzuna or paste a specific job, score your fit, and get an AI-drafted cover letter.</p>
</header>

<section class="card">
  <h2>Search jobs</h2>
  <p class="muted">
    Searches RemoteOK (no setup needed) and Adzuna (needs a free key, covers far more listings and locations).
  </p>

  {#if !showAdzunaForm}
    {#if sourceConfigs.find((c) => c.source === "adzuna")}
      <p class="muted">
        Adzuna connected ({sourceConfigs.find((c) => c.source === "adzuna").default_country}).
        <button class="secondary" onclick={() => (showAdzunaForm = true)}>Edit</button>
        <button class="danger" onclick={removeAdzuna}>Remove</button>
      </p>
    {:else}
      <button class="secondary" onclick={() => (showAdzunaForm = true)}>+ Add Adzuna key (optional)</button>
    {/if}
  {:else}
    <div class="entry">
      <p class="muted">
        Free at <a href="https://developer.adzuna.com" target="_blank" rel="noreferrer">developer.adzuna.com</a> --
        register, create an app, and paste the App ID + App Key below.
      </p>
      <label for="adzuna_app_id">App ID</label>
      <input id="adzuna_app_id" bind:value={adzunaForm.app_id} />
      <label for="adzuna_app_key">App Key</label>
      <input id="adzuna_app_key" type="password" bind:value={adzunaForm.app_key} placeholder="leave blank to keep current key" />
      <label for="adzuna_country">Country code</label>
      <input id="adzuna_country" bind:value={adzunaForm.default_country} placeholder="us, gb, pt, de..." />
      <button onclick={saveAdzuna} disabled={savingAdzuna || !adzunaForm.app_id}>
        {savingAdzuna ? "Saving..." : "Save"}
      </button>
      <button class="secondary" onclick={() => (showAdzunaForm = false)}>Cancel</button>
      {#if adzunaError}<p class="error">{adzunaError}</p>{/if}
    </div>
  {/if}

  <label for="search_keywords">Keywords</label>
  <input id="search_keywords" bind:value={searchForm.keywords} placeholder="e.g. backend engineer" />
  <label for="search_location">Location (Adzuna only)</label>
  <input id="search_location" bind:value={searchForm.location} placeholder="e.g. Lisbon" />
  <label for="search_country">Country (Adzuna only)</label>
  <input
    id="search_country"
    list="adzuna-country-options"
    bind:value={searchForm.country}
    placeholder="us"
    style="text-transform: lowercase;"
  />
  <datalist id="adzuna-country-options">
    <option value="us">United States</option>
    <option value="gb">United Kingdom</option>
    <option value="de">Germany</option>
    <option value="fr">France</option>
    <option value="es">Spain</option>
    <option value="it">Italy</option>
    <option value="nl">Netherlands</option>
    <option value="pl">Poland</option>
    <option value="at">Austria</option>
    <option value="br">Brazil</option>
    <option value="ca">Canada</option>
    <option value="in">India</option>
    <option value="mx">Mexico</option>
    <option value="nz">New Zealand</option>
    <option value="sg">Singapore</option>
    <option value="za">South Africa</option>
    <option value="au">Australia</option>
    <option value="pt">Portugal</option>
  </datalist>
  <p class="muted">
    Pick one of the suggestions or type any 2-letter country code -- Adzuna documents around 18 markets; if a code
    isn't supported you'll get a clear error rather than a silent empty result. Switching this doesn't change your
    saved default, just this search.
  </p>
  <label class="checkbox-label" for="search_remote_only">
    <input id="search_remote_only" type="checkbox" bind:checked={searchForm.remote_only} style="width: auto; display: inline-block;" />
    Remote only
  </label>
  <button onclick={search} disabled={searching}>{searching ? "Searching..." : "Search"}</button>
  {#if searchError}<p class="error">{searchError}</p>{/if}
  {#each searchWarnings as w (w.source)}
    <p class="error">{w.source}: {w.message}</p>
  {/each}
</section>

<section class="card">
  <h2>Or paste a specific job</h2>
  <textarea rows="4" bind:value={pasteText} placeholder="https://... or paste the job description here"></textarea>
  <button onclick={pasteJob} disabled={pasting || !pasteText.trim()}>{pasting ? "Extracting..." : "Extract job"}</button>
  {#if pasteError}<p class="error">{pasteError}</p>{/if}
</section>

{#if results.length > 0}
  <section class="card">
    <h2>Results ({results.length})</h2>
    {#each results as job (job.id)}
      {@const s = stateFor(job.id)}
      <div class="entry">
        <h3>{job.title} @ {job.company}</h3>
        <p class="muted">
          {#if job.location}{job.location} &middot; {/if}
          via {job.source}
          {#if job.salary_min || job.salary_max}
            &middot; {job.salary_min ?? "?"}-{job.salary_max ?? "?"}
          {/if}
        </p>
        <p>{job.description_text.slice(0, 300)}{job.description_text.length > 300 ? "..." : ""}</p>
        <a href={job.url} target="_blank" rel="noreferrer"><button class="secondary" type="button">View original listing &amp; apply &rarr;</button></a>

        {#if !profile}
          <p class="muted">Set up your profile to score and draft for this job.</p>
        {:else}
          <button onclick={() => scoreJob(job)} disabled={s.scoring}>
            {s.scoring ? "Scoring..." : s.score ? "Re-score" : "Score my fit"}
          </button>
          {#if s.scoreError}<p class="error">{s.scoreError}</p>{/if}
          {#if s.score}
            <p>
              <strong>Fit: {s.score.fit_score}/100</strong>
              {#if s.score.parse_degraded}<span class="muted">(low-confidence)</span>{/if}
              -- {s.score.rationale_text}
            </p>

            {#if aiProviders.length > 1}
              <label class="muted" for={`cover-letter-provider-${job.id}`}>Write with</label>
              <select
                id={`cover-letter-provider-${job.id}`}
                value={s.coverLetterProviderId ?? ""}
                onchange={(e) => setCoverLetterProvider(job.id, e.target.value)}
              >
                <option value="">Default (task-routed)</option>
                {#each aiProviders as p (p.id)}
                  <option value={p.id}>{p.provider} -- {p.default_model}{p.is_default ? " (default)" : ""}</option>
                {/each}
              </select>
            {/if}
            <button class="secondary" onclick={() => generateCoverLetter(job)} disabled={s.drafting}>
              {s.drafting ? "Writing..." : "Generate cover letter"}
            </button>
            {#if s.draftError}<p class="error">{s.draftError}</p>{/if}
            {#if s.draft}
              <div class="autofill-preview">
                <p><strong>Subject:</strong> {s.draft.subject}</p>
                <p style="white-space: pre-wrap;">{s.draft.body_text}</p>
                <button class="secondary" onclick={() => copyCoverLetter(s.draft)}>Copy to clipboard</button>
              </div>
            {/if}

            <button class="secondary" onclick={() => getApplicationHelp(job)} disabled={s.gettingHelp}>
              {s.gettingHelp ? "Reading form..." : "Get application help"}
            </button>
            {#if s.helpError}<p class="error">{s.helpError}</p>{/if}
            {#if s.help}
              <div class="autofill-preview">
                {#if s.help.ats === "greenhouse" && s.help.answers.length > 0}
                  <p class="muted">
                    Suggested answers for this Greenhouse application form -- <strong>review every one before
                    pasting</strong>, especially anything about visas, sponsorship, or legal questions. A blank
                    answer means there wasn't enough profile info to suggest one; fill those in yourself.
                  </p>
                  <ul class="question-list">
                    {#each s.help.answers as a (a.label)}
                      <li>
                        <strong>{a.label}</strong>{#if a.required}<span class="error"> *</span>{/if}
                        {#if a.field_type === "file"}
                          <p class="muted">(upload this yourself -- not something we can suggest text for)</p>
                        {:else}
                          <p class:muted={!a.suggested_answer}>
                            {a.suggested_answer || "No suggestion -- please answer this one yourself."}
                            {#if a.parse_degraded}<span class="muted"> (low-confidence)</span>{/if}
                          </p>
                        {/if}
                      </li>
                    {/each}
                  </ul>
                {:else if s.help.note}
                  <p class="muted">{s.help.note}</p>
                {/if}
              </div>
            {/if}

            {#if s.applied}
              <p class="muted">Marked as applied.</p>
            {:else}
              <button class="secondary" onclick={() => markApplied(job)} disabled={s.marking}>
                {s.marking ? "Marking..." : "Mark as applied"}
              </button>
            {/if}
          {/if}
        {/if}
      </div>
    {/each}
  </section>
{/if}

<style>
  .question-list {
    list-style: none;
    padding: 0;
    margin: 0.5rem 0 0;
  }
  .question-list li {
    padding: 0.5rem 0;
    border-bottom: 1px solid var(--color-border);
  }
  .question-list li:last-child {
    border-bottom: none;
  }
  .question-list p {
    margin: 0.25rem 0 0;
  }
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
  .entry {
    border: 1px solid var(--color-border);
    border-radius: var(--radius-sm);
    padding: 0.75rem 1rem 1rem;
    margin-bottom: 1rem;
  }
  .checkbox-label {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    margin: 0.6rem 0;
  }
  .autofill-preview {
    margin-top: 0.75rem;
    padding: 1rem;
    border: 1px solid var(--color-accent);
    border-radius: var(--radius-sm);
    background: var(--color-surface-tint);
  }
</style>
