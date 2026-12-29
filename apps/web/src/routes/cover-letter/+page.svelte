<script>
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { api } from "$lib/api.js";

  let profile = $state(null);
  let coverLetters = $state([]);
  let loading = $state(true);

  let fileInput;
  let uploading = $state(false);
  let uploadError = $state("");
  let deletingId = $state(null);

  onMount(async () => {
    try {
      profile = await api.getProfile();
      if (profile) {
        coverLetters = await api.listCoverLetters(profile.id);
      }
    } catch {
      // API unreachable -- render the empty state instead of hanging.
    } finally {
      loading = false;
    }
  });

  function triggerUpload() {
    if (!profile) {
      goto("/profile");
      return;
    }
    fileInput.click();
  }

  async function handleFileSelected(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file || !profile) return;
    uploadError = "";
    uploading = true;
    try {
      await api.uploadCoverLetter(profile.id, file);
      coverLetters = await api.listCoverLetters(profile.id);
    } catch (err) {
      uploadError = err.message;
    } finally {
      uploading = false;
    }
  }

  async function removeCoverLetter(doc) {
    if (!confirm(`Delete "${doc.filename}"? This can't be undone.`)) return;
    deletingId = doc.id;
    try {
      await api.deleteCoverLetter(profile.id, doc.id);
      coverLetters = coverLetters.filter((c) => c.id !== doc.id);
    } catch (err) {
      uploadError = err.message;
    } finally {
      deletingId = null;
    }
  }
</script>

<input type="file" accept=".pdf,.docx" bind:this={fileInput} onchange={handleFileSelected} style="display: none;" />

<header class="page-header">
  <span class="eyebrow">Step 2 &middot; Tailored outreach</span>
  <h1>Cover letters</h1>
  <p class="muted">
    Upload one or more ready-written cover letters (PDF or DOCX). Keep them here so you can attach the right one when
    applying to a job -- these are stored as-is, not rewritten by AI.
  </p>
</header>

{#if loading}
  <p class="muted">Loading…</p>
{:else if !profile}
  <section class="card">
    <h2>Create your profile first</h2>
    <p class="muted">You need a profile before you can attach cover letters to it.</p>
    <button onclick={() => goto("/profile")}>Go to AI create my CV &rarr;</button>
  </section>
{:else}
  <section class="card">
    <h2>Your cover letters ({coverLetters.length})</h2>

    {#if coverLetters.length > 0}
      <ul class="doc-list">
        {#each coverLetters as doc (doc.id)}
          <li>
            <span class="file-icon-box"><img src="/icons/file-text.svg" alt="" width="18" height="18" /></span>
            <div class="doc-meta">
              <p class="doc-name">{doc.filename}</p>
              <p class="doc-type muted">{doc.mime_type}</p>
            </div>
            <button class="danger" onclick={() => removeCoverLetter(doc)} disabled={deletingId === doc.id}>
              {deletingId === doc.id ? "Deleting..." : "Delete"}
            </button>
          </li>
        {/each}
      </ul>
    {:else}
      <p class="muted">No cover letters uploaded yet.</p>
    {/if}

    <button class="secondary upload-trigger" onclick={triggerUpload} disabled={uploading} type="button">
      <img src="/icons/plus.svg" alt="" width="12" height="12" />
      {uploading ? "Uploading…" : "Upload a cover letter"}
    </button>
    <p class="muted hint">PDF, DOCX up to 5MB</p>
    {#if uploadError}<p class="error">{uploadError}</p>{/if}
  </section>

  <section class="card">
    <h2>Using a cover letter</h2>
    <p class="muted">
      When you draft an application from <a href="/jobs">Find &amp; apply to jobs</a>, AplAI can also generate a
      tailored cover letter draft with AI for that specific role -- these uploaded files are for when you'd rather
      send one you already wrote yourself.
    </p>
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
  .doc-list {
    list-style: none;
    padding: 0;
    margin: 0 0 1rem;
  }
  .doc-list li {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.6rem 0;
    border-bottom: 1px solid var(--color-border);
  }
  .doc-list li:last-child {
    border-bottom: none;
  }
  .doc-list button {
    margin-top: 0;
    margin-left: auto;
  }
  .file-icon-box {
    background: var(--color-surface-tint);
    border-radius: 6px;
    width: 32px;
    height: 32px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .doc-meta {
    min-width: 0;
  }
  .doc-name {
    margin: 0;
    font-weight: 600;
    font-size: 0.9rem;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .doc-type {
    margin: 0;
  }
  .upload-trigger {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
  }
  .hint {
    margin: 0.35rem 0 0;
  }
</style>
