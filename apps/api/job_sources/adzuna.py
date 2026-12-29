"""Adzuna Search API connector (https://developer.adzuna.com).

Requires a free app_id + app_key pair (configured via JobSourceConfig,
entered by the user in Settings). Covers many countries; the specific
country is part of the URL path, not a query parameter -- callers can
override which one to search per-request via JobSearchQuery.country
(falling back to the saved default_country when not given), so searching a
different country's market doesn't require going into Settings each time.
"""

from datetime import datetime

import httpx

from apps.api.job_sources.base import (
    JobSearchQuery,
    JobSourceConnector,
    NormalizedJobListing,
    SourceConfig,
)

_BASE_URL = "https://api.adzuna.com/v1/api/jobs"


class AdzunaConnectionError(RuntimeError):
    pass


class AdzunaConnector(JobSourceConnector):
    source_name = "adzuna"
    requires_api_key = True

    async def fetch_listings(self, query: JobSearchQuery, config: SourceConfig) -> list[NormalizedJobListing]:
        app_id = config.extra.get("app_id")
        app_key = config.api_key
        country = query.country or config.extra.get("country", "us")
        if not app_id or not app_key:
            raise AdzunaConnectionError("Adzuna requires both an app_id and an app_key.")

        params = {
            "app_id": app_id,
            "app_key": app_key,
            "results_per_page": 20,
            "content-type": "application/json",
        }
        if query.keywords:
            params["what"] = query.keywords
        if query.location:
            params["where"] = query.location

        url = f"{_BASE_URL}/{country}/search/1"
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise AdzunaConnectionError(
                f"Adzuna returned {exc.response.status_code}. Check your app_id/app_key and country code."
            ) from exc
        except httpx.HTTPError as exc:
            raise AdzunaConnectionError(f"Could not reach Adzuna: {exc}") from exc

        data = response.json()
        return [self._normalize(entry) for entry in data.get("results", [])]

    def _normalize(self, entry: dict) -> NormalizedJobListing:
        company = (entry.get("company") or {}).get("display_name", "Unknown company")
        location = (entry.get("location") or {}).get("display_name")
        posted_at = None
        if entry.get("created"):
            try:
                posted_at = datetime.fromisoformat(entry["created"])
            except ValueError:
                posted_at = None

        return NormalizedJobListing(
            source="adzuna",
            source_job_id=str(entry.get("id")) if entry.get("id") else None,
            title=entry.get("title", "Untitled role"),
            company=company,
            location=location,
            description_text=entry.get("description", ""),
            url=entry.get("redirect_url", ""),
            salary_min=int(entry["salary_min"]) if entry.get("salary_min") else None,
            salary_max=int(entry["salary_max"]) if entry.get("salary_max") else None,
            posted_at=posted_at,
        )
