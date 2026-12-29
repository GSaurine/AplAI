"""RemoteOK public API connector (https://remoteok.com/api).

No API key required. RemoteOK's terms of service ask that any use of this
API links back to the original listing and credits Remote OK as the source
-- the UI surfaces both a "via RemoteOK" label and the original listing URL
for every result to honor that.

The API returns *all* current listings (no server-side keyword/location
filtering), so this connector filters client-side.
"""

from datetime import datetime

import httpx
from bs4 import BeautifulSoup

from apps.api.job_sources.base import (
    JobSearchQuery,
    JobSourceConnector,
    NormalizedJobListing,
    SourceConfig,
)

_API_URL = "https://remoteok.com/api"
# RemoteOK blocks requests without a browser-like User-Agent.
_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; AplAI/0.1; open-source job assistant)"}


class RemoteOKConnectionError(RuntimeError):
    pass


class RemoteOKConnector(JobSourceConnector):
    source_name = "remoteok"
    requires_api_key = False

    async def fetch_listings(self, query: JobSearchQuery, config: SourceConfig) -> list[NormalizedJobListing]:
        try:
            async with httpx.AsyncClient(timeout=15, headers=_HEADERS) as client:
                response = await client.get(_API_URL)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise RemoteOKConnectionError(f"Could not reach RemoteOK: {exc}") from exc

        entries = response.json()
        # The first array element is RemoteOK's API terms-of-service notice, not a job.
        listings = [self._normalize(e) for e in entries if e.get("id")]

        if query.keywords:
            needle = query.keywords.lower()
            listings = [
                listing
                for listing in listings
                if needle in listing.title.lower()
                or needle in listing.company.lower()
                or needle in listing.description_text.lower()
            ]
        return listings

    def _normalize(self, entry: dict) -> NormalizedJobListing:
        description_html = entry.get("description", "")
        description_text = BeautifulSoup(description_html, "html.parser").get_text(separator="\n").strip()

        posted_at = None
        if entry.get("date"):
            try:
                posted_at = datetime.fromisoformat(entry["date"])
            except ValueError:
                posted_at = None

        salary_min = entry.get("salary_min") or None
        salary_max = entry.get("salary_max") or None

        return NormalizedJobListing(
            source="remoteok",
            source_job_id=str(entry["id"]),
            title=entry.get("position", "Untitled role"),
            company=entry.get("company", "Unknown company"),
            location=entry.get("location") or "Remote",
            remote_type="remote",
            description_raw=description_html,
            description_text=description_text,
            url=entry.get("apply_url") or entry.get("url", ""),
            salary_min=salary_min,
            salary_max=salary_max,
            posted_at=posted_at,
        )
