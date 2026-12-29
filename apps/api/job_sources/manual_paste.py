"""Manual job ingestion: the user pastes a job URL or raw job description
text, and an AI provider structures it into a NormalizedJobListing.

This isn't a JobSourceConnector subclass -- it's driven by a single AI
extraction call per user submission rather than a polled search -- but it
produces the same NormalizedJobListing shape so it flows through the rest of
the pipeline identically to API-sourced listings.
"""

import re
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from apps.api.ai_providers.base import AIProvider
from apps.api.job_sources.base import NormalizedJobListing

_USER_AGENT = "AplAI/0.1 (open-source job application assistant; local self-hosted instance)"

# Sites that require a login to view a job posting (or otherwise block
# non-browser requests) at all -- fetching these gets us a sign-in wall, not
# the job text, no matter what User-Agent we send. Scraping around that is
# explicitly out of scope (see job_sources/base.py), so we fail fast with a
# clear message instead of burning an AI call on garbage input.
_LOGIN_WALLED_DOMAINS = {
    "linkedin.com": "LinkedIn",
    "indeed.com": "Indeed",
    "glassdoor.com": "Glassdoor",
}


def _login_walled_site_name(url: str) -> str | None:
    host = (urlparse(url).hostname or "").removeprefix("www.")
    for domain, name in _LOGIN_WALLED_DOMAINS.items():
        if host == domain or host.endswith(f".{domain}"):
            return name
    return None


async def _fetch_raw_text(text_or_url: str) -> tuple[str, str | None]:
    stripped = text_or_url.strip()
    if not stripped.startswith(("http://", "https://")):
        return stripped, None

    site_name = _login_walled_site_name(stripped)
    if site_name:
        raise ValueError(
            f"{site_name} requires being logged in to view job postings, so AplAI can't fetch this link "
            f"automatically -- it would only see a sign-in page. Open the listing yourself, copy the job "
            f"description text, and paste that here instead of the link."
        )

    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
            response = await client.get(stripped, headers={"User-Agent": _USER_AGENT})
            response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise ValueError(f"That link returned an error ({exc.response.status_code}) -- check the URL is correct.") from exc
    except httpx.HTTPError as exc:
        raise ValueError(f"Couldn't reach that link ({exc.__class__.__name__}) -- check the URL is correct.") from exc

    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text, stripped


async def ingest_manual_job(text_or_url: str, ai_provider: AIProvider) -> NormalizedJobListing:
    raw_text, source_url = await _fetch_raw_text(text_or_url)
    if not raw_text:
        raise ValueError("Could not extract any text from the provided job URL or text.")

    extracted = await ai_provider.extract_job_from_text(raw_text, source_url)
    if not extracted.title or not extracted.company:
        # The model looked at the fetched text and didn't find a job posting
        # in it -- most often because the page needed a login, ran its
        # content in JS we didn't execute, or the pasted text just wasn't a
        # job description. Surface that clearly instead of saving a job with
        # "Untitled role @ Unknown company" and no real content.
        hint = (
            " If this came from a link, try opening it yourself and pasting the job description text directly "
            "instead."
            if source_url
            else ""
        )
        raise ValueError(f"Couldn't find a job posting in that text.{hint}")

    return NormalizedJobListing(
        source="manual",
        source_job_id=None,
        title=extracted.title,
        company=extracted.company,
        location=extracted.location,
        description_raw=raw_text,
        description_text=extracted.description_text,
        url=source_url or "",
        salary_min=extracted.salary_min,
        salary_max=extracted.salary_max,
    )
