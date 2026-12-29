<script>
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { api } from "$lib/api.js";

  let profile = $state(null);
  let cvDocuments = $state([]);
  let coverLetters = $state([]);
  let outreachTemplates = $state([]);
  let applications = $state([]);
  let loading = $state(true);

  let fileInput;
  let uploading = $state(false);
  let uploadError = $state("");

  let coverLetterInput;
  let clUploading = $state(false);
  let clUploadError = $state("");

  onMount(async () => {
    try {
      const templatesPromise = api.listOutreachTemplates();
      profile = await api.getProfile();
      if (profile) {
        [cvDocuments, coverLetters, applications] = await Promise.all([
          api.listCVDocuments(profile.id),
          api.listCoverLetters(profile.id),
          api.listApplications(),
        ]);
      }
      outreachTemplates = await templatesPromise;
    } catch {
      // API unreachable -- render the empty-state cards instead of hanging on "loading".
    } finally {
      loading = false;
    }
  });

  const latestCv = $derived(cvDocuments.length > 0 ? cvDocuments[cvDocuments.length - 1] : null);
  const latestCoverLetter = $derived(coverLetters.length > 0 ? coverLetters[coverLetters.length - 1] : null);
  const previewTemplates = $derived(outreachTemplates.slice(0, 3));

  function statusLine(cv) {
    if (cv.parse_status === "success") return "Ready to analyze";
    if (cv.parse_status === "failed") return "Parsing failed — try replacing the file";
    return "Processing…";
  }

  async function handleFileSelected(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    if (!profile) {
      goto("/profile");
      return;
    }
    uploadError = "";
    uploading = true;
    try {
      await api.uploadCV(profile.id, file);
      cvDocuments = await api.listCVDocuments(profile.id);
    } catch (err) {
      uploadError = err.message;
    } finally {
      uploading = false;
    }
  }

  function triggerUpload() {
    if (!profile) {
      goto("/profile");
      return;
    }
    fileInput.click();
  }

  function triggerCoverLetterUpload() {
    if (!profile) {
      goto("/profile");
      return;
    }
    coverLetterInput.click();
  }

  async function handleCoverLetterSelected(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file || !profile) return;
    clUploadError = "";
    clUploading = true;
    try {
      await api.uploadCoverLetter(profile.id, file);
      coverLetters = await api.listCoverLetters(profile.id);
    } catch (err) {
      clUploadError = err.message;
    } finally {
      clUploading = false;
    }
  }
</script>

<input type="file" accept=".pdf,.docx" bind:this={fileInput} onchange={handleFileSelected} style="display: none;" />
<input type="file" accept=".pdf,.docx" bind:this={coverLetterInput} onchange={handleCoverLetterSelected} style="display: none;" />

<section class="hero">
  <h1>AplAI</h1>
  <p class="tagline">open sourced platform for automatic job applications using AI</p>
</section>

