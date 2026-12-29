<script>
  import { onMount } from "svelte";
  import { api } from "$lib/api.js";

  const EMPTY_FORM = {
    full_name: "",
    email: "",
    phone: "",
    location: "",
    headline: "",
    summary: "",
    linkedin_url: "",
    portfolio_url: "",
    github_url: "",
    work_authorization: "",
    willing_to_relocate: null,
    skills: "",
    years_experience: "",
    desired_roles: "",
    desired_locations: "",
    salary_expectation_min: "",
    salary_expectation_max: "",
    remote_preference: "",
    work_experience: [],
    education: [],
  };

  let profile = $state(null);
  let form = $state({ ...EMPTY_FORM });
  let saving = $state(false);
  let saveError = $state("");
  let justSaved = $state(false);

  let cvDocuments = $state([]);
  let uploading = $state(false);
  let uploadError = $state("");
  let deletingCvId = $state(null);

  let autofillingId = $state(null);
  let autofillPreview = $state(null);
  let autofillSourceId = $state(null);
  let autofillError = $state("");

  let deletingProfile = $state(false);
  let deleteProfileError = $state("");

  onMount(loadProfile);

  async function loadProfile() {
    try {
      profile = await api.getProfile();
      if (profile) {
        hydrateFormFromProfile(profile);
        cvDocuments = await api.listCVDocuments(profile.id);
      }
    } catch {
      // API unreachable -- the form still works for a fresh profile once it's back.
    }
  }

  function hydrateFormFromProfile(p) {
    form = {
      full_name: p.full_name ?? "",
      email: p.email ?? "",
      phone: p.phone ?? "",
      location: p.location ?? "",
      headline: p.headline ?? "",
      summary: p.summary ?? "",
      linkedin_url: p.linkedin_url ?? "",
      portfolio_url: p.portfolio_url ?? "",
      github_url: p.github_url ?? "",
      work_authorization: p.work_authorization ?? "",
      willing_to_relocate: p.willing_to_relocate ?? null,
      skills: (p.skills ?? []).join(", "),
      years_experience: p.years_experience ?? "",
      desired_roles: (p.desired_roles ?? []).join(", "),
      desired_locations: (p.desired_locations ?? []).join(", "),
      salary_expectation_min: p.salary_expectation_min ?? "",
      salary_expectation_max: p.salary_expectation_max ?? "",
      remote_preference: p.remote_preference ?? "",
      work_experience: (p.work_experience ?? []).map((w) => ({ ...w })),
      education: (p.education ?? []).map((e) => ({ ...e })),
    };
  }

  function toCsvList(value) {
    return value.split(",").map((s) => s.trim()).filter(Boolean);
  }

  function toIntOrNull(value) {
    return value === "" || value === null || value === undefined ? null : parseInt(value, 10);
  }

  function toFloatOrNull(value) {
    return value === "" || value === null || value === undefined ? null : parseFloat(value);
  }

  async function saveProfile() {
    saveError = "";
    justSaved = false;
    saving = true;
    try {
      const payload = {
        full_name: form.full_name,
        email: form.email,
        phone: form.phone || null,
        location: form.location || null,
        headline: form.headline || null,
        summary: form.summary || null,
        linkedin_url: form.linkedin_url || null,
        portfolio_url: form.portfolio_url || null,
        github_url: form.github_url || null,
        work_authorization: form.work_authorization || null,
        willing_to_relocate: form.willing_to_relocate,
        skills: toCsvList(form.skills),
        years_experience: toFloatOrNull(form.years_experience),
        desired_roles: toCsvList(form.desired_roles),
        desired_locations: toCsvList(form.desired_locations),
        salary_expectation_min: toIntOrNull(form.salary_expectation_min),
        salary_expectation_max: toIntOrNull(form.salary_expectation_max),
        remote_preference: form.remote_preference || null,
        work_experience: form.work_experience,
        education: form.education,
      };
      profile = profile ? await api.updateProfile(profile.id, payload) : await api.createProfile(payload);
      hydrateFormFromProfile(profile);
      justSaved = true;
    } catch (err) {
      saveError = err.message;
    } finally {
      saving = false;
    }
  }

  async function handleFileSelected(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file || !profile) return;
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

  async function deleteCv(cvDoc) {
    if (!confirm(`Delete "${cvDoc.filename}"? This can't be undone.`)) return;
    uploadError = "";
    deletingCvId = cvDoc.id;
    try {
      await api.deleteCVDocument(profile.id, cvDoc.id);
      cvDocuments = cvDocuments.filter((c) => c.id !== cvDoc.id);
      if (autofillSourceId === cvDoc.id) {
        autofillPreview = null;
        autofillSourceId = null;
      }
    } catch (err) {
      uploadError = err.message;
    } finally {
      deletingCvId = null;
    }
  }

  async function deleteProfile() {
    if (!profile) return;
    if (!confirm("Delete your entire profile, including all uploaded CVs and tracked applications? This can't be undone.")) {
      return;
    }
    deleteProfileError = "";
    deletingProfile = true;
    try {
      await api.deleteProfile(profile.id);
      profile = null;
      form = { ...EMPTY_FORM };
      cvDocuments = [];
      autofillPreview = null;
      autofillSourceId = null;
    } catch (err) {
      deleteProfileError = err.message;
    } finally {
      deletingProfile = false;
    }
  }

  async function runAutofill(cvDoc) {
    autofillError = "";
    autofillPreview = null;
    autofillingId = cvDoc.id;
    try {
      autofillPreview = await api.autofillFromCV(profile.id, cvDoc.id);
      autofillSourceId = cvDoc.id;
    } catch (err) {
      autofillError = err.message;
    } finally {
      autofillingId = null;
    }
  }

  function applyAutofill() {
    if (!autofillPreview) return;
    const p = autofillPreview;
    if (p.full_name && !form.full_name) form.full_name = p.full_name;
    if (p.email && !form.email) form.email = p.email;
    if (p.phone && !form.phone) form.phone = p.phone;
    if (p.location && !form.location) form.location = p.location;
    if (p.headline && !form.headline) form.headline = p.headline;
    if (p.summary && !form.summary) form.summary = p.summary;
    if (p.linkedin_url && !form.linkedin_url) form.linkedin_url = p.linkedin_url;
    if (p.years_experience != null && form.years_experience === "") form.years_experience = p.years_experience;
    if (p.skills?.length) {
      const existing = toCsvList(form.skills);
      form.skills = Array.from(new Set([...existing, ...p.skills])).join(", ");
    }
    if (p.work_experience?.length) {
      form.work_experience = [...form.work_experience, ...p.work_experience.map((w) => ({ ...w }))];
    }
    if (p.education?.length) {
      form.education = [...form.education, ...p.education.map((e) => ({ ...e }))];
    }
    autofillPreview = null;
    autofillSourceId = null;
  }

  function dismissAutofill() {
    autofillPreview = null;
    autofillSourceId = null;
  }

  function addWorkExperience() {
    form.work_experience = [
      ...form.work_experience,
      { company: "", title: "", location: "", start_date: "", end_date: "", current: false, description: "" },
    ];
  }

  function removeWorkExperience(index) {
    form.work_experience = form.work_experience.filter((_, i) => i !== index);
  }

  function addEducation() {
    form.education = [
      ...form.education,
      { school: "", degree: "", field_of_study: "", start_date: "", end_date: "" },
    ];
  }

  function removeEducation(index) {
    form.education = form.education.filter((_, i) => i !== index);
  }
