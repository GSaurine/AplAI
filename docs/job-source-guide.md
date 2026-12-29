# Job sources & ATS integration notes

## Non-goal: scraping LinkedIn, Indeed, or similar

AplAI never scrapes sites like LinkedIn or Indeed, and never automates
logging into or interacting with them on the user's behalf. Their Terms of
Service prohibit this, and doing it anyway would typically require
bypassing bot detection. Job discovery only uses official, public APIs
(Adzuna, RemoteOK) or job text/URLs the user pastes in themselves.

## Search connectors (apps/api/job_sources/)

- **Adzuna** (`adzuna.py`) — free API, requires an `app_id`/`app_key` pair
  the user gets from developer.adzuna.com and enters in Settings.
- **RemoteOK** (`remoteok.py`) — fully public, no key. Requires a
  browser-like `User-Agent` header or requests are blocked. Their terms ask
  that any use link back to the original listing and credit RemoteOK as the
  source — the UI does this for every result.

## ATS "apply via API" — verified findings

We investigated whether AplAI could submit applications programmatically to
Greenhouse, Lever, Ashby, and Workday for arbitrary jobs found via search.
**It can't, for any of them**: every one of these platforms treats
"submit an application via API" as a B2B integration surface gated behind
an API key that only the *hiring company* can generate (from their own ATS
account settings) — not something a job seeker can self-provision for a
company they don't work at. Building an auto-submit feature against these
endpoints would return 401/403 for virtually every real job. Sources:
[Greenhouse Job Board API](https://developers.greenhouse.io/job-board.html),
[Lever Postings API](https://github.com/lever/postings-api),
[Ashby applicationForm.submit](https://developers.ashbyhq.com/reference/applicationformsubmit).

## What *is* public: application question schemas (Greenhouse only)

Greenhouse's `boards-api.greenhouse.io` Job Board API is fully public for
**reads**, including the exact application form schema for a job
(`GET /v1/boards/{token}/jobs/{id}?questions=true` — no auth) verified live
against several real company boards. This includes required/optional
flags, field types (`input_text`, `textarea`, `input_file`,
`multi_value_single_select` with option labels), and importantly excludes
nothing about the actual question text.

We use this to power an "application help" preview: fetch the real
questions for a Greenhouse-hosted posting, ask the AI to suggest answers
grounded in the user's profile, and show them for the user to review before
pasting into the real form. We do **not** auto-answer or send anything —
see `services/pipeline/application_questions.py`.

`demographic_questions` (voluntary EEO self-disclosure: race, gender,
veteran/disability status) are deliberately excluded from what's sent to
the AI or shown as a suggestion — those are the user's own information to
disclose or decline, never something to auto-fill.

Lever's `api.lever.co/v1/postings` endpoint is documented as public in
their GitHub README, but **as of this writing it returns 401 Unauthorized
even for GET requests** against every real site we tested. So Lever job
pages are detected (for labeling/attribution) but we can't fetch their
question schema right now. If Lever's read API becomes public again, or a
user supplies their own key, this connector is the natural place to add it
(`apps/api/job_sources/ats_detect.py`, `greenhouse.py`).

Workday has no standardized public job-board API pattern at all — every
integration is bespoke per corporate tenant — so it isn't attempted.