{#if !loading}
  <div class="step-grid">
    <!-- Step 1: Resume Parser -->
    <div class="step-card">
      <div class="card-header">
        <span class="step-badge">Step 1</span>
        <span class="process-label">Resume Parser</span>
      </div>

      {#if latestCv}
        <div class="dropzone filled">
          <div class="user-info-stack">
            <span class="success-indicator">
              <img src="/icons/check.svg" alt="" width="12" height="12" />
              CV Uploaded
            </span>
            <p class="uploaded-name">{profile.full_name}</p>
          </div>
          <div class="file-pill">
            <span class="file-icon-box"><img src="/icons/file.svg" alt="" width="16" height="16" /></span>
            <div class="file-meta">
              <p class="file-name">{latestCv.filename}</p>
              <p class="file-status">{statusLine(latestCv)}</p>
            </div>
          </div>
          <button class="cta-btn upload-new-btn" onclick={triggerUpload} disabled={uploading} type="button">
            <img src="/icons/file-up.svg" alt="" width="14" height="14" />
            {uploading ? "Uploading…" : "Upload a new CV"}
          </button>
        </div>
      {:else}
        <button class="dropzone empty" onclick={triggerUpload} disabled={uploading} type="button">
          <span class="icon-circle"><img src="/icons/file-up.svg" alt="" width="22" height="22" /></span>
          <div class="text-stack">
            <p class="primary-action-text">{uploading ? "Uploading…" : "Click here to upload your CV"}</p>
            <p class="secondary-action-text">or drag and drop your file here</p>
          </div>
          <p class="constraints-text">PDF, DOCX up to 5MB</p>
        </button>
      {/if}
      {#if uploadError}<p class="error">{uploadError}</p>{/if}
    </div>

    <!-- Step 2: Tailored Outreach -->
    <div class="step-card">
      <div class="card-header">
        <span class="step-badge">Step 2</span>
        <span class="process-label">Tailored Outreach</span>
      </div>

      {#if latestCoverLetter}
        <div class="dropzone filled">
          <div class="user-info-stack">
            <span class="success-indicator">
              <img src="/icons/check.svg" alt="" width="12" height="12" />
              Added successfully
            </span>
            <p class="uploaded-name">Cover Letter Attached</p>
          </div>
          <div class="file-pill">
            <span class="file-icon-box"><img src="/icons/file-text.svg" alt="" width="16" height="16" /></span>
            <div class="file-meta">
              <p class="file-name">{latestCoverLetter.filename}</p>
              <p class="file-status">{coverLetters.length} file{coverLetters.length === 1 ? "" : "s"} on hand</p>
            </div>
          </div>
          <div class="dual-actions">
            <button class="secondary" onclick={() => goto("/cover-letter")} type="button">Manage</button>
            <button class="cta-btn" onclick={triggerCoverLetterUpload} disabled={clUploading} type="button">
              <img src="/icons/plus.svg" alt="" width="12" height="12" />
              {clUploading ? "Uploading…" : "Add another"}
            </button>
          </div>
        </div>
      {:else}
        <button class="dropzone empty" onclick={triggerCoverLetterUpload} disabled={clUploading} type="button">
          <span class="icon-circle sm"><img src="/icons/file-text.svg" alt="" width="20" height="20" /></span>
          <div class="text-stack">
            <p class="primary-action-text">Cover Letter</p>
            <p class="secondary-action-text">Stand out by adding a personalized cover letter to your application.</p>
          </div>
          <span class="cta-btn" role="none">
            <img src="/icons/plus.svg" alt="" width="14" height="14" />
            {clUploading ? "Uploading…" : "Add Cover Letter"}
          </span>
        </button>
      {/if}
      {#if clUploadError}<p class="error">{clUploadError}</p>{/if}
    </div>

    <!-- Step 3: Instant Networking -->
    <div class="step-card templates-card">
      <div class="card-header">
        <span class="step-badge">Step 3</span>
        <span class="process-label">Instant Networking</span>
      </div>
      <div class="title-stack">
        <p class="card-title">Premade Emails</p>
        <p class="card-subtitle">Personalized, ready-to-send messages to connect with HR or employees at your target company.</p>
      </div>
      {#if previewTemplates.length > 0}
        <div class="template-list">
          {#each previewTemplates as tpl (tpl.id)}
            <button class="template-row as-link" onclick={() => goto("/outreach")} type="button">
              <span class="icon-container"><img src="/icons/mail.svg" alt="" width="18" height="18" /></span>
              <div class="text-meta">
                <div class="row-title-badge">
                  <p class="row-title">{tpl.title}</p>
                  {#if tpl.category}<span class="row-badge">{tpl.category}</span>{/if}
                </div>
                <p class="row-preview">{tpl.subject}</p>
              </div>
              <span class="action-arrow" role="none">
                <img src="/icons/arrow-right.svg" alt="" width="12" height="12" />
              </span>
            </button>
          {/each}
        </div>
        <p class="footer-hint">
          <img src="/icons/sparkles.svg" alt="" width="14" height="14" />
          {outreachTemplates.length} template{outreachTemplates.length === 1 ? "" : "s"} ready &mdash; pick one, fill in the company, and send
        </p>
      {:else}
        <div class="dropzone empty">
          <span class="icon-circle sm"><img src="/icons/mail.svg" alt="" width="18" height="18" /></span>
          <div class="text-stack">
            <p class="primary-action-text">No templates yet</p>
            <p class="secondary-action-text">Write a few ready-to-send emails once, then reuse them for every company.</p>
          </div>
          <button class="cta-btn" onclick={() => goto("/outreach")} type="button">
            <img src="/icons/plus.svg" alt="" width="14" height="14" />
            Create templates
          </button>
        </div>
      {/if}
    </div>

    <!-- Step 4: Start Applying -->
    <div class="step-card">
      <div class="card-header">
        <span class="step-badge">Step 4</span>
        <span class="process-label">Application Send</span>
      </div>
      <div class="dropzone empty">
        <span class="icon-circle"><img src="/icons/arrow-right.svg" alt="" width="18" height="18" /></span>
        <div class="text-stack">
          <p class="primary-action-text">Start applying</p>
          <p class="secondary-action-text">Search jobs, score your fit, and send tailored applications.</p>
        </div>
        <button class="cta-btn" onclick={() => goto("/jobs")} type="button">Find jobs &rarr;</button>
      </div>
    </div>
  </div>
{/if}

<style>
  .hero {
    text-align: center;
    padding: 2.5rem 0 2rem;
  }
  .hero h1 {
    margin: 0;
    font-size: 3rem;
    font-weight: 800;
    color: var(--color-accent-dark);
  }
  .tagline {
    margin: 0.5rem 0 0;
    font-style: italic;
    color: var(--color-accent-dark);
    font-size: 1.1rem;
  }

  .step-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 1.5rem;
  }
  @media (max-width: 720px) {
    .step-grid {
      grid-template-columns: 1fr;
    }
  }

  .step-card {
    background: var(--color-surface);
    border: 1px solid var(--color-border);
    border-radius: var(--radius-card);
    box-shadow: var(--shadow-card);
    padding: 1rem;
    display: flex;
    flex-direction: column;
    gap: 0.75rem;
  }

  .card-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }

  .step-badge {
    background: var(--color-accent-soft);
    color: var(--color-accent-dark);
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    padding: 0.25rem 0.5rem;
    border-radius: 6px;
  }

  .process-label {
    font-size: 0.7rem;
    font-weight: 600;
    color: var(--color-text-faint);
  }

  .dropzone {
    background: var(--color-surface-tint);
    border: 1.5px dashed var(--color-border-mint);
    border-radius: var(--radius-md);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 0.75rem;
    padding: 1.25rem;
    flex: 1;
    text-align: center;
    font: inherit;
  }

  .dropzone.filled {
    border-style: solid;
    align-items: stretch;
    text-align: left;
  }

  button.dropzone {
    cursor: pointer;
    color: inherit;
  }

  button.dropzone:hover:not(:disabled) {
    filter: none;
    border-color: var(--color-accent-dark);
  }

  .icon-circle {
    background: var(--color-surface);
    box-shadow: 0px 4px 4px rgba(0, 200, 179, 0.12);
    border-radius: 22px;
    width: 44px;
    height: 44px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .icon-circle.sm {
    width: 40px;
    height: 40px;
    border-radius: 20px;
  }

  .text-stack {
    display: flex;
    flex-direction: column;
    gap: 0.25rem;
    align-items: center;
    text-align: center;
  }

  .primary-action-text {
    margin: 0;
    font-weight: 600;
    font-size: 0.9rem;
    color: var(--color-text);
  }

  .secondary-action-text {
    margin: 0;
    font-size: 0.8rem;
    color: var(--color-text-muted);
  }

  .constraints-text {
    margin: 0;
    font-size: 0.65rem;
    color: var(--color-text-faint);
  }

  .cta-btn {
    margin: 0;
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    background: var(--color-accent-dark);
    color: white;
    font-size: 0.8rem;
    font-weight: 700;
    padding: 0.5rem 1rem;
    border-radius: var(--radius-sm);
    box-shadow: 0px 2px 2px rgba(1, 150, 134, 0.14);
  }

  /* uploaded state */
  .user-info-stack {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 0.4rem;
  }
  .success-indicator {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    background: var(--color-accent-soft-strong);
    color: var(--color-accent-dark);
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.03em;
    text-transform: uppercase;
    padding: 0.25rem 0.65rem;
    border-radius: var(--radius-pill);
  }
  .uploaded-name {
    margin: 0;
    font-weight: 700;
    font-size: 1.1rem;
    color: var(--color-text);
  }
  .file-pill {
    background: var(--color-surface);
    border: 1px solid var(--color-border);
    border-radius: var(--radius-sm);
    display: flex;
    align-items: center;
    gap: 0.6rem;
    padding: 0.6rem 0.75rem;
  }
  .file-icon-box {
    background: var(--color-surface-tint);
    border-radius: 6px;
    width: 28px;
    height: 28px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .file-meta {
    min-width: 0;
    flex: 1;
  }
  .file-name {
    margin: 0;
    font-weight: 600;
    font-size: 0.8rem;
    color: var(--color-text-secondary);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .file-status {
    margin: 0;
    font-size: 0.7rem;
    color: var(--color-text-faint);
  }
  .upload-new-btn {
    align-self: stretch;
    justify-content: center;
    margin: 0;
    width: 100%;
  }

  /* Step 3 template list */
  .templates-card {
    grid-column: span 1;
  }
  .title-stack {
    display: flex;
    flex-direction: column;
    gap: 0.25rem;
  }
  .card-title {
    margin: 0;
    font-weight: 700;
    font-size: 1rem;
    color: var(--color-text);
  }
  .card-subtitle {
    margin: 0;
    font-size: 0.8rem;
    line-height: 1.4;
    color: var(--color-text-muted);
  }
  .template-list {
    display: flex;
    flex-direction: column;
    gap: 0.6rem;
  }
  .template-row {
    background: var(--color-surface-muted);
    border: 1px solid var(--color-surface-tint);
    border-radius: 10px;
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.6rem;
  }
  button.template-row.as-link {
    width: 100%;
    margin: 0;
    text-align: left;
    font: inherit;
    color: inherit;
    cursor: pointer;
  }
  button.template-row.as-link:hover:not(:disabled) {
    filter: none;
    border-color: var(--color-accent);
  }
  .dual-actions {
    display: flex;
    gap: 0.5rem;
    width: 100%;
  }
  .dual-actions button {
    margin: 0;
    flex: 1;
    justify-content: center;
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
    flex: 1;
    min-width: 0;
    font-weight: 700;
    font-size: 0.8rem;
    color: var(--color-text);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .row-badge {
    background: var(--color-border);
    color: var(--color-text-secondary);
    font-size: 0.6rem;
    font-weight: 600;
    padding: 0.1rem 0.4rem;
    border-radius: 4px;
    flex-shrink: 0;
  }
  .row-preview {
    margin: 0;
    font-size: 0.7rem;
    color: var(--color-text-faint);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .action-arrow {
    margin: 0;
    background: var(--color-surface);
    border: 1px solid var(--color-border);
    border-radius: 14px;
    width: 28px;
    height: 28px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    padding: 0;
  }
  .action-arrow:hover:not(:disabled) {
    filter: none;
    border-color: var(--color-accent);
  }
  .footer-hint {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.4rem;
    margin: 0;
    padding-top: 0.25rem;
    color: var(--color-accent-dark);
    font-size: 0.75rem;
    font-weight: 600;
    text-align: center;
  }
</style>
