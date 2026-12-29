<script>
  import { onMount } from "svelte";
  import { api } from "$lib/api.js";

  const EMPTY_FORM = { title: "", category: "", subject: "", body_text: "" };
  const DEFAULT_TEMPLATES = [
    {
      title: "Follow-up to HR Team",
      category: "HR Team",
      subject: "Following up on my application for {{role}}",
      body_text:
        "Hi {{name}},\n\nI recently applied for the {{role}} role at {{company}} and wanted to follow up to express my continued interest. I'd love the opportunity to discuss how my background could contribute to the team.\n\nBest regards,\n{{my_name}}",
    },
    {
      title: "Introduction to Peers",
      category: "Employees",
      subject: "Enjoying {{company}}'s work -- quick intro",
      body_text:
        "Hi {{name}},\n\nI love {{company}}'s work and would enjoy connecting to learn more about your experience there. Would you be open to a brief chat?\n\nThanks,\n{{my_name}}",
    },
    {
      title: "Post-Interview Thanks",
      category: "Interview",
      subject: "Thank you for the chat today",
      body_text:
        "Hi {{name}},\n\nThank you for the chat today! I enjoyed learning about the role and the team at {{company}}. Looking forward to hearing about next steps.\n\nBest,\n{{my_name}}",
    },
  ];

  let profile = $state(null);
  let templates = $state([]);
  let loading = $state(true);
  let listError = $state("");

  let showForm = $state(false);
  let editingId = $state(null);
  let form = $state({ ...EMPTY_FORM });
  let saving = $state(false);
  let saveError = $state("");
  let deletingId = $state(null);
  let seeding = $state(false);

  let composingId = $state(null);
  let composeForm = $state({ company: "", name: "", email: "" });

  onMount(async () => {
    try {
      profile = await api.getProfile();
      templates = await api.listOutreachTemplates();
    } catch (err) {
      listError = err.message;
    } finally {
      loading = false;
    }
  });

  function fill(text, vars) {
    return text.replace(/{{\s*(\w+)\s*}}/g, (_, key) => vars[key] ?? `[${key}]`);
  }

  function templateVars(tpl) {
    return {
      company: composeForm.company || "[Company]",
      name: composeForm.name || "[Name]",
      role: composeForm.role || "[Role]",
      my_name: profile?.full_name || "your name",
    };
  }

  function startCreate() {
    editingId = null;
    form = { ...EMPTY_FORM };
    showForm = true;
  }

  function startEdit(tpl) {
    editingId = tpl.id;
    form = { title: tpl.title, category: tpl.category ?? "", subject: tpl.subject, body_text: tpl.body_text };
    showForm = true;
  }

  function cancelForm() {
    showForm = false;
    editingId = null;
    saveError = "";
  }

  async function saveTemplate() {
    saveError = "";
    saving = true;
    try {
      const payload = { ...form, category: form.category || null };
      if (editingId) {
        const updated = await api.updateOutreachTemplate(editingId, payload);
        templates = templates.map((t) => (t.id === editingId ? updated : t));
      } else {
        const created = await api.createOutreachTemplate(payload);
        templates = [...templates, created];
      }
      showForm = false;
      editingId = null;
      form = { ...EMPTY_FORM };
    } catch (err) {
      saveError = err.message;
    } finally {
      saving = false;
    }
  }

  async function removeTemplate(tpl) {
    if (!confirm(`Delete the "${tpl.title}" template?`)) return;
    deletingId = tpl.id;
    try {
      await api.deleteOutreachTemplate(tpl.id);
      templates = templates.filter((t) => t.id !== tpl.id);
      if (composingId === tpl.id) composingId = null;
    } catch (err) {
      listError = err.message;
    } finally {
      deletingId = null;
    }
  }

  async function seedDefaults() {
    seeding = true;
    try {
      for (const tpl of DEFAULT_TEMPLATES) {
        const created = await api.createOutreachTemplate(tpl);
        templates = [...templates, created];
      }
    } catch (err) {
      listError = err.message;
    } finally {
      seeding = false;
    }
  }

  function openCompose(tpl) {
    composingId = composingId === tpl.id ? null : tpl.id;
    composeForm = { company: "", name: "", email: "" };
  }

  function sendTemplate(tpl) {
    const vars = templateVars(tpl);
    const subject = fill(tpl.subject, vars);
    const body = fill(tpl.body_text, vars);
    const to = encodeURIComponent(composeForm.email || "");
    const params = new URLSearchParams({ subject, body });
    window.location.href = `mailto:${to}?${params.toString()}`;
  }
