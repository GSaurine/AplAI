<script>
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { api } from "$lib/api.js";

  let profile = $state(null);
  let cvDocuments = $state([]);
  let applications = $state([]);
  let loading = $state(true);
  let expandedCvId = $state(null);

  onMount(async () => {
    try {
      profile = await api.getProfile();
      if (profile) {
        [cvDocuments, applications] = await Promise.all([api.listCVDocuments(profile.id), api.listApplications()]);
      }
    } catch {
      // API unreachable -- fall back to the empty state instead of hanging on "loading".
    } finally {
      loading = false;
    }
  });

  function toggleCvText(id) {
    expandedCvId = expandedCvId === id ? null : id;
  }

  const PARSE_STATUS_LABEL = { success: "Parsed by AI", failed: "Parsing failed", pending: "Processing" };
</script>

<header class="page-header">
  <span class="eyebrow">My data</span>
  <h1>Everything AplAI has read about you</h1>
  <p class="muted">
    Every field below was either extracted by AI from an uploaded CV, or entered directly by you. Nothing here is
    sent anywhere except the AI provider you've configured, when you explicitly trigger an action.
  </p>
</header>

{#if loading}
  <p class="muted">Loading…</p>
{:else if !profile}
  <section class="card">
    <h2>No data yet</h2>
    <p class="muted">You haven't created a profile or uploaded a CV yet.</p>
    <button onclick={() => goto("/profile")}>Go to AI create my CV &rarr;</button>
  </section>
{:else}
  <section class="card">
    <h2>Personal info</h2>
    <dl class="field-grid">
      <div><dt>Full name</dt><dd>{profile.full_name || "—"}</dd></div>
      <div><dt>Email</dt><dd>{profile.email || "—"}</dd></div>
      <div><dt>Phone</dt><dd>{profile.phone || "—"}</dd></div>
      <div><dt>Location</dt><dd>{profile.location || "—"}</dd></div>
      <div><dt>Headline</dt><dd>{profile.headline || "—"}</dd></div>
      <div><dt>Years of experience</dt><dd>{profile.years_experience ?? "—"}</dd></div>
      <div><dt>LinkedIn</dt><dd>{profile.linkedin_url || "—"}</dd></div>
      <div><dt>Portfolio</dt><dd>{profile.portfolio_url || "—"}</dd></div>
      <div><dt>GitHub</dt><dd>{profile.github_url || "—"}</dd></div>
      <div><dt>Work authorization</dt><dd>{profile.work_authorization || "—"}</dd></div>
      <div><dt>Willing to relocate</dt><dd>{profile.willing_to_relocate === null ? "Not specified" : profile.willing_to_relocate ? "Yes" : "No"}</dd></div>
      <div><dt>Remote preference</dt><dd>{profile.remote_preference || "Not specified"}</dd></div>
    </dl>
    {#if profile.summary}
      <p class="section-label">Summary</p>
      <p>{profile.summary}</p>
    {/if}
  </section>

  <section class="card">
    <h2>Skills &amp; preferences</h2>
    <p class="section-label">Skills ({profile.skills.length})</p>
    {#if profile.skills.length > 0}
      <div class="chip-row">
        {#each profile.skills as skill (skill)}<span class="chip">{skill}</span>{/each}
      </div>
    {:else}
      <p class="muted">None recorded.</p>
    {/if}
    <p class="section-label">Desired roles</p>
    {#if profile.desired_roles.length > 0}
      <div class="chip-row">
        {#each profile.desired_roles as role (role)}<span class="chip">{role}</span>{/each}
      </div>
    {:else}
      <p class="muted">None recorded.</p>
    {/if}
    <p class="section-label">Desired locations</p>
    {#if profile.desired_locations.length > 0}
      <div class="chip-row">
        {#each profile.desired_locations as loc (loc)}<span class="chip">{loc}</span>{/each}
      </div>
    {:else}
      <p class="muted">None recorded.</p>
    {/if}
    <p class="section-label">Salary expectation</p>
    <p class="muted">
      {profile.salary_expectation_min ?? "?"} &ndash; {profile.salary_expectation_max ?? "?"}
    </p>
  </section>

  <section class="card">
    <h2>Work experience ({profile.work_experience.length})</h2>
    {#if profile.work_experience.length > 0}
      {#each profile.work_experience as entry, i (i)}
        <div class="entry">
          <p class="entry-title">{entry.title} &middot; {entry.company}</p>
          <p class="muted">
            {entry.location || "—"} &middot; {entry.start_date || "?"} &ndash; {entry.current ? "present" : entry.end_date || "?"}
          </p>
          {#if entry.description}<p class="entry-desc">{entry.description}</p>{/if}
        </div>
      {/each}
    {:else}
      <p class="muted">None recorded.</p>
    {/if}
  </section>

  <section class="card">
    <h2>Education ({profile.education.length})</h2>
    {#if profile.education.length > 0}
      {#each profile.education as entry, i (i)}
        <div class="entry">
          <p class="entry-title">{entry.degree || "Degree"} &middot; {entry.school}</p>
          <p class="muted">
            {entry.field_of_study || "—"} &middot; {entry.start_date || "?"} &ndash; {entry.end_date || "?"}
          </p>
        </div>
      {/each}
    {:else}
      <p class="muted">None recorded.</p>
    {/if}
  </section>

  <section class="card">
    <h2>CV documents ({cvDocuments.length})</h2>
    {#if cvDocuments.length > 0}
      {#each cvDocuments as cv (cv.id)}
        <div class="entry">
          <p class="entry-title">{cv.filename}</p>
          <p class="muted">{cv.mime_type} &middot; {PARSE_STATUS_LABEL[cv.parse_status] ?? cv.parse_status}</p>
          {#if cv.parsed_text}
            <button class="secondary" onclick={() => toggleCvText(cv.id)}>
              {expandedCvId === cv.id ? "Hide extracted text" : "View extracted text"}
            </button>
            {#if expandedCvId === cv.id}
              <pre class="extracted-text">{cv.parsed_text}</pre>
            {/if}
          {/if}
        </div>
      {/each}
    {:else}
      <p class="muted">No CV uploaded yet.</p>
    {/if}
  </section>

  <section class="card">
    <h2>Applications tracked ({applications.length})</h2>
    {#if applications.length > 0}
      <ul class="app-list">
        {#each applications as a (a.id)}
          <li><span class="badge">{a.status}</span> <span class="muted">mode: {a.mode}</span></li>
        {/each}
      </ul>
    {:else}
      <p class="muted">No applications yet.</p>
    {/if}
  </section>
{/if}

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
  .field-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.75rem 1.5rem;
    margin: 0;
  }
  .field-grid dt {
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--color-text-faint);
    margin-bottom: 0.15rem;
  }
  .field-grid dd {
    margin: 0;
    font-size: 0.9rem;
    color: var(--color-text);
    word-break: break-word;
  }
  .section-label {
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--color-text-faint);
    margin: 1rem 0 0.4rem;
  }
  .chip-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
  }
  .chip {
    background: var(--color-surface-tint);
    color: var(--color-accent-dark);
    border: 1px solid var(--color-accent-soft-strong);
    border-radius: var(--radius-pill);
    padding: 0.2rem 0.65rem;
    font-size: 0.8rem;
  }
  .entry {
    border-bottom: 1px solid var(--color-border);
    padding: 0.75rem 0;
  }
  .entry:last-child {
    border-bottom: none;
    padding-bottom: 0;
  }
  .entry-title {
    margin: 0 0 0.2rem;
    font-weight: 600;
  }
  .entry-desc {
    margin: 0.4rem 0 0;
    font-size: 0.85rem;
    color: var(--color-text-secondary);
  }
  .extracted-text {
    white-space: pre-wrap;
    background: var(--color-bg-alt);
    border: 1px solid var(--color-border);
    border-radius: var(--radius-sm);
    padding: 0.75rem;
    font-size: 0.8rem;
    max-height: 320px;
    overflow-y: auto;
    margin-top: 0.5rem;
  }
  .app-list {
    list-style: none;
    padding: 0;
    margin: 0;
  }
  .app-list li {
    padding: 0.5rem 0;
    border-bottom: 1px solid var(--color-border);
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }
  .app-list li:last-child {
    border-bottom: none;
  }
</style>