</script>

<header class="page-header">
  <span class="eyebrow">AI create my CV</span>
  <h1>Build your profile</h1>
  <p class="muted">Fill in your details manually, or upload a CV below and let AI suggest the data for you.</p>
</header>

<section class="card">
  <h2>Personal info</h2>
  <div class="grid-2">
    <div>
      <label for="full_name">Full name</label>
      <input id="full_name" bind:value={form.full_name} placeholder="Ada Lovelace" />
    </div>
    <div>
      <label for="email">Email</label>
      <input id="email" type="email" bind:value={form.email} placeholder="you@example.com" />
    </div>
    <div>
      <label for="phone">Phone</label>
      <input id="phone" bind:value={form.phone} placeholder="+1 555 0100" />
    </div>
    <div>
      <label for="location">Location</label>
      <input id="location" bind:value={form.location} placeholder="Lisbon, Portugal" />
    </div>
    <div>
      <label for="linkedin_url">LinkedIn URL</label>
      <input id="linkedin_url" bind:value={form.linkedin_url} placeholder="https://linkedin.com/in/..." />
    </div>
    <div>
      <label for="portfolio_url">Portfolio / website</label>
      <input id="portfolio_url" bind:value={form.portfolio_url} placeholder="https://..." />
    </div>
    <div>
      <label for="github_url">GitHub URL</label>
      <input id="github_url" bind:value={form.github_url} placeholder="https://github.com/..." />
    </div>
    <div>
      <label for="years_experience">Years of experience</label>
      <input id="years_experience" type="number" step="0.5" bind:value={form.years_experience} />
    </div>
  </div>

  <label for="headline">Headline</label>
  <input id="headline" bind:value={form.headline} placeholder="Backend engineer" />

  <label for="summary">Summary</label>
  <textarea id="summary" rows="3" bind:value={form.summary} placeholder="Short professional summary"></textarea>

  <label for="skills">Skills (comma-separated)</label>
  <input id="skills" bind:value={form.skills} placeholder="Python, FastAPI, SQL" />
</section>