</script>

<header class="page-header">
  <span class="eyebrow">Step 3 &middot; Instant networking</span>
  <h1>Premade emails</h1>
  <p class="muted">
    Write each outreach message once, then reuse it for every company: pick a template, fill in who it's going to,
    and send -- it opens in your own email app, ready to go.
  </p>
</header>

{#if loading}
  <p class="muted">Loading…</p>
{:else}
  <section class="card">
    <div class="section-head">
      <h2>Your templates ({templates.length})</h2>
      <button class="secondary" onclick={startCreate}>+ New template</button>
    </div>
    {#if listError}<p class="error">{listError}</p>{/if}

    {#if showForm}
      <div class="entry form">
        <label for="tpl_title">Title</label>
        <input id="tpl_title" bind:value={form.title} placeholder="Follow-up to HR Team" />
        <label for="tpl_category">Category badge (optional)</label>
        <input id="tpl_category" bind:value={form.category} placeholder="HR Team" />
        <label for="tpl_subject">Subject</label>
        <input id="tpl_subject" bind:value={form.subject} placeholder="Following up on my application for {'{{role}}'}" />
        <label for="tpl_body">Body</label>
        <textarea id="tpl_body" rows="6" bind:value={form.body_text} placeholder={"Hi {{name}},\n\n..."}></textarea>
        <p class="muted">
          Use placeholders <code>{"{{name}}"}</code>, <code>{"{{company}}"}</code>, <code>{"{{role}}"}</code>, and
          <code>{"{{my_name}}"}</code> -- they're filled in right before sending.
        </p>
        <button onclick={saveTemplate} disabled={saving || !form.title || !form.subject || !form.body_text}>
          {saving ? "Saving..." : editingId ? "Save changes" : "Create template"}
        </button>
        <button class="secondary" onclick={cancelForm}>Cancel</button>
        {#if saveError}<p class="error">{saveError}</p>{/if}
      </div>
    {/if}

    {#if templates.length === 0 && !showForm}
      <p class="muted">No templates yet.</p>
      <button class="secondary" onclick={seedDefaults} disabled={seeding}>
        {seeding ? "Adding..." : "Add 3 example templates"}
      </button>
    {/if}

    <div class="template-list">
      {#each templates as tpl (tpl.id)}
        <div class="template-row">
          <span class="icon-container"><img src="/icons/mail.svg" alt="" width="18" height="18" /></span>
          <div class="text-meta">
            <div class="row-title-badge">
              <p class="row-title">{tpl.title}</p>
              {#if tpl.category}<span class="row-badge">{tpl.category}</span>{/if}
            </div>
            <p class="row-preview">{tpl.subject}</p>
          </div>
          <div class="row-actions">
            <button class="secondary" onclick={() => startEdit(tpl)}>Edit</button>
            <button class="danger" onclick={() => removeTemplate(tpl)} disabled={deletingId === tpl.id}>
              {deletingId === tpl.id ? "..." : "Delete"}
            </button>
            <button class="action-arrow" onclick={() => openCompose(tpl)} title="Use this template" type="button">
              <img src="/icons/arrow-right.svg" alt="" width="12" height="12" />
            </button>
          </div>
        </div>

        {#if composingId === tpl.id}
          <div class="compose-panel">
            <div class="grid-2">
              <div>
                <label for="compose_email_{tpl.id}">Recipient email</label>
                <input id="compose_email_{tpl.id}" type="email" bind:value={composeForm.email} placeholder="hr@company.com" />
              </div>
              <div>
                <label for="compose_company_{tpl.id}">Company</label>
                <input id="compose_company_{tpl.id}" bind:value={composeForm.company} placeholder="Acme Inc." />
              </div>
              <div>
                <label for="compose_name_{tpl.id}">Recipient name</label>
                <input id="compose_name_{tpl.id}" bind:value={composeForm.name} placeholder="Jamie" />
              </div>
              <div>
                <label for="compose_role_{tpl.id}">Role (optional)</label>
                <input id="compose_role_{tpl.id}" bind:value={composeForm.role} placeholder="Backend Engineer" />
              </div>
            </div>
            <p class="preview-label">Preview</p>
            <div class="preview-box">
              <p class="preview-subject">{fill(tpl.subject, templateVars(tpl))}</p>
              <p class="preview-body">{fill(tpl.body_text, templateVars(tpl))}</p>
            </div>
            <button onclick={() => sendTemplate(tpl)} disabled={!composeForm.email}>Send &rarr;</button>
            {#if !composeForm.email}<p class="muted">Add a recipient email to send.</p>{/if}
          </div>
        {/if}
      {/each}
    </div>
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
  .section-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
  }
  .section-head button {
    margin-top: 0;
  }
  .entry.form {
    border: 1px solid var(--color-border);
    border-radius: var(--radius-sm);
    padding: 0.9rem 1rem 1rem;
    margin: 1rem 0;
  }
  .entry.form code {
    background: var(--color-bg-alt);
    padding: 0.05rem 0.3rem;
    border-radius: 4px;
  }
  .template-list {
    display: flex;
    flex-direction: column;
    gap: 0.6rem;
    margin-top: 1rem;
  }
  .template-row {
    background: var(--color-surface-muted);
    border: 1px solid var(--color-surface-tint);
    border-radius: 10px;
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.7rem 0.75rem;
  }
  .icon-container {
    background: var(--color-surface-tint);
    border-radius: var(--radius-sm);
    width: 36px;
    height: 36px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .text-meta {
    flex: 1;
    min-width: 0;
  }
  .row-title-badge {
    display: flex;
    align-items: center;
    gap: 0.4rem;
  }
  .row-title {
    margin: 0;
    font-weight: 700;
    font-size: 0.9rem;
    color: var(--color-text);
  }
  .row-badge {
    background: var(--color-border);
    color: var(--color-text-secondary);
    font-size: 0.65rem;
    font-weight: 600;
    padding: 0.1rem 0.45rem;
    border-radius: 4px;
    flex-shrink: 0;
  }
  .row-preview {
    margin: 0.1rem 0 0;
    font-size: 0.78rem;
    color: var(--color-text-faint);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .row-actions {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    flex-shrink: 0;
  }
  .row-actions button {
    margin-top: 0;
  }
  .action-arrow {
    background: var(--color-surface);
    border: 1px solid var(--color-border);
    border-radius: 14px;
    width: 28px;
    height: 28px;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 0;
  }
  .compose-panel {
    background: var(--color-surface-tint);
    border: 1px solid var(--color-accent-soft-strong);
    border-radius: var(--radius-md);
    padding: 1rem;
    margin: -0.2rem 0 0.6rem;
  }
  .grid-2 {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0 1rem;
  }
  .preview-label {
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--color-text-faint);
    margin: 0.75rem 0 0.4rem;
  }
  .preview-box {
    background: var(--color-surface);
    border: 1px solid var(--color-border);
    border-radius: var(--radius-sm);
    padding: 0.75rem;
  }
  .preview-subject {
    margin: 0 0 0.4rem;
    font-weight: 700;
    font-size: 0.85rem;
  }
  .preview-body {
    margin: 0;
    font-size: 0.82rem;
    white-space: pre-wrap;
    color: var(--color-text-secondary);
  }
</style>
