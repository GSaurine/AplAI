# AplAI

Open-source, self-hosted job application assistant. Bring your own AI API key
(Claude, OpenAI, or a free local Ollama model) and let AplAI help you score job
fit, draft outreach emails, and track applications — semi-automatically (you
approve each step) or fully automatically (it runs on a schedule).

> Status: early development (M1 — core skeleton). See [`docs/architecture.md`](docs/architecture.md)
> for the full design and build roadmap.

## Why

Commercial tools like LoopCV automate job applications but require trusting a
third party with your CV, your email account, and a subscription fee. AplAI
runs entirely on your own machine: your data stays local, you use your own AI
API key (including free local models via Ollama), and the code is open for
anyone to audit or extend.

## Non-goals

- **No scraping of LinkedIn/Indeed or similar sites.** Job discovery only uses
  official APIs/feeds (Adzuna, RemoteOK, Greenhouse, Lever, RSS) or job text
  you paste in yourself. See [`docs/job-source-guide.md`](docs/job-source-guide.md).
- **No inbox reading.** Email sending uses a send-only scope; AplAI never
  reads your inbox, so it can't auto-detect recruiter replies (yet).

## Quickstart

```bash
cp .env.example .env    # fill in at least one AI provider, or just run Ollama locally
pip install -e ".[dev]"
uvicorn apps.api.main:app --reload
```

The API serves on `http://localhost:8000`. The web UI (`apps/web`) is a
separate SvelteKit app during development — see `apps/web/README.md` once M1
UI work lands.

## License

Apache-2.0 — see [LICENSE](LICENSE).
