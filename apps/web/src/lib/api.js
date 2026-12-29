const BASE = "/api";

async function request(path, options = {}) {
  const response = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${response.status}`);
  }
  if (response.status === 204) return null;
  return response.json();
}

async function uploadFile(path, file) {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(`${BASE}${path}`, { method: "POST", body: formData });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${response.status}`);
  }
  return response.json();
}

export const api = {
  getProfile: () => request("/profile"),
  createProfile: (payload) => request("/profile", { method: "POST", body: JSON.stringify(payload) }),
  updateProfile: (id, payload) => request(`/profile/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  deleteProfile: (id) => request(`/profile/${id}`, { method: "DELETE" }),

  uploadCV: (profileId, file) => uploadFile(`/profile/${profileId}/cv`, file),
  listCVDocuments: (profileId) => request(`/profile/${profileId}/cv`),
  deleteCVDocument: (profileId, cvDocumentId) =>
    request(`/profile/${profileId}/cv/${cvDocumentId}`, { method: "DELETE" }),
  autofillFromCV: (profileId, cvDocumentId) =>
    request(`/profile/${profileId}/cv/${cvDocumentId}/autofill`, { method: "POST" }),

  uploadCoverLetter: (profileId, file) => uploadFile(`/profile/${profileId}/cover-letter`, file),
  listCoverLetters: (profileId) => request(`/profile/${profileId}/cover-letter`),
  deleteCoverLetter: (profileId, coverLetterId) =>
    request(`/profile/${profileId}/cover-letter/${coverLetterId}`, { method: "DELETE" }),

  listOutreachTemplates: () => request("/outreach-templates"),
  createOutreachTemplate: (payload) => request("/outreach-templates", { method: "POST", body: JSON.stringify(payload) }),
  updateOutreachTemplate: (id, payload) =>
    request(`/outreach-templates/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  deleteOutreachTemplate: (id) => request(`/outreach-templates/${id}`, { method: "DELETE" }),

  listAIProviders: () => request("/ai-providers"),
  createAIProvider: (payload) => request("/ai-providers", { method: "POST", body: JSON.stringify(payload) }),
  deleteAIProvider: (id) => request(`/ai-providers/${id}`, { method: "DELETE" }),
  setDefaultProvider: (id) => request(`/ai-providers/${id}/set-default`, { method: "POST" }),
  checkAIProviderHealth: (id) => request(`/ai-providers/${id}/health`, { method: "POST" }),
  discoverModels: (payload) => request("/ai-providers/discover-models", { method: "POST", body: JSON.stringify(payload) }),

  pasteJob: (textOrUrl) => request("/jobs/paste", { method: "POST", body: JSON.stringify({ text_or_url: textOrUrl }) }),
  listJobs: () => request("/jobs"),
  searchJobs: (payload) => request("/jobs/search", { method: "POST", body: JSON.stringify(payload) }),

  listJobSourceConfigs: () => request("/job-sources/config"),
  upsertJobSourceConfig: (payload) => request("/job-sources/config", { method: "POST", body: JSON.stringify(payload) }),
  deleteJobSourceConfig: (id) => request(`/job-sources/config/${id}`, { method: "DELETE" }),

  createApplication: (jobListingId, userProfileId, mode = "semi_auto") =>
    request("/applications", {
      method: "POST",
      body: JSON.stringify({ job_listing_id: jobListingId, user_profile_id: userProfileId, mode }),
    }),
  listApplications: () => request("/applications"),
  scoreApplication: (id) => request(`/applications/${id}/score`, { method: "POST" }),
  draftCoverLetter: (id, providerId = null) =>
    request(`/applications/${id}/draft-cover-letter`, {
      method: "POST",
      body: JSON.stringify({ ai_provider_id: providerId }),
    }),
  applicationQuestions: (id) => request(`/applications/${id}/application-questions`, { method: "POST" }),
  markApplied: (id) => request(`/applications/${id}/mark-applied`, { method: "POST" }),
};