<section class="card">
  <h2>Work authorization &amp; relocation</h2>
  <div class="grid-2">
    <div>
      <label for="work_authorization">Work authorization</label>
      <input
        id="work_authorization"
        bind:value={form.work_authorization}
        placeholder="e.g. EU citizen, US visa sponsorship needed"
      />
    </div>
    <div>
      <label for="willing_to_relocate">Willing to relocate</label>
      <select id="willing_to_relocate" bind:value={form.willing_to_relocate}>
        <option value={null}>Not specified</option>
        <option value={true}>Yes</option>
        <option value={false}>No</option>
      </select>
    </div>
  </div>
</section>

<section class="card">
  <h2>Job preferences</h2>
  <div class="grid-2">
    <div>
      <label for="desired_roles">Desired roles (comma-separated)</label>
      <input id="desired_roles" bind:value={form.desired_roles} placeholder="Backend engineer, Tech lead" />
    </div>
    <div>
      <label for="desired_locations">Desired locations (comma-separated)</label>
      <input id="desired_locations" bind:value={form.desired_locations} placeholder="Remote, Lisbon" />
    </div>
    <div>
      <label for="remote_preference">Remote preference</label>
      <select id="remote_preference" bind:value={form.remote_preference}>
        <option value="">Not specified</option>
        <option value="remote">Remote only</option>
        <option value="hybrid">Hybrid</option>
        <option value="onsite">On-site</option>
      </select>
    </div>
    <div>
      <label for="salary_min">Salary expectation (min)</label>
      <input id="salary_min" type="number" bind:value={form.salary_expectation_min} />
    </div>
    <div>
      <label for="salary_max">Salary expectation (max)</label>
      <input id="salary_max" type="number" bind:value={form.salary_expectation_max} />
    </div>
  </div>
</section>

<section class="card">
  <h2>Work experience</h2>
  {#each form.work_experience as entry, i (i)}
    <div class="entry">
      <div class="grid-2">
        <div>
          <label for={`we_company_${i}`}>Company</label>
          <input id={`we_company_${i}`} bind:value={entry.company} />
        </div>
        <div>
          <label for={`we_title_${i}`}>Title</label>
          <input id={`we_title_${i}`} bind:value={entry.title} />
        </div>
        <div>
          <label for={`we_location_${i}`}>Location</label>
          <input id={`we_location_${i}`} bind:value={entry.location} />
        </div>
        <div>
          <label for={`we_start_${i}`}>Start date</label>
          <input id={`we_start_${i}`} bind:value={entry.start_date} placeholder="2021" />
        </div>
        <div>
          <label for={`we_end_${i}`}>End date</label>
          <input id={`we_end_${i}`} bind:value={entry.end_date} placeholder="2023 or blank if current" disabled={entry.current} />
        </div>
        <div class="checkbox-row">
          <label for={`we_current_${i}`}>
            <input id={`we_current_${i}`} type="checkbox" bind:checked={entry.current} style="width: auto; display: inline-block;" />
            Current role
          </label>
        </div>
      </div>
      <label for={`we_desc_${i}`}>Description</label>
      <textarea id={`we_desc_${i}`} rows="2" bind:value={entry.description}></textarea>
      <button class="secondary" onclick={() => removeWorkExperience(i)}>Remove</button>
    </div>
  {/each}
  <button class="secondary" onclick={addWorkExperience}>+ Add work experience</button>
</section>

<section class="card">
  <h2>Education</h2>
  {#each form.education as entry, i (i)}
    <div class="entry">
      <div class="grid-2">
        <div>
          <label for={`ed_school_${i}`}>School</label>
          <input id={`ed_school_${i}`} bind:value={entry.school} />
        </div>
        <div>
          <label for={`ed_degree_${i}`}>Degree</label>
          <input id={`ed_degree_${i}`} bind:value={entry.degree} />
        </div>
        <div>
          <label for={`ed_field_${i}`}>Field of study</label>
          <input id={`ed_field_${i}`} bind:value={entry.field_of_study} />
        </div>
        <div>
          <label for={`ed_start_${i}`}>Start date</label>
          <input id={`ed_start_${i}`} bind:value={entry.start_date} />
        </div>
        <div>
          <label for={`ed_end_${i}`}>End date</label>
          <input id={`ed_end_${i}`} bind:value={entry.end_date} />
        </div>
      </div>
      <button class="secondary" onclick={() => removeEducation(i)}>Remove</button>
    </div>
  {/each}
  <button class="secondary" onclick={addEducation}>+ Add education</button>
</section>

<section class="card">
  <button onclick={saveProfile} disabled={saving || !form.full_name || !form.email}>
    {saving ? "Saving..." : profile ? "Save profile" : "Create profile"}
  </button>
  {#if justSaved}<span class="muted"> Saved.</span>{/if}
  {#if saveError}<p class="error">{saveError}</p>{/if}
</section>

<section class="card">
  <h2>CV / resume</h2>
  {#if !profile}
    <p class="muted">Save your profile (name + email) above first, then you can upload a CV.</p>
  {:else}
    <p class="muted">Upload a PDF or DOCX. The AI can then read it and suggest data to fill in above.</p>
    <input type="file" accept=".pdf,.docx" onchange={handleFileSelected} disabled={uploading} />
    {#if uploading}<p class="muted">Uploading &amp; extracting text...</p>{/if}
    {#if uploadError}<p class="error">{uploadError}</p>{/if}

    {#if cvDocuments.length > 0}
      <ul class="cv-list">
        {#each cvDocuments as cv (cv.id)}
          <li>
            <strong>{cv.filename}</strong>
            <span class="muted"> ({cv.parse_status})</span>
            {#if cv.parse_status === "success"}
              <button class="secondary" onclick={() => runAutofill(cv)} disabled={autofillingId === cv.id}>
                {autofillingId === cv.id ? "Reading CV..." : "Autofill from this CV"}
              </button>
            {/if}
            <button class="danger" onclick={() => deleteCv(cv)} disabled={deletingCvId === cv.id}>
              {deletingCvId === cv.id ? "Deleting..." : "Delete"}
            </button>
          </li>
        {/each}
      </ul>
    {/if}
    {#if autofillError}<p class="error">{autofillError}</p>{/if}

    {#if autofillPreview}
      <div class="autofill-preview">
        <h3>
          AI-suggested data
          {#if autofillPreview.parse_degraded}<span class="muted">(low-confidence model output)</span>{/if}
        </h3>
        <p class="muted">Review below, then apply. Fields you've already filled in above are never overwritten.</p>
        <ul>
          {#if autofillPreview.full_name}<li><strong>Name:</strong> {autofillPreview.full_name}</li>{/if}
          {#if autofillPreview.email}<li><strong>Email:</strong> {autofillPreview.email}</li>{/if}
          {#if autofillPreview.phone}<li><strong>Phone:</strong> {autofillPreview.phone}</li>{/if}
          {#if autofillPreview.location}<li><strong>Location:</strong> {autofillPreview.location}</li>{/if}
          {#if autofillPreview.headline}<li><strong>Headline:</strong> {autofillPreview.headline}</li>{/if}
          {#if autofillPreview.linkedin_url}<li><strong>LinkedIn:</strong> {autofillPreview.linkedin_url}</li>{/if}
          {#if autofillPreview.skills?.length}<li><strong>Skills:</strong> {autofillPreview.skills.join(", ")}</li>{/if}
          {#if autofillPreview.work_experience?.length}
            <li><strong>Work experience:</strong> {autofillPreview.work_experience.length} entr{autofillPreview.work_experience.length === 1 ? "y" : "ies"} found</li>
          {/if}
          {#if autofillPreview.education?.length}
            <li><strong>Education:</strong> {autofillPreview.education.length} entr{autofillPreview.education.length === 1 ? "y" : "ies"} found</li>
          {/if}
        </ul>
        <button onclick={applyAutofill}>Apply to form above</button>
        <button class="secondary" onclick={dismissAutofill}>Dismiss</button>
      </div>
    {/if}
  {/if}
</section>

{#if profile}
  <section class="card danger-zone">
    <h2>Danger zone</h2>
    <p class="muted">
      Permanently deletes your profile, all uploaded CVs, and all tracked applications for this profile.
    </p>
    <button class="danger" onclick={deleteProfile} disabled={deletingProfile}>
      {deletingProfile ? "Deleting..." : "Delete profile"}
    </button>
    {#if deleteProfileError}<p class="error">{deleteProfileError}</p>{/if}
  </section>
{/if}

<style>
  .grid-2 {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0 1rem;
  }
  .entry {
    border: 1px solid var(--color-border);
    border-radius: var(--radius-sm);
    padding: 0.75rem 1rem 0.25rem;
    margin-bottom: 1rem;
  }
  .checkbox-row {
    display: flex;
    align-items: end;
    padding-bottom: 0.5rem;
  }
  .checkbox-row label {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    margin: 0;
    color: inherit;
  }
  .cv-list {
    list-style: none;
    padding: 0;
  }
  .cv-list li {
    padding: 0.4rem 0;
    border-bottom: 1px solid var(--color-border);
  }
  .autofill-preview {
    margin-top: 1rem;
    padding: 1rem;
    border: 1px solid var(--color-accent);
    border-radius: var(--radius-sm);
    background: var(--color-surface-tint);
  }
  .autofill-preview ul {
    margin: 0.5rem 0;
    padding-left: 1.2rem;
  }
  .danger-zone {
    border-color: var(--color-danger-soft);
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
</style>
